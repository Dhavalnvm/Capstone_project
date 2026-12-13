import type { AlertRow } from "../types";
import LevelBadge from "./LevelBadge";

export default function AlertsPanel({ alerts, onSelect }: { alerts: AlertRow[]; onSelect: (id: number) => void }) {
  return (
    <section className="card">
      <h2>Recent alerts</h2>
      {!alerts.length && <p className="muted">None yet.</p>}
      <ul className="alerts">
        {alerts.map((a, i) => (
          <li key={`${a.unit_id}-${a.cycle}-${a.level}-${i}`}>
            <button className="link" onClick={() => onSelect(a.unit_id)}>Engine {a.unit_id}</button>{" "}
            <LevelBadge level={a.level} /> <span className="muted">cycle {a.cycle}, p10 {a.rul_p10.toFixed(1)}</span>
            <div className="muted small">{a.reason}</div>
          </li>
        ))}
      </ul>
    </section>
  );
}
