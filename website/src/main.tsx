import "@fontsource-variable/overpass";
import "./style.css";
import { StrictMode, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Navigate, NavLink, Route, Routes, useLocation } from "react-router-dom";
import { lateRule, loadSite, type Site } from "./data";
import { CheckFlightPage } from "./pages/CheckFlightPage";
import { TipsPage } from "./pages/TipsPage";

/** Old links to /risk?from=...&to=... keep working on the home page. */
function ToHome() {
  const { search } = useLocation();
  return <Navigate to={{ pathname: "/", search }} replace />;
}

function App() {
  const [site, setSite] = useState<Site>();
  const [failed, setFailed] = useState(false);

  useEffect(() => { loadSite().then(setSite, () => setFailed(true)); }, []);

  return (
    <>
      <header className="top">
        <div className="shell top-inner">
          <span className="brand">Flight Delay Guide</span>
          <nav aria-label="Pages"><NavLink to="/" end>Check a flight</NavLink><NavLink to="/tips">Travel tips</NavLink></nav>
        </div>
      </header>
      <main className="shell">
        {failed && <p className="notice">The flight data couldn’t load. Check your connection and refresh the page.</p>}
        {!site && !failed && <p className="notice">Loading flight data…</p>}
        {site && (
          <Routes>
            <Route path="/" element={<><title>Check a Flight · Flight Delay Guide</title><CheckFlightPage site={site} /></>} />
            <Route path="/tips" element={<><title>Travel Tips · Flight Delay Guide</title><TipsPage site={site} /></>} />
            <Route path="/risk" element={<ToHome />} />
            <Route path="/time" element={<Navigate to="/tips" replace />} />
            <Route path="/reasons" element={<Navigate to="/tips" replace />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        )}
      </main>
      {site && (
        <footer className="shell footer">
          <p>{lateRule(site)}</p>
          <p>Source: U.S. Bureau of Transportation Statistics, On-Time Performance, {site.years[0]}–{site.years.at(-1)}. Weather: <a href="https://open-meteo.com">Open-Meteo</a> historical weather (ERA5), CC BY 4.0. Business Analytics Capstone.</p>
        </footer>
      )}
    </>
  );
}

createRoot(document.getElementById("root")!).render(
  <StrictMode><BrowserRouter><App /></BrowserRouter></StrictMode>,
);
