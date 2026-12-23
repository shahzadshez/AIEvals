# Hosted Refund Agent API

Standalone FastAPI service for the sample refund agent. The prompt, schemas, purchase data, and tools are local to this project; no import from the repository's `Agent/` directory is required. Refund ticket issuance only returns a sample confirmation and has no external effect.

## Requirements and local setup

Use Python 3.13+ and `uv`. From `HostedAgent/`:

```powershell
uv sync --group dev
Copy-Item .env.example .env
```

Set `GEMINI_API_KEY` and `HOSTED_AGENT_TOKEN` in `.env`. Use a long random value for the service token. The required environment variables are:

| Variable | Required | Default | Purpose |
| --- | --- | --- | --- |
| `GEMINI_API_KEY` | Yes | — | Gemini credential |
| `HOSTED_AGENT_TOKEN` | Yes | — | Bearer token required by chat |
| `GEMINI_MODEL` | No | `gemini-3.5-flash-lite` | Gemini model name |
| `GEMINI_TIMEOUT_SECONDS` | No | `30` | Per Gemini request timeout |
| `GEMINI_MAX_RETRIES` | No | `2` | Explicit model retry count |
| `AGENT_REQUEST_TIMEOUT_SECONDS` | No | Computed from Gemini timeout/retries plus 5 seconds | Overall API agent deadline |

The service fails during startup if either required credential is missing. Conversation transcripts are stored on disk, grouped by conversation ID. LangGraph's in-memory checkpointer still holds the live agent state, so a saved transcript remains available after restart but cannot currently resume the agent's internal state. Run one service process for v1.

## Run locally

```powershell
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Public readiness check:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
```

Authenticated chat example:

```powershell
curl.exe -X POST http://127.0.0.1:8000/v1/chat `
  -H "Authorization: Bearer $env:HOSTED_AGENT_TOKEN" `
  -H "Content-Type: application/json" `
  -d '{"message":"I need help with a refund"}'
```

Send the returned `conversation_id` with the next message to continue the same LangGraph thread. Every chat response includes a unique `request_id` in its JSON body and `X-Request-ID` header, plus answer, `conversation_status` (`in_progress` or `completed`), and sanitized tool-call details.

Each chat attempt is appended atomically to one conversation transcript in `chat/`, keyed by a hash of its conversation ID. The transcript includes the conversation ID and a `messages` array; each entry includes timestamp, request ID, input, answer or error, conversation status, tool calls, and duration. Generated JSON transcripts are ignored by Git. Requests rejected before an authenticated chat is accepted are not added to a conversation transcript.

## Tests

```powershell
uv run pytest
```

Tests use a fake agent and do not call Gemini or create real refund side effects.
