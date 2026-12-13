import { useEffect, useRef, useState } from "react";
import { url } from "./api";
import type { ReplayStatus } from "./types";

/** Live feed. Ticks are used only as a signal to refetch, so the payload shape does not matter. */
export function useLiveStream(onTick: () => void) {
  const [status, setStatus] = useState<ReplayStatus | null>(null);
  const [connected, setConnected] = useState(false);
  const tickRef = useRef(onTick);
  tickRef.current = onTick;

  useEffect(() => {
    const es = new EventSource(url("/stream"));
    let last = 0;
    es.onopen = () => setConnected(true);
    es.onerror = () => setConnected(false);          // EventSource reconnects by itself
    es.addEventListener("status", (e) => setStatus(JSON.parse((e as MessageEvent).data)));
    const poke = () => {
      const now = Date.now();
      if (now - last > 800) { last = now; tickRef.current(); }   // throttle: at most about one refresh per second
    };
    es.addEventListener("tick", poke);
    es.addEventListener("alert", poke);
    return () => es.close();
  }, []);

  return { status, setStatus, connected };
}
