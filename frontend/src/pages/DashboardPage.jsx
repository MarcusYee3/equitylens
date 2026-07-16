import { useEffect, useState } from "react";
import { listEquities } from "../api/client.js";
import EquityTable from "../components/EquityTable.jsx";

export default function DashboardPage() {
  const [equities, setEquities] = useState([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [count, setCount] = useState(0);

  useEffect(() => {
    setLoading(true);
    const params = search ? { search } : {};
    listEquities(params)
      .then((data) => {
        setEquities(data.results ?? data);
        setCount(data.count ?? (data.results ?? data).length);
      })
      .finally(() => setLoading(false));
  }, [search]);

  return (
    <div>
      <div className="card">
        <h2>Equity Universe</h2>
        <p className="secondary">
          {count} equities tracked · sentiment scored via FinBERT (HuggingFace) on real-time
          news, cached alongside realized volatility from historical price data.
        </p>
        <input
          className="search-input"
          placeholder="Search ticker or company..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        {loading ? <p className="muted">Loading...</p> : <EquityTable equities={equities} />}
      </div>
    </div>
  );
}
