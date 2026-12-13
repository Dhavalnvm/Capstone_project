import { useEffect, useMemo, useState } from "react";
import { Area, CartesianGrid, ComposedChart, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../api";
import type { EngineResponse } from "../types";
import LevelBadge from "./LevelBadge";

interface Props { subset: string; engineId: number | null; version: number }

export default function EnginePanel({ subset, engineId, version }: Props) {
  const [data, setData] = useState<EngineResponse | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [sensor, setSensor] = useState<string>("");

  useEffect(() => {
    if (engineId == null) { setData(null); return; }
    let live = true;
    api.engine(engineId, subset)
      .then((d) => { if (live) { setData(d); setErr(null); setSensor((s) => s || d.sensors[0]?.name || ""); } })
      .catch((e) => live && setErr(String(e)));
    return () => { live = false; };
  }, [engineId, subset, version]);

  const hist = useMemo(() => (data?.history ?? []).map((h) => ({ cycle: h.cycle, p10: h.rul_p10, p50: h.rul_p50, p90: h.rul_p90, band: Math.max(0, h.rul_p90 - h.rul_p10), health: h.health_score })), [data]);
  const sens = useMemo(() => {
    const s = data?.sensors.find((x) => x.name === sensor);
    return s && data ? data.sensor_cycles.map((c, i) => ({ cycle: c, value: s.values[i] })) : [];
  }, [data, sensor]);

  if (engineId == null) return <section className="card"><h2>Engine</h2><p className="muted">Select an engine in the table.</p></section>;
  if (err) return <section className="card"><h2>Engine {engineId}</h2><p className="err">{err}</p></section>;
  if (!data) return <section className="card"><p className="muted">Loading…</p></section>;
  const last = data.history[data.history.length - 1];

  return (
    <section className="card">
      <h2>Engine {data.engine_id} {last && <LevelBadge level={last.alert_level} />}</h2>
      {last && <p>Cycle {last.cycle}: RUL p50 <b>{last.rul_p50.toFixed(1)}</b> cycles (80% band {last.rul_p10.toFixed(1)} to {last.rul_p90.toFixed(1)}), health {last.health_score.toFixed(2)}.</p>}
      {data.true_rul_after_last_observed_cycle != null && <p className="muted">Ground truth RUL after the last recorded test cycle: {data.true_rul_after_last_observed_cycle} (never shown to the model).</p>}

      <h3>Predicted RUL with 80% band</h3>
      <div className="chart" role="img" aria-label="Predicted remaining useful life with 80 percent band over cycles">
        <ResponsiveContainer width="100%" height={220}>
          <ComposedChart data={hist}>
            <CartesianGrid strokeDasharray="3 3" stroke="var(--grid)" />
            <XAxis dataKey="cycle" stroke="var(--muted)" /><YAxis stroke="var(--muted)" />
            <Tooltip />
            <Area type="monotone" dataKey="p10" stackId="b" stroke="none" fill="transparent" isAnimationActive={false} name="p10" />
            <Area type="monotone" dataKey="band" stackId="b" stroke="none" fill="var(--series-a)" fillOpacity={0.25} isAnimationActive={false} name="p10 to p90 width" />
            <Line type="monotone" dataKey="p50" stroke="var(--series-a)" strokeWidth={2} dot={false} isAnimationActive={false} name="p50" />
          </ComposedChart>
        </ResponsiveContainer>
      </div>

      <h3>Sensor <select value={sensor} onChange={(e) => setSensor(e.target.value)}>{data.sensors.map((s) => <option key={s.name}>{s.name}</option>)}</select></h3>
      <div className="chart" role="img" aria-label={`Sensor ${sensor} over cycles`}>
        <ResponsiveContainer width="100%" height={160}>
          <LineChart data={sens}>
            <CartesianGrid strokeDasharray="3 3" stroke="var(--grid)" />
            <XAxis dataKey="cycle" stroke="var(--muted)" /><YAxis domain={["auto", "auto"]} stroke="var(--muted)" />
            <Tooltip />
            <Line type="monotone" dataKey="value" stroke="var(--series-b)" strokeWidth={1.5} dot={false} isAnimationActive={false} />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </section>
  );
}
