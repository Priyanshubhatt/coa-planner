from pathlib import Path

from coa.loader import load_scenario, parse_scenario
from coa.sensitivity import sensitivity, variants

EXAMPLE = Path(__file__).resolve().parent.parent / "scenarios" / "example_convoy.yaml"


def test_one_variant_per_hazard_direction_plus_time_limit():
    s = load_scenario(EXAMPLE)
    labels = [(a, c) for a, c, _ in variants(s)]
    assert len(labels) == 2 * len(s.hazards) + 2
    assert ("time limit", "20% higher: 26 -> 31") in labels
    assert ("central ambush zone loss chance", "doubled: 0.1 -> 0.2") in labels


def test_variants_do_not_modify_the_original():
    s = load_scenario(EXAMPLE)
    variants(s)
    assert s.hazards[0].loss_chance == 0.10
    assert s.time_limit == 26


def test_doubling_is_capped_at_certain_loss():
    s = parse_scenario(
        {
            "name": "cap",
            "grid": {"width": 3, "height": 3},
            "start": [0, 0],
            "objective": [2, 2],
            "units": 1,
            "min_units_to_succeed": 1,
            "time_limit": 10,
            "hazards": [{"name": "h", "x": [1, 1], "y": [1, 1], "loss_chance": 0.8}],
        }
    )
    changed = dict(((a, c), v) for a, c, v in variants(s))
    assert changed[("h loss chance", "doubled: 0.8 -> 1")].hazards[0].loss_chance == 1.0


def test_example_sensitivity():
    result = sensitivity(load_scenario(EXAMPLE))
    by_change = {v.change: v for v in result}
    # A 20% longer time limit (31) lets the slow north-then-east edge route arrive,
    # so it climbs out of last place.
    assert by_change["20% higher: 26 -> 31"].plans_moved > 0
    # The winner crosses no hazard, so making a hazard deadlier cannot unseat it.
    assert not by_change["doubled: 0.1 -> 0.2"].winner_changed
    # Most disruptive first.
    moved = [(not v.winner_changed, -v.plans_moved) for v in result]
    assert moved == sorted(moved)
