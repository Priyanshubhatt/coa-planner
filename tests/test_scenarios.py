from pathlib import Path

import pytest

from coa.loader import load_scenario

SCENARIO_DIR = Path(__file__).resolve().parent.parent / "scenarios"


def test_example_convoy_loads():
    s = load_scenario(SCENARIO_DIR / "example_convoy.yaml")
    assert s.name == "Example convoy"
    assert (s.grid.width, s.grid.height) == (10, 10)
    assert s.start == (0, 0)
    assert s.objective == (9, 9)
    assert s.time_limit == 26
    assert [h.name for h in s.hazards] == ["central ambush zone", "east road patrol"]
    assert s.terrain.rough[0].row == 9
    assert (s.seed, s.runs) == (42, 1000)


@pytest.mark.parametrize("path", sorted(SCENARIO_DIR.glob("*.yaml")), ids=lambda p: p.name)
def test_every_bundled_scenario_is_valid(path):
    load_scenario(path)
