import { useEffect, useRef, useState } from "react";
import { chatStream } from "../api";
import type { ChatCitation, ChatMessage } from "../types";

const SUGGESTIONS = ["Which engines are most at risk?", "What is the critical alert threshold?", "Why is engine 42 degrading?", "Compare the removal policies at a 20:1 cost ratio"];

export default function ChatPanel() {
  const [msgs, setMsgs] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [stage, setStage] = useState("");
  const abort = useRef<AbortController | null>(null);
  const end = useRef<HTMLDivElement>(null);
  useEffect(() => { end.current?.scrollIntoView({ behavior: "smooth" }); }, [msgs, stage]);

  const send = async (text: string) => {
    const q = text.trim();
    if (!q || busy) return;
    const history = msgs;
    setMsgs([...history, { role: "user", content: q }, { role: "assistant", content: "", tools: [] }]);
    setInput(""); setBusy(true); setStage("routing");
    const patch = (fn: (m: ChatMessage) => ChatMessage) => setMsgs((cur) => cur.map((m, i) => (i === cur.length - 1 ? fn(m) : m)));
    abort.current = new AbortController();
    try {
      await chatStream(q, history, (e) => {
        if (e.type === "stage") setStage(String(e.stage ?? ""));
        else if (e.type === "tool_start") patch((m) => ({ ...m, tools: [...(m.tools ?? []), String(e.tool)] }));
        else if (e.type === "token") patch((m) => ({ ...m, content: m.content + String(e.token ?? e.text ?? e.content ?? "") }));
        else if (e.type === "final") patch((m) => ({ ...m, content: String(e.answer ?? m.content), verified: Boolean(e.verified), note: String(e.note ?? ""), citations: (e.citations as ChatCitation[]) ?? [] }));
        else if (e.type === "error") patch((m) => ({ ...m, content: `Error: ${String(e.message ?? e.error ?? "unknown")}` }));
      }, abort.current.signal);
    } catch (e) {
      if ((e as Error).name !== "AbortError") patch((m) => ({ ...m, content: `Could not reach the assistant: ${String(e)}` }));
    } finally { setBusy(false); setStage(""); }
  };

  return (
    <section className="card chat">
      <h2>Assistant</h2>
      <p className="muted small">Answers come from tools over the fleet database and cited documents. It never computes an RUL itself. SOP passages are synthetic examples.</p>
      <div className="log" aria-live="polite">
        {!msgs.length && <div className="chips">{SUGGESTIONS.map((s) => <button key={s} onClick={() => send(s)}>{s}</button>)}</div>}
        {msgs.map((m, i) => (
          <div key={i} className={`msg ${m.role}`}>
            <div className="who">{m.role === "user" ? "You" : "Assistant"}</div>
            <div className="text">{m.content || (busy && i === msgs.length - 1 ? `… ${stage}` : "")}</div>
            {m.tools && m.tools.length > 0 && <div className="muted small">tools: {m.tools.join(", ")}</div>}
            {m.role === "assistant" && m.verified !== undefined && (
              <div className={`small ${m.verified ? "ok-text" : "warn-text"}`}>{m.verified ? "Figures and citations checked against the evidence." : m.note || "Unverified"}</div>
            )}
            {m.citations && m.citations.length > 0 && (
              <ul className="small cites">{m.citations.map((c) => <li key={c.tag}>[{c.tag}] {c.citation}</li>)}</ul>
            )}
          </div>
        ))}
        <div ref={end} />
      </div>
      <form onSubmit={(e) => { e.preventDefault(); send(input); }} className="row">
        <input value={input} onChange={(e) => setInput(e.target.value)} placeholder="Ask about the fleet, an engine, the policy or the documents" aria-label="Message" disabled={busy} />
        {busy ? <button type="button" onClick={() => abort.current?.abort()}>Stop</button> : <button type="submit">Send</button>}
      </form>
    </section>
  );
}
