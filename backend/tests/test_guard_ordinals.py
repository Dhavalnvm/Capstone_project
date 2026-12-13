from agent.guard import check

TOOL = [{"output": {"rul_p10_cycles": 1.6, "rul_p50_cycles": 9.1, "rul_p90_cycles": 19.8, "latest_cycle": 156}}]


def test_percentile_ordinals_are_not_figures():
    a = "RUL is 1.6 cycles at the 10th percentile. The 50th and 90th percentiles predict 9.1 and 19.8 cycles."
    assert check(a, TOOL, [], "What is the RUL of engine 42?")["ok"]


def test_invented_figure_still_flagged_next_to_ordinals():
    r = check("The 10th percentile is 1.6 cycles and the 90th is 25.0 cycles.", TOOL, [], "q")
    assert not r["ok"] and r["unsupported_numbers"] == [25.0]


def test_plain_numbers_unaffected():
    assert check("Engine at cycle 156 has 1.6 cycles left.", TOOL, [], "q")["ok"]
    assert not check("Engine has 77 cycles left.", TOOL, [], "q")["ok"]
