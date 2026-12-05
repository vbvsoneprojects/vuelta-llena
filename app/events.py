"""Bus de eventos en memoria -> SSE. Todo lo que ve el dashboard pasa por aquí."""
import asyncio
import json
import time
from typing import Any


class Bus:
    def __init__(self) -> None:
        self._subs: set[asyncio.Queue] = set()
        self._seq = 0

    def subscribe(self) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=1000)
        self._subs.add(q)
        return q

    def unsubscribe(self, q: asyncio.Queue) -> None:
        self._subs.discard(q)

    def publish(self, tipo: str, data: Any = None) -> None:
        self._seq += 1
        evento = {"seq": self._seq, "tipo": tipo, "ts": time.time(), "data": _plano(data)}
        for q in list(self._subs):
            try:
                q.put_nowait(evento)
            except asyncio.QueueFull:
                self._subs.discard(q)


def _plano(x: Any) -> Any:
    if hasattr(x, "model_dump"):
        return x.model_dump()
    if isinstance(x, dict):
        return {k: _plano(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_plano(v) for v in x]
    return x


def sse(evento: dict) -> str:
    return f"data: {json.dumps(evento, ensure_ascii=False)}\n\n"


bus = Bus()
