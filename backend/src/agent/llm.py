from __future__ import annotations

import os

from langchain_ollama import ChatOllama

from rul.config import load_yaml


def agent_cfg() -> dict:
    cfg = dict(load_yaml("agent.yaml"))
    cfg["chat_model"] = os.getenv("OLLAMA_CHAT_MODEL", cfg["chat_model"])
    cfg["num_ctx"] = int(os.getenv("OLLAMA_NUM_CTX", cfg["num_ctx"]))
    return cfg


def get_chat_model(temperature: float | None = None) -> ChatOllama:
    cfg = agent_cfg()
    kw = dict(model=cfg["chat_model"], base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
              num_ctx=cfg["num_ctx"], temperature=cfg["temperature"] if temperature is None else temperature)
    try:
        return ChatOllama(**kw, reasoning=False)              # switch off Qwen3-style "thinking" output
    except Exception:                                         # noqa: BLE001  (older package without 'reasoning')
        return ChatOllama(**kw)