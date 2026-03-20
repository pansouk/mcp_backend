# MCP RAG Backend

A hands-on demo of a Retrieval-Augmented Generation (RAG) pipeline using the Model Context Protocol (MCP) and Claude.

## Architecture

```
User Question
     │
     ▼
mcp_rag_client.py          (MCP Client + RAG orchestrator)
     │
     │  stdio transport
     ▼
mcp_kb_server.py           (MCP Server — Knowledge Base)
     │
     │  reads
     ▼
knowledge.txt              (plain-text knowledge base)
     │
     │  matched lines returned to client
     ▼
simple_search()            (keyword-based retriever)
     │
     │  relevant context
     ▼
ask_claude()               (Anthropic API call)
     │
     ▼
Grounded Answer
```

## Files

| File | Role |
|------|------|
| `mcp_kb_server.py` | MCP server that exposes `knowledge.txt` as a resource at `kb://knowledge` |
| `mcp_rag_client.py` | MCP client that reads the resource, retrieves relevant lines, and queries Claude |
| `knowledge.txt` | Plain-text knowledge base (one fact / paragraph per line) |
| `.env` | Runtime secrets (not committed — copy from `.env-dist`) |

## How It Works

### 1. MCP Server (`mcp_kb_server.py`)

- Built with `FastMCP`.
- Registers a single resource at the URI `kb://knowledge`.
- When a client reads that resource it opens `knowledge.txt` and returns the full text as a plain string.
- Run standalone: `python mcp_kb_server.py`

### 2. MCP Client / RAG pipeline (`mcp_rag_client.py`)

Runs as a single async session (`run_demo`):

1. **Spawn the server** — launches `mcp_kb_server.py` as a subprocess over stdio (`StdioServerParameters`).
2. **Initialize session** — performs the MCP handshake (`session.initialize()`).
3. **List resources** — calls `session.list_resources()` and prints the available URIs.
4. **Read knowledge** — calls `session.read_resource("kb://knowledge")` and unpacks the returned `TextResourceContents` into a plain string.
5. **Accept a question** — prompts the user for input.
6. **Retrieve** (`simple_search`) — tokenises the question (lowercased, punctuation removed) and returns every line from the knowledge base that contains at least one of the question's words.
7. **Generate** (`ask_claude`) — sends the retrieved lines as grounded context to Claude via the Anthropic API. The system prompt instructs Claude to answer **only** from the provided context and to say "I don't know" if the context is insufficient.
8. **Display** — prints the retrieved context snippets and Claude's final answer.

### 3. Retriever (`simple_search`)

A minimal keyword-matching retriever:
- Cleans both the question and each knowledge-base line (lowercase + strip punctuation).
- Returns all lines that contain **any** word from the question.
- No embeddings, no vector store — intentionally simple for demonstration purposes.

### 4. Generator (`ask_claude`)

Calls `client.messages.create` with:
- **Model**: configured via `MODEL` env var (default: `claude-sonnet-4-5-20250929`).
- **Max tokens**: 200.
- **System prompt**: restricts the model to only use the supplied context.
- **User message**: context lines + the original question.

## Setup

### Prerequisites

- Python ≥ 3.11
- [uv](https://docs.astral.sh/uv/) (recommended) or pip

### Install dependencies

```bash
uv sync
# or
pip install -e .
```

### Configure environment

```bash
cp .env-dist .env
# Edit .env and set:
# ANTHROPIC_API_KEY=sk-ant-...
# MODEL=claude-sonnet-4-6          # optional, uses default if blank
```

### Run

```bash
python mcp_rag_client.py
```

You will be prompted to enter a question. The client spins up the MCP server automatically.

## Example Session

```
=== Hands-On: MCP Retrieval Backend + Claude (with .env) ===

MCP Resources:
 - kb://knowledge

Reading resource: kb://knowledge

Ask a question:
> Who is Mara Voss?

--- Retrieved Context (from MCP resources kb://knowledge) ---
- Mara pulled her coat tighter and listened.
- "Mara Voss," he said, when she was close enough.
- Because you know the eastern docks...

Querying Claude...

--- Claude's Grounded Answer ---
Mara Voss is a woman in Crestwick who has knowledge of the eastern docks ...
```

## Dependencies

| Package | Purpose |
|---------|---------|
| `anthropic` | Anthropic Python SDK for calling Claude |
| `mcp` | Model Context Protocol SDK (server + client) |
| `python-dotenv` | Load `.env` into environment variables |
