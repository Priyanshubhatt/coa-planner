"""Command line: python -m coa scenarios/example_convoy.yaml"""

from __future__ import annotations

import argparse
import sys

from coa.loader import ScenarioError, load_scenario
from coa.scorer import Analysis, analyze
from coa.sensitivity import sensitivity


def format_table(analysis: Analysis) -> str:
    header = f"{'#':>2}  {'Plan':<40} {'Success':>8} {'Units lost':>11} {'Time':>6}"
    rows = [header, "-" * len(header)]
    for i, p in enumerate(analysis.plans, start=1):
        time = f"{p.avg_time:.0f}" if p.avg_time is not None else "-"
        rows.append(
            f"{i:>2}  {p.name:<40} {p.success_rate:>8.0%} {p.avg_units_lost:>11.2f} {time:>6}"
        )
    return "\n".join(rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="coa", description="Rank courses of action.")
    parser.add_argument("scenario", help="path to a scenario YAML file")
    parser.add_argument("--seed", type=int, help="override the scenario's seed")
    parser.add_argument(
        "--sensitivity", action="store_true", help="also show which assumption matters most"
    )
    args = parser.parse_args(argv)

    try:
        scenario = load_scenario(args.scenario)
    except (ScenarioError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    if args.seed is not None:
        scenario = scenario.model_copy(update={"seed": args.seed})

    analysis = analyze(scenario)
    print(
        f"{scenario.name}: {len(analysis.plans)} plans, {scenario.runs} runs each, "
        f"seed {scenario.seed}\n"
    )
    print(format_table(analysis))
    print()
    print(analysis.explanation)
    if args.sensitivity:
        print()
        print("Sensitivity (one assumption changed at a time, most disruptive first):")
        for v in sensitivity(scenario):
            winner = f"new winner: {v.new_winner}" if v.winner_changed else "same winner"
            print(f"- {v.assumption}, {v.change}: {winner}, {v.plans_moved} plan(s) moved")
    return 0


if __name__ == "__main__":
    sys.exit(main())
