"""Batches predictions and alert events into ClickHouse. Row-by-row inserts would create too many parts."""
from __future__ import annotations

import asyncio
import time

import pandas as pd

from db import fleet
from rul.inference.scorer import Prediction


def _write(preds: list[Prediction], alerts: list[dict]) -> int:
    n = 0
    if preds:
        n = fleet.write_predictions(pd.DataFrame([p.to_dict() for p in preds]))
    if alerts:
        fleet.write_alerts(alerts)
    return n


class Sink:
    def __init__(self, max_rows: int = 500, max_seconds: float = 1.0, max_buffer: int = 200_000):
        self.max_rows, self.max_seconds, self.max_buffer = max_rows, max_seconds, max_buffer
        self._preds: list[Prediction] = []
        self._alerts: list[dict] = []
        self._last = time.monotonic()
        self.written = 0
        self.errors = 0

    def add(self, preds: list[Prediction], alerts: list[dict]) -> None:
        self._preds.extend(preds)
        self._alerts.extend(alerts)

    @property
    def pending(self) -> int:
        return len(self._preds)

    async def maybe_flush(self) -> None:
        if self.pending >= self.max_rows or time.monotonic() - self._last >= self.max_seconds:
            await self.flush()

    async def flush(self) -> None:
        preds, alerts = self._preds, self._alerts
        self._preds, self._alerts = [], []
        self._last = time.monotonic()
        if not (preds or alerts):
            return
        try:
            self.written += await asyncio.to_thread(_write, preds, alerts)
        except Exception as exc:                              # noqa: BLE001  (ClickHouse down, etc.)
            self.errors += 1
            print(f"[sink] write failed, keeping buffer: {exc}")
            self._preds = (preds + self._preds)[-self.max_buffer:]
            self._alerts = alerts + self._alerts