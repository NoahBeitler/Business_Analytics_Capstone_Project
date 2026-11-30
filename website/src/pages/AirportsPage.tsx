import { useEffect, useMemo, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { BarChart } from "../components/BarChart";
import { Ranking, type RankItem } from "../components/Ranking";
import { UsMap, type MapPoint } from "../components/UsMap";
import {
  addUpAirports, addUpCauses, addUpDetail, airlineName, CAUSES, cancelledShare, hourName, lateRate, loadAirport, loadAirports,
  MONTHS, num, pct, points, SCALE, type Airport, type AirportData, type AirportRow, type Filters, type Site,
} from "../data";

const LISTED = 20;
const DIRECTIONS = [
  { id: "dep", label: "Departing from", verb: "leaving", hour: "scheduled departure hour" },
  { id: "arr", label: "Arriving at", verb: "arriving at", hour: "scheduled arrival hour" },
];

function CauseChart({ shares, flights }: { shares: number[]; flights: number }) {
  if (!flights) return <p className="notice">No flights 15+ minutes late to explain.</p>;
  const order = CAUSES.map((c, i) => ({ ...c, share: shares[i] })).sort((a, b) => b.share - a.share);
  const max = Math.max(...order.map((c) => c.share));
  return (
    <ol className="causes">
      {order.map((c) => (
        <li key={c.name}>
          <span className="cause-name">{c.name}<small>{c.controllable ? "Airline’s side" : "Outside the airline"}</small></span>
          <span className="track"><span className={c.controllable ? "fill own" : "fill outside"} style={{ width: `${(100 * c.share) / max}%` }} /></span>
          <span className="value">{pct(c.share, 0)}</span>
        </li>
      ))}
    </ol>
  );
}

export function AirportsPage({ site, filters }: { site: Site; filters: Filters }) {
  const [params, setParams] = useSearchParams();
  const top = useRef<HTMLElement>(null);
  const [rows, setRows] = useState<AirportRow[]>();
  const [failed, setFailed] = useState(false);
  const [detail, setDetail] = useState<{ code: string; data?: AirportData }>();

  const dir = params.get("dir") === "arr" ? 1 : 0;
  const direction = DIRECTIONS[dir];
  const byCode = useMemo(() => new Map(site.airports.map((a, i) => [a[0], i])), [site]);
  const asked = params.get("airport")?.toUpperCase() ?? "ATL";
  const code = byCode.has(asked) ? asked : "ATL";
  const place = (c: string) => {
    const a = site.airports[byCode.get(c)!];
    return a[1] ? `${a[1]}, ${a[2]}` : c;
  };
  const fullName = (c: string) => site.airports[byCode.get(c)!][3] || place(c);
  const set = (next: { airport?: string; dir?: number }) => setParams(
    { airport: next.airport ?? code, dir: DIRECTIONS[next.dir ?? dir].id }, { preventScrollReset: true });
  const pickFromList = (c: string) => {
    set({ airport: c });
    top.current?.scrollIntoView({ block: "start" });
    top.current?.focus({ preventScroll: true });
  };

  useEffect(() => { loadAirports().then(setRows, () => setFailed(true)); }, []);
  useEffect(() => {
    let current = true;
    loadAirport(code).then((data) => current && setDetail({ code, data }), () => current && setDetail({ code }));
    return () => { current = false; };
  }, [code]);

  const summary = useMemo(() => rows && addUpAirports(rows, site, filters, dir), [rows, site, filters, dir]);
  if (failed) return <p className="notice">The airport data couldn’t load. Refresh the page to try again.</p>;
  if (!summary) return <p className="notice">Loading airports…</p>;

  const { airports, total } = summary;
  const average = lateRate(total);
  const airport = airports.find((a) => a.code === code);
  const ranked = airports.filter((a) => a.completed >= site.minFlights).sort((a, b) => lateRate(b) - lateRate(a));
  const worst = ranked.slice(0, LISTED);
  const best = ranked.slice(-LISTED).reverse();
  const max = worst.length ? lateRate(worst[0]) : 1;
  const who = filters.airline ? airlineName(filters.airline) : "all airlines";
  const rankItems = (list: Airport[]): RankItem[] => list.map((a) => ({
    key: a.code, label: a.code, rate: lateRate(a),
    detail: `${fullName(a.code)}: ${pct(lateRate(a))} of ${num(a.completed)} arrivals late`,
  }));
  const mapPoints: MapPoint[] = airports.flatMap((a) => {
    const [, , , , latitude, longitude] = site.airports[a.index];
    return latitude === null || longitude === null || !a.completed ? [] : [{
      code: a.code, label: `${a.code} · ${fullName(a.code)}`, latitude, longitude,
      flights: a.scheduled, rate: lateRate(a), few: a.completed < site.minFlights,
    }];
  });

  const ready = detail?.code === code ? detail : undefined;
  const hours = addUpDetail(ready?.data?.hours[dir], site, filters);
  const months = addUpDetail(ready?.data?.months[dir], site, filters);
  const causes = addUpCauses(ready?.data?.causes[dir], site, filters);
  const outside = CAUSES.reduce((sum, c, i) => sum + (c.controllable ? 0 : causes.shares[i] || 0), 0);
  const rate = airport ? lateRate(airport) : NaN;
  const options = [...airports].sort((a, b) => a.code.localeCompare(b.code));

  return (
    <>
      <section className="picker" ref={top} tabIndex={-1} aria-labelledby="page-title">
        <h1 id="page-title">Which airports are most likely to make my customer late?</h1>
        <div className="picker-row airport-row">
          <div className="segmented" role="group" aria-label="Direction">
            {DIRECTIONS.map((d, i) => (
              <button key={d.id} type="button" aria-pressed={dir === i} onClick={() => set({ dir: i })}>{d.label}</button>
            ))}
          </div>
          <label className="field">Airport
            <select id="airport" value={code} onChange={(e) => set({ airport: e.target.value })}>
              {!airport && <option value={code}>{code} – {place(code)}</option>}
              {options.map((a) => <option key={a.code} value={a.code}>{a.code} – {place(a.code)}</option>)}
            </select>
          </label>
        </div>
      </section>

      {!airport ? (
        <p className="notice">No {who} flights {direction.verb} {code} in {filters.years.join(", ")}. Change the airline or years at the top, or pick another airport.</p>
      ) : (
        <>
          <dl className="cards">
            <div className="main"><dt>{direction.label} {code}: share that arrived late</dt><dd>{pct(rate)}</dd></div>
            <div><dt>Compared with the {pct(average)} average</dt><dd>{points(rate - average)}</dd></div>
            <div><dt>Flights in the data</dt><dd>{num(airport.scheduled)}</dd></div>
            <div><dt>Share cancelled</dt><dd>{pct(cancelledShare(airport))}</dd></div>
          </dl>
          <p className="airport-name">{fullName(code)} · {place(code)}</p>
          {airport.completed < site.minFlights && (
            <p className="few-note">Few flights, less reliable: only {num(airport.completed)} arrivals match your choices.</p>
          )}
          <p className="tip">
            <strong>Agent tip</strong>
            {rate > average
              ? `${code} is late more often than average. For connections through it, book a longer connection time, or connect through a more reliable airport.`
              : `${code} is late no more often than average, so it is a reasonable airport for connections.`}
            {outside >= 0.3 && ` About ${pct(outside, 0)} of its delay minutes come from weather and air traffic, which no airline can avoid there.`}
          </p>

          {!ready ? <p className="notice">Loading this airport…</p>
            : !ready.data ? <p className="notice">This airport’s details couldn’t load. Refresh the page to try again.</p> : (
              <div className="charts three">
                <BarChart title={`By ${direction.hour}`} average={average}
                  howToRead="How to read it: lower bars are better hours."
                  bars={[...hours.keys()].sort((a, b) => a - b).map((h) => ({ key: h, label: hourName(h), counts: hours.get(h) }))} />
                <BarChart title="By month" average={average}
                  howToRead="How to read it: taller bars are months to warn the customer about."
                  bars={MONTHS.map((label, i) => ({ key: i + 1, label, counts: months.get(i + 1) }))} />
                <figure className="chart">
                  <figcaption><h3>Why flights were delayed</h3></figcaption>
                  <p className="readout">Share of delay minutes, {num(causes.flights)} flights 15+ min late</p>
                  <CauseChart shares={causes.shares} flights={causes.flights} />
                  <p className="how">
                    How to read it: weather and air traffic depend on the airport, not the airline. BTS records causes only
                    for flights 15+ minutes late, so this chart uses that rule instead of ours.
                  </p>
                </figure>
              </div>
            )}
        </>
      )}

      <section aria-labelledby="map-title">
        <h2 id="map-title">Airports {direction.verb === "leaving" ? "by departing flights" : "by arriving flights"}</h2>
        <UsMap points={mapPoints} selected={code} minFlights={site.minFlights} onPick={pickFromList} />
        <div className="scale" aria-label="Color scale: share that arrived late">
          <span>Share late</span>
          {SCALE.map((s) => <span key={s.label}><i style={{ background: s.color }} />{s.label}</span>)}
        </div>
      </section>

      <section aria-labelledby="rankings">
        <h2 id="rankings">Most and least reliable airports</h2>
        <p className="how">
          How to read it: longer bars mean more flights arrived late; the gray tick is the {pct(average)} average.
          Only airports with {num(site.minFlights)}+ arrivals are ranked ({num(ranked.length)} airports, {who}).
        </p>
        {ranked.length < 2 * LISTED
          ? <p className="notice">Too few airports have {num(site.minFlights)}+ arrivals for a ranking. Add a year or choose all airlines.</p>
          : (
            <div className="charts">
              <Ranking title={`${LISTED} most often late`} items={rankItems(worst)} max={max} average={average} onPick={pickFromList} />
              <Ranking title={`${LISTED} least often late`} items={rankItems(best)} max={max} average={average} onPick={pickFromList} />
            </div>
          )}
      </section>
    </>
  );
}
