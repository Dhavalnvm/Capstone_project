"""Rule-based router first (cheap, deterministic), LLM structured-output planner only as a fallback."""
from __future__ import annotations

import re

from langchain_core.messages import HumanMessage, SystemMessage

from agent.llm import get_chat_model
from agent.schemas import Plan
from agent.tools import TOOLS

_ENG = re.compile(r"(?:engine|unit)\s*(?:#|no\.?|number)?\s*(\d{1,4})", re.I)
_SUB = re.compile(r"\bFD00([1-4])\b", re.I)
_RATIO = re.compile(r"(\d+(?:\.\d+)?)\s*(?::|to|x|times)\s*1\b|ratio\s*(?:of|=|is)?\s*(\d+(?:\.\d+)?)", re.I)

# Strong policy intent: checked BEFORE the docs phrases, so "how does the policy..." is not a docs question.
_POLICY_STRONG = ("policy", "policies", "oracle", "fixed schedule", "simulat", "cost ratio", "ratio of")
_DOCS = ("what is", "what does", "how does", "define", "explain how", "paper", "dataset", "c-mapss", "cmapss",
         "sop", "procedure", "conformal", "model card", "interval mean", "how accurate",
         "coverage", "calibrat", "which model", "model is", "how many sensors", "sensors are used", "window")
# Weak policy words: only used after the docs phrases, so "what is the critical alert threshold" stays a docs question.
_POLICY_WEAK = ("cost", "ratio", "threshold", "unscheduled", "life recovered", "aog")
_FLEET = ("fleet", "which engines", "riskiest", "most at risk", "critical", "warning", "need removal", "soon",
          "top ", "lowest", "highest risk", "engines with")
_WHY = ("why", "explain", "drift", "sensor", "cause", "degrad")
_ACT = ("what should", "action", "procedure", "sop", "escalat", "do about", "next step")

_WORDS = {"two": 2, "three": 3, "four": 4, "five": 5, "ten": 10}
_NUM = r"(\d+|" + "|".join(_WORDS) + r")"
_TOPN = (re.compile(rf"(?:top|first|lowest|riskiest)\s*{_NUM}\b"), re.compile(rf"\b{_NUM}\s+(?:engines|units)\b"))

PLANNER_PROMPT = ("You choose tools for a turbofan reliability assistant. Return at most 3 steps. "
                  "Return NO steps for greetings or small talk. Tools:\n"
                  + "\n".join(f"- {n}: {d}" for n, (_, _, d) in TOOLS.items()))


def _step(tool: str, args: dict) -> dict:
    return {"tool": tool, "args": args}


def _top_n(ql: str) -> int:
    for pat in _TOPN:
        m = pat.search(ql)
        if m:
            g = m.group(1)
            return int(g) if g.isdigit() else _WORDS[g]
    return 10


def rule_plan(q: str) -> list[dict] | None:
    ql = q.lower()
    eng, sub = _ENG.search(q), _SUB.search(q)
    base = {"subset": f"FD00{sub.group(1)}"} if sub else {}

    def policy_step() -> list[dict]:
        m = _RATIO.search(q)
        ratio = float(next(g for g in m.groups() if g)) if m else 10.0
        return [_step("simulate_policy", {"cost_ratio": ratio, **base})]

    if eng:
        a = {"engine_id": int(eng.group(1)), **base}
        steps = [_step("get_engine_rul", a)]
        if any(w in ql for w in _WHY):
            steps.append(_step("explain_engine", a))
        if any(w in ql for w in _ACT):
            steps.append(_step("search_docs", {"query": "alert handling removal escalation procedure"}))
        return steps
    if any(w in ql for w in _POLICY_STRONG):
        return policy_step()
    if any(w in ql for w in _DOCS):
        return [_step("search_docs", {"query": q})]
    if any(w in ql for w in _POLICY_WEAK):
        return policy_step()
    if any(w in ql for w in _FLEET):
        return [_step("fleet_summary", {"top_n": _top_n(ql), **base})]
    return None


async def llm_plan(q: str) -> list[dict]:
    try:
        planner = get_chat_model(temperature=0).with_structured_output(Plan)
        plan = await planner.ainvoke([SystemMessage(PLANNER_PROMPT), HumanMessage(q)])
        return [{"tool": s.tool, "args": s.args} for s in plan.steps]
    except Exception:                                         # noqa: BLE001
        return [_step("search_docs", {"query": q})]


async def make_plan(q: str) -> list[dict]:
    return rule_plan(q) or await llm_plan(q)