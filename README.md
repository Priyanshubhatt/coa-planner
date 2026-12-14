# COA Planner

A small course-of-action planner: describe a grid scenario, and it generates candidate routes,
simulates each one many times, ranks them, and explains why the top plan won.

> **Synthetic data only.** Every map, unit and hazard in this project is made up. It models
> nothing real and is a planning and decision-support demo, not an operational tool.

Work in progress. See [COA_PLAN.md](COA_PLAN.md) for the build plan.

## Development

```bash
python -m venv .venv
.venv/Scripts/activate      # Windows; use `source .venv/bin/activate` on macOS/Linux
pip install -e ".[dev]"
pytest
ruff check .
```
