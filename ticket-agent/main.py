"""
AI-Powered Enterprise Ticket Assistant
FastAPI wrapper around existing Groq router + MCP ticket tools.

Engineering Improvement: Conversation Memory
- Each session (by session_id) retains message history
- The LLM sees prior turns, enabling follow-up questions like
  "close the one I just created"
"""

import asyncio
import uuid
from contextlib import asynccontextmanager
from collections import defaultdict
from typing import Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from router import ToolRouter
from models.schema import ToolCall, FinalAnswer

# ---------------------------------------------------------------------------
# Globals
# ---------------------------------------------------------------------------
router = ToolRouter()
# session_id -> list of {"role": ..., "content": ...}
memory: dict[str, list] = defaultdict(list)
MAX_HISTORY = 20   # keep last 20 messages per session to cap token usage
MAX_ITER = 5


# ---------------------------------------------------------------------------
# Request / Response schemas
# ---------------------------------------------------------------------------
class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=500)
    session_id: Optional[str] = Field(
        default=None,
        description="Omit to start a new session; pass back to continue a conversation"
    )

class AskResponse(BaseModel):
    answer: str
    session_id: str
    iterations: int


# ---------------------------------------------------------------------------
# Core agent loop (reuses your existing router + MCP)
# ---------------------------------------------------------------------------
async def run_agent(question: str, session_id: str) -> tuple[str, int]:
    """Run the Groq router + MCP tool loop and return (answer, iterations)."""

    server_params = StdioServerParameters(
        command="python",
        args=["mcp_server.py"]
    )

    # Append user message to persistent memory
    memory[session_id].append({"role": "user", "content": question})

    # Trim to last MAX_HISTORY messages to avoid ballooning token usage
    messages = memory[session_id][-MAX_HISTORY:]

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            iterations = 0
            for i in range(MAX_ITER):
                iterations = i + 1
                response = router.route(messages)

                if isinstance(response, FinalAnswer):
                    # Persist assistant answer to memory
                    memory[session_id].append(
                        {"role": "assistant", "content": response.final_answer}
                    )
                    return response.final_answer, iterations

                if isinstance(response, ToolCall):
                    try:
                        tool_result = await session.call_tool(
                            response.tool, response.arguments
                        )
                        tool_output = tool_result.content[0].text
                    except Exception as e:
                        # Fallback: inject error so LLM can recover gracefully
                        tool_output = f"Tool error: {str(e)}"

                    messages.append(
                        {"role": "assistant", "content": response.model_dump_json()}
                    )
                    messages.append(
                        {"role": "user", "content": f"Tool Result:\n{tool_output}"}
                    )

            # Exceeded max iterations — return graceful fallback
            fallback = "I wasn't able to complete your request in time. Please try rephrasing."
            memory[session_id].append({"role": "assistant", "content": fallback})
            return fallback, iterations


# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------
app = FastAPI(
    title="Enterprise Ticket Assistant",
    description="AI agent for ticket management via Groq + MCP",
    version="1.0.0"
)


@app.post("/ask", response_model=AskResponse)
async def ask(body: AskRequest):
    """
    Main endpoint. Accepts a question, routes it through the Groq LLM,
    calls MCP ticket tools as needed, and returns a final answer.

    Pass session_id back across requests to enable conversation memory.
    """
    # Validate question isn't just whitespace
    question = body.question.strip()
    if not question:
        raise HTTPException(status_code=422, detail="Question cannot be empty.")

    # Create or reuse session
    session_id = body.session_id or str(uuid.uuid4())

    try:
        answer, iterations = await run_agent(question, session_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent error: {str(e)}")

    return AskResponse(answer=answer, session_id=session_id, iterations=iterations)


@app.delete("/session/{session_id}")
def clear_session(session_id: str):
    """Clear conversation memory for a session."""
    memory.pop(session_id, None)
    return {"cleared": session_id}


@app.get("/health")
def health():
    return {"status": "ok"}