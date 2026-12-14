"""The map: bounds, terrain cost and hazard lookup for a scenario.

Movement is 4-way (up, down, left, right). The cost of a step depends on the cell you
move into: 2 time units if it is rough, otherwise 1.
"""

from __future__ import annotations

from coa.models import Cell, Hazard, Scenario

NORMAL_COST = 1
ROUGH_COST = 2


class GridMap:
    def __init__(self, scenario: Scenario):
        self.width = scenario.grid.width
        self.height = scenario.grid.height
        self.hazards = scenario.hazards
        self.rough_rows = {b.row for b in scenario.terrain.rough if b.row is not None}
        self.rough_cols = {b.col for b in scenario.terrain.rough if b.col is not None}

    def in_bounds(self, cell: Cell) -> bool:
        x, y = cell
        return 0 <= x < self.width and 0 <= y < self.height

    def is_rough(self, cell: Cell) -> bool:
        x, y = cell
        return y in self.rough_rows or x in self.rough_cols

    def step_cost(self, cell: Cell) -> int:
        """Time to move into this cell."""
        return ROUGH_COST if self.is_rough(cell) else NORMAL_COST

    def path_time(self, path: list[Cell]) -> int:
        """Total time for a path. The start cell is free; every later cell costs its step."""
        return sum(self.step_cost(cell) for cell in path[1:])

    def hazards_at(self, cell: Cell) -> list[Hazard]:
        """Every hazard whose rectangle contains this cell (hazards may overlap)."""
        x, y = cell
        return [h for h in self.hazards if h.x[0] <= x <= h.x[1] and h.y[0] <= y <= h.y[1]]

    def neighbours(self, cell: Cell) -> list[Cell]:
        x, y = cell
        candidates = [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
        return [c for c in candidates if self.in_bounds(c)]
