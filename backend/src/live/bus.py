"""In-memory pub/sub for SSE clients. Each subscriber has a bounded queue and a slow one loses its oldest
message instead of stalling the scorer. Call publish() only from the event-loop thread."""
from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator


class Bus:
    def __init__(self, maxsize: int = 500):
        self.maxsize = maxsize
        self._subs: set[asyncio.Queue] = set()

    def subscribe(self) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=self.maxsize)
        self._subs.add(q)
        return q

    def unsubscribe(self, q: asyncio.Queue) -> None:
        self._subs.discard(q)

    def publish(self, event: dict) -> None:
        for q in list(self._subs):
            if q.full():
                try:
                    q.get_nowait()
                except asyncio.QueueEmpty:
                    pass
            q.put_nowait(event)

    async def listen(self) -> AsyncIterator[dict]:
        q = self.subscribe()
        try:
            while True:
                yield await q.get()
        finally:
            self.unsubscribe(q)

    @property
    def n_subscribers(self) -> int:
        return len(self._subs)