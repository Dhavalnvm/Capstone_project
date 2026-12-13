"""Replays the official test engines one flight cycle per tick, scoring each tick as it arrives.
Reads the raw files (not ClickHouse), so the live view still works if the database is down.

  python -m live.replay --subset FD001 --start 100 --end 110 --speed 50 --write     # smoke test
"""
from __future__ import annotations

import argparse
import asyncio
import contextlib

from live.bus import Bus
from live.sink import Sink
from rul.config import check_subset
from rul.data.loader import load_test
from rul.data.schema import CYCLE, UNIT
from rul.inference.scorer import AlertTracker, Prediction, Scorer
from rul.registry.active import load_active_bundle, model_version


def _slim(p: Prediction) -> dict:
    return {"unit_id": p.unit_id, "cycle": p.cycle, "rul_p10": round(p.rul_p10, 1),
            "rul_p50": round(p.rul_p50, 1), "rul_p90": round(p.rul_p90, 1),
            "health_score": round(p.health_score, 3), "alert_level": p.alert_level}


class ReplayController:
    def __init__(self, bus: Bus, sink: Sink | None = None):
        self.bus, self.sink = bus, sink
        self.state = "idle"                    # idle | running | paused | finished
        self.subset: str | None = None
        self.model_version: str | None = None
        self.speed = 2.0                       # ticks per second; one tick = one flight cycle for the fleet
        self.tick = self.max_tick = self.end_cycle = self.n_engines = 0
        self.scorer: Scorer | None = None
        self.tracker = AlertTracker()
        self._by_cycle: dict = {}
        self._task: asyncio.Task | None = None
        self._running = asyncio.Event()

    def status(self) -> dict:
        return {"type": "status", "state": self.state, "subset": self.subset, "tick": self.tick,
                "max_tick": self.max_tick, "end_cycle": self.end_cycle, "speed": self.speed,
                "model_version": self.model_version, "n_engines": self.n_engines}

    def _announce(self) -> None:
        self.bus.publish(self.status())

    async def start(self, subset: str, speed: float = 2.0, start_cycle: int = 1,
                    end_cycle: int | None = None) -> None:
        check_subset(subset)
        await self.stop()
        bundle = await asyncio.to_thread(load_active_bundle, subset)
        df = await asyncio.to_thread(load_test, subset)
        self.subset, self.model_version = subset, model_version(subset)
        self.scorer, self.tracker = Scorer(bundle, self.model_version), AlertTracker()
        self.speed = max(0.05, float(speed))
        self.max_tick = int(df[CYCLE].max())
        self.end_cycle = min(end_cycle or self.max_tick, self.max_tick)
        self.n_engines = int(df[UNIT].nunique())
        self._by_cycle = {int(c): g for c, g in df.groupby(CYCLE)}
        self.tick = max(0, start_cycle - 1)
        if start_cycle > 1:                                   # backfill history quickly so charts are not empty
            preds = await asyncio.to_thread(self.scorer.score_rows, df[df[CYCLE] < start_cycle])
            events = self.tracker.update(preds)
            if self.sink:
                self.sink.add(preds, events)
                await self.sink.flush()
        self.state = "running"
        self._running.set()
        self._task = asyncio.create_task(self._run(start_cycle))
        self._announce()

    async def _run(self, start_cycle: int) -> None:
        for t in range(start_cycle, self.end_cycle + 1):
            await self._running.wait()
            rows = self._by_cycle.get(t)
            if rows is not None and len(rows):
                preds = await asyncio.to_thread(self.scorer.score_rows, rows)
                events = self.tracker.update(preds)
                self.bus.publish({"type": "tick", "subset": self.subset, "tick": t,
                                  "predictions": [_slim(p) for p in preds]})
                for e in events:
                    self.bus.publish({"type": "alert", **e})
                if self.sink:
                    self.sink.add(preds, events)
                    await self.sink.maybe_flush()
            self.tick = t
            await asyncio.sleep(1.0 / self.speed)
        if self.sink:
            await self.sink.flush()
        self.state = "finished"
        self._announce()

    def pause(self) -> None:
        if self.state == "running":
            self._running.clear()
            self.state = "paused"
            self._announce()

    def resume(self) -> None:
        if self.state == "paused":
            self.state = "running"
            self._running.set()
            self._announce()

    def set_speed(self, speed: float) -> None:
        self.speed = max(0.05, float(speed))
        self._announce()

    async def stop(self) -> None:
        if self._task and not self._task.done():
            self._task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._task
        self._task = None
        if self.sink:
            await self.sink.flush()
        if self.state != "idle":
            self.state = "idle"
            self._announce()

    async def reset(self) -> None:
        """Stop, forget buffers, and clear what the replay wrote to ClickHouse."""
        from db import fleet

        await self.stop()
        self.tick = 0
        self.tracker.reset()
        if self.scorer:
            self.scorer.reset()
        await asyncio.to_thread(fleet.reset_replay)
        self._announce()


async def _demo(args) -> None:
    bus = Bus()
    sink = Sink() if args.write else None
    ctl = ReplayController(bus, sink)
    q = bus.subscribe()
    await ctl.start(args.subset, args.speed, args.start, args.end)
    await ctl._task
    ticks = alerts = preds = 0
    while not q.empty():
        ev = q.get_nowait()
        ticks += ev["type"] == "tick"
        alerts += ev["type"] == "alert"
        preds += len(ev.get("predictions", []))
    print(f"replayed cycles {args.start}..{ctl.end_cycle}: {ticks} ticks, {preds} predictions, {alerts} alert events")
    if sink:
        print(f"written to ClickHouse: {sink.written} rows, errors: {sink.errors}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--subset", default="FD001")
    ap.add_argument("--speed", type=float, default=50.0)
    ap.add_argument("--start", type=int, default=1)
    ap.add_argument("--end", type=int, default=None)
    ap.add_argument("--write", action="store_true", help="also write to ClickHouse")
    asyncio.run(_demo(ap.parse_args()))