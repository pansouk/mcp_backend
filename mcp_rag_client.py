import asyncio
import os
import string

from anthropic import Anthropic
from dotenv import load_dotenv
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

load_dotenv()


def clean_text(text: str) -> str:
    """Lowercase + remove punctuation for simple keyword matching"""
    return text.translate(str.maketrans("", "", string.punctuation)).lower()


def simple_search(question: str, lines: list[str]) -> list[str]:
    """
    Very basic retreiver:
    - tokenizes the question
    - returns any line that contains at least one question word
    """
    question_words = clean_text(question).split()
    results: list[str] = []

    for line in lines:
        line_clean = clean_text(line)
        if any(word in line_clean for word in question_words):
            results.append(line.strip())

    return results


def get_claude_client() -> Anthropic:
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError("Api key not present!")
    return Anthropic(api_key=api_key)


def ask_claude(question: str, context_lines: list[str]) -> str:
    """
    Call Claude with the retreived context + use question.
    Return a short, grounded answer.
    """
    client = get_claude_client()

    context_text = (
        "\n".join(context_lines) if context_lines else "(no relevant context found)"
    )

    response = client.messages.create(
        model=os.getenv("MODEL", "claude-sonnet-4-5-20250929"),
        max_tokens=200,
        system=(
            "You are a helpful assistant. "
            "You must answer the user's question using ONLY the provided context. "
            "If the context does not contain the answer, say you don't know. "
            "Keep the answer brief and to the point."
        ),
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": (
                            "Here is some context from an MCP Knowledge resourse:\n\n"
                            f"{context_text}\n\n"
                            f"Question:\n{question}\n\n"
                            "Answer using ony the context above."
                        ),
                    }
                ],
            }
        ],
    )

    for block in response.content:
        if getattr(block, "type", "") == "text":
            return block.text.strip()

    return "No text response from Claude"


# MCP Client Logic


async def run_demo() -> None:
    print("=== Hands-On: MCP Reteival Backend + Claude (with .env) ===\n")

    # 1. Configure parameters to the MCP Server
    server_params = StdioServerParameters(
        command="python", args=["mcp_kb_server.py"], env=None
    )

    # 2. Open stdio transport and MCP client session
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            # 3. Initialize MCP Session
            await session.initialize()

            # 4. List available resources (for visibility in the demo)
            resources = await session.list_resources()
            print("MCP Resources:")
            for res in resources.resources:
                print(" -", res.uri)

            print("\nReading resource: kb://knowledge\n")

            # 5. Read the knowledge resource via MCP
            # read_resource returns: (meta, ('contents', [TextResourceContents(...)]))
            meta, contents_wrapper = await session.read_resource("kb://knowledge")

            text = ""

            # Typical shape: ("contents", [TextResourcesContents(...), ...])
            if (
                isinstance(contents_wrapper, tuple)
                and len(contents_wrapper) == 2
                and contents_wrapper[0] == "contents"
            ):
                items = contents_wrapper[1]
                text_parts: list[str] = []
                for item in items:
                    item_text = getattr(item, "text", None)
                    if item_text:
                        text_parts.append(item_text)
                text = "\n".join(text_parts)
            else:
                # Fallback to other possible shapes
                if isinstance(contents_wrapper, bytes):
                    text = contents_wrapper.decode("utf-8", errors="ignore")
                else:
                    text = str(contents_wrapper)

            lines = text.splitlines()

            # 6. Ask a question
            question = input("Ask a question:\n>")

            # 7. Retrieve relevant lines from the MCP-provided content
            matches = simple_search(question, lines)

            print("\n--- Retreived Context (from MCP resources kb://knowlwdge) ---")
            if not matches:
                print("No relevant information found in knoledge.txt via MCP.")
            else:
                # Show only the first 3 lines to keep output short
                max_to_show = 3
                for m in matches[:max_to_show]:
                    print("-", m)
                if len(matches) > max_to_show:
                    print(f"... (+{len(matches) - max_to_show} more lines not shown)")

            # 8. Call Claude with the retreived context
            print("\nQuering Claude...\n")
            try:
                answer = ask_claude(question, matches)
            except Exception as e:
                print("Error calling Claude:", e)
                return

            # 9. Show Claude's grounded answer
            print("--- Claude's Grounded Answer ---")
            print(answer)


def main() -> None:
    asyncio.run(run_demo())


if __name__ == "__main__":
    main()
