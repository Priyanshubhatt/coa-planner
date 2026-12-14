"""Turn simulation runs into metrics, a ranking and a plain-text explanation."""

from __future__ import annotations

from dataclasses import dataclass

from coa.generator import Plan, generate_plans
from coa.grid import GridMap
from coa.models import Cell, Scenario
from coa.simulator import RunResult, simulate_many


@dataclass(frozen=True)
class PlanResult:
    name: str
    path: list[Cell]
    path_time: int
    hazards_crossed: list[str]
    runs: int
    success_rate: float
    avg_units_lost: float
    avg_time: float | None  # over successful runs only; None if no run succeeded
    time_limit_failures: int
    casualty_failures: int


@dataclass(frozen=True)
class Analysis:
    scenario: Scenario
    plans: list[PlanResult]  # ranked, best first
    explanation: str


def score_plan(plan: Plan, results: list[RunResult], grid: GridMap) -> PlanResult:
    runs = len(results)
    successes = [r for r in results if r.success]
    crossed = []
    for cell in plan.path[1:]:
        for hazard in grid.hazards_at(cell):
            if hazard.name not in crossed:
                crossed.append(hazard.name)
    return PlanResult(
        name=plan.name,
        path=plan.path,
        path_time=grid.path_time(plan.path),
        hazards_crossed=crossed,
        runs=runs,
        success_rate=len(successes) / runs,
        avg_units_lost=sum(r.units_lost for r in results) / runs,
        avg_time=sum(r.time for r in successes) / len(successes) if successes else None,
        time_limit_failures=sum(1 for r in results if r.failure == "time"),
        casualty_failures=sum(1 for r in results if r.failure == "casualties"),
    )


def rank(results: list[PlanResult]) -> list[PlanResult]:
    """Best first: highest success rate, then fewest units lost, then quickest."""

    def key(r: PlanResult):
        time = r.avg_time if r.avg_time is not None else float("inf")
        return (-r.success_rate, r.avg_units_lost, time)

    return sorted(results, key=key)


def pct(x: float) -> str:
    return f"{x:.0%}"


def why_not(plan: PlanResult, best: PlanResult, scenario: Scenario) -> str:
    """One sentence on the main weakness of a plan that is not the recommendation."""
    if plan.time_limit_failures == plan.runs:
        return (
            f"{plan.name}: never arrives in time: {plan.path_time} time units against a "
            f"limit of {scenario.time_limit}."
        )
    if plan.casualty_failures > 0:
        hazards = " and ".join(plan.hazards_crossed)
        return (
            f"{plan.name}: crosses {hazards} and fails in "
            f"{pct(plan.casualty_failures / plan.runs)} of runs because too few units survive."
        )
    worse = []
    if plan.avg_units_lost > best.avg_units_lost:
        worse.append(f"loses {plan.avg_units_lost:.2f} units on average")
    if plan.path_time > best.path_time:
        worse.append(f"takes {plan.path_time} time units instead of {best.path_time}")
    if not worse:
        return f"{plan.name}: as good as the recommended plan on every measure."
    return f"{plan.name}: always succeeds, but {' and '.join(worse)}."


def explain(ranked: list[PlanResult], scenario: Scenario) -> str:
    best = ranked[0]
    lines = [
        f"Recommended: {best.name}. It succeeds in {pct(best.success_rate)} of {best.runs} "
        f"runs, loses {best.avg_units_lost:.2f} of {scenario.units} units on average and takes "
        f"{best.path_time} time units (limit {scenario.time_limit})."
    ]
    if best.hazards_crossed:
        lines.append(f"It still crosses {' and '.join(best.hazards_crossed)}.")
    if len(ranked) > 1:
        second = ranked[1]
        lines.append(
            f"Runner-up: {second.name}, {pct(second.success_rate)} success, "
            f"{second.avg_units_lost:.2f} units lost on average."
        )
        lines.append("")
        lines.append("Why the others rank lower:")
        lines.extend(f"- {why_not(p, best, scenario)}" for p in ranked[1:])
    return "\n".join(lines)


def analyze(scenario: Scenario) -> Analysis:
    """The whole engine: generate plans, simulate each, score, rank and explain."""
    grid = GridMap(scenario)
    results = [
        score_plan(plan, simulate_many(scenario, grid, plan), grid)
        for plan in generate_plans(scenario)
    ]
    ranked = rank(results)
    return Analysis(scenario=scenario, plans=ranked, explanation=explain(ranked, scenario))
