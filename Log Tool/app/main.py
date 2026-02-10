from __future__ import annotations

import asyncio
import logging
import os
import uuid
from functools import partial
from pathlib import Path

import anyio
from fastapi import FastAPI, HTTPException, Request, WebSocket
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field
from pydantic import field_validator

from .ssh_manager import SSHCommandError, SSHManager

APP_PORT = int(os.getenv("APP_PORT", "8501"))
DEFAULT_TAIL_LINES = int(os.getenv("DEFAULT_TAIL_LINES", "200"))
DEFAULT_USE_SUDO = os.getenv("DEFAULT_USE_SUDO", "true").strip().lower() in {"1", "true", "yes", "on"}
DEFAULT_SSH_HOST = os.getenv("DEFAULT_SSH_HOST", "").strip()
DEFAULT_SSH_PORT = int(os.getenv("DEFAULT_SSH_PORT", "22"))
DEFAULT_SSH_USERNAME = os.getenv("DEFAULT_SSH_USERNAME", "").strip()

TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

app = FastAPI(title="Docker Log Viewer Tool")

logger = logging.getLogger("log_tool")

_sessions: dict[str, SSHManager] = {}
_sessions_lock = asyncio.Lock()


class ConnectRequest(BaseModel):
    host: str = Field(..., min_length=1, description="IP/hostname của server")
    username: str = Field(..., min_length=1, description="SSH username")
    password: str = Field(..., min_length=1, description="SSH password")
    port: int = Field(22, ge=1, le=65535, description="SSH port")
    use_sudo: bool = Field(True, description="Chạy docker qua sudo")

    @field_validator("host", "username")
    @classmethod
    def _strip_non_empty(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Không được để trống.")
        return stripped


async def _get_manager(session_id: str) -> SSHManager:
    async with _sessions_lock:
        manager = _sessions.get(session_id)
    if manager is None:
        raise HTTPException(status_code=401, detail="Session không hợp lệ hoặc đã hết hạn.")
    return manager


def _require_session_id(request: Request) -> str:
    session_id = request.headers.get("x-session-id")
    if not session_id:
        raise HTTPException(status_code=401, detail="Thiếu X-Session-ID.")
    return session_id


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": f"Internal error: {exc}"})


@app.get("/", response_class=HTMLResponse)
async def index(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "default_tail_lines": DEFAULT_TAIL_LINES,
            "default_use_sudo": DEFAULT_USE_SUDO,
            "default_ssh_host": DEFAULT_SSH_HOST,
            "default_ssh_port": DEFAULT_SSH_PORT,
            "default_ssh_username": DEFAULT_SSH_USERNAME,
        },
    )


@app.post("/api/connect")
async def api_connect(payload: ConnectRequest) -> dict[str, str]:
    manager = SSHManager(
        host=payload.host,
        username=payload.username,
        password=payload.password,
        port=payload.port,
        use_sudo=payload.use_sudo,
    )

    try:
        await anyio.to_thread.run_sync(manager.connect)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Kết nối SSH thất bại: {exc}") from exc

    session_id = uuid.uuid4().hex
    async with _sessions_lock:
        _sessions[session_id] = manager
    return {"session_id": session_id}


@app.post("/api/disconnect")
async def api_disconnect(request: Request) -> dict[str, bool]:
    session_id = _require_session_id(request)
    async with _sessions_lock:
        manager = _sessions.pop(session_id, None)

    if manager is not None:
        await anyio.to_thread.run_sync(manager.disconnect)
    return {"ok": True}


@app.get("/api/containers")
async def api_containers(request: Request) -> dict[str, object]:
    session_id = _require_session_id(request)
    manager = await _get_manager(session_id)
    try:
        containers = await anyio.to_thread.run_sync(manager.list_containers)
    except SSHCommandError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Lỗi khi lấy containers: {exc}") from exc
    return {"containers": containers}


@app.get("/api/logs/{container_id}")
async def api_logs(container_id: str, request: Request, tail: int = DEFAULT_TAIL_LINES) -> dict[str, object]:
    session_id = _require_session_id(request)
    manager = await _get_manager(session_id)
    tail = max(1, min(5000, int(tail)))
    try:
        logs = await anyio.to_thread.run_sync(partial(manager.get_logs, container_id, tail=tail))
    except SSHCommandError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Lỗi khi lấy logs: {exc}") from exc
    return {"container_id": container_id, "tail": tail, "logs": logs}


@app.websocket("/ws/logs/{container_id}")
async def ws_logs(websocket: WebSocket, container_id: str) -> None:
    session_id = websocket.query_params.get("session_id")
    tail_raw = websocket.query_params.get("tail") or str(DEFAULT_TAIL_LINES)

    if not session_id:
        await websocket.close(code=4401)
        return

    try:
        tail = max(1, min(5000, int(tail_raw)))
    except ValueError:
        tail = DEFAULT_TAIL_LINES

    manager = await _get_manager(session_id)
    await websocket.accept()

    try:
        channel = await anyio.to_thread.run_sync(partial(manager.open_logs_stream, container_id, tail=tail))
    except Exception as exc:
        await websocket.send_text(f"[error] Không thể mở stream logs: {exc}")
        await websocket.close(code=1011)
        return

    try:
        while True:
            if channel.recv_ready():
                data = channel.recv(4096)
                if not data:
                    break
                await websocket.send_text(data.decode(errors="replace"))
                continue

            if channel.exit_status_ready():
                if not channel.recv_ready():
                    break

            await asyncio.sleep(0.1)
    except Exception:
        # Client đóng kết nối hoặc lỗi I/O.
        pass
    finally:
        try:
            channel.close()
        except Exception:
            pass
