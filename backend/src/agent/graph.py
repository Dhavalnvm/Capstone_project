"""LangGraph: router -> tools -> answer -> guard. Nodes push events to an async queue that run_agent() yields,
which is how the API streams tokens, tool calls and citations over SSE.

    python -m agent.graph "what is the critical alert threshold?"
"""
from __future__ import annotations

import asyncio
import json
import sys
from collections.abc import AsyncIterator
from functools import lru_cache
from typing import TypedDict

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_core.runnables import RunnableConfig
from langgraph.graph import END, START, StateGraph

from agent import guard
from agent.llm import get_chat_model
from agent.prompts import SYSTEM_PROMPT, build_context
from agent.router import make_plan
from agent.tools import run_tool


class AgentState(TypedDict, total=False):
    question: str
    history: list[dict]
    plan: list[dict]
    tool_results: list[dict]
    passages: list[dict]
    answer: str
    verdict: dict


def _emit(config: RunnableConfig):
    return config["configurable"]["emit"]


async def router_node(state: AgentState, config: RunnableConfig) -> dict:
    emit = _emit(config)
    await emit({"type": "stage", "stage": "routing"})
    plan = await make_plan(state["question"])
    await emit({"type": "plan", "steps": plan})
    return {"plan": plan}


async def tools_node(state: AgentState, config: RunnableConfig) -> dict:
    emit, results, passages = _emit(config), [], []
    for step in state["plan"]:
        await emit({"type": "tool_start", "tool": step["tool"], "args": step["args"]})
        out = await asyncio.to_thread(run_tool, step["tool"], step["args"])
        summary = out
        if step["tool"] == "search_docs" and "passages" in out:
            for p in out["passages"]:
                passages.append({"tag": f"S{len(passages) + 1}", **p})
            summary = {"n_passages": len(out["passages"]), "note": out.get("note", "")}
        results.append({"tool": step["tool"], "args": step["args"], "output": out, "summary": summary})
        await emit({"type": "tool_result", "tool": step["tool"], "ok": "error" not in out, "output": summary})
    return {"tool_results": results, "passages": passages}


async def answer_node(state: AgentState, config: RunnableConfig) -> dict:
    emit = _emit(config)
    await emit({"type": "stage", "stage": "answering"})
    msgs = [SystemMessage(SYSTEM_PROMPT)]
    for h in state.get("history", [])[-4:]:
        msgs.append(HumanMessage(h["content"]) if h["role"] == "user" else AIMessage(h["content"]))
    msgs.append(HumanMessage(build_context(state["question"], state.get("tool_results", []),
                                           state.get("passages", []))))
    text = ""
    async for chunk in get_chat_model().astream(msgs):
        if chunk.content:
            text += chunk.content
            await emit({"type": "token", "text": chunk.content})
    return {"answer": text.strip()}


async def guard_node(state: AgentState, config: RunnableConfig) -> dict:
    v = guard.check(state["answer"], state.get("tool_results", []), state.get("passages", []), state["question"])
    cites = [{"tag": p["tag"], "citation": p["citation"], "is_synthetic": p["is_synthetic"]}
             for p in state.get("passages", [])]
    await _emit(config)({"type": "final", "answer": state["answer"], "verified": v["ok"],
                         "note": guard.note(v), "checks": v, "citations": cites})
    return {"verdict": v}


@lru_cache(maxsize=1)
def get_graph():
    g = StateGraph(AgentState)
    g.add_node("router", router_node)
    g.add_node("tools", tools_node)
    g.add_node("answer", answer_node)
    g.add_node("guard", guard_node)
    g.add_edge(START, "router")
    g.add_conditional_edges("router", lambda s: "tools" if s["plan"] else "answer")
    g.add_edge("tools", "answer")
    g.add_edge("answer", "guard")
    g.add_edge("guard", END)
    return g.compile()


async def run_agent(question: str, history: list[dict] | None = None) -> AsyncIterator[dict]:
    queue: asyncio.Queue = asyncio.Queue()
    done = object()

    async def emit(ev: dict) -> None:
        await queue.put(ev)

    async def runner() -> None:
        try:
            await get_graph().ainvoke({"question": question, "history": history or []},
                                      config={"configurable": {"emit": emit}})
        except Exception as exc:                              # noqa: BLE001
            await queue.put({"type": "error",
                             "message": f"{type(exc).__name__}: {exc}. Is Ollama running with the chat model pulled?"})
        finally:
            await queue.put(done)

    task = asyncio.create_task(runner())
    while (ev := await queue.get()) is not done:
        yield ev
    await task


if __name__ == "__main__":
    async def _main() -> None:
        q = " ".join(sys.argv[1:]) or "What is the critical alert threshold?"
        async for ev in run_agent(q):
            if ev["type"] == "token":
                print(ev["text"], end="", flush=True)
            else:
                print(f"\n<{ev['type']}> {json.dumps({k: v for k, v in ev.items() if k != 'type'}, default=str)[:400]}")

    asyncio.run(_main())