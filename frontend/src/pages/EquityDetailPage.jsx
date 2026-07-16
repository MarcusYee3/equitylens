import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { getEquity, getEquityNews, triggerScoringJob } from "../api/client.js";
import SentimentBadge from "../components/SentimentBadge.jsx";
import StatTile from "../components/StatTile.jsx";
import TimeSeriesPanel from "../components/TimeSeriesPanel.jsx";

export default function EquityDetailPage() {
  const { ticker } = useParams();
  const [equity, setEquity] = useState(null);
  const [articles, setArticles] = useState([]);
  const [triggering, setTriggering] = useState(false);
  const [loading, setLoading] = useState(true);

  const load = () => {
    setLoading(true);
    Promise.all([getEquity(ticker), getEquityNews(ticker)])
      .then(([eq, news]) => {
        setEquity(eq);
        setArticles(news);
      })
      .finally(() => setLoading(false));
  };

  useEffect(load, [ticker]);

  const handleTrigger = async () => {
    setTriggering(true);
    try {
      await triggerScoringJob(ticker);
      load();
    } finally {
      setTriggering(false);
    }
  };

  if (loading) return <p className="muted">Loading...</p>;
  if (!equity) return <p className="muted">Not found.</p>;

  const series = equity.time_series ?? [];
  const lastVol = [...series].reverse().find((d) => d.volatility !== null);
  const lastSentiment = [...series].reverse().find((d) => d.sentiment_avg !== null);

  return (
    <div>
      <Link to="/" className="muted" style={{ fontSize: 13 }}>
        &larr; back to dashboard
      </Link>
      <div className="card" style={{ marginTop: 12 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
          <div>
            <h2 style={{ marginBottom: 4 }}>
              {equity.ticker} <span className="secondary">— {equity.name}</span>
            </h2>
            <p className="muted" style={{ marginTop: 0 }}>
              {equity.sector} · {equity.industry}
            </p>
          </div>
          <button className="primary" onClick={handleTrigger} disabled={triggering}>
            {triggering ? "Scoring..." : "Score latest news"}
          </button>
        </div>

        <div className="stat-row">
          <StatTile
            label="Latest sentiment (FinBERT)"
            value={<SentimentBadge score={lastSentiment?.sentiment_avg ?? null} />}
          />
          <StatTile
            label="30d realized volatility"
            value={lastVol ? `${(lastVol.volatility * 100).toFixed(1)}%` : "—"}
          />
          <StatTile label="Articles cached" value={articles.length} />
        </div>

        {series.length > 0 ? (
          <>
            <TimeSeriesPanel
              title="Realized volatility (30d, annualized)"
              data={series}
              dataKey="volatility"
              color="var(--series-1)"
              formatValue={(v) => `${(v * 100).toFixed(1)}%`}
              formatAxis={(v) => `${(v * 100).toFixed(0)}%`}
            />
            <div style={{ height: 20 }} />
            <TimeSeriesPanel
              title="Sentiment score (avg compound, FinBERT)"
              data={series}
              dataKey="sentiment_avg"
              color="var(--series-2)"
              formatValue={(v) => v.toFixed(2)}
              formatAxis={(v) => v.toFixed(1)}
            />
          </>
        ) : (
          <p className="muted">No time series data cached yet — trigger scoring or wait for the worker's next pass.</p>
        )}
      </div>

      <div className="card">
        <h3>Recent news</h3>
        {articles.length === 0 && <p className="muted">No articles cached for this ticker.</p>}
        {articles.map((a) => {
          const finbert = a.scores.find((s) => s.model_used === "finbert");
          return (
            <div key={a.id} style={{ padding: "10px 0", borderBottom: "1px solid var(--gridline)" }}>
              <div style={{ display: "flex", justifyContent: "space-between", gap: 12 }}>
                <a href={a.url} target="_blank" rel="noreferrer" style={{ color: "var(--text-primary)", fontWeight: 600, textDecoration: "none" }}>
                  {a.headline}
                </a>
                <SentimentBadge score={finbert?.compound_score ?? null} />
              </div>
              <p className="muted" style={{ fontSize: 13, margin: "4px 0 0" }}>
                {new Date(a.published_at).toLocaleDateString()} · {a.source}
              </p>
            </div>
          );
        })}
      </div>
    </div>
  );
}
