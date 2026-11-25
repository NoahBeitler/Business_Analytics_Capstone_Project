import { useEffect, useMemo, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { BarChart } from "../components/BarChart";
import { RouteTable } from "../components/RouteTable";
import {
  addUpDetail, addUpRoutes, airlineName, cancelledShare, hourName, lateColor, lateRate, loadOrigin, MIN_BAR, MONTHS, num, pct,
  points, SCALE, type Filters, type OriginData, type Route, type Site,
} from "../data";

const LISTED = 15;

function Ranking({ title, routes, max, city, onPick }: {
  title: string; routes: Route[]; max: number; city: (c: string) => string; onPick: (r: Route) => void;
}) {
  return (
    <div className="ranking">
      <h3>{title}</h3>
      <ol>
        {routes.map((r) => (
          <li key={`${r.from}-${r.to}`}>
            <button type="button" onClick={() => onPick(r)}
              title={`${city(r.from)} to ${city(r.to)}: ${pct(lateRate(r))} of ${num(r.completed)} arrivals late`}>
              <span className="code">{r.from}–{r.to}</span>
              <span className="track"><span className="fill" style={{ width: `${(100 * lateRate(r)) / max}%`, background: lateColor(lateRate(r)) }} /></span>
              <span className="value">{pct(lateRate(r))}</span>
            </button>
          </li>
        ))}
      </ol>
    </div>
  );
}

export function RoutesPage({ site, filters }: { site: Site; filters: Filters }) {
  const [params, setParams] = useSearchParams();
  const top = useRef<HTMLElement>(null);
  const [detail, setDetail] = useState<{ code: string; data?: OriginData }>();

  const places = useMemo(() => new Map(site.airports.map(([code, city, state]) => [code, city ? `${city}, ${state}` : code])), [site]);
  const city = (code: string) => places.get(code) ?? code;

  // every route in the data, whatever the filters, for the pickers
  const network = useMemo(() => {
    const map = new Map<string, Set<string>>();
    for (const [o, d] of site.rows) {
      const from = site.airports[o][0];
      if (!map.has(from)) map.set(from, new Set());
      map.get(from)!.add(site.airports[d][0]);
    }
    return map;
  }, [site]);
  const origins = useMemo(() => [...network.keys()].sort(), [network]);

  const asked = params.get("from")?.toUpperCase() ?? "ATL";
  const from = network.has(asked) ? asked : "ATL";
  const dests = [...network.get(from)!].sort();
  const askedTo = params.get("to")?.toUpperCase() ?? "BOS";
  const to = dests.includes(askedTo) ? askedTo : dests[0];
  const pick = (f: string, t: string) => setParams({ from: f, to: t }, { preventScrollReset: true });
  const pickFromList = (r: Route) => {
    pick(r.from, r.to);
    top.current?.scrollIntoView({ block: "start" });
    top.current?.focus({ preventScroll: true });
  };

  useEffect(() => {
    let current = true;
    loadOrigin(from).then((data) => current && setDetail({ code: from, data }), () => current && setDetail({ code: from }));
    return () => { current = false; };
  }, [from]);

  const { routes, total } = useMemo(() => addUpRoutes(site, filters), [site, filters]);
  const average = lateRate(total);
  const route = routes.find((r) => r.from === from && r.to === to);
  const ranked = useMemo(
    () => routes.filter((r) => r.completed >= site.minFlights).sort((a, b) => lateRate(b) - lateRate(a)), [routes, site]);
  const worst = ranked.slice(0, LISTED);
  const best = ranked.slice(-LISTED).reverse();
  const max = worst.length ? lateRate(worst[0]) : 1;

  const ready = detail?.code === from ? detail : undefined;
  const hours = addUpDetail(ready?.data?.hours[to], site, filters);
  const months = addUpDetail(ready?.data?.months[to], site, filters);
  const flownHours = [...hours.keys()].sort((a, b) => a - b);
  const who = filters.airline ? airlineName(filters.airline) : "all airlines";

  const usable = flownHours.filter((h) => hours.get(h)!.completed >= MIN_BAR);
  const earliest = usable[0];
  const rate = route ? lateRate(route) : NaN;
  const tip = !route || !Number.isFinite(rate) ? undefined
    : rate > average
      ? `This route is late more often than average. Suggest the earliest departure${earliest !== undefined
        ? ` (around ${hourName(earliest)}, ${pct(lateRate(hours.get(earliest)!))} late)` : ""}, or a nonstop instead of a connection.`
      : "This route is late no more often than average. The hour still matters: compare the bars below before booking.";

  return (
    <>
      <section className="picker" ref={top} tabIndex={-1} aria-labelledby="page-title">
        <h1 id="page-title">Is my customer’s route usually on time?</h1>
        <div className="picker-row">
          <label className="field">From
            <select id="from" value={from} onChange={(e) => {
              const next = network.get(e.target.value)!;
              pick(e.target.value, next.has(to) ? to : [...next].sort()[0]);
            }}>
              {origins.map((c) => <option key={c} value={c}>{c} – {city(c)}</option>)}
            </select>
          </label>
          <button type="button" className="swap" aria-label="Swap origin and destination" title="Swap origin and destination"
            disabled={!network.get(to)?.has(from)} onClick={() => pick(to, from)}>⇄</button>
          <label className="field">To
            <select id="to" value={to} onChange={(e) => pick(from, e.target.value)}>
              {dests.map((c) => <option key={c} value={c}>{c} – {city(c)}</option>)}
            </select>
          </label>
        </div>
      </section>

      {!route ? (
        <p className="notice">No {who} flights from {from} to {to} in {filters.years.join(", ")}. Change the airline or years at the top, or pick another route.</p>
      ) : (
        <>
          <dl className="cards">
            <div className="main"><dt>Share of flights that arrived late</dt><dd>{pct(rate)}</dd></div>
            <div><dt>Compared with the {pct(average)} average</dt><dd>{points(rate - average)}</dd></div>
            <div><dt>Flights in the data</dt><dd>{num(route.scheduled)}</dd></div>
            <div><dt>Share cancelled</dt><dd>{pct(cancelledShare(route))}</dd></div>
          </dl>
          {route.completed < site.minFlights && (
            <p className="few-note">Few flights, less reliable: only {num(route.completed)} arrivals match your choices.</p>
          )}
          {tip && <p className="tip"><strong>Agent tip</strong> {tip}</p>}

          {!ready ? <p className="notice">Loading this route…</p>
            : !ready.data ? <p className="notice">This route’s hours and months couldn’t load. Refresh the page to try again.</p> : (
              <>
                <div className="charts">
                  <BarChart title={`${from}–${to} by departure hour`} average={average}
                    howToRead="How to read it: lower bars are better hours to book on this route."
                    bars={flownHours.map((h) => ({ key: h, label: hourName(h), counts: hours.get(h) }))} />
                  <BarChart title={`${from}–${to} by month`} average={average}
                    howToRead="How to read it: taller bars are months to warn the customer about."
                    bars={MONTHS.map((label, i) => ({ key: i + 1, label, counts: months.get(i + 1) }))} />
                </div>
                <div className="scale" aria-label="Color scale: share that arrived late">
                  <span>Share late</span>
                  {SCALE.map((s) => <span key={s.label}><i style={{ background: s.color }} />{s.label}</span>)}
                </div>
              </>
            )}
        </>
      )}

      <section aria-labelledby="rankings">
        <h2 id="rankings">Most and least reliable routes</h2>
        <p className="how">
          How to read it: longer bars mean more flights arrived late; the average is {pct(average)}. Only routes
          with {num(site.minFlights)}+ arrivals are ranked ({num(ranked.length)} routes, {who}).
        </p>
        {ranked.length < 2 * LISTED
          ? <p className="notice">Too few routes have {num(site.minFlights)}+ arrivals for a ranking. Add a year or choose all airlines.</p>
          : (
            <div className="charts">
              <Ranking title={`${LISTED} most often late`} routes={worst} max={max} city={city} onPick={pickFromList} />
              <Ranking title={`${LISTED} least often late`} routes={best} max={max} city={city} onPick={pickFromList} />
            </div>
          )}
      </section>

      <RouteTable routes={routes} average={average} minFlights={site.minFlights} city={city} onPick={pickFromList} />
    </>
  );
}
