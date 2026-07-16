import { Link } from "react-router-dom";
import SentimentBadge from "./SentimentBadge.jsx";

export default function EquityTable({ equities }) {
  return (
    <table>
      <thead>
        <tr>
          <th>Ticker</th>
          <th>Name</th>
          <th>Sector</th>
          <th>Sentiment</th>
          <th>30d Volatility</th>
        </tr>
      </thead>
      <tbody>
        {equities.map((eq) => (
          <tr key={eq.ticker}>
            <td>
              <Link to={`/equities/${eq.ticker}`}>{eq.ticker}</Link>
            </td>
            <td className="secondary">{eq.name}</td>
            <td className="muted">{eq.sector}</td>
            <td>
              <SentimentBadge score={eq.latest_sentiment?.avg_compound_score ?? null} />
            </td>
            <td className="secondary">
              {eq.latest_volatility
                ? `${(eq.latest_volatility.realized_vol_annualized * 100).toFixed(1)}%`
                : <span className="muted">no data</span>}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
