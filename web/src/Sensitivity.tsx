import { useState } from "react";
import { fetchSensitivity, type Scenario, type SensitivityRow } from "./api";

// Re-runs the analysis with one assumption changed at a time and lists what moved.
export function Sensitivity({ scenario }: { scenario: Scenario }) {
  const [rows, setRows] = useState<SensitivityRow[] | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function run() {
    setLoading(true);
    setError(null);
    try {
      setRows(await fetchSensitivity(scenario));
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="sensitivity">
      <h2>Sensitivity</h2>
      <p>Which assumption, if it were wrong, would change the ranking most?</p>
      <button onClick={run} disabled={loading}>
        {loading ? "Checking…" : "Check sensitivity"}
      </button>
      {error && <pre className="error">{error}</pre>}
      {rows && (
        <table>
          <thead>
            <tr>
              <th>Assumption</th>
              <th>Change</th>
              <th>Winner</th>
              <th>Plans moved</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.assumption + r.change} className={r.winner_changed ? "changed" : ""}>
                <td>{r.assumption}</td>
                <td>{r.change}</td>
                <td>{r.winner_changed ? `changes to ${r.new_winner}` : "same"}</td>
                <td>{r.plans_moved}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
