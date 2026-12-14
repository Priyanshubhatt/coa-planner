"""Sensitivity: which single assumption, if it were wrong, would change the ranking most?

Each variant changes one input (a hazard's loss chance halved or doubled, or the time limit
20% lower or higher), re-runs the whole analysis with the same seed, and compares the new
ranking with the original one.
"""

from __future__ import annotations

from dataclasses import dataclass

from coa.models import Scenario
from coa.scorer import analyze


@dataclass(frozen=True)
class Variant:
    assumption: str
    change: str
    new_winner: str
    winner_changed: bool
    plans_moved: int  # plans whose rank position differs from the original ranking


def variants(scenario: Scenario) -> list[tuple[str, str, Scenario]]:
    """(assumption, change, changed scenario) for every one-at-a-time change."""
    out = []
    for i, hazard in enumerate(scenario.hazards):
        for factor, label in ((0.5, "halved"), (2.0, "doubled")):
            new_chance = min(1.0, hazard.loss_chance * factor)
            hazards = list(scenario.hazards)
            hazards[i] = hazard.model_copy(update={"loss_chance": new_chance})
            out.append(
                (
                    f"{hazard.name} loss chance",
                    f"{label}: {hazard.loss_chance:.3g} -> {new_chance:.3g}",
                    scenario.model_copy(update={"hazards": hazards}),
                )
            )
    for factor, label in ((0.8, "20% lower"), (1.2, "20% higher")):
        new_limit = max(1, round(scenario.time_limit * factor))
        out.append(
            (
                "time limit",
                f"{label}: {scenario.time_limit} -> {new_limit}",
                scenario.model_copy(update={"time_limit": new_limit}),
            )
        )
    return out


def sensitivity(scenario: Scenario) -> list[Variant]:
    """Every variant, the ones that change the ranking most first."""
    base = [p.name for p in analyze(scenario).plans]
    results = []
    for assumption, change, changed in variants(scenario):
        names = [p.name for p in analyze(changed).plans]
        moved = sum(1 for i, name in enumerate(base) if i >= len(names) or names[i] != name)
        results.append(
            Variant(
                assumption=assumption,
                change=change,
                new_winner=names[0],
                winner_changed=names[0] != base[0],
                plans_moved=moved,
            )
        )
    return sorted(results, key=lambda v: (not v.winner_changed, -v.plans_moved))
