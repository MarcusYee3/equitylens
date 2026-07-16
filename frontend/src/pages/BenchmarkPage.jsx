import { useEffect, useState } from "react";
import { getBenchmarkRun, listBenchmarkRuns, triggerBenchmarkRun } from "../api/client.js";
import BenchmarkLatencyChart from "../components/BenchmarkLatencyChart.jsx";
import StatTile from "../components/StatTile.jsx";

export default function BenchmarkPage() {
  const [runs, setRuns] = useState([]);
  const [detail, setDetail] = useState(null);
  const [loading, setLoading] = useState(true);
  const [triggering, setTriggering] = useState(false);
  const [error, setError] = useState(null);

  const load = () => {
    setLoading(true);
    listBenchmarkRuns()
      .then((data) => {
        const results = data.results ?? data;
        setRuns(results);
        const completed = results.find((r) => r.status === "complete");
        if (completed) {
          return getBenchmarkRun(completed.id).then(setDetail);
        }
        setDetail(null);
      })
      .finally(() => setLoading(false));
  };

  useEffect(load, []);

  const handleTrigger = async () => {
    setTriggering(true);
    setError(null);
    try {
      await triggerBenchmarkRun(20);
      load();
    } catch (e) {
      setError(e.response?.data?.detail || "Benchmark run failed.");
    } finally {
      setTriggering(false);
    }
  };

  const cohereEnabled = runs[0]?.cohere_enabled ?? true;

  if (loading) return <p className="muted">Loading...</p>;

  return (
    <div>
      <div className="card">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
          <div>
            <h2>Cohere vs. FinBERT Benchmark</h2>
            <p className="secondary">
              Compares the original FinBERT (HuggingFace) sentiment pipeline against a scoring
              layer built on Cohere's Embed + Classify endpoints — agreement rate, latency, and
              accuracy against a held-out labeled eval set.
            </p>
          </div>
          <button className="primary" onClick={handleTrigger} disabled={triggering || !cohereEnabled}>
            {triggering ? "Running..." : "Run new benchmark"}
          </button>
        </div>

        {!cohereEnabled && (
          <div className="banner">
            Cohere comparison disabled — set <code>COHERE_API_KEY</code> to enable live
            benchmarking against the FinBERT pipeline.
          </div>
        )}
        {error && <div className="banner">{error}</div>}

        {!detail && cohereEnabled && (
          <p className="muted">No completed benchmark runs yet. Trigger one above.</p>
        )}

        {detail && (
          <>
            <div className="stat-row">
              <StatTile
                label="Agreement rate"
                value={`${(detail.agreement_rate * 100).toFixed(0)}%`}
                sub={`n=${detail.sample_size} articles`}
              />
              <StatTile
                label="FinBERT eval accuracy"
                value={detail.eval_accuracy_finbert !== null ? `${(detail.eval_accuracy_finbert * 100).toFixed(0)}%` : "—"}
                sub="held-out labeled set"
              />
              <StatTile
                label="Cohere eval accuracy"
                value={detail.eval_accuracy_cohere !== null ? `${(detail.eval_accuracy_cohere * 100).toFixed(0)}%` : "—"}
                sub="held-out labeled set"
              />
            </div>

            <div className="panel-title">Average scoring latency</div>
            <BenchmarkLatencyChart
              finbertMs={detail.avg_latency_finbert_ms}
              cohereMs={detail.avg_latency_cohere_ms}
            />

            <h3 style={{ marginTop: 24 }}>Per-article comparison</h3>
            <table>
              <thead>
                <tr>
                  <th>Headline</th>
                  <th>FinBERT</th>
                  <th>Cohere</th>
                  <th>Agree</th>
                </tr>
              </thead>
              <tbody>
                {detail.items.map((item, i) => (
                  <tr key={i}>
                    <td className="secondary" style={{ maxWidth: 360 }}>{item.headline}</td>
                    <td>{item.finbert_label} ({item.finbert_score.toFixed(2)})</td>
                    <td>{item.cohere_label} ({item.cohere_score.toFixed(2)})</td>
                    <td className={item.agree ? "agree-cell" : "disagree-cell"}>
                      {item.agree ? "Agree" : "Disagree"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </>
        )}
      </div>
    </div>
  );
}
