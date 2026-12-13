import pytest

from agent.router import rule_plan

CASES = [
    ("How does the p10 threshold policy compare with a fixed schedule?", "simulate_policy"),
    ("What is the cost of each policy at a ratio of 5?", "simulate_policy"),
    ("What is the critical alert threshold?", "search_docs"),          # weak word 'threshold' must not win
    ("How is the interval coverage calibrated?", "search_docs"),
    ("Which model is running for FD001?", "search_docs"),
    ("How many sensors are used for FD001?", "search_docs"),
    ("Give me the three engines with the lowest p10", "fleet_summary"),
]


@pytest.mark.parametrize("q,tool", CASES)
def test_first_tool(q, tool):
    assert rule_plan(q)[0]["tool"] == tool


def test_top_n_words_and_digits():
    assert rule_plan("Give me the three engines with the lowest p10")[0]["args"]["top_n"] == 3
    assert rule_plan("List the top 5 engines by risk")[0]["args"]["top_n"] == 5


def test_engine_why_plans_lookup_then_explain():
    assert [s["tool"] for s in rule_plan("Why is engine 42 degrading?")] == ["get_engine_rul", "explain_engine"]


def test_engine_action_plans_lookup_then_docs():
    assert [s["tool"] for s in rule_plan("What should I do about a critical alert on engine 42?")] == \
        ["get_engine_rul", "search_docs"]