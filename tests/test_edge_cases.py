"""Edge cases across the whole engine."""

from pathlib import Path

import pytest

from coa.loader import load_scenario, parse_scenario
from coa.scorer import analyze

EXAMPLE = Path(__file__).resolve().parent.parent / "scenarios" / "example_convoy.yaml"


def scenario(**overrides):
    data = {
        "name": "Edge",
        "grid": {"width": 6, "height": 6},
        "start": [0, 0],
        "objective": [5, 5],
        "units": 3,
        "min_units_to_succeed": 1,
        "time_limit": 30,
        "runs": 300,
        "seed": 3,
    }
    data.update(overrides)
    return parse_scenario(data)


@pytest.mark.parametrize("seed", [1, 2, 3, 4, 5])
def test_example_ranking_top_is_stable_across_seeds(seed):
    s = load_scenario(EXAMPLE).model_copy(update={"seed": seed})
    names = [p.name for p in analyze(s).plans]
    assert names[0] == "Hazard-avoiding shortest path"
    assert names[-1] == "Edge route: north then east"
    assert names.index("Direct diagonal") > names.index("Edge route: east then north")


def test_adjacent_objective():
    a = analyze(scenario(objective=[1, 0]))
    assert len(a.plans) == 1
    assert a.plans[0].success_rate == 1.0


def test_zero_loss_hazard_costs_nothing():
    hz = [{"name": "harmless", "x": [0, 5], "y": [0, 5], "loss_chance": 0.0}]
    a = analyze(scenario(hazards=hz))
    assert all(p.success_rate == 1.0 and p.avg_units_lost == 0 for p in a.plans)


def test_hazard_covering_every_cell_cannot_be_avoided():
    hz = [{"name": "everywhere", "x": [0, 5], "y": [0, 5], "loss_chance": 1.0}]
    a = analyze(scenario(hazards=hz))
    assert all(p.success_rate == 0.0 for p in a.plans)
    assert all(p.casualty_failures == p.runs for p in a.plans)
    assert "crosses everywhere" in a.explanation


def test_all_units_needed_means_any_loss_fails():
    hz = [{"name": "light", "x": [1, 4], "y": [0, 5], "loss_chance": 0.05}]
    a = analyze(scenario(hazards=hz, min_units_to_succeed=3, objective=[5, 0]))
    for p in a.plans:
        # A run succeeds only if nobody is lost, so lost units imply failures.
        if p.avg_units_lost > 0:
            assert p.success_rate < 1.0


def test_every_plan_too_slow():
    a = analyze(scenario(time_limit=5))
    assert all(p.success_rate == 0.0 and p.avg_time is None for p in a.plans)
    assert "never arrives in time" in a.explanation


def test_overlapping_hazards_both_apply():
    one = [{"name": "a", "x": [1, 1], "y": [0, 0], "loss_chance": 0.5}]
    two = one + [{"name": "b", "x": [1, 1], "y": [0, 0], "loss_chance": 0.5}]

    def direct(hazards):
        plans = analyze(scenario(hazards=hazards, objective=[2, 0], runs=2000)).plans
        return next(p for p in plans if p.name == "Direct diagonal")  # straight through (1, 0)

    lost_one, lost_two = direct(one), direct(two)
    # survive one: 0.5, survive both: 0.25 -> expected losses 1.5 vs 2.25 of 3 units
    assert lost_one.avg_units_lost == pytest.approx(1.5, abs=0.1)
    assert lost_two.avg_units_lost == pytest.approx(2.25, abs=0.1)


def test_moving_south_west():
    a = analyze(scenario(start=[5, 5], objective=[0, 0]))
    assert all(p.path[0] == (5, 5) and p.path[-1] == (0, 0) for p in a.plans)
    assert any("south" in p.name for p in a.plans)


def test_largest_grid_runs():
    s = scenario(grid={"width": 50, "height": 50}, objective=[49, 49], time_limit=200, runs=50)
    a = analyze(s)
    assert a.plans[0].success_rate == 1.0
