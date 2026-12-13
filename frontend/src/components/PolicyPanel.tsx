import { useMemo, useState } from "react";
import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../api";
import type { PolicyResponse } from "../types";

const COLORS: Record<string, string> = { fixed: "var(--series-b)", p10_threshold: "var(--series-a)", oracle: "var(--series-c)" };

export default function PolicyPanel({ subset }: { subset: string }) {
  const [ratio, setRatio] = useState(10);
  const [res, setRes] = useState<PolicyResponse | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const run = async () => {
    setBusy(true); setErr(null);
    try { setRes(await api.simulate(subset, ratio)); } catch (e) { setErr(String(e)); } finally { setBusy(false); }
  };

  const chart = useMemo(() => {
    const by = new Map<number, Record<string, number>>();
    (res?.sweep ?? []).forEach((s) => { by.set(s.cost_ratio, { ...(by.get(s.cost_ratio) ?? { ratio: s.cost_ratio }), [s.policy]: s.total_cost }); });
    return [...by.values()].sort((a, b) => a.ratio - b.ratio);
  }, [res]);
  const policies = useMemo(() => [...new Set((res?.sweep ?? []).map((s) => s.policy))], [res]);

  return (
    <section className="card">
      <h2>Removal policy simulator</h2>
      <p className="muted">Unscheduled failure costs this many times a planned removal. All costs are stated assumptions.</p>
      <div className="row">
        <label>Cost ratio <input type="number" min={1} max={1000} value={ratio} onChange={(e) => setRatio(Math.max(1, +e.target.value))} /></label>
        <button onClick={run} disabled={busy}>{busy ? "Simulating… first run can take a few seconds" : "Run simulation"}</button>
      </div>
      {err && <p className="err">{err}</p>}
      {res && (
        <>
          <p>{res.subset}, {res.n_held_out_engines} held-out engines, reference: {res.reference}.</p>
          <div className="scroll">
            <table>
              <thead><tr><th>Policy</th><th>Param</th><th>Failures</th><th>Mean wasted cycles</th><th>Total cost</th><th>Unscheduled avoided</th><th>Life recovered</th></tr></thead>
              <tbody>{res.rows.map((r, i) => (
                <tr key={i}><td>{r.policy}</td><td>{r.param}</td><td>{r.n_failures}</td><td>{r.mean_wasted_cycles.toFixed(1)}</td><td>{r.cost.toFixed(2)}</td><td>{r.unscheduled_avoided}</td><td>{r.life_recovered_cycles.toFixed(1)}</td></tr>
              ))}</tbody>
            </table>
          </div>
          <h3>Best total cost per policy across cost ratios</h3>
          <div className="chart" role="img" aria-label="Total cost per policy against cost ratio">
            <ResponsiveContainer width="100%" height={260}>
              <LineChart data={chart}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--grid)" />
                <XAxis dataKey="ratio" scale="log" type="number" domain={["dataMin", "dataMax"]} stroke="var(--muted)" label={{ value: "cost ratio", position: "insideBottom", offset: -2 }} />
                <YAxis stroke="var(--muted)" /><Tooltip /><Legend />
                {policies.map((p) => <Line key={p} type="monotone" dataKey={p} stroke={COLORS[p] ?? "var(--series-d)"} strokeWidth={2} dot isAnimationActive={false} />)}
              </LineChart>
            </ResponsiveContainer>
          </div>
          <p className="muted small">{res.caveat}. The best parameter per policy is chosen on the same engines it is scored on, so the gap is optimistic.</p>
        </>
      )}
    </section>
  );
}
