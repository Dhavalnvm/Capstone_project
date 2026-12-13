"""Faithfulness check: every number in the answer must appear in a tool output, a source passage or the
question, and every [S#] tag must exist. A soft guard: it flags, it does not rewrite.
Ordinals such as '10th percentile' are labels, not figures, so they are ignored."""
from __future__ import annotations

import json
import re

_NUM = re.compile(r"(?<![\w.])\d+(?:\.\d+)?(?!\d|\s?(?:st|nd|rd|th)\b)")


def _numbers(text: str) -> list[float]:
    return [float(x) for x in _NUM.findall(text)]


def check(answer: str, tool_results: list[dict], passages: list[dict], question: str) -> dict:
    clean = re.sub(r"\[S\d+\]", " ", answer)
    clean = re.sub(r"(?m)^\s*\d+[.)]\s", " ", clean)                  # list numerals
    allowed = (_numbers(json.dumps([r["output"] for r in tool_results], default=str))
               + _numbers(" ".join(p["text"] for p in passages)) + _numbers(question))
    bad = sorted({n for n in _numbers(clean) if not any(abs(n - a) <= 0.51 or round(a) == n for a in allowed)})
    tags = set(re.findall(r"\[S(\d+)\]", answer))
    invalid = sorted(t for t in tags if not 1 <= int(t) <= len(passages))
    missing = bool(passages) and not tags
    return {"ok": not (bad or invalid or missing), "unsupported_numbers": bad[:10],
            "invalid_citations": invalid, "missing_citation": missing}


def note(v: dict) -> str:
    if v["ok"]:
        return ""
    bits = []
    if v["unsupported_numbers"]:
        bits.append(f"these figures were not found in the tool output: {v['unsupported_numbers']}")
    if v["invalid_citations"]:
        bits.append(f"citations that do not exist: {v['invalid_citations']}")
    if v["missing_citation"]:
        bits.append("the answer used documents but cited none")
    return "Unverified: " + "; ".join(bits)