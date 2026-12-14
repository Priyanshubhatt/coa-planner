"""Candidate plans: a few simple, different ways to get from start to objective.

A plan is a named, ordered list of cells. Every consecutive pair of cells is one step apart.
North is +y (row 9 is the north edge on a 10-row grid), east is +x.
"""

from __future__ import annotations

import heapq
from dataclasses import dataclass

from coa.grid import GridMap
from coa.models import Cell, Hazard, Scenario

MAX_PLANS = 5
# Extra cost the safest-path search adds per step into a hazard, per unit of loss_chance.
# A 0.10 hazard cell then "costs" 1 + 10 = 11, so the search detours unless the detour is long.
HAZARD_PENALTY = 100


@dataclass(frozen=True)
class Plan:
    name: str
    path: list[Cell]


def sign(n: int) -> int:
    return (n > 0) - (n < 0)


def straight(start: Cell, end: Cell) -> list[Cell]:
    """Cells from start to end along one row or column (start and end share x or y)."""
    (x, y), (ex, ey) = start, end
    dx, dy = sign(ex - x), sign(ey - y)
    path = [start]
    while (x, y) != end:
        x, y = x + dx, y + dy
        path.append((x, y))
    return path


def staircase(start: Cell, end: Cell) -> list[Cell]:
    """Step x, then y, then x, ... toward end; once one axis matches, go straight."""
    (x, y), (ex, ey) = start, end
    path = [start]
    move_x = True
    while (x, y) != end:
        if x != ex and (move_x or y == ey):
            x += sign(ex - x)
        else:
            y += sign(ey - y)
        move_x = not move_x
        path.append((x, y))
    return path


def l_route(start: Cell, end: Cell, x_first: bool) -> list[Cell]:
    """All the way along one axis, then all the way along the other."""
    corner = (end[0], start[1]) if x_first else (start[0], end[1])
    return straight(start, corner) + straight(corner, end)[1:]


def via(start: Cell, waypoint: Cell, end: Cell) -> list[Cell]:
    return staircase(start, waypoint) + staircase(waypoint, end)[1:]


def safest_path(grid: GridMap, start: Cell, end: Cell) -> list[Cell]:
    """Dijkstra where each step costs its time plus a penalty for entering hazard cells."""
    best = {start: 0.0}
    came_from: dict[Cell, Cell] = {}
    queue: list[tuple[float, Cell]] = [(0.0, start)]
    while queue:
        cost, cell = heapq.heappop(queue)
        if cell == end:
            break
        if cost > best[cell]:
            continue  # an outdated queue entry; a cheaper route to this cell was found
        for nxt in grid.neighbours(cell):
            risk = sum(h.loss_chance for h in grid.hazards_at(nxt))
            new_cost = cost + grid.step_cost(nxt) + HAZARD_PENALTY * risk
            if new_cost < best.get(nxt, float("inf")):
                best[nxt] = new_cost
                came_from[nxt] = cell
                heapq.heappush(queue, (new_cost, nxt))
    path = [end]
    while path[-1] != start:
        path.append(came_from[path[-1]])
    return path[::-1]


def worst_hazard_on(grid: GridMap, path: list[Cell]) -> Hazard | None:
    """The highest-loss hazard the path enters, or None if it enters none."""
    touched = [h for cell in path[1:] for h in grid.hazards_at(cell)]
    return max(touched, key=lambda h: h.loss_chance, default=None)


def wide_arc(grid: GridMap, start: Cell, end: Cell, hazard: Hazard) -> list[Cell] | None:
    """Go via one corner just outside the hazard's box, so the route never enters it.

    Tries all four outside corners. Among routes that avoid this hazard, it prefers the one
    with the least risk from all other hazards, then the quickest.
    """
    (x0, x1), (y0, y1) = hazard.x, hazard.y
    corners = [(x0 - 1, y0 - 1), (x0 - 1, y1 + 1), (x1 + 1, y0 - 1), (x1 + 1, y1 + 1)]
    options = []
    for corner in corners:
        if not grid.in_bounds(corner):
            continue
        path = via(start, corner, end)
        if not any(hazard in grid.hazards_at(cell) for cell in path):
            options.append(path)
    if not options:
        return None

    def risk(path: list[Cell]) -> float:
        return sum(h.loss_chance for cell in path[1:] for h in grid.hazards_at(cell))

    return min(options, key=lambda p: (risk(p), grid.path_time(p), len(p)))


def compass(start: Cell, end: Cell) -> tuple[str, str]:
    """Words for the horizontal and vertical direction from start to end."""
    horizontal = "east" if end[0] >= start[0] else "west"
    vertical = "north" if end[1] >= start[1] else "south"
    return horizontal, vertical


def generate_plans(scenario: Scenario) -> list[Plan]:
    """Build the candidate plans, drop duplicates, and keep at most MAX_PLANS."""
    grid = GridMap(scenario)
    start, end = scenario.start, scenario.objective
    horizontal, vertical = compass(start, end)

    direct = staircase(start, end)
    candidates = [
        Plan("Hazard-avoiding shortest path", safest_path(grid, start, end)),
        Plan("Direct diagonal", direct),
        Plan(f"Edge route: {vertical} then {horizontal}", l_route(start, end, x_first=False)),
        Plan(f"Edge route: {horizontal} then {vertical}", l_route(start, end, x_first=True)),
    ]
    worst = worst_hazard_on(grid, direct)
    if worst is not None:
        arc = wide_arc(grid, start, end, worst)
        if arc is not None:
            candidates.append(Plan(f"Wide arc around {worst.name}", arc))

    plans, seen = [], set()
    for plan in candidates:
        key = tuple(plan.path)
        if key not in seen:
            seen.add(key)
            plans.append(plan)
    return plans[:MAX_PLANS]
