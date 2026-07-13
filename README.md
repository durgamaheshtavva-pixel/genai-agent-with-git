# GenAI Tool-Using Agent

A production-ready, provider-agnostic AI agent built in Python. It can reason,
call tools (calculator, web search, file reading), and expose itself via a
**FastAPI** backend and a **Streamlit** chat UI.

Works with **Anthropic Claude** or **OpenAI GPT** — just set the matching API
key and the agent auto-selects the provider.

## Features

- 🔧 **Tool-calling agent loop** — model decides when to call tools, agent executes them, results are fed back until a final answer is produced.
- 🔌 **Provider-agnostic** — swap between Anthropic and OpenAI with zero code changes (env var driven).
- 🧰 **Built-in tools** — calculator (safe AST eval), web search (DuckDuckGo, no API key needed), local file reader.
- ⚡ **FastAPI backend** — `/chat` endpoint with session/conversation history.
- 🖥️ **Streamlit UI** — simple chat interface for local testing/demos.
- 🐳 **Dockerized** — `Dockerfile` + `docker-compose.yml` included.
- ✅ **Tests** — pytest suite covering tools and agent logic.
- 🔁 **CI** — GitHub Actions workflow runs tests on every push.

## Architecture

```
User (Streamlit UI / HTTP client)
        │
        ▼
   FastAPI  /chat
        │
        ▼
     Agent  ──────┐
        │         │  tool calls
        ▼         ▼
  LLM Provider   Tools
 (Claude/OpenAI) (calculator, web_search, file_tools)
```

The agent loop (`src/agent.py`):
1. Send conversation + tool definitions to the LLM provider.
2. If the model requests a tool call, execute it locally and append the result.
3. Repeat until the model returns a final text answer.
4. Return the answer (plus the full trace, for debugging/UI display).

## Project Structure

```
genai-agent/
├── src/
│   ├── config.py          # env/config loading, provider selection
│   ├── llm_providers.py   # Anthropic + OpenAI adapters, unified interface
│   ├── agent.py           # core agent loop
│   └── tools/
│       ├── calculator.py  # safe arithmetic evaluation
│       ├── web_search.py  # DuckDuckGo search (no key required)
│       └── file_tools.py  # sandboxed local file reading
├── api/
│   └── main.py             # FastAPI app
├── app/
│   └── streamlit_app.py    # Streamlit chat UI
├── tests/
│   └── test_agent.py
├── .github/workflows/ci.yml
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── .env.example
```

## Setup

```bash
git clone <your-repo-url>
cd genai-agent
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# edit .env and set ANTHROPIC_API_KEY or OPENAI_API_KEY
```

## Running

### FastAPI backend

```bash
uvicorn api.main:app --reload --port 8000
```

Then:

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What is 342 * 17, and then search for who invented the calculator?"}'
```

### Streamlit UI

```bash
streamlit run app/streamlit_app.py
```

Open the printed local URL and chat with the agent directly.

### Docker

```bash
docker compose up --build
```
This starts the FastAPI backend on `:8000`. Add `ANTHROPIC_API_KEY` / `OPENAI_API_KEY` to a `.env` file first (used automatically by `docker-compose.yml`).

## Configuration

Set exactly one of these in `.env` (or export as environment variables):

| Variable | Description |
|---|---|
| `ANTHROPIC_API_KEY` | Uses Claude (`claude-sonnet-4-6` by default) |
| `OPENAI_API_KEY` | Uses OpenAI (`gpt-4o-mini` by default) |

Override the model with `LLM_MODEL=...` in `.env`.

## Adding a new tool

1. Create a function in `src/tools/your_tool.py` that takes keyword args and returns a string.
2. Register it in `src/tools/__init__.py`'s `TOOL_REGISTRY` and `TOOL_SCHEMAS`.
3. The agent will automatically expose it to the LLM and route calls to it.

## Testing

```bash
pytest -v
```

## License

MIT — see `LICENSE`.
