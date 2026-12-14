"""HTTP API for the engine.

GET  /health     -> {"status": "ok"}
GET  /scenarios  -> the bundled example scenarios (name, file name and YAML text)
POST /analyze    -> body: a scenario as JSON; returns ranked plans and the explanation
POST /sensitivity -> body: a scenario as JSON; which assumption changes the ranking most

If the built web page exists (COA_WEB_DIR, default web/dist), it is served at "/".
"""

from __future__ import annotations

import os
from dataclasses import asdict
from pathlib import Path
from typing import Annotated, Any

from fastapi import Body, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from coa.loader import ScenarioError, load_scenario, parse_scenario
from coa.models import Scenario
from coa.scorer import analyze
from coa.sensitivity import sensitivity

REPO_ROOT = Path(__file__).resolve().parents[2]
SCENARIO_DIR = Path(os.environ.get("COA_SCENARIO_DIR", REPO_ROOT / "scenarios"))
WEB_DIR = Path(os.environ.get("COA_WEB_DIR", REPO_ROOT / "web" / "dist"))

app = FastAPI(title="COA Planner", version="0.1.0")

# The Vite dev server runs on another port, so the browser needs CORS to call the API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/scenarios")
def list_scenarios() -> list[dict[str, str]]:
    examples = []
    for path in sorted(SCENARIO_DIR.glob("*.yaml")):
        examples.append(
            {
                "file": path.name,
                "name": load_scenario(path).name,
                "yaml": path.read_text(encoding="utf-8"),
            }
        )
    return examples


def parse_or_422(body: dict[str, Any]) -> Scenario:
    try:
        return parse_scenario(body)
    except ScenarioError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/analyze")
def analyze_scenario(body: Annotated[dict[str, Any], Body()]) -> dict[str, Any]:
    scenario = parse_or_422(body)
    result = analyze(scenario)
    return {
        "scenario": scenario.model_dump(mode="json"),
        "plans": [asdict(p) for p in result.plans],
        "explanation": result.explanation,
    }


@app.post("/sensitivity")
def sensitivity_scenario(body: Annotated[dict[str, Any], Body()]) -> list[dict[str, Any]]:
    return [asdict(v) for v in sensitivity(parse_or_422(body))]


# Mounted last so the API routes above take priority over static files.
if WEB_DIR.is_dir():
    app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")
