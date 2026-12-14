from pathlib import Path

import pytest

from coa.generator import Plan, generate_plans, safest_path, staircase
from coa.grid import GridMap
from coa.loader import load_scenario, parse_scenario

EXAMPLE = Path(__file__).resolve().parent.parent / "scenarios" / "example_convoy.yaml"


def scenario(**overrides):
    data = {
        "name": "Gen test",
        "grid": {"width": 8, "height": 8},
        "start": [0, 0],
        "objective": [7, 7],
        "units": 2,
        "min_units_to_succeed": 1,
        "time_limit": 40,
        "hazards": [{"name": "middle", "x": [2, 5], "y": [2, 5], "loss_chance": 0.2}],
    }
    data.update(overrides)
    return parse_scenario(data)


def assert_valid_route(plan: Plan, s):
    grid = GridMap(s)
    assert plan.path[0] == s.start
    assert plan.path[-1] == s.objective
    for a, b in zip(plan.path, plan.path[1:], strict=False):
        assert abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1, f"{plan.name}: jump {a} -> {b}"
        assert grid.in_bounds(b)


@pytest.mark.parametrize(
    "s",
    [
        load_scenario(EXAMPLE),
        scenario(),
        scenario(start=[7, 7], objective=[0, 0]),  # moving south-west
        scenario(start=[0, 7], objective=[7, 0], hazards=[]),
        scenario(grid={"width": 2, "height": 2}, start=[0, 0], objective=[1, 1], hazards=[]),
    ],
)
def test_every_plan_is_a_valid_route(s):
    plans = generate_plans(s)
    assert 1 <= len(plans) <= 5
    for plan in plans:
        assert_valid_route(plan, s)


def test_plans_are_unique_and_named():
    plans = generate_plans(load_scenario(EXAMPLE))
    paths = [tuple(p.path) for p in plans]
    assert len(paths) == len(set(paths))
    names = [p.name for p in plans]
    assert len(names) == len(set(names))


def test_example_gives_five_plans():
    plans = generate_plans(load_scenario(EXAMPLE))
    assert len(plans) == 5


def test_staircase_alternates_x_then_y():
    assert staircase((0, 0), (2, 3)) == [(0, 0), (1, 0), (1, 1), (2, 1), (2, 2), (2, 3)]


def test_safest_path_avoids_hazard_when_a_clear_route_exists():
    s = scenario()
    grid = GridMap(s)
    path = safest_path(grid, s.start, s.objective)
    assert all(not grid.hazards_at(c) for c in path)
    assert len(path) == 15  # still a shortest route: 14 steps


def test_wide_arc_skips_the_worst_hazard():
    s = scenario()
    grid = GridMap(s)
    arcs = [p for p in generate_plans(s) if p.name.startswith("Wide arc")]
    assert len(arcs) == 1
    assert all(not grid.hazards_at(c) for c in arcs[0].path)


def test_tiny_grid_collapses_duplicates():
    s = scenario(grid={"width": 2, "height": 2}, start=[0, 0], objective=[1, 0], hazards=[])
    plans = generate_plans(s)
    assert len(plans) == 1  # every generator finds the same one-step route
    assert plans[0].path == [(0, 0), (1, 0)]


def test_wide_arc_prefers_a_route_clear_of_every_hazard():
    s = load_scenario(EXAMPLE)
    grid = GridMap(s)
    arc = next(p for p in generate_plans(s) if p.name.startswith("Wide arc"))
    assert all(not grid.hazards_at(c) for c in arc.path)
