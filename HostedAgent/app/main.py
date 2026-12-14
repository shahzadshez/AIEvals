import asyncio
import json
import time
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from langgraph.errors import GraphRecursionError

from .agent import build_agent
from .auth import require_bearer_token
from .config import Settings
from .records import write_record
from .schemas import ChatRequest, ChatResponse

def create_app(agent_factory: Callable = build_agent, token: str | None = None, gemini_key: str | None = None,
               record_dir: Path | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.settings = Settings.from_env(token_override=token, gemini_key_override=gemini_key)
        app.state.agent = agent_factory()
        yield

    app = FastAPI(title="Hosted Refund Agent", version="1.0.0", lifespan=lifespan)
    app.state.record_dir = record_dir

    @app.middleware("http")
    async def request_id_header(request: Request, call_next):
        request.state.request_id = str(uuid.uuid4())
        request.state.request_started_at = time.perf_counter()
        response = await call_next(request)
        response.headers["X-Request-ID"] = request.state.request_id
        return response

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException):
        request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
        rejected_request_record(request, request_id, str(exc.detail))
        return JSONResponse(status_code=exc.status_code,
                            content={"detail": exc.detail, "request_id": request_id},
                            headers={**(exc.headers or {}), "X-Request-ID": request_id})

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
        rejected_request_record(request, request_id, "Request validation failed.")
        return JSONResponse(status_code=422,
                            content={"detail": jsonable_encoder(exc.errors()), "request_id": request_id},
                            headers={"X-Request-ID": request_id})

    @app.exception_handler(Exception)
    async def unexpected_error(request: Request, exc: Exception):
        request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
        rejected_request_record(request, request_id, "Internal server error.")
        return JSONResponse(status_code=500,
                            content={"detail": "Internal server error.", "request_id": request_id},
                            headers={"X-Request-ID": request_id})

    @app.get("/health")
    async def health(request: Request):
        return {"status": "ok", "request_id": request.state.request_id}

    def save(record: dict):
        write_record(record, app.state.record_dir) if app.state.record_dir else write_record(record)

    def rejected_request_record(request: Request, request_id: str, error: str):
        if request.url.path != "/v1/chat" or getattr(request.state, "record_written", False):
            return
        raw_body = getattr(request, "_body", b"")
        try:
            body = json.loads(raw_body) if raw_body else {}
        except (TypeError, ValueError):
            body = {}
        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "request_id": request_id,
            "conversation_id": body.get("conversation_id") if isinstance(body, dict) else None,
            "agent_input": body.get("message") if isinstance(body, dict) else None,
            "answer": None,
            "error": error,
            "conversation_status": "error",
            "tool_calls": [],
            "duration_seconds": round(time.perf_counter() - request.state.request_started_at, 6),
        }
        save(record)

    @app.post("/v1/chat", response_model=ChatResponse, dependencies=[Depends(require_bearer_token)])
    async def chat(payload: ChatRequest, request: Request):
        request_id = request.state.request_id
        conversation_id = payload.conversation_id or str(uuid.uuid4())
        started = asyncio.get_running_loop().time()
        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "request_id": request_id,
            "conversation_id": conversation_id,
            "agent_input": payload.message,
            "answer": None,
            "error": None,
            "conversation_status": "unknown",
            "tool_calls": [],
        }
        try:
            result = await asyncio.wait_for(
                asyncio.to_thread(
                    request.app.state.agent.invoke,
                    {"messages": [{"role": "user", "content": payload.message}]},
                    config={"configurable": {"thread_id": conversation_id}, "recursion_limit": 20},
                ),
                timeout=request.app.state.settings.agent_request_timeout_seconds,
            )
            structured = result["structured_response"]
            answer = structured.answer
            continuing = structured.conversation
            calls = []
            for message in result.get("messages", []):
                for call in getattr(message, "tool_calls", []) or []:
                    safe_call = {"name": call.get("name", ""), "args": call.get("args", {})}
                    calls.append(safe_call)
            for message in result.get("messages", []):
                name = getattr(message, "name", None)
                if name:
                    calls.append({"name": name, "args": {}, "result": getattr(message, "content", None)})
            status = "in_progress" if continuing else "completed"
            record.update(answer=answer, conversation_status=status, tool_calls=calls)
            response = ChatResponse(answer=answer, conversation_status=status, request_id=request_id,
                                    conversation_id=conversation_id, tool_calls=calls)
            return JSONResponse(content=response.model_dump(), headers={"X-Request-ID": request_id})
        except (TimeoutError, asyncio.TimeoutError) as exc:
            record.update(error="The refund agent timed out while waiting for Gemini.", conversation_status="error")
            raise HTTPException(status_code=504, detail=record["error"], headers={"X-Request-ID": request_id}) from exc
        except GraphRecursionError as exc:
            record.update(error="The agent exceeded its step limit.", conversation_status="error")
            raise HTTPException(status_code=500, detail=record["error"], headers={"X-Request-ID": request_id}) from exc
        except Exception as exc:
            if is_timeout_error(exc):
                record.update(error="The Gemini request timed out while waiting for a response.", conversation_status="error")
                raise HTTPException(status_code=504, detail=record["error"], headers={"X-Request-ID": request_id}) from exc
            record.update(error=f"Agent request failed: {type(exc).__name__}", conversation_status="error")
            raise HTTPException(status_code=502, detail="The refund agent could not complete the request.", headers={"X-Request-ID": request_id}) from exc
        finally:
            record["duration_seconds"] = round(asyncio.get_running_loop().time() - started, 6)
            request.state.record_written = True
            save(record)

    return app


def is_timeout_error(error: Exception) -> bool:
    """Recognize timeout exceptions wrapped by model/provider libraries."""
    pending: list[BaseException] = [error]
    seen: set[int] = set()
    while pending:
        current = pending.pop()
        if id(current) in seen:
            continue
        seen.add(id(current))
        name = type(current).__name__.lower()
        if "timeout" in name or "deadlineexceeded" in name:
            return True
        if getattr(current, "code", None) in (408, 504) or getattr(current, "status_code", None) in (408, 504):
            return True
        if current.__cause__ is not None:
            pending.append(current.__cause__)
        if current.__context__ is not None:
            pending.append(current.__context__)
    return False


app = create_app()
