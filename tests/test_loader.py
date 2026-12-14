import pytest

from coa.loader import ScenarioError, load_scenario, parse_scenario


def valid_data():
    """A small valid scenario as plain Python data. Tests copy it and break one thing."""
    return {
        "name": "Test",
        "grid": {"width": 5, "height": 5},
        "start": [0, 0],
        "objective": [4, 4],
        "units": 3,
        "min_units_to_succeed": 2,
        "time_limit": 20,
        "terrain": {"rough": [{"row": 4}]},
        "hazards": [{"name": "zone", "x": [1, 2], "y": [1, 2], "loss_chance": 0.1}],
        "seed": 7,
        "runs": 100,
    }


def test_valid_scenario_parses():
    s = parse_scenario(valid_data())
    assert s.name == "Test"
    assert s.start == (0, 0)
    assert s.objective == (4, 4)
    assert s.hazards[0].x == (1, 2)
    assert s.terrain.rough[0].row == 4


def test_optional_fields_have_defaults():
    data = valid_data()
    for key in ("terrain", "hazards", "seed", "runs"):
        del data[key]
    s = parse_scenario(data)
    assert s.terrain.rough == []
    assert s.hazards == []
    assert s.seed == 0
    assert s.runs == 1000


@pytest.mark.parametrize(
    "change, expected",
    [
        ({"grid": {"width": 1, "height": 5}}, "grid.width"),
        ({"grid": {"width": 5, "height": 51}}, "grid.height"),
        ({"start": [5, 0]}, "start"),
        ({"objective": [0, -1]}, "objective"),
        ({"objective": [0, 0]}, "start and objective must be different"),
        ({"min_units_to_succeed": 0}, "min_units_to_succeed"),
        ({"min_units_to_succeed": 4}, "units (3) must be >= min_units_to_succeed (4)"),
        ({"time_limit": 0}, "time_limit"),
        ({"units": 101}, "units"),
        ({"units": 20, "runs": 10_000}, "units x runs is 200,000; the limit is 100,000"),
        ({"runs": 0}, "runs"),
        ({"runs": 10_001}, "runs"),
        ({"unknown_field": 1}, "unknown_field"),
    ],
)
def test_invalid_scenarios_give_clear_errors(change, expected):
    data = valid_data()
    data.update(change)
    with pytest.raises(ScenarioError) as err:
        parse_scenario(data)
    assert expected in str(err.value)


@pytest.mark.parametrize(
    "hazard, expected",
    [
        ({"name": "h", "x": [1, 2], "y": [1, 2], "loss_chance": 1.5}, "loss_chance"),
        ({"name": "h", "x": [1, 2], "y": [1, 2], "loss_chance": -0.1}, "loss_chance"),
        ({"name": "h", "x": [3, 1], "y": [1, 2], "loss_chance": 0.1}, "low <= high"),
        ({"name": "h", "x": [1, 9], "y": [1, 2], "loss_chance": 0.1}, "outside the grid"),
    ],
)
def test_invalid_hazards(hazard, expected):
    data = valid_data()
    data["hazards"] = [hazard]
    with pytest.raises(ScenarioError) as err:
        parse_scenario(data)
    assert expected in str(err.value)


@pytest.mark.parametrize(
    "band, expected",
    [
        ({"row": 5}, "outside the grid"),
        ({"col": -1}, "outside the grid"),
        ({}, "exactly one of row or col"),
        ({"row": 1, "col": 1}, "exactly one of row or col"),
    ],
)
def test_invalid_rough_terrain(band, expected):
    data = valid_data()
    data["terrain"] = {"rough": [band]}
    with pytest.raises(ScenarioError) as err:
        parse_scenario(data)
    assert expected in str(err.value)


def test_load_scenario_from_yaml(tmp_path):
    path = tmp_path / "s.yaml"
    path.write_text(
        "name: File test\n"
        "grid: { width: 4, height: 4 }\n"
        "start: [0, 0]\n"
        "objective: [3, 3]\n"
        "units: 2\n"
        "min_units_to_succeed: 1\n"
        "time_limit: 10\n"
    )
    s = load_scenario(path)
    assert s.name == "File test"


def test_load_scenario_rejects_non_mapping(tmp_path):
    path = tmp_path / "s.yaml"
    path.write_text("- just\n- a list\n")
    with pytest.raises(ScenarioError, match="mapping"):
        load_scenario(path)


def test_load_scenario_reports_bad_yaml(tmp_path):
    path = tmp_path / "s.yaml"
    path.write_text("name: [unclosed\n")
    with pytest.raises(ScenarioError, match="YAML"):
        load_scenario(path)
