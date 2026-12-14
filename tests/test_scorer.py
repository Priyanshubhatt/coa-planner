from pathlib import Path

import pytest

from coa.generator import Plan
from coa.grid import GridMap
from coa.loader import load_scenario, parse_scenario
from coa.scorer import analyze, explain, rank, score_plan
from coa.simulator import RunResult

EXAMPLE = Path(__file__).resolve().parent.parent / "scenarios" / "example_convoy.yaml"


def small_scenario(**overrides):
    data = {
        "name": "Score test",
        "grid": {"width": 4, "height": 4},
        "start": [0, 0],
        "objective": [3, 0],
        "units": 4,
        "min_units_to_succeed": 2,
        "time_limit": 10,
    }
    data.update(overrides)
    return parse_scenario(data)


def test_score_plan_hand_checked():
    s = small_scenario()
    plan = Plan("p", [(0, 0), (1, 0), (2, 0), (3, 0)])
    results = [
        RunResult(success=True, units_lost=0, time=3, failure=None),
        RunResult(success=True, units_lost=2, time=3, failure=None),
        RunResult(success=False, units_lost=3, time=3, failure="casualties"),
        RunResult(success=False, units_lost=1, time=3, failure="time"),
    ]
    r = score_plan(plan, results, GridMap(s))
    assert r.success_rate == 0.5
    assert r.avg_units_lost == 1.5  # (0 + 2 + 3 + 1) / 4
    assert r.avg_time == 3
    assert r.casualty_failures == 1
    assert r.time_limit_failures == 1
    assert r.runs == 4


def test_avg_time_is_none_when_nothing_succeeds():
    s = small_scenario()
    plan = Plan("p", [(0, 0), (1, 0)])
    results = [RunResult(success=False, units_lost=0, time=99, failure="time")]
    assert score_plan(plan, results, GridMap(s)).avg_time is None


def make_result(name, success_rate, lost, time):
    s = small_scenario()
    plan = Plan(name, [(0, 0), (1, 0)])
    runs = 10
    wins = round(success_rate * runs)
    results = [RunResult(True, lost, time, None)] * wins + [
        RunResult(False, lost, time, "casualties")
    ] * (runs - wins)
    return score_plan(plan, results, GridMap(s))


def test_rank_orders_by_success_then_losses_then_time():
    plans = [
        make_result("slow", 1.0, 0, 9),
        make_result("risky", 0.5, 0, 1),
        make_result("fast", 1.0, 0, 3),
        make_result("lossy", 1.0, 1, 1),
    ]
    assert [p.name for p in rank(plans)] == ["fast", "slow", "lossy", "risky"]


def test_rank_puts_never_successful_plans_last_among_equals():
    plans = [make_result("none-a", 0.0, 0, 5), make_result("some", 0.2, 0, 5)]
    assert [p.name for p in rank(plans)] == ["some", "none-a"]


@pytest.fixture(scope="module")
def example():
    return analyze(load_scenario(EXAMPLE))


def test_example_recommends_the_clear_route(example):
    best = example.plans[0]
    assert best.success_rate == 1.0
    assert best.hazards_crossed == []
    assert best.avg_time == 19


def test_example_direct_route_fails_about_half_the_time(example):
    direct = next(p for p in example.plans if p.name == "Direct diagonal")
    # 7 ambush cells at 0.10: a unit survives with 0.9**7 = 0.478; 2 of 3 must survive,
    # so P(success) = 3 p^2 (1 - p) + p^3 = 0.467.
    assert abs(direct.success_rate - 0.467) < 0.05
    assert direct.casualty_failures > 0


def test_example_explanation_names_winner_runner_up_and_reasons(example):
    text = example.explanation
    assert text.startswith(f"Recommended: {example.plans[0].name}.")
    assert f"Runner-up: {example.plans[1].name}" in text
    assert "never arrives in time: 28 time units against a limit of 26" in text
    assert "crosses central ambush zone and fails in" in text


def test_explain_with_one_plan_has_no_runner_up():
    s = small_scenario()
    only = make_result("only", 1.0, 0, 3)
    text = explain([only], s)
    assert "Runner-up" not in text
    assert text.startswith("Recommended: only.")


def test_explanation_says_what_is_worse_about_a_safe_but_slow_plan(example):
    expected = "Wide arc around central ambush zone: always succeeds, but takes 24 time units"
    assert f"{expected} instead of 19." in example.explanation
    assert "but loses 0.00" not in example.explanation
