// Types and calls for the COA Planner API (see src/coa/api.py).

export type Cell = [number, number];

export interface Hazard {
  name: string;
  x: [number, number];
  y: [number, number];
  loss_chance: number;
}

export interface Scenario {
  name: string;
  grid: { width: number; height: number };
  start: Cell;
  objective: Cell;
  units: number;
  min_units_to_succeed: number;
  time_limit: number;
  terrain: { rough: { row: number | null; col: number | null }[] };
  hazards: Hazard[];
  seed: number;
  runs: number;
}

export interface PlanResult {
  name: string;
  path: Cell[];
  path_time: number;
  hazards_crossed: string[];
  runs: number;
  success_rate: number;
  avg_units_lost: number;
  avg_time: number | null;
  time_limit_failures: number;
  casualty_failures: number;
}

export interface Analysis {
  scenario: Scenario;
  plans: PlanResult[];
  explanation: string;
}

export interface ExampleScenario {
  file: string;
  name: string;
  yaml: string;
}

// In development the page runs on Vite's port and calls the API on port 8000.
// In Docker the API serves the page itself, so the same origin is used.
const API_BASE = import.meta.env.DEV ? "http://localhost:8000" : "";

async function readError(response: Response): Promise<string> {
  try {
    const body = await response.json();
    return typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
  } catch {
    return `${response.status} ${response.statusText}`;
  }
}

export async function fetchScenarios(): Promise<ExampleScenario[]> {
  const response = await fetch(`${API_BASE}/scenarios`);
  if (!response.ok) throw new Error(await readError(response));
  return response.json();
}

export async function analyze(scenario: unknown): Promise<Analysis> {
  const response = await fetch(`${API_BASE}/analyze`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(scenario),
  });
  if (!response.ok) throw new Error(await readError(response));
  return response.json();
}

export interface SensitivityRow {
  assumption: string;
  change: string;
  new_winner: string;
  winner_changed: boolean;
  plans_moved: number;
}

export async function fetchSensitivity(scenario: Scenario): Promise<SensitivityRow[]> {
  const response = await fetch(`${API_BASE}/sensitivity`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(scenario),
  });
  if (!response.ok) throw new Error(await readError(response));
  return response.json();
}
