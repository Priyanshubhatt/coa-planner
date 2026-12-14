from coa.grid import GridMap
from coa.loader import parse_scenario


def make_map(**overrides):
    data = {
        "name": "Grid test",
        "grid": {"width": 6, "height": 5},
        "start": [0, 0],
        "objective": [5, 4],
        "units": 2,
        "min_units_to_succeed": 1,
        "time_limit": 30,
        "terrain": {"rough": [{"row": 4}, {"col": 2}]},
        "hazards": [
            {"name": "box", "x": [1, 2], "y": [1, 3], "loss_chance": 0.2},
            {"name": "overlap", "x": [2, 2], "y": [3, 3], "loss_chance": 0.5},
        ],
    }
    data.update(overrides)
    return GridMap(parse_scenario(data))


def test_in_bounds():
    g = make_map()
    assert g.in_bounds((0, 0))
    assert g.in_bounds((5, 4))
    assert not g.in_bounds((6, 0))
    assert not g.in_bounds((0, 5))
    assert not g.in_bounds((-1, 0))


def test_rough_rows_and_columns():
    g = make_map()
    assert g.is_rough((0, 4))  # row 4
    assert g.is_rough((2, 0))  # col 2
    assert not g.is_rough((1, 1))


def test_step_cost_depends_on_cell_entered():
    g = make_map()
    assert g.step_cost((0, 4)) == 2
    assert g.step_cost((1, 1)) == 1


def test_path_time_sums_steps_after_the_start():
    g = make_map()
    # start (0,0) -> (1,0) cost 1 -> (2,0) rough cost 2 -> (3,0) cost 1
    assert g.path_time([(0, 0), (1, 0), (2, 0), (3, 0)]) == 4


def test_hazard_lookup_is_inclusive_and_handles_overlap():
    g = make_map()
    assert [h.name for h in g.hazards_at((1, 1))] == ["box"]
    assert [h.name for h in g.hazards_at((2, 3))] == ["box", "overlap"]
    assert g.hazards_at((3, 3)) == []
    assert g.hazards_at((0, 0)) == []


def test_neighbours_stay_inside_the_grid():
    g = make_map()
    assert sorted(g.neighbours((0, 0))) == [(0, 1), (1, 0)]
    assert len(g.neighbours((3, 2))) == 4


def test_no_terrain_or_hazards():
    g = make_map(terrain={"rough": []}, hazards=[])
    assert g.step_cost((2, 4)) == 1
    assert g.hazards_at((1, 1)) == []
