# COA Planner

[![CI](https://github.com/Priyanshubhatt/coa-planner/actions/workflows/ci.yml/badge.svg)](https://github.com/Priyanshubhatt/coa-planner/actions/workflows/ci.yml)

A small course-of-action planner. You describe a grid scenario; it generates candidate routes,
simulates each one a thousand times with seeded randomness, ranks them, and explains in plain
language why the top plan won.

> **Synthetic data only.** Every map, unit and hazard in this project is made up. It models
> nothing real. It is a planning and decision-support demo, not an operational tool.

![The web page: five routes drawn on the example map, the ranking table and the explanation](docs/screenshot.png)

## Run it

With Docker (the only requirement):

```bash
git clone https://github.com/Priyanshubhatt/coa-planner.git
cd coa-planner
docker compose up --build
```

Open <http://localhost:8000>. The example scenario is analysed on load. Edit the YAML and
press **Analyse** to try your own. The API docs are at <http://localhost:8000/docs>.

### Without Docker

Python 3.10 or newer:

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"

python -m coa scenarios/example_convoy.yaml   # ranking in the terminal
python -m coa scenarios/example_convoy.yaml --sensitivity
pytest                                         # tests
uvicorn coa.api:app --port 8000                # API
```

For the web page in development (Node 20 or newer), run `npm install` then `npm run dev` in
`web/`, and open <http://localhost:5173> while the API runs on port 8000.

## Example output

```
 #  Plan                                      Success  Units lost   Time
------------------------------------------------------------------------
 1  Hazard-avoiding shortest path                100%        0.00     19
 2  Wide arc around central ambush zone          100%        0.00     24
 3  Edge route: east then north                   98%        0.32     19
 4  Direct diagonal                               48%        1.55     19
 5  Edge route: north then east                    0%        0.00      -

Recommended: Hazard-avoiding shortest path. It succeeds in 100% of 1000 runs, loses 0.00 of 3
units on average and takes 19 time units (limit 26).
Runner-up: Wide arc around central ambush zone, 100% success, 0.00 units lost on average.

Why the others rank lower:
- Wide arc around central ambush zone: always succeeds, but takes 24 time units instead of 19.
- Edge route: east then north: crosses east road patrol and fails in 2% of runs because too
  few units survive.
- Direct diagonal: crosses central ambush zone and fails in 52% of runs because too few units
  survive.
- Edge route: north then east: never arrives in time: 28 time units against a limit of 26.
```

## How it works

```
scenario.yaml -> loader -> generator -> simulator -> scorer -> CLI / API -> web page
```

1. **Scenario** ([`models.py`](src/coa/models.py), [`loader.py`](src/coa/loader.py)): a YAML
   file with the grid, start, objective, units, the minimum that must arrive, a time limit,
   rough terrain and hazard zones. Pydantic validates it and reports every problem in one
   readable line.
2. **Candidate plans** ([`generator.py`](src/coa/generator.py)): a staircase diagonal, two
   L-shaped edge routes, a wide arc around the worst hazard on the diagonal, and a Dijkstra
   shortest path that adds a penalty for hazard cells. Duplicates are removed (at most 5 remain).
3. **Simulation** ([`simulator.py`](src/coa/simulator.py)): each step costs 1 time unit (2 on
   rough terrain). On every hazard cell entered, each surviving unit is lost independently with
   that hazard's `loss_chance`. A run fails if it is too slow or too few units survive. All
   randomness comes from `random.Random(seed)`, and each plan gets a fresh generator, so the
   same seed always gives the same numbers and every plan faces the same sequence of random
   numbers.
4. **Scoring** ([`scorer.py`](src/coa/scorer.py)): success rate, average units lost, average
   time over successful runs, and failures counted by cause. Plans are ranked by success, then
   losses, then time. The explanation is built from those numbers; no LLM is involved.
5. **Sensitivity** ([`sensitivity.py`](src/coa/sensitivity.py)): changes one assumption at a
   time (each hazard's loss chance halved or doubled, the time limit 20% lower or higher),
   re-runs the analysis with the same seed, and reports which change moves the ranking most.
   On the example, the winner never changes; the time limit is the assumption that matters,
   because a tighter limit rules out the slower safe route.
6. **Interfaces**: a CLI ([`__main__.py`](src/coa/__main__.py)), a FastAPI service
   ([`api.py`](src/coa/api.py)) with `GET /health`, `GET /scenarios`, `POST /analyze` and
   `POST /sensitivity`, and
   a one-page React + TypeScript app in [`web/`](web/).

The engine (`models` through `scorer`) never imports the API or the web code, so it can be
tested on its own.

### Scenario format

```yaml
# Coordinates are [x, y]: x is the column, y is the row. North is +y.
name: Example convoy
grid: { width: 10, height: 10 }      # 2 to 50 each way
start: [0, 0]
objective: [9, 9]
units: 3                             # 1 to 100
min_units_to_succeed: 2
time_limit: 26
terrain:
  rough:                             # whole rows or columns; 2 time units per step
    - { row: 9 }
hazards:                             # inclusive boxes; may overlap
  - { name: central ambush zone, x: [3, 6], y: [3, 6], loss_chance: 0.10 }
  - { name: east road patrol, x: [9, 9], y: [3, 6], loss_chance: 0.03 }
seed: 42
runs: 1000                           # 1 to 10,000; units x runs at most 100,000
```

## Testing

`pytest` runs 97 tests: validation rules, grid lookups, that every generated plan is a valid
one-step-at-a-time route, that the simulator is reproducible (same seed, same result; no
hazards, 100% success; impossible time limit, 0% success), a hand-checked scoring example,
the API endpoints, and edge cases such as unavoidable hazards and the largest grid. One test
checks the ranking against probability worked out by hand: the direct route crosses 7 ambush
cells at 10%, so P(success) = 3p²(1−p) + p³ with p = 0.9⁷, about 47%. Another checks that the
example's winner and last place stay the same across five seeds.

CI (GitHub Actions) runs ruff and pytest on Python 3.11 and 3.12, type-checks and builds the
web page, and builds the Docker image.

## What this does not model

- **Real terrain or maps.** The map is a small grid with whole-row or whole-column rough
  terrain and rectangular hazards.
- **Real units or real data.** Units are identical counters. Everything is synthetic.
- **An adversary that reacts.** Hazards are fixed probabilities; nothing adapts to the plan.
- **Anything beyond movement.** No supply, communications, weather, visibility or timing
  between groups. One group follows one route; it cannot split up or change plan mid-route.
- **Uncertainty in the inputs.** Loss chances are taken as exact. The sensitivity check
  changes one assumption at a time, so it does not catch two assumptions being wrong together.

## Next steps

- Step-by-step replay of the best and worst runs.
- Richer rules: diagonal movement, per-cell terrain, hazards that change over time.
- Opponent behaviour that responds to the chosen route.
- Map layers from open GIS data, on synthetic scenarios.
- An optional LLM helper that turns a plain-English description into the YAML, always shown
  to a person to confirm before it runs.

## Project layout

```
src/coa/      engine (models, loader, grid, generator, simulator, scorer), CLI and API
tests/        pytest suite
scenarios/    example scenarios (synthetic)
web/          React + TypeScript page (Vite)
docs/NOTES.md short notes on each build step
```

Built with Python, FastAPI, Pydantic, React and Vite. Everything here is free and open source,
and no API keys are needed.
