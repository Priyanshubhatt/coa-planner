import random

from coa.generator import Plan
from coa.grid import GridMap
from coa.loader import parse_scenario
from coa.simulator import simulate_many, simulate_once

ROUTE = [(0, 0), (1, 0), (2, 0), (3, 0), (3, 1), (3, 2)]  # 5 steps


def scenario(**overrides):
    data = {
        "name": "Sim test",
        "grid": {"width": 5, "height": 5},
        "start": [0, 0],
        "objective": [3, 2],
        "units": 3,
        "min_units_to_succeed": 2,
        "time_limit": 10,
        "hazards": [{"name": "strip", "x": [1, 2], "y": [0, 0], "loss_chance": 0.3}],
        "runs": 500,
        "seed": 1,
    }
    data.update(overrides)
    return parse_scenario(data)


def run_many(s, route=ROUTE):
    return simulate_many(s, GridMap(s), Plan("test", route))


def test_same_seed_gives_same_result():
    s = scenario()
    assert run_many(s) == run_many(s)


def test_different_seed_usually_differs():
    a = run_many(scenario(seed=1))
    b = run_many(scenario(seed=2))
    assert [r.units_lost for r in a] != [r.units_lost for r in b]


def test_zero_hazard_gives_full_success():
    s = scenario(hazards=[])
    results = run_many(s)
    assert all(r.success for r in results)
    assert all(r.units_lost == 0 for r in results)
    assert all(r.time == 5 for r in results)


def test_impossible_time_limit_gives_zero_success():
    s = scenario(time_limit=4, hazards=[])
    results = run_many(s)
    assert not any(r.success for r in results)
    assert all(r.failure == "time" for r in results)


def test_certain_loss_fails_on_casualties():
    s = scenario(hazards=[{"name": "wall", "x": [1, 1], "y": [0, 0], "loss_chance": 1.0}])
    result = simulate_once(s, GridMap(s), ROUTE, random.Random(0))
    assert not result.success
    assert result.failure == "casualties"
    assert result.units_lost == 3


def test_start_cell_is_not_a_hazard_step():
    # A hazard on the start cell only: units are already there, so nobody is lost.
    s = scenario(hazards=[{"name": "home", "x": [0, 0], "y": [0, 0], "loss_chance": 1.0}])
    assert all(r.success for r in run_many(s))


def test_loss_rate_matches_probability():
    # Two hazard cells at 0.3 each: a unit survives with 0.7 ** 2 = 0.49.
    s = scenario(runs=5000, min_units_to_succeed=1)
    results = run_many(s)
    lost = sum(r.units_lost for r in results) / (len(results) * 3)
    assert abs(lost - 0.51) < 0.02


def test_run_count_matches_scenario():
    assert len(run_many(scenario(runs=37))) == 37
