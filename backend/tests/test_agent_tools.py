"""No LLM and no database needed: routing rules and the faithfulness guard."""
from agent.guard import check, note
from agent.router import rule_plan
from rag.retriever import citation


def _first(q):
    plan = rule_plan(q)
    assert plan, f"no rule matched: {q}"
    return plan[0]


def test_docs_question_routes_to_search():
    assert _first("What is the critical alert threshold?")["tool"] == "search_docs"


def test_fleet_question_routes_to_fleet_summary():
    assert _first("Which engines are most at risk?")["tool"] == "fleet_summary"


def test_policy_question_extracts_cost_ratio():
    step = _first("Compare the removal policies at a 20:1 cost ratio")
    assert step["tool"] == "simulate_policy" and step["args"]["cost_ratio"] == 20.0


def test_engine_question_extracts_engine_id():
    step = _first("What is the RUL of engine 42?")
    assert step["tool"] == "get_engine_rul" and step["args"]["engine_id"] == 42


def test_guard_accepts_supported_numbers_and_citation():
    r = check("Critical when p10 is 15 cycles or less [S1].",
              [], [{"text": "critical: p10 RUL <= 15 cycles"}], "threshold?")
    assert r["ok"] and note(r) == ""


def test_guard_flags_invented_number():
    r = check("The p10 is 99 cycles.", [{"output": {"rul": 12.0}}], [], "q")
    assert not r["ok"] and 99.0 in r["unsupported_numbers"]
    assert note(r).startswith("Unverified")


def test_guard_flags_bad_and_missing_citations():
    assert check("x [S3]", [], [{"text": "a"}], "q")["invalid_citations"] == ["3"]
    assert check("no tags here", [], [{"text": "a"}], "q")["missing_citation"]


def test_citation_does_not_double_the_synthetic_label():
    c = citation({"title": "SOP-01 Alert handling (synthetic)", "page": -1, "is_synthetic": True})
    assert c.count("synthetic") == 1
    assert "synthetic example" in citation({"title": "SOP-02 Removal", "page": -1, "is_synthetic": True})
