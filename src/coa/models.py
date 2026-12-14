"""Pydantic models for a scenario.

Coordinates are (x, y): x is the column (0 .. width-1), y is the row (0 .. height-1).
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, model_validator

Cell = tuple[int, int]

# Simulation work grows with units x runs; this cap keeps one analysis to a few seconds.
MAX_UNIT_RUNS = 100_000


class StrictModel(BaseModel):
    """Base model that rejects unknown fields, so a typo in a scenario file is an error."""

    model_config = ConfigDict(extra="forbid")


class Grid(StrictModel):
    width: int = Field(ge=2, le=50)
    height: int = Field(ge=2, le=50)


class RoughBand(StrictModel):
    """A whole row or a whole column of rough terrain."""

    row: int | None = None
    col: int | None = None

    @model_validator(mode="after")
    def one_of_row_or_col(self) -> RoughBand:
        if (self.row is None) == (self.col is None):
            raise ValueError("a rough band needs exactly one of row or col")
        return self


class Terrain(StrictModel):
    rough: list[RoughBand] = []


class Hazard(StrictModel):
    """A rectangle of cells, inclusive on both ends: x=(3, 6) covers columns 3, 4, 5 and 6."""

    name: str
    x: tuple[int, int]
    y: tuple[int, int]
    loss_chance: float = Field(ge=0.0, le=1.0)

    @model_validator(mode="after")
    def ranges_in_order(self) -> Hazard:
        for axis, (low, high) in (("x", self.x), ("y", self.y)):
            if low > high:
                raise ValueError(f"hazard '{self.name}': {axis} range must be low <= high")
        return self


class Scenario(StrictModel):
    name: str
    grid: Grid
    start: Cell
    objective: Cell
    units: int = Field(ge=1, le=100)
    min_units_to_succeed: int = Field(ge=1)
    time_limit: int = Field(gt=0)
    terrain: Terrain = Terrain()
    hazards: list[Hazard] = []
    seed: int = 0
    runs: int = Field(default=1000, ge=1, le=10_000)

    @model_validator(mode="after")
    def check_consistency(self) -> Scenario:
        """Rules that involve more than one field."""
        w, h = self.grid.width, self.grid.height

        def inside(x: int, y: int) -> bool:
            return 0 <= x < w and 0 <= y < h

        for label, (x, y) in (("start", self.start), ("objective", self.objective)):
            if not inside(x, y):
                raise ValueError(f"{label} {[x, y]} is outside the grid ({w} x {h})")
        if self.start == self.objective:
            raise ValueError("start and objective must be different")
        if self.units < self.min_units_to_succeed:
            raise ValueError(
                f"units ({self.units}) must be >= min_units_to_succeed "
                f"({self.min_units_to_succeed})"
            )
        if self.units * self.runs > MAX_UNIT_RUNS:
            raise ValueError(
                f"units x runs is {self.units * self.runs:,}; the limit is {MAX_UNIT_RUNS:,}"
            )
        for hz in self.hazards:
            if not (inside(hz.x[0], hz.y[0]) and inside(hz.x[1], hz.y[1])):
                raise ValueError(f"hazard '{hz.name}' is outside the grid ({w} x {h})")
        for band in self.terrain.rough:
            if band.row is not None and not 0 <= band.row < h:
                raise ValueError(f"rough row {band.row} is outside the grid ({w} x {h})")
            if band.col is not None and not 0 <= band.col < w:
                raise ValueError(f"rough col {band.col} is outside the grid ({w} x {h})")
        return self
