import { useCallback, useEffect, useState } from "react";
import { api } from "./api";
import { useLiveStream } from "./hooks";
import type { AlertRow, FleetResponse, Health } from "./types";
import ReplayBar from "./components/ReplayBar";
import FleetPanel from "./components/FleetPanel";
import EnginePanel from "./components/EnginePanel";
import AlertsPanel from "./components/AlertsPanel";
import PolicyPanel from "./components/PolicyPanel";
import ModelsPanel from "./components/ModelsPanel";
import ChatPanel from "./components/ChatPanel";

type Tab = "fleet" | "policy" | "models" | "assistant";
const TABS: { id: Tab; label: string }[] = [
  { id: "fleet", label: "Fleet" }, { id: "policy", label: "Policy" },
  { id: "models", label: "Models" }, { id: "assistant", label: "Assistant" },
];

export default function App() {
  const [tab, setTab] = useState<Tab>("fleet");
  const [health, setHealth] = useState<Health | null>(null);
  const [subset, setSubset] = useState("FD001");
  const [fleet, setFleet] = useState<FleetResponse | null>(null);
  const [alerts, setAlerts] = useState<AlertRow[]>([]);
  const [selected, setSelected] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [version, setVersion] = useState(0);              // bumps on every refresh so child panels refetch

  const refresh = useCallback(async () => {
    try {
      const [f, a] = await Promise.all([api.fleet(subset), api.alerts(subset)]);
      setFleet(f); setAlerts(a); setError(null); setVersion((v) => v + 1);
    } catch (e) { setError(String(e)); }
  }, [subset]);

  const { status, setStatus, connected } = useLiveStream(refresh);

  useEffect(() => { api.health().then((h) => { setHealth(h); if (h.subsets_with_models.length && !h.subsets_with_models.includes(subset)) setSubset(h.subsets_with_models[0]); }).catch((e) => setError(String(e))); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { setSelected(null); refresh(); }, [subset, refresh]);

  return (
    <div className="app">
      <header>
        <h1>Fleet RUL dashboard</h1>
        <label>Subset{" "}
          <select value={subset} onChange={(e) => setSubset(e.target.value)}>
            {(health?.subsets_with_models.length ? health.subsets_with_models : ["FD001"]).map((s) => <option key={s}>{s}</option>)}
          </select>
        </label>
        <span className="pill" title="live stream connection">{connected ? "stream connected" : "stream offline"}</span>
        <span className="pill">{health ? `ClickHouse ${health.clickhouse ? "up" : "down"} · Ollama ${health.ollama ? "up" : "down"}` : "checking backend"}</span>
      </header>

      <ReplayBar subset={subset} status={status} onStatus={setStatus} onChanged={refresh} />
      {error && <div className="banner" role="alert">Backend problem: {error}</div>}

      <nav role="tablist">
        {TABS.map((t) => (
          <button key={t.id} role="tab" aria-selected={tab === t.id} className={tab === t.id ? "active" : ""} onClick={() => setTab(t.id)}>{t.label}</button>
        ))}
      </nav>

      {tab === "fleet" && (
        <div className="grid">
          <FleetPanel fleet={fleet} selected={selected} onSelect={setSelected} />
          <div className="stack">
            <EnginePanel subset={subset} engineId={selected} version={version} />
            <AlertsPanel alerts={alerts} onSelect={setSelected} />
          </div>
        </div>
      )}
      {tab === "policy" && <PolicyPanel subset={subset} />}
      {tab === "models" && <ModelsPanel />}
      {tab === "assistant" && <ChatPanel />}

      <footer>Sensor data and RUL are real C-MAPSS. SOPs and costs are synthetic assumptions. Intervals are split-conformal 80%.</footer>
    </div>
  );
}
