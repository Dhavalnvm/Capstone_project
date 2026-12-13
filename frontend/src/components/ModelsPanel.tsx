import { useEffect, useState } from "react";
import { api } from "../api";
import type { ModelsResponse } from "../types";

export default function ModelsPanel() {
  const [data, setData] = useState<ModelsResponse | null>(null);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => { api.models().then(setData).catch((e) => setErr(String(e))); }, []);

  if (err) return <section className="card"><p className="err">{err}</p></section>;
  if (!data) return <section className="card"><p className="muted">Loading…</p></section>;
  return (
    <section className="card">
      <h2>Models <small>source: {data.source}</small></h2>
      <p className="muted">Test-set scores on the official last-window protocol. Coverage is the conformal 80% band, reported for the ensemble.</p>
      <div className="scroll">
        <table>
          <thead><tr><th>Version</th><th>Subset</th><th>Type</th><th>RMSE</th><th>NASA score</th><th>Coverage</th><th>Cap</th><th>Window</th><th>Active</th></tr></thead>
          <tbody>{data.models.map((m, i) => (
            <tr key={i}><td>{m.model_version}</td><td>{m.subset}</td><td>{m.model_type}</td><td>{m.rmse.toFixed(2)}</td><td>{m.nasa_score.toFixed(0)}</td>
              <td>{m.coverage_80 > 0 ? m.coverage_80.toFixed(2) : "n/a"}</td><td>{m.rul_cap}</td><td>{m.window_len}</td><td>{m.is_active ? "yes" : ""}</td></tr>
          ))}</tbody>
        </table>
      </div>
    </section>
  );
}
