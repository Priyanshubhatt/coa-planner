"""Load a scenario from YAML (or an already-parsed dict) and validate it."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError

from coa.models import Scenario


class ScenarioError(ValueError):
    """A scenario could not be read or failed validation. The message lists every problem."""


def parse_scenario(data: Any) -> Scenario:
    """Validate parsed data (e.g. from YAML or a JSON request body) into a Scenario."""
    if not isinstance(data, dict):
        raise ScenarioError("scenario must be a mapping of fields, e.g. 'name: ...'")
    try:
        return Scenario.model_validate(data)
    except ValidationError as exc:
        raise ScenarioError(format_errors(exc)) from exc


def load_scenario(path: str | Path) -> Scenario:
    """Read a YAML file and validate it."""
    text = Path(path).read_text(encoding="utf-8")
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise ScenarioError(f"invalid YAML in {path}: {exc}") from exc
    return parse_scenario(data)


def format_errors(exc: ValidationError) -> str:
    """Turn pydantic's error list into one readable line per problem: 'field.path: message'."""
    lines = []
    for err in exc.errors():
        where = ".".join(str(part) for part in err["loc"])
        message = err["msg"].removeprefix("Value error, ")
        lines.append(f"{where}: {message}" if where else message)
    return "invalid scenario:\n  " + "\n  ".join(lines)
