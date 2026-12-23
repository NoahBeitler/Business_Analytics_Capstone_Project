// Home page: a planned flight's chance of arriving late, from the team's final model, with what an agent needs
// to advise the customer: a safer hour, the other airlines on the route, and the route's bad months, cancellations
// and airports. Same model rules as the Streamlit prototype (archive/streamlit_dashboard/components/risk.py).

import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { HourRiskChart, type HourRisk } from "../components/HourRiskChart";
import {
  addUpAirports, addUpRoutes, airportChoice, allFlights, WEATHER_BANDS, airlineName, cancelledShare, chanceLate, hourName, lateFrom,
  lateRate, loadAirports, loadModel, loadOrigin, MIN_BAR, MONTHS, num, pct, rarelySeen, riskLabel,
  type AirportRow, type Flight, type Model, type OriginData, type Site,
} from "../data";

const MIN_HISTORY = 30;       // fewer past flights than this is too few to show a late rate
const MIN_LATEST_YEAR = 20;   // still flown = at least this many flights scheduled in the latest year
const MIN_GAIN = 0.02;        // suggest another hour only if it lowers the chance by 2+ points
const CLEAR_GAP = 0.02;       // a month or airport is only called out when it is 2+ points worse than average

const inTwoWeeks = () => {
  const d = new Date();
  d.setDate(d.getDate() + 14);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
};
const pick = <T,>(options: T[], wanted: T | null | undefined, fallback: T) =>
  wanted != null && options.includes(wanted) ? wanted : options.includes(fallback) ? fallback : options[0];

type Past = { flights: number; late: number };
const pastRate = (p?: Past) => (p && p.flights >= MIN_HISTORY ? p.late / p.flights : undefined);
const addPast = (map: Map<number, Past>, key: number, flights: number, late: number) => {
  const p = map.get(key) ?? { flights: 0, late: 0 };
  p.flights += flights; p.late += late;
  map.set(key, p);
};
type Alternative = { airline: string; hour: number; chance: number; best: { hour: number; chance: number }; past?: number };

export function CheckFlightPage({ site }: { site: Site }) {
  const [params, setParams] = useSearchParams();
  const [model, setModel] = useState<Model>();
  const [airportRows, setAirportRows] = useState<AirportRow[]>();
  const [failed, setFailed] = useState(false);
  const [origin, setOrigin] = useState<{ code: string; data?: OriginData }>();
  const [date, setDate] = useState(inTwoWeeks);
  const [time, setTime] = useState("17:30");
  const [typed, setTyped] = useState<{ key: string; value: string }>();
  const [moreOpen, setMoreOpen] = useState(false);
  // Forecast at both airports, tied to the route it was entered for: a new route starts with the typical weather for the month (empty = typical)
  const [forecast, setForecast] = useState<{ route: string; values: Record<string, string> }>({ route: "", values: {} });

  useEffect(() => { loadModel().then(setModel, () => setFailed(true)); }, []);
  useEffect(() => { loadAirports().then(setAirportRows, () => setAirportRows([])); }, []);   // only for the airport notes

  // Network averages for the route's context (all years, all airlines)
  const routeTotals = useMemo(() => addUpRoutes(site, allFlights(site)), [site]);
  const airportTotals = useMemo(() => airportRows && [0, 1].map((dir) => addUpAirports(airportRows, site, allFlights(site), dir)),
    [airportRows, site]);

  // Only routes and airlines still flown in the latest year (model.flown, made by scripts/build-data.mjs)
  const flown = model?.flown ?? {};
  const asked = { from: params.get("from")?.toUpperCase(), to: params.get("to")?.toUpperCase(), airline: params.get("airline")?.toUpperCase() };
  const origins = Object.keys(flown).sort();
  const from = pick(origins, asked.from, "ATL");
  const dests = Object.keys(flown[from] ?? {}).sort();
  const to = pick(dests, asked.to, "BOS");
  const airlines = [...(flown[from]?.[to] ?? [])].sort((a, b) => airlineName(a).localeCompare(airlineName(b)));
  const airline = pick(airlines, asked.airline, "DL");
  const route = `${from}-${to}`;
  const weather = forecast.route === route ? forecast.values : {};   // weather entered for other airports is dropped
  const set = (next: { from?: string; to?: string; airline?: string }) =>
    setParams({ from: next.from ?? from, to: next.to ?? to, airline: next.airline ?? airline }, { preventScrollReset: true });
  const switched = (asked.from && asked.from !== from) || (asked.to && asked.to !== to) || (asked.airline && asked.airline !== airline);

  useEffect(() => {
    if (!from) return;
    let current = true;
    loadOrigin(from).then((data) => current && setOrigin({ code: from, data }), () => current && setOrigin({ code: from }));
    return () => { current = false; };
  }, [from]);

  if (failed) return <p className="notice">The model couldn’t load. Refresh the page to try again.</p>;
  if (!model) return <p className="notice">Loading the model…</p>;

  if (!from) return <p className="notice">No routes to show. Rebuild the website data (npm run data).</p>;
  const data = origin && origin.code === from ? origin.data : undefined;
  const typical = data?.minutes?.[to]?.[airline];
  const minutesKey = `${from}-${to}-${airline}`;
  const minutesText = typed?.key === minutesKey ? typed.value : String(typical ?? "");
  const minutes = Number(minutesText);
  const minutesOk = minutesText.trim() !== "" && Number.isFinite(minutes) && minutes >= 20 && minutes <= 1400;
  const hour = Number(time.split(":")[0]);
  const ready = !!date && /^\d{1,2}:\d{2}$/.test(time) && minutesOk;
  const forecastAdded = Object.keys(weather).length > 0;   // any weather chosen; the rest stays typical for the month

  // Past flights on this route: by hour (all airlines), by airline, and each airline's hours still flown
  const latest = site.years.length - 1;
  const past = new Map<number, Past>();
  const pastByAirline = new Map<number, Past>();
  const latestHours = new Map<number, Map<number, number>>();   // airline -> hour -> flights scheduled in the latest year
  for (const [h, y, a, scheduled, , completed, late] of data?.hours[to] ?? []) {
    addPast(past, h, completed, late);
    addPast(pastByAirline, a, completed, late);
    if (y !== latest) continue;
    const hours = latestHours.get(a) ?? new Map<number, number>();
    hours.set(h, (hours.get(h) ?? 0) + scheduled);
    latestHours.set(a, hours);
  }
  const flownHours = (code: string) => [...(latestHours.get(site.airlines.indexOf(code)) ?? [])]
    .filter(([, n]) => n >= MIN_LATEST_YEAR).map(([h]) => h).sort((a, b) => a - b);
  const ownHours = flownHours(airline);
  const hours = [...new Set([...ownHours, hour])].sort((a, b) => a - b);

  const flight = (h: number, code = airline): Flight => ({ airline: code, origin: from, dest: to, date, hour: h, minutes, weather });
  const usesWeather = Object.keys(model.terms).some((name) => /^(Origin|Dest)(Rain|Snow|Gusts)$/.test(name));
  const rows: HourRisk[] = ready ? hours.map((h) => {
    const rate = pastRate(past.get(h));
    return { hour: h, chance: chanceLate(model, flight(h)), past: rate === undefined ? undefined : { rate, flights: past.get(h)!.flights } };
  }) : [];
  const chance = rows.find((r) => r.hour === hour)?.chance ?? NaN;
  const best = rows.reduce<HourRisk | undefined>((b, r) => (!b || r.chance < b.chance ? r : b), undefined);
  const safer = best && chance - best.chance >= MIN_GAIN ? best : undefined;
  const label = ready ? riskLabel(model, chance) : "";
  const diff = Math.round(100 * (chance - model.averageLate));   // points vs. the average training flight
  const routeAll = [...past.values()].reduce((s, p) => ({ flights: s.flights + p.flights, late: s.late + p.late }), { flights: 0, late: 0 });
  const routeRate = pastRate(routeAll);
  const rare = ready ? rarelySeen(model, flight(hour)) : [];
  const [low, medium] = model.riskLabels.map(([limit]) => limit);
  const years = `${site.years[0]}–${site.years.at(-1)}`;

  // Other airlines on the route: each one's departure closest to the customer's, and its safest hour
  const alternatives: Alternative[] = ready ? airlines.map((code) => {
    const own = flownHours(code);
    const options = own.length ? own : [hour];
    const closest = options.reduce((c, h) => (Math.abs(h - hour) < Math.abs(c - hour) ? h : c));
    const byHour = options.map((h) => ({ hour: h, chance: chanceLate(model, flight(h, code)) }));
    const bestHour = byHour.reduce((b, r) => (r.chance < b.chance ? r : b));
    return {
      airline: code, hour: closest, chance: byHour.find((r) => r.hour === closest)!.chance, best: bestHour,
      past: pastRate(pastByAirline.get(site.airlines.indexOf(code))),
    };
  }).sort((a, b) => a.chance - b.chance) : [];
  const yours = alternatives.find((a) => a.airline === airline);
  const better = alternatives[0] && yours && yours.chance - alternatives[0].chance >= MIN_GAIN ? alternatives[0] : undefined;

  // Route context, shown only when it matters
  const flightMonth = Number(date.split("-")[1]);
  const byMonth = new Map<number, Past>();
  for (const [m, , , , , completed, late] of data?.months[to] ?? []) addPast(byMonth, m, completed, late);
  const badMonths = routeRate === undefined ? [] : [...byMonth]
    .filter(([, p]) => p.flights >= MIN_BAR && p.late / p.flights >= routeRate + CLEAR_GAP)
    .sort(([, a], [, b]) => b.late / b.flights - a.late / a.flights).slice(0, 3);
  const routeCounts = routeTotals.routes.find((r) => r.from === from && r.to === to);
  const routeCancelled = routeCounts ? cancelledShare(routeCounts) : NaN;
  const averageCancelled = cancelledShare(routeTotals.total);
  const airportNotes = airportTotals ? ([[from, 0, "leaving"], [to, 1, "arriving at"]] as const).flatMap(([code, dir, verb]) => {
    const { airports, total } = airportTotals[dir];
    const a = airports.find((x) => x.code === code);
    if (!a || a.completed < site.minFlights || lateRate(a) < lateRate(total) + CLEAR_GAP) return [];
    return [`Flights ${verb} ${code} are late clearly more often than average (${pct(lateRate(a), 0)} vs ${pct(lateRate(total), 0)}).`
      + (dir === 1 ? ` If the customer connects at ${code}, book a longer connection.` : " Leave extra time for a connection after this flight.")];
  }) : [];

  return (
    <>
      <section className="picker" aria-labelledby="page-title">
        <h1 id="page-title">How likely is this flight to arrive late?</h1>
        <p className="lead">Enter your customer’s flight to see its risk, a safer departure hour and how other airlines on the route compare.</p>
        <div className="risk-form">
          <label className="field">From
            <select value={from} onChange={(e) => set({ from: e.target.value })}>
              {origins.map((c) => <option key={c} value={c}>{airportChoice(site, c)}</option>)}
            </select>
          </label>
          <label className="field">To
            <select value={to} onChange={(e) => set({ to: e.target.value })}>
              {dests.map((c) => <option key={c} value={c}>{airportChoice(site, c)}</option>)}
            </select>
          </label>
          <label className="field">Operating airline
            <select value={airline} onChange={(e) => set({ airline: e.target.value })}>
              {airlines.map((a) => <option key={a} value={a}>{airlineName(a)}</option>)}
            </select>
            <small>The airline that flies the plane, which can differ from the one on the ticket.</small>
          </label>
          <label className="field">Flight date
            <input type="date" value={date} onChange={(e) => setDate(e.target.value)} />
          </label>
          <label className="field">Scheduled departure (local time)
            <input type="time" value={time} step={900} onChange={(e) => setTime(e.target.value)} />
          </label>
        </div>
        <details className="more-options" open={moreOpen || (!!data && !minutesOk)} onToggle={(e) => setMoreOpen(e.currentTarget.open)}>
          <summary>
            More options <span className="summary-note">
              flight time {minutesOk ? `${minutes} min` : "missing"} · {forecastAdded ? "weather forecast added" : "typical weather for the month"}
            </span>
          </summary>
          <div className="risk-form">
            <label className="field">Scheduled flight time (minutes)
              <input type="number" min={20} max={1400} step={5} value={minutesText}
                onChange={(e) => setTyped({ key: minutesKey, value: e.target.value })} />
              <small>{typical ? `Filled in with this airline’s typical time on the route (${typical} min).` : "Gate to gate."}</small>
            </label>
          </div>
          {usesWeather && (
            <fieldset className="risk-form weather-form">
              <legend>Weather forecast for the flight date (optional). Left on “typical”, the chance uses the usual weather at both airports in that month.</legend>
              {(["Origin", "Dest"] as const).map((end) => Object.entries(WEATHER_BANDS).map(([kind, band]) => {
                const key = `${end}${kind}`;
                return (
                  <label className="field" key={key}>{band.label} at {end === "Origin" ? from : to}
                    <select value={weather[key] ?? ""} onChange={(e) => {
                      const values = { ...weather };
                      if (e.target.value) values[key] = e.target.value; else delete values[key];
                      setForecast({ route, values });
                    }}>
                      <option value="">typical for the month</option>
                      {band.levels.map((l) => <option key={l} value={l}>{l}</option>)}
                    </select>
                    <small>{band.note}</small>
                  </label>
                );
              }))}
            </fieldset>
          )}
        </details>
        {switched && (
          <p className="few-note switched">
            {asked.from}–{asked.to ?? "?"}{asked.airline ? ` on ${airlineName(asked.airline)}` : ""} wasn’t flown regularly
            in {site.years.at(-1)} ({MIN_LATEST_YEAR}+ flights in a departure hour), so this shows {from}–{to} on {airlineName(airline)} instead.
          </p>
        )}
      </section>

      {!data ? <p className="notice">{origin?.code === from ? "This airport’s details couldn’t load. Refresh the page to try again." : "Loading the route…"}</p>
        : !ready ? <p className="notice">Fill in the date, departure time and a flight time between 20 and 1,400 minutes (under More options) to see the estimate.</p>
          : (
            <>
              {model.modelRule && (
                <p className="few-note">
                  The saved model was trained on an earlier definition of late ({model.modelRule}). The past late rates use the
                  current one, so compare them loosely until the model is rerun.
                </p>
              )}
              <dl className="cards three-up">
                <div className="main"><dt>Chance of arriving late</dt><dd>{pct(chance, 0)}</dd></div>
                <div><dt>Risk</dt><dd><span className={`risk-badge ${label.toLowerCase()}`}>{label}</span></dd></div>
                <div><dt>Compared with the average flight ({pct(model.averageLate, 0)})</dt><dd>{diff >= 0 ? "+" : "−"}{Math.abs(diff)} {Math.abs(diff) === 1 ? "point" : "points"}</dd></div>
              </dl>
              <p className="risk-sentence">
                <strong>{label} risk:</strong> about {Math.round(100 * chance)} in 100 similar flights arrive late.
                {!ownHours.includes(hour) && ` ${airlineName(airline)} rarely left at ${hourName(hour)} on this route in ${site.years.at(-1)}, so check the departure time.`}
              </p>
              <div className="tip">
                <strong>What to suggest</strong>
                <ul className="suggestions">
                  <li>
                    {safer
                      ? <>Leaving around <b>{hourName(safer.hour)}</b> lowers the chance to <b>{pct(safer.chance, 0)}</b> ({Math.round(100 * (chance - safer.chance))} points less).</>
                      : <>No other hour {airlineName(airline)} flies on this route is clearly safer.</>}
                  </li>
                  {better && (
                    <li>
                      <b>{airlineName(better.airline)}</b> at {hourName(better.hour)} has a <b>{pct(better.chance, 0)}</b> chance
                      ({Math.round(100 * (chance - better.chance))} points less than {airlineName(airline)}).
                    </li>
                  )}
                  {badMonths.some(([m]) => m === flightMonth) && (
                    <li>{MONTHS[flightMonth - 1]} is one of this route’s worst months, so have a backup flight in mind.</li>
                  )}
                </ul>
              </div>

              <div className="risk-layout">
                <section className="chart" aria-labelledby="history-title">
                  <h3 id="history-title">This route</h3>
                  <p className="how">{years}, all airlines</p>
                  <dl className="history">
                    {[["any hour", routeAll], [`${hourName(hour)} departures`, past.get(hour)]].map(([when, p]) => {
                      const counts = p as Past | undefined;
                      const rate = pastRate(counts);
                      return (
                        <div key={when as string}>
                          <dt>{from}–{to}, {when as string}</dt>
                          <dd>{rate === undefined ? `too few flights (${num(counts?.flights ?? 0)})` : <><b>{pct(rate, 0)}</b> late of {num(counts!.flights)} flights</>}</dd>
                        </div>
                      );
                    })}
                    {badMonths.length > 0 && (
                      <div>
                        <dt>Months late most often</dt>
                        <dd>{badMonths.map(([m, p]) => `${MONTHS[m - 1]} (${pct(p.late / p.flights, 0)})`).join(", ")}</dd>
                      </div>
                    )}
                    {Number.isFinite(routeCancelled) && (
                      <div>
                        <dt>Flights cancelled</dt>
                        <dd><b>{pct(routeCancelled)}</b> (average {pct(averageCancelled)})</dd>
                      </div>
                    )}
                  </dl>
                  {airportNotes.map((note) => <p key={note} className="few-note airport-note">{note}</p>)}
                  {rare.length > 0 && (
                    <p className="how">{rare.join(", ")} had little training data, so the estimate leans on the other details.</p>
                  )}
                </section>

                <section className="chart" aria-labelledby="hours-title">
                  <h3 id="hours-title">Risk by departure hour</h3>
                  <p className="how">Hours {airlineName(airline)} flies {from}–{to}, same date and flight time.</p>
                  <HourRiskChart rows={rows} chosen={hour} />
                  <details className="as-table">
                    <summary>Show as a table</summary>
                    <div className="table-wrap">
                      <table>
                        <thead><tr><th>Departure hour</th><th>Risk</th><th>Model estimate</th><th>Past late rate</th><th>Past flights</th></tr></thead>
                        <tbody>
                          {rows.map((r) => (
                            <tr key={r.hour}>
                              <th>{hourName(r.hour)}{r.hour === hour && " (yours)"}</th>
                              <td>{riskLabel(model, r.chance)}</td>
                              <td>{pct(r.chance, 0)}</td>
                              <td>{r.past ? pct(r.past.rate, 0) : "–"}</td>
                              <td>{past.get(r.hour) ? num(past.get(r.hour)!.flights) : "–"}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </details>
                </section>
              </div>

              <section aria-labelledby="airlines-title">
                <h2 id="airlines-title">Other airlines on this route</h2>
                {alternatives.length < 2 ? (
                  <p className="how">Only {airlineName(airline)} flies {from}–{to} regularly, so there is no other airline to compare.</p>
                ) : (
                  <>
                    <p className="how">
                      Same date{forecastAdded ? ", weather" : ""} and flight time. Each airline at its departure closest to {hourName(hour)}, safest first.
                      Choose an airline to check its flight.
                    </p>
                    <div className="table-wrap">
                      <table className="airlines-table">
                        <thead>
                          <tr><th>Airline</th><th>Closest departure</th><th>Chance late</th><th>Risk</th><th>Its safest hour</th><th>Past late rate</th></tr>
                        </thead>
                        <tbody>
                          {alternatives.map((a) => (
                            <tr key={a.airline} className={a.airline === airline ? "chosen-row" : undefined}>
                              <th>
                                {a.airline === airline
                                  ? <><b>{airlineName(a.airline)}</b> (chosen)</>
                                  : <button type="button" className="route-link" onClick={() => set({ airline: a.airline })}>{airlineName(a.airline)}</button>}
                              </th>
                              <td>{hourName(a.hour)}</td>
                              <td>{pct(a.chance, 0)}</td>
                              <td><span className={`risk-badge small ${riskLabel(model, a.chance).toLowerCase()}`}>{riskLabel(model, a.chance)}</span></td>
                              <td>{a.best.hour === a.hour ? "same" : `${hourName(a.best.hour)} (${pct(a.best.chance, 0)})`}</td>
                              <td>{a.past === undefined ? "–" : pct(a.past, 0)}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </>
                )}
              </section>

              <details className="explain">
                <summary>How to read this</summary>
                <ul>
                  <li><b>Late</b> means arriving {site.lateMinutes}+ minutes late, or {Math.round(100 * site.lateShare)}%+ of the scheduled flight time late, whichever is lower. For this flight, that is {lateFrom(site, minutes)} or more minutes.</li>
                  <li><b>Risk labels:</b> Low is under {pct(low, 0)}, Medium is {pct(low, 0)} to under {pct(medium, 0)}, High is {pct(medium, 0)} and over.</li>
                  <li><b>The estimate</b> comes from a logistic regression on {model.trainYears.join("–")} flights, using airline, airports, month, weekday, departure hour, flight length and the day’s weather at both airports. With no forecast under More options, it uses the typical weather: the chance is averaged over every past day of that month at both airports ({model.weather?.start.slice(0, 4)}–{site.years.at(-1)}, Open-Meteo). It is computed in your browser from the model’s published coefficients.</li>
                  <li><b>This route</b> shows what happened on {from}–{to} in {years}. Months and airports are only called out when they are clearly ({Math.round(100 * CLEAR_GAP)}+ points) worse than average.</li>
                  <li><b>Limits:</b> it ranks flights by risk and can’t say whether one flight will be late. It doesn’t know air traffic or the incoming plane, and it covers late arrivals only, not cancellations.</li>
                </ul>
              </details>
            </>
          )}
    </>
  );
}
