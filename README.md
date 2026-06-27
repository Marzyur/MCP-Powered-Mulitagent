# AI-Powered Enterprise Ticket Assistant

An end-to-end AI agent that accepts plain English questions via a REST API and performs real business actions — creating, listing, closing, and fetching support tickets.

---

## Stack

- **FastAPI** — REST API layer
- **Groq** — LLaMA 3.3 70B as the reasoning/routing LLM
- **MCP** (Model Context Protocol) — tool execution layer
- **Pydantic** — request validation
- **Python 3.10+**

---

## Architecture

```
POST /ask
    └── FastAPI (main.py)
         ├── Input validation (Pydantic)
         ├── Conversation memory (session_id)
         └── Agent loop
              ├── router.py  →  Groq LLM decides tool or final answer
              └── mcp_server.py  →  executes ticket tools
                   └── tools/ticket_store.py  →  reads/writes ticket.json
```

---

## Project Structure

```
ticket-agent/
├── main.py               # FastAPI app, agent loop, conversation memory
├── router.py             # Groq LLM router — returns ToolCall or FinalAnswer
├── mcp_instance.py       # Shared FastMCP instance (breaks circular import)
├── mcp_server.py         # MCP server entry point
├── tools/
│   └── ticket_store.py   # MCP tool definitions (create, list, close, get, find)
├── models/
│   └── schema.py         # Pydantic models — Ticket, ToolCall, FinalAnswer
├── ticket.json           # Mock ticket data store
├── .env                  # GROQ_API_KEY
└── requirements.txt
```

---

## Setup

```bash
git clone <your-repo-url>
cd ticket-agent

python -m venv env
# Windows
.\env\Scripts\activate
# Mac/Linux
source env/bin/activate

pip install -r requirements.txt
```

Create a `.env` file:

```
GROQ_API_KEY=your_groq_api_key_here
```

---

## Run

```bash
uvicorn main:app --reload
```

API is live at `http://localhost:8000`
Swagger UI at `http://localhost:8000/docs`

---

## API

### `POST /ask`

```json
{
  "question": "List all tickets",
  "session_id": "optional — omit to start a new session"
}
```

Response:

```json
{
  "answer": "Here are all tickets: ...",
  "session_id": "2b859785-2b22-41e7-854e-c174388daed6",
  "iterations": 2
}
```

### `DELETE /session/{session_id}`

Clears conversation memory for a session.

### `GET /health`

Returns `{ "status": "ok" }`.

---

## Test Inputs

**Normal query**
```json
{ "question": "List all tickets" }
```

**Challenging — Turn 1**
```json
{ "question": "there is a problem with the payment gateway, raise a ticket" }
```

**Challenging — Turn 2** (paste session_id from Turn 1)
```json
{
  "question": "close it",
  "session_id": "PASTE_SESSION_ID_HERE"
}
```

Turn 2 works with no ticket ID typed — conversation memory gives the LLM full context from Turn 1.

---

## Available Tools

| Tool | Description |
|---|---|
| `create_ticket(title)` | Creates a new open ticket |
| `list_tickets()` | Returns all tickets |
| `close_ticket(ticket_id)` | Closes a ticket by ID |
| `get_ticket(ticket_id)` | Fetches a single ticket by ID |
| `find_ticket_by_title(title)` | Finds a ticket by title (case-insensitive) |

---

## Engineering Highlights

**Conversation memory** — each session stores a message history keyed by `session_id`. The LLM sees the full history on every call, enabling natural follow-up queries. Trimmed to the last 20 messages to control token usage.

**Circular import fix** — `mcp_server.py` and `ticket_store.py` previously imported from each other, crashing the server on startup. Resolved by extracting `mcp_instance.py` as a neutral shared module.

**Error handling** — tool call failures are caught and fed back to the LLM as context so it can recover gracefully. Max iteration fallback prevents infinite loops.

**Input validation** — Pydantic enforces `min_length=1`, `max_length=500` on questions, returning clean 422 errors before the LLM is ever called.

---

## Tradeoff

Session memory uses an in-process Python dict — zero dependencies, instant to implement. Resets on server restart and won't work across multiple workers. The production upgrade is Redis, swappable in one function inside `main.py`.
