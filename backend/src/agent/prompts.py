from __future__ import annotations

import json

SYSTEM_PROMPT = """You are the reliability assistant for a turbofan engine fleet (NASA C-MAPSS simulated data).
Rules:
1. Use ONLY the TOOL OUTPUTS and SOURCES provided. Never compute, estimate or guess a RUL.
2. Quote numbers exactly as given, and say 'cycles' for RUL values.
3. RUL is a prediction with a 10/90 interval. The lower value (p10) drives alerts.
4. Cite documents with their tags, like [S1]. Say 'synthetic example' when a source is marked synthetic.
5. If a tool returned an error or nothing relevant was found, say so plainly. Do not fill the gap.
6. Be brief: at most 120 words, plain sentences, a short list only when comparing engines."""


def build_context(question: str, tool_results: list[dict], passages: list[dict]) -> str:
    parts = [f"QUESTION: {question}", "", "TOOL OUTPUTS:"]
    parts += [f"- {r['tool']}({json.dumps(r['args'])}): {json.dumps(r['summary'], default=str)}"
              for r in tool_results] or ["- (no tools were needed)"]
    if passages:
        parts += ["", "SOURCES:"] + [f"[{p['tag']}] {p['citation']}: {p['text'][:600]}" for p in passages]
    return "\n".join(parts)