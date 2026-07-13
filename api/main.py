"""
FastAPI backend exposing the agent over HTTP.

Run with:
    uvicorn api.main:app --reload --port 8000
"""
import sys
import uuid
from pathlib import Path

# Ensure repo root is importable regardless of cwd
sys.path.append(str(Path(__file__).resolve().parent.parent))

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from src.agent import Agent

app = FastAPI(title="GenAI Tool-Using Agent API", version="1.0.0")

# In-memory session store: session_id -> native provider message history.
# Swap for Redis/DB in production.
_SESSIONS: dict[str, list[dict]] = {}

_agent: Agent | None = None


def get_agent() -> Agent:
    global _agent
    if _agent is None:
        _agent = Agent()
    return _agent


class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None


class ChatResponse(BaseModel):
    session_id: str
    answer: str
    trace: list[dict]


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    if not req.message.strip():
        raise HTTPException(status_code=400, detail="message must not be empty")

    session_id = req.session_id or str(uuid.uuid4())
    history = _SESSIONS.get(session_id, [])

    try:
        agent = get_agent()
        result = agent.run(req.message, history=history)
    except Exception as e:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(e)) from e

    # NOTE: for simplicity, session memory only retains the final user/assistant
    # text turns (not intermediate tool-call blocks). This keeps multi-turn
    # chat working across both providers without leaking provider-specific
    # message formats between turns. For full tool-trace memory, persist
    # `result.trace` alongside the session and reconstruct native messages
    # per-provider instead.
    _SESSIONS[session_id] = history + [
        {"role": "user", "content": req.message},
        {"role": "assistant", "content": result.answer},
    ]

    return ChatResponse(session_id=session_id, answer=result.answer, trace=result.trace)


@app.delete("/session/{session_id}")
def clear_session(session_id: str):
    _SESSIONS.pop(session_id, None)
    return {"status": "cleared"}
