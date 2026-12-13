import { useMemo, useState } from "react";
import type { FleetResponse, Level } from "../types";
import LevelBadge from "./LevelBadge";

const ORDER: Level[] = ["critical", "warning", "watch", "ok"];

interface Props { fleet: FleetResponse | null; selected: number | null; onSelect: (id: number) => void }

export default function FleetPanel({ fleet, selected, onSelect }: Props) {
  const [filter, setFilter] = useState<Level | "all">("all");
  const rows = useMemo(() => (fleet?.engines ?? []).filter((r) => filter === "all" || r.alert_level === filter), [fleet, filter]);

  if (!fleet) return <section className="card"><p className="muted">Loading fleet…</p></section>;
  if (!fleet.engines.length) return <section className="card"><h2>Fleet</h2><p className="muted">No predictions yet. Press Start in the replay bar.</p></section>;

  return (
    <section className="card">
      <h2>Fleet <small>{fleet.model_version} · {fleet.n_engines} engines</small></h2>
      <div className="chips">
        <button className={filter === "all" ? "active" : ""} onClick={() => setFilter("all")}>all</button>
        {ORDER.map((l) => (
          <button key={l} className={filter === l ? "active" : ""} onClick={() => setFilter(l)}>{l} {fleet.alert_counts[l] ?? 0}</button>
        ))}
      </div>
      <div className="scroll">
        <table>
          <thead><tr><th>Engine</th><th>Cycle</th><th>p10</th><th>p50</th><th>p90</th><th>Health</th><th>Alert</th></tr></thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.engine_id} tabIndex={0} className={r.engine_id === selected ? "sel" : ""}
                  onClick={() => onSelect(r.engine_id)} onKeyDown={(e) => e.key === "Enter" && onSelect(r.engine_id)}>
                <td>{r.engine_id}</td><td>{r.cycle}</td>
                <td>{r.rul_p10.toFixed(1)}</td><td>{r.rul_p50.toFixed(1)}</td><td>{r.rul_p90.toFixed(1)}</td>
                <td>{r.health_score.toFixed(2)}</td><td><LevelBadge level={r.alert_level} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
