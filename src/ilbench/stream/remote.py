"""远程传输接口。

`RemoteLink` 是向外发送帧的协议。默认关闭；启用后通过 HTTP POST 把 JPEG
推送到 `stream.remote.push_url`，目标可以是另一台工作台实例的
`/api/stream/<camera>/frames` 接口，也可以是任意接收 JPEG 的服务。
需要 WebRTC、RTSP、WebSocket 时，实现同样的协议并替换 `create_link` 即可。
"""

from __future__ import annotations

import logging
import queue
import threading
import urllib.request
from typing import Protocol

logger = logging.getLogger(__name__)


class RemoteLink(Protocol):
    enabled: bool

    def send(self, camera: str, data: bytes, width: int = 0, height: int = 0, timestamp: float = 0.0) -> None: ...

    def close(self) -> None: ...


class NullLink:
    enabled = False

    def send(self, camera: str, data: bytes, width: int = 0, height: int = 0, timestamp: float = 0.0) -> None:
        return None

    def close(self) -> None:
        return None


class HttpPushLink:
    """后台线程推送 JPEG，队列满时丢弃最旧帧，避免阻塞相机线程。"""

    enabled = True

    def __init__(self, url: str, token: str = '', capacity: int = 8, timeout: float = 2.0):
        self.url = url
        self.token = token
        self.timeout = timeout
        self._queue: queue.Queue = queue.Queue(maxsize=capacity)
        self._thread = threading.Thread(target=self._run, name='stream-push', daemon=True)
        self._thread.start()

    def send(self, camera: str, data: bytes, width: int = 0, height: int = 0, timestamp: float = 0.0) -> None:
        payload = {
            'camera': camera,
            'data': data,
            'width': width,
            'height': height,
            'timestamp': timestamp,
        }
        try:
            self._queue.put_nowait(payload)
        except queue.Full:
            try:
                self._queue.get_nowait()
                self._queue.put_nowait(payload)
            except queue.Empty:
                pass

    def _run(self) -> None:
        while True:
            payload = self._queue.get()
            if payload is None:
                break
            try:
                self._post(payload)
            except Exception as exc:  # 网络异常不应影响预览
                logger.warning('remote push failed: %s', exc)

    def _post(self, payload: dict) -> None:
        headers = {
            'Content-Type': 'image/jpeg',
            'X-Stream-Camera': payload['camera'],
            'X-Stream-Timestamp': str(payload['timestamp']),
            'X-Stream-Width': str(payload['width']),
            'X-Stream-Height': str(payload['height']),
        }
        if self.token:
            headers['X-Stream-Token'] = self.token
        request = urllib.request.Request(self.url, data=payload['data'], method='POST', headers=headers)
        with urllib.request.urlopen(request, timeout=self.timeout):
            pass

    def close(self) -> None:
        try:
            self._queue.put_nowait(None)
        except queue.Full:
            try:
                self._queue.get_nowait()
                self._queue.put_nowait(None)
            except queue.Empty:
                pass
        self._thread.join(timeout=1.0)


def create_link(remote: dict | None) -> RemoteLink:
    remote = remote or {}
    if not remote.get('enabled'):
        return NullLink()
    url = str(remote.get('push_url') or '').strip()
    if not url.startswith(('http://', 'https://')):
        raise ValueError('stream.remote.push_url must start with http:// or https://')
    return HttpPushLink(url, str(remote.get('token') or ''))
