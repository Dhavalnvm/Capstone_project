"""Usage (from backend/):
  uv run python tests/eval/run_eval.py retrieval        # needs Ollama (embeddings) and the Chroma index
  uv run python tests/eval/run_eval.py agent            # routing only, no LLM
  uv run python tests/eval/run_eval.py agent --full     # runs the whole graph, needs Ollama and ClickHouse
PASS = the expected tool appears anywhere in the plan. DEFER = no rule matched, the LLM planner decides.
"""
from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "src"))


def retrieval() -> int:
    from rag.retriever import search

    items = yaml.safe_load((HERE / "retrieval_questions.yaml").read_text(encoding="utf-8"))
    ok = 0
    for it in items:
        hits = search(it["q"])
        if it.get("expect_none"):
            good = not hits
        else:
            good = any(h["doc_type"] == it["expect_type"] and
                       (not it.get("expect_text") or it["expect_text"] in h["text"].lower()) for h in hits)
        ok += good
        top = f"{hits[0]['score']:.2f} {hits[0]['citation']}" if hits else "no hits"
        print(f"{'PASS' if good else 'FAIL'}  {it['q']}  ->  {top}")
    print(f"\nretrieval: {ok}/{len(items)}")
    return len(items) - ok


async def _final(q: str) -> dict:
    from agent.graph import run_agent

    final = {}
    async for ev in run_agent(q, []):
        if ev["type"] == "final":
            final = ev
    return final


def agent(full: bool) -> int:
    from agent.router import rule_plan

    items = yaml.safe_load((HERE / "agent_prompts.yaml").read_text(encoding="utf-8"))
    routed = deferred = verified = needed = 0
    for it in items:
        plan = rule_plan(it["q"])
        tools = [s["tool"] for s in plan] if plan else []
        if not plan:
            status, deferred = "DEFER", deferred + 1
        elif it["expect_tool"] in tools:
            status, routed = "PASS ", routed + 1
        else:
            status = "FAIL "
        line = f"{status} {it['q']}  ->  {', '.join(tools) or 'LLM planner'}"
        if full and it.get("check_final"):
            needed += 1
            f = asyncio.run(_final(it["q"]))
            v = bool(f.get("verified"))
            verified += v
            line += f"   verified={v}"
        print(line)
    fails = len(items) - routed - deferred
    print(f"\nrouting: {routed} pass, {deferred} deferred to the LLM planner, {fails} fail, of {len(items)}"
          + (f"   verified answers: {verified}/{needed}" if full else ""))
    return fails


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["retrieval", "agent"])
    ap.add_argument("--full", action="store_true")
    a = ap.parse_args()
    sys.exit(1 if (retrieval() if a.what == "retrieval" else agent(a.full)) else 0)