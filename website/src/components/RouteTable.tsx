import { useMemo, useState } from "react";
import { cancelledShare, lateRate, num, pct, points, type Route } from "../data";

type Props = {
  routes: Route[]; average: number; minFlights: number;
  city: (code: string) => string; onPick: (r: Route) => void;
};
type Column = { id: string; label: string; value: (r: Route) => number | string };
const PAGE = 20;

export function RouteTable({ routes, average, minFlights, city, onPick }: Props) {
  const [search, setSearch] = useState("");
  const [sort, setSort] = useState({ id: "flights", down: true });
  const [page, setPage] = useState(0);

  const columns: Column[] = [
    { id: "route", label: "Route", value: (r) => `${r.from}-${r.to}` },
    { id: "flights", label: "Flights", value: (r) => r.scheduled },
    { id: "late", label: "Arrived late", value: lateRate },
    { id: "diff", label: "Vs. average", value: (r) => lateRate(r) - average },
    { id: "cancelled", label: "Cancelled", value: cancelledShare },
  ];

  const found = useMemo(() => {
    const words = search.toLowerCase().split(/[\s\-–,]+/).filter(Boolean);
    const value = columns.find((c) => c.id === sort.id)!.value;
    const matches = routes.filter((r) => {
      const text = `${r.from} ${city(r.from)} ${r.to} ${city(r.to)}`.toLowerCase();
      return words.every((w) => text.includes(w));
    });
    // routes with no arrivals have no rate: always last
    const missing = (x: number | string) => typeof x === "number" && !Number.isFinite(x);
    return matches.sort((a, b) => {
      const [x, y] = [value(a), value(b)];
      if (missing(x) || missing(y)) return Number(missing(x)) - Number(missing(y));
      const order = typeof x === "string" ? x.localeCompare(y as string) : x - (y as number);
      return sort.down ? -order : order;
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [routes, search, sort, average]);

  const pages = Math.max(1, Math.ceil(found.length / PAGE));
  const current = Math.min(page, pages - 1);
  const rows = found.slice(current * PAGE, (current + 1) * PAGE);

  return (
    <section aria-labelledby="all-routes">
      <div className="section-head">
        <h2 id="all-routes">All routes</h2>
        <label className="inline-field">Search
          <input id="route-search" type="search" placeholder="City or airport code" value={search}
            onChange={(e) => { setSearch(e.target.value); setPage(0); }} />
        </label>
      </div>
      <p className="how">How to read it: click a column name to sort, or a route to see its details at the top of the page.</p>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              {columns.map((c) => (
                <th key={c.id} scope="col" aria-sort={sort.id === c.id ? (sort.down ? "descending" : "ascending") : undefined}>
                  <button type="button" onClick={() => {
                    setSort({ id: c.id, down: sort.id === c.id ? !sort.down : c.id !== "route" });
                    setPage(0);
                  }}>{c.label}<span aria-hidden="true">{sort.id === c.id ? (sort.down ? " ↓" : " ↑") : ""}</span></button>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={`${r.from}-${r.to}`}>
                <th scope="row">
                  <button type="button" className="route-link" onClick={() => onPick(r)}>{r.from}–{r.to}</button>
                  <span className="cities">{city(r.from)} to {city(r.to)}</span>
                  {r.completed < minFlights && <span className="few">Few flights, less reliable</span>}
                </th>
                <td>{num(r.scheduled)}</td>
                <td>{pct(lateRate(r))}</td>
                <td>{points(lateRate(r) - average)}</td>
                <td>{pct(cancelledShare(r))}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {rows.length === 0 && <p className="notice">No route matches “{search}”. Try a city name or a 3-letter airport code.</p>}
      </div>
      <div className="pager">
        <span>{num(found.length)} routes, page {current + 1} of {num(pages)}</span>
        <button type="button" disabled={current === 0} onClick={() => setPage(current - 1)}>Previous</button>
        <button type="button" disabled={current >= pages - 1} onClick={() => setPage(current + 1)}>Next</button>
      </div>
    </section>
  );
}
