import type { AlertRow, ChatMessage, EngineResponse, FleetResponse, Health, ModelsResponse, PolicyResponse, ReplayStatus } from "./types";

const BASE: string = import.meta.env.VITE_API_URL ?? "http://localhost:8000";
const KEY = import.meta.env.VITE_API_KEY as string | undefined;

export function url(path: string): string {
  const u = new URL(path, BASE);
  if (KEY) u.searchParams.set("api_key", KEY);
  return u.toString();
}

async function call<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await fetch(url(path), init);
  if (!r.ok) throw new Error(`${r.status} ${(await r.text()).slice(0, 200)}`);
  return (await r.json()) as T;
}
const post = <T,>(path: string, body?: unknown) =>
  call<T>(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: body === undefined ? undefined : JSON.stringify(body) });

export const api = {
  health: () => call<Health>("/health"),
  fleet: (subset: string) => call<FleetResponse>(`/fleet?subset=${subset}&limit=300`),
  alerts: (subset: string) => call<AlertRow[]>(`/alerts?subset=${subset}&limit=30`),
  engine: (id: number, subset: string) => call<EngineResponse>(`/engines/${id}?subset=${subset}`),
  models: () => call<ModelsResponse>("/models"),
  simulate: (subset: string, cost_ratio: number) => post<PolicyResponse>("/policy/simulate", { subset, cost_ratio }),
  replay: {
    status: () => call<ReplayStatus>("/replay/status"),
    start: (subset: string, speed: number, start_cycle: number) => post<ReplayStatus>("/replay/start", { subset, speed, start_cycle }),
    pause: () => post<ReplayStatus>("/replay/pause"),
    resume: () => post<ReplayStatus>("/replay/resume"),
    stop: () => post<ReplayStatus>("/replay/stop"),
    reset: () => post<ReplayStatus>("/replay/reset"),
    speed: (speed: number) => post<ReplayStatus>("/replay/speed", { speed }),
  },
};

export interface ChatEvent { type: string; [k: string]: unknown }

/** POST + Server-Sent Events (EventSource cannot POST, so parse the stream by hand). */
export async function chatStream(message: string, history: ChatMessage[], onEvent: (e: ChatEvent) => void, signal?: AbortSignal) {
  const r = await fetch(url("/chat"), {
    method: "POST", signal, headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message, history: history.map(({ role, content }) => ({ role, content })) }),
  });
  if (!r.ok || !r.body) throw new Error(`chat failed: ${r.status}`);
  const reader = r.body.getReader();
  const dec = new TextDecoder();
  let buf = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buf += dec.decode(value, { stream: true }).replace(/\r\n/g, "\n");
    let i: number;
    while ((i = buf.indexOf("\n\n")) >= 0) {
      const block = buf.slice(0, i);
      buf = buf.slice(i + 2);
      let event = "message";
      const data: string[] = [];
      for (const line of block.split("\n")) {
        if (line.startsWith("event:")) event = line.slice(6).trim();
        else if (line.startsWith("data:")) data.push(line.slice(5).trimStart());
      }
      if (!data.length) continue;
      try { onEvent({ ...JSON.parse(data.join("\n")), type: event }); } catch { /* ignore keep-alive or malformed frames */ }
    }
  }
}
