from __future__ import annotations

import threading
import time
from dataclasses import dataclass


@dataclass
class Frame:
    data: bytes
    seq: int
    timestamp: float
    width: int = 0
    height: int = 0
    source: str = 'local'


class FrameBus:
    """保存每路相机的最新一帧，供 HTTP 预览和转发复用。"""

    def __init__(self):
        self._frames: dict[str, Frame] = {}
        self._counts: dict[str, int] = {}
        self._seq = 0
        self._lock = threading.Lock()

    def publish(self, name: str, data: bytes, width: int = 0, height: int = 0, source: str = 'local') -> Frame:
        if not data:
            raise ValueError('empty frame')
        with self._lock:
            self._seq += 1
            frame = Frame(data, self._seq, time.time(), width, height, source)
            self._frames[name] = frame
            self._counts[name] = self._counts.get(name, 0) + 1
            return frame

    def latest(self, name: str) -> Frame | None:
        with self._lock:
            return self._frames.get(name)

    def count(self, name: str) -> int:
        with self._lock:
            return self._counts.get(name, 0)

    def clear(self) -> None:
        with self._lock:
            self._frames.clear()
            self._counts.clear()
