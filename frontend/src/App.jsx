import { NavLink, Route, Routes } from "react-router-dom";
import BenchmarkPage from "./pages/BenchmarkPage.jsx";
import DashboardPage from "./pages/DashboardPage.jsx";
import EquityDetailPage from "./pages/EquityDetailPage.jsx";

export default function App() {
  return (
    <>
      <nav className="app-nav">
        <span className="brand">EquityLens</span>
        <NavLink to="/" end className={({ isActive }) => (isActive ? "active" : "")}>
          Dashboard
        </NavLink>
        <NavLink to="/benchmark" className={({ isActive }) => (isActive ? "active" : "")}>
          Benchmark
        </NavLink>
      </nav>
      <div className="app-shell">
        <Routes>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/equities/:ticker" element={<EquityDetailPage />} />
          <Route path="/benchmark" element={<BenchmarkPage />} />
        </Routes>
      </div>
    </>
  );
}
