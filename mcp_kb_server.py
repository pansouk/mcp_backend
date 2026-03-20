import os
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Knowledge Base Server")

DATA_FILE = "knowledge.txt"


@mcp.resource("kb://knowledge")
def read_knowledge() -> str:
    """
    Expose the content of knowledge.txt as plain text.

    IMPORTANT:
    We return ONLY a string here (no (content, mime_type) tuple),
    so that the MCP client receives content as str or bytes.
    """
    if not os.path.exists(DATA_FILE):
        return "[ERROR] knowledge.txt not found. Please create it in the same folder."

    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return f.read()


if __name__ == "__main__":
    mcp.run()
