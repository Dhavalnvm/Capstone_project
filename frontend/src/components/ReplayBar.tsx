import { useState } from "react";
import { api } from "../api";
import type { ReplayStatus } from "../types";

interface Props { subset: string; status: ReplayStatus | null; onStatus: (s: ReplayStatus) => void; onChanged: () => void }

export default function ReplayBar({ subset, status, onStatus, onChanged }: Props) {
  const [speed, setSpeed] = useState(5);
  const [start, setStart] = useState(100);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const run = async (fn: () => Promise<ReplayStatus>) => {
    setBusy(true); setErr(null);
    try { onStatus(await fn()); onChanged(); } catch (e) { setErr(String(e)); } finally { setBusy(false); }
  };
  const state = status?.state ?? "idle";
  const running = state === "running", paused = state === "paused";
  const pct = status && status.max_tick > 0 ? Math.round((status.tick / status.max_tick) * 100) : 0;

  return (
    <section className="bar">
      <strong>Replay</strong>
      <span className="pill">{state}</span>
      {status && status.max_tick > 0 && <span>tick {status.tick}/{status.max_tick} ({pct}%)</span>}
      <label>Start cycle <input type="number" min={1} value={start} onChange={(e) => setStart(Math.max(1, +e.target.value))} disabled={running || paused} /></label>
      <label>Speed <input type="number" min={1} max={200} value={speed} onChange={(e) => setSpeed(Math.max(1, +e.target.value))} /></label>
      {!running && !paused && <button disabled={busy} onClick={() => run(() => api.replay.start(subset, speed, start))}>Start</button>}
      {running && <button disabled={busy} onClick={() => run(api.replay.pause)}>Pause</button>}
      {paused && <button disabled={busy} onClick={() => run(api.replay.resume)}>Resume</button>}
      {(running || paused) && <button disabled={busy} onClick={() => run(() => api.replay.speed(speed))}>Apply speed</button>}
      {(running || paused) && <button disabled={busy} onClick={() => run(api.replay.stop)}>Stop</button>}
      <button className="danger" disabled={busy} onClick={() => { if (confirm("Clear predictions, fleet_latest and alerts from ClickHouse?")) run(api.replay.reset); }}>Reset data</button>
      {err && <span className="err">{err}</span>}
    </section>
  );
}
