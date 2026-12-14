import yaml from "js-yaml";
import { useEffect, useState } from "react";
import { analyze, fetchScenarios, type Analysis, type ExampleScenario } from "./api";
import { GridView, PLAN_COLOURS } from "./GridView";
import { Sensitivity } from "./Sensitivity";

export function App() {
  const [examples, setExamples] = useState<ExampleScenario[]>([]);
  const [text, setText] = useState("");
  const [result, setResult] = useState<Analysis | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [highlighted, setHighlighted] = useState<number | null>(null);

  async function run(source: string) {
    setLoading(true);
    setError(null);
    try {
      // YAML is a superset of JSON, so this accepts either format.
      const scenario = yaml.load(source);
      setResult(await analyze(scenario));
    } catch (e) {
      setResult(null);
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }

  // On first load, fetch the examples and analyse the first one so the page is not empty.
  useEffect(() => {
    fetchScenarios()
      .then((list) => {
        setExamples(list);
        if (list.length > 0) {
          setText(list[0].yaml);
          void run(list[0].yaml);
        }
      })
      .catch((e: Error) => setError(`Could not reach the API: ${e.message}`));
  }, []);

  return (
    <main>
      <header>
        <h1>COA Planner</h1>
        <p>
          Generates candidate routes, simulates each one many times, and ranks them.{" "}
          <strong>Synthetic data only.</strong>
        </p>
      </header>

      <div className="layout">
        <section className="editor">
          <label>
            Example{" "}
            <select
              onChange={(e) => {
                const chosen = examples.find((s) => s.file === e.target.value);
                if (chosen) setText(chosen.yaml);
              }}
            >
              {examples.map((s) => (
                <option key={s.file} value={s.file}>
                  {s.name}
                </option>
              ))}
            </select>
          </label>
          <textarea
            value={text}
            onChange={(e) => setText(e.target.value)}
            spellCheck={false}
            wrap="off"
            aria-label="Scenario (YAML or JSON)"
          />
          <button onClick={() => run(text)} disabled={loading || !text.trim()}>
            {loading ? "Analysing…" : "Analyse"}
          </button>
          {error && (
            <pre className="error" role="alert">
              {error}
            </pre>
          )}
        </section>

        <section className="results">
          {result && (
            <>
              <GridView
                scenario={result.scenario}
                plans={result.plans}
                highlighted={highlighted}
              />
              <p className="legend">
                <span className="swatch hazard" /> hazard (darker = deadlier){" "}
                <span className="swatch rough" /> rough terrain (2 time units per step) · S start
                · O objective
              </p>
              <table>
                <thead>
                  <tr>
                    <th>#</th>
                    <th>Plan</th>
                    <th>Success</th>
                    <th>Units lost</th>
                    <th>Time</th>
                  </tr>
                </thead>
                <tbody>
                  {result.plans.map((p, i) => (
                    <tr
                      key={p.name}
                      onMouseEnter={() => setHighlighted(i)}
                      onMouseLeave={() => setHighlighted(null)}
                    >
                      <td>{i + 1}</td>
                      <td>
                        <span className="swatch" style={{ background: PLAN_COLOURS[i] }} />
                        {p.name}
                      </td>
                      <td>{Math.round(p.success_rate * 100)}%</td>
                      <td>{p.avg_units_lost.toFixed(2)}</td>
                      <td>{p.avg_time === null ? "-" : p.avg_time.toFixed(0)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <pre className="explanation">{result.explanation}</pre>
              <Sensitivity key={JSON.stringify(result.scenario)} scenario={result.scenario} />
            </>
          )}
        </section>
      </div>
    </main>
  );
}
