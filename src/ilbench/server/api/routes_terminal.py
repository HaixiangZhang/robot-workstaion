import asyncio
import json
import os
import pty
import fcntl
import signal
import struct
import subprocess
import termios
from contextlib import suppress
from urllib.parse import urlparse

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from ...paths import PROJECT_ROOT

router = APIRouter(tags=['terminal'])

DEFAULT_COLS = 120
DEFAULT_ROWS = 30
MAX_CHUNK = 65536


def _resize(fd: int, rows: int, cols: int) -> None:
    try:
        fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack('HHHH', rows, cols, 0, 0))
    except OSError:
        pass


def _spawn():
    master, slave = pty.openpty()
    env = {**os.environ, 'PYTHONPATH': 'src', 'TERM': 'xterm-256color'}
    process = subprocess.Popen(
        [os.environ.get('SHELL') or '/bin/bash', '-l'],
        stdin=slave,
        stdout=slave,
        stderr=slave,
        cwd=PROJECT_ROOT,
        env=env,
        start_new_session=True,
        close_fds=True,
    )
    os.close(slave)
    _resize(master, DEFAULT_ROWS, DEFAULT_COLS)
    return master, process


def _allowed_origin(origin: str) -> bool:
    if not origin:
        return True
    return urlparse(origin).hostname in {'127.0.0.1', 'localhost', '::1'}


def _size(message: dict, key: str, default: int, low: int, high: int) -> int:
    try:
        value = int(message.get(key, default))
    except (TypeError, ValueError):
        return default
    return max(low, min(high, value))


@router.websocket('/terminal/ws')
async def terminal_session(websocket: WebSocket):
    if not _allowed_origin(websocket.headers.get('origin', '')):
        await websocket.close(code=1008)
        return

    await websocket.accept()
    master, process = _spawn()
    loop = asyncio.get_running_loop()
    queue: asyncio.Queue = asyncio.Queue()

    def on_readable() -> None:
        try:
            chunk = os.read(master, MAX_CHUNK)
        except OSError:
            chunk = b''
        if chunk:
            queue.put_nowait(chunk)
        else:
            with suppress(ValueError):
                loop.remove_reader(master)
            queue.put_nowait(None)

    loop.add_reader(master, on_readable)

    async def pump() -> None:
        while True:
            chunk = await queue.get()
            if chunk is None:
                break
            try:
                await websocket.send_text(chunk.decode('utf-8', errors='replace'))
            except Exception:
                break

    pump_task = asyncio.create_task(pump())
    try:
        while True:
            raw = await websocket.receive_text()
            try:
                message = json.loads(raw)
            except ValueError:
                continue
            if message.get('type') == 'input':
                os.write(master, str(message.get('data', '')).encode())
            elif message.get('type') == 'resize':
                _resize(
                    master,
                    _size(message, 'rows', DEFAULT_ROWS, 5, 200),
                    _size(message, 'cols', DEFAULT_COLS, 20, 400),
                )
    except (WebSocketDisconnect, RuntimeError):
        pass
    finally:
        pump_task.cancel()
        with suppress(ValueError):
            loop.remove_reader(master)
        with suppress(OSError):
            os.close(master)
        with suppress(ProcessLookupError):
            os.killpg(process.pid, signal.SIGTERM)
        with suppress(ProcessLookupError):
            os.killpg(process.pid, signal.SIGKILL)
