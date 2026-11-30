import "@fontsource-variable/overpass";
import "./style.css";
import { StrictMode, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Navigate, NavLink, Route, Routes } from "react-router-dom";
import { lateRule, loadSite, type Filters, type Site } from "./data";
import { FilterBar } from "./components/FilterBar";
import { AirportsPage } from "./pages/AirportsPage";
import { RoutesPage } from "./pages/RoutesPage";
import { TimePage } from "./pages/TimePage";

function App() {
  const [site, setSite] = useState<Site>();
  const [failed, setFailed] = useState(false);
  const [filters, setFilters] = useState<Filters>({ years: [], airline: "" });   // shared by every page

  useEffect(() => {
    loadSite().then((s) => { setSite(s); setFilters({ years: s.years, airline: "" }); }, () => setFailed(true));
  }, []);

  return (
    <>
      <header className="top">
        <div className="shell top-inner">
          <span className="brand">Flight Delay Guide</span>
          <nav aria-label="Pages"><NavLink to="/routes">Routes</NavLink><NavLink to="/airports">Airports</NavLink><NavLink to="/time">Time of day</NavLink></nav>
        </div>
      </header>
      {site && <FilterBar site={site} filters={filters} onChange={setFilters} />}
      <main className="shell">
        {failed && <p className="notice">The flight data couldn’t load. Check your connection and refresh the page.</p>}
        {!site && !failed && <p className="notice">Loading flight data…</p>}
        {site && (
          <Routes>
            <Route path="/routes" element={<><title>Routes · Flight Delay Guide</title><RoutesPage site={site} filters={filters} /></>} />
            <Route path="/airports" element={<><title>Airports · Flight Delay Guide</title><AirportsPage site={site} filters={filters} /></>} />
            <Route path="/time" element={<><title>Time of Day · Flight Delay Guide</title><TimePage site={site} filters={filters} /></>} />
            <Route path="*"element={<Navigate to="/routes" replace />} />
          </Routes>
        )}
      </main>
      {site && (
        <footer className="shell footer">
          <p>{lateRule(site)}</p>
          <p>Source: U.S. Bureau of Transportation Statistics, On-Time Performance, {site.years[0]}–{site.years.at(-1)}. Business Analytics Capstone.</p>
        </footer>
      )}
    </>
  );
}

createRoot(document.getElementById("root")!).render(
  <StrictMode><BrowserRouter><App /></BrowserRouter></StrictMode>,
);
