# Build notes

One short entry per task: what was built and why.

## T1: repo skeleton
Set up a `src/` layout package (`coa`), a `pyproject.toml` with only two runtime dependencies
(pydantic, PyYAML) plus pytest and ruff for development, and a `.gitignore` that keeps `.env`
and the virtual env out of git. The `src/` layout means tests run against the installed package,
not whatever happens to be in the current folder.

## T2: models and loader
`models.py` describes a scenario as Pydantic models. Single-field rules (grid 2 to 50,
probabilities 0 to 1, runs 1 to 10,000) are `Field` limits, and rules that compare fields (start
inside the grid, units >= min_units_to_succeed) sit in one `model_validator`. Unknown keys are
rejected so a typo cannot be silently ignored. `loader.py` reads YAML with `safe_load` (never
runs code from the file) and turns pydantic's errors into one readable line per problem.
Coordinates are `(x, y)`: x is the column, y is the row.

## T3: grid
`GridMap` wraps a scenario and answers the map questions the rest of the engine asks: is a cell
inside the grid, what does it cost to step into it (2 if rough, else 1), which hazards cover it,
and which cells are next to it (4-way movement). Rough rows and columns are stored as sets so
each lookup is constant time. The start cell costs nothing; each cell entered after it costs its
step.

## T4: example scenario
`scenarios/example_convoy.yaml` is the plan's example: a 10 x 10 grid with an ambush zone in the
middle, a light patrol on the east edge, and a rough northern ridge on row 9. One test checks its
values, and a second test loads every file in `scenarios/`, so a broken example can never ship.

## T5: CI
GitHub Actions runs the same three checks I run locally (`ruff check`, `ruff format --check`,
`pytest`) on every push to main and every pull request, against Python 3.11 and 3.12. If a
commit breaks a test or the style rules, the badge goes red before anyone else sees it.

## T6: plan generator
`generator.py` builds five kinds of route and drops duplicates: a staircase diagonal, two
L-shaped edge routes, a wide arc through a corner just outside the worst hazard on the
diagonal, and a Dijkstra search where entering a hazard cell adds `100 x loss_chance` to the
step cost. Each one is a simple, separate idea, so the simulator has real alternatives to
compare. On a tiny or empty map several generators can give the same route, so fewer than
three plans is possible there.

## T7: simulator
`simulate_once` walks a path: on every cell entered, each surviving unit rolls against each
hazard covering that cell. The run then fails on time if the path is too slow, otherwise on
casualties if too few units are left. `simulate_many` gives each plan a fresh
`random.Random(seed)`, so all plans face the same sequence of random numbers (a fairer
comparison), and the same seed always reproduces the same numbers.

## T8: scorer
`score_plan` turns a list of runs into the metrics (success rate, average units lost, average
time over successful runs, and failure counts by cause). `rank` sorts by success, then losses,
then time. `explain` writes the text from those numbers with no LLM: each non-winning plan gets
one sentence naming its main weakness. `analyze` chains generate -> simulate -> score -> rank ->
explain and is the single entry point used by the CLI and the API. While testing, the wide arc
turned out to cross the same patrol cells as an edge route and produce identical numbers, so it
now prefers a corner whose route avoids every hazard.

## T9: CLI
`python -m coa <file>` loads a scenario, runs `analyze`, and prints a ranking table followed by
the explanation. `--seed` overrides the file's seed, which is a quick way to check that the
ranking stays the same across seeds. Bad or missing files print a clear error and exit with
code 1 instead of a traceback.

## T10: API
`api.py` is a thin FastAPI layer over the engine: `/health`, `/scenarios` (the bundled YAML
files) and `/analyze`. The analyze body is taken as a plain dict and passed through
`parse_scenario`, so the API gives the same readable messages as the CLI, as a 422. The engine
does not import the API; the dependency only points one way. CORS allows the Vite dev server,
and in Docker the built web page is served from the same app. `units` is now capped at 100 so
one request cannot tie up the server.

## T11: web page
A single React page (`web/src/App.tsx`) with a scenario picker, a text box, an Analyse button,
loading and error states, a ranking table and the explanation. `GridView.tsx` draws the map as
SVG with north at the top (so y is flipped), hazards shaded by loss chance, rough terrain
hatched, and each route in a colour-blind-safe colour, nudged slightly so routes that share
cells stay visible. Hovering a table row highlights its route. The text box accepts YAML or
JSON because `js-yaml` parses both before the JSON is sent to `/analyze`.

## T12: Docker
A two-stage `Dockerfile`: a Node stage builds the web page, then a slim Python 3.12 image
installs the package and serves both the API and the built page from one uvicorn process, as a
non-root user with a health check. `docker compose up` is the one command to run everything.
`.dockerignore` keeps the virtual env, `node_modules` and git history out of the image.

## T14: edge cases and CI
New tests cover an adjacent objective, harmless and unavoidable hazards, overlapping hazards
(both apply), routes running south-west, the 50 x 50 maximum grid, and a check that the
example's ranking keeps the same winner and loser across five seeds. Timing the largest
allowed input (100 units x 10,000 runs) showed about a minute per request, so scenarios are now
limited to units x runs <= 100,000. CI also type-checks and builds the web page and builds the
Docker image.

## T13: README
The README covers: what the tool is, a screenshot, the one-command Docker run, the non-Docker
steps, sample output, how each module works, the scenario format, how it is tested, an honest
"what this does not model" section, the synthetic-data statement and next steps. The screenshot
was taken with headless Edge from the Docker build, so it shows exactly what `docker compose up`
serves.

## T15: stretch: sensitivity view
`sensitivity.py` asks "which assumption, if it were wrong, would change the ranking most?" It
makes one change at a time (each hazard's loss chance halved or doubled, the time limit 20%
lower or higher), re-runs `analyze` with the same seed, and counts how many plans changed
position and whether the winner changed. It is available as `--sensitivity` on the CLI,
`POST /sensitivity` in the API, and a button on the web page. On the example, the time limit
is the assumption that matters. The other stretch goals (replay, LLM helper) were left out on
purpose.
