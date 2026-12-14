"""Monte Carlo simulation of a plan.

Rules for one run:
- The group walks the plan's path. Time is the sum of step costs (see grid.py).
- On every cell entered (not the start cell), for every hazard covering it, each surviving
  unit is independently lost with that hazard's loss_chance.
- The run fails on "time" if the path takes longer than time_limit, otherwise on
  "casualties" if fewer than min_units_to_succeed units survive. Otherwise it succeeds.

All randomness comes from a random.Random(seed), so the same seed gives the same results.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

from coa.generator import Plan
from coa.grid import GridMap
from coa.models import Cell, Scenario


@dataclass(frozen=True)
class RunResult:
    success: bool
    units_lost: int
    time: int
    failure: str | None  # None, "time" or "casualties"


def simulate_once(
    scenario: Scenario, grid: GridMap, path: list[Cell], rng: random.Random
) -> RunResult:
    survivors = scenario.units
    for cell in path[1:]:
        for hazard in grid.hazards_at(cell):
            survivors -= sum(1 for _ in range(survivors) if rng.random() < hazard.loss_chance)

    time = grid.path_time(path)
    if time > scenario.time_limit:
        failure = "time"
    elif survivors < scenario.min_units_to_succeed:
        failure = "casualties"
    else:
        failure = None
    return RunResult(
        success=failure is None,
        units_lost=scenario.units - survivors,
        time=time,
        failure=failure,
    )


def simulate_many(scenario: Scenario, grid: GridMap, plan: Plan) -> list[RunResult]:
    """Run the plan scenario.runs times.

    Each plan gets a fresh random.Random(scenario.seed), so every plan faces the same
    sequence of random numbers. That makes the comparison between plans fairer, and adding or
    removing a plan does not change the other plans' results.
    """
    rng = random.Random(scenario.seed)
    return [simulate_once(scenario, grid, plan.path, rng) for _ in range(scenario.runs)]
