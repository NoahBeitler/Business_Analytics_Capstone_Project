// Page 5: a planned flight's chance of arriving late, from the team's final model.
// Same rules as the Streamlit prototype (dashboard/components/risk.py).

import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { HourRiskChart, type HourRisk } from "../components/HourRiskChart";
import {
  WEATHER_BANDS, airlineName, chanceLate, hourName, lateFrom, loadModel, loadOrigin, num, pct, rarelySeen, riskLabel,
  type Flight, type Model, type OriginData, type Site,
} from "../data";

const MIN_HISTORY = 30;       // fewer past flights than this is too few to show a late rate
const MIN_LATEST_YEAR = 20;   // still flown = at least this many flights scheduled in the latest year
const MIN_GAIN = 0.02;        // suggest another hour only if it lowers the chance by 2+ points

const inTwoWeeks = () => {
  const d = new Date();
  d.setDate(d.getDate() + 14);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
};
const pick = <T,>(options: T[], wanted: T | null | undefined, fallback: T) =>
  wanted != null && options.includes(wanted) ? wanted : options.includes(fallback) ? fallback : options[0];

type Past = { flights: number; late: number };
const pastRate = (p?: Past) => (p && p.flights >= MIN_HISTORY ? p.late / p.flights : undefined);

export function RiskPage({ site }: { site: Site }) {
  const [params, setParams] = useSearchParams();
  const [model, setModel] = useState<Model>();
  const [failed, setFailed] = useState(false);
  const [origin, setOrigin] = useState<{ code: string; data?: OriginData }>();
  const [date, setDate] = useState(inTwoWeeks);
  const [time, setTime] = useState("17:30");
  const [typed, setTyped] = useState<{ key: string; value: string }>();
  // Forecast at both airports, tied to the route it was entered for: a new route starts on a fair day (empty = fair day)
  const [forecast, setForecast] = useState<{ route: string; values: Record<string, string> }>({ route: "", values: {} });

  useEffect(() => { loadModel().then(setModel, () => setFailed(true)); }, []);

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

  const city = (c: string) => {
    const a = site.airports.find((x) => x[0] === c);
    return a?.[1] ? `${a[1]}, ${a[2]}` : c;
  };

  if (failed) return <p className="notice">The model couldn’t load. Refresh the page to try again.</p>;
  if (!model) return <p className="notice">Loading the model…</p>;

  if (!from) return <p className="notice">No routes to show. Rebuild the website data (npm run data).</p>;
  const data = origin && origin.code === from ? origin.data : undefined;
  const typical = data?.minutes?.[to]?.[airline];
  const minutesKey = `${from}-${to}-${airline}`;
  const minutesText = typed?.key === minutesKey ? typed.value : String(typical ?? "");
  const minutes = Number(minutesText);
  const minutesOk = Number.isFinite(minutes) && minutes >= 20 && minutes <= 1400;
  const hour = Number(time.split(":")[0]);
  const ready = !!date && /^\d{1,2}:\d{2}$/.test(time) && minutesOk;

  // Past flights on this route by hour: all airlines, and the chosen airline's hours still flown
  const latest = site.years.length - 1;
  const airlineIndex = site.airlines.indexOf(airline);
  const past = new Map<number, Past>();
  const ownLatest = new Map<number, number>();
  for (const [h, y, a, scheduled, , completed, late] of data?.hours[to] ?? []) {
    const p = past.get(h) ?? { flights: 0, late: 0 };
    p.flights += completed; p.late += late;
    past.set(h, p);
    if (a === airlineIndex && y === latest) ownLatest.set(h, (ownLatest.get(h) ?? 0) + scheduled);
  }
  const ownHours = [...ownLatest].filter(([, n]) => n >= MIN_LATEST_YEAR).map(([h]) => h);
  const hours = [...new Set([...ownHours, hour])].sort((a, b) => a - b);

  const flight = (h: number): Flight => ({ airline, origin: from, dest: to, date, hour: h, minutes, weather });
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
  const rare = ready ? rarelySeen(model, flight(hour)) : [];
  const [low, medium] = model.riskLabels.map(([limit]) => limit);
  const years = `${site.years[0]}–${site.years.at(-1)}`;

  return (
    <>
      <section className="picker" aria-labelledby="page-title">
        <h1 id="page-title">How likely is this flight to arrive late?</h1>
        <p className="lead">Choose a planned flight to see its risk and whether another departure hour is safer.</p>
        <div className="risk-form">
          <label className="field">From
            <select value={from} onChange={(e) => set({ from: e.target.value })}>
              {origins.map((c) => <option key={c} value={c}>{c} – {city(c)}</option>)}
            </select>
          </label>
          <label className="field">To
            <select value={to} onChange={(e) => set({ to: e.target.value })}>
              {dests.map((c) => <option key={c} value={c}>{c} – {city(c)}</option>)}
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
          <label className="field">Scheduled flight time (minutes)
            <input type="number" min={20} max={1400} step={5} value={minutesText}
              onChange={(e) => setTyped({ key: minutesKey, value: e.target.value })} />
            <small>{typical ? `Filled in with this airline’s typical time on the route (${typical} min).` : "Gate to gate."}</small>
          </label>
        </div>
        {usesWeather && (
          <fieldset className="risk-form weather-form">
            <legend>Weather forecast for the flight date (leave on the first choice for a fair day)</legend>
            {(["Origin", "Dest"] as const).map((end) => Object.entries(WEATHER_BANDS).map(([kind, band]) => {
              const key = `${end}${kind}`;
              return (
                <label className="field" key={key}>{band.label} at {end === "Origin" ? from : to}
                  <select value={weather[key] ?? band.levels[0]} onChange={(e) => setForecast({ route, values: { ...weather, [key]: e.target.value } })}>
                    {band.levels.map((l) => <option key={l} value={l}>{l}</option>)}
                  </select>
                  <small>{band.note}</small>
                </label>
              );
            }))}
          </fieldset>
        )}
        {switched && (
          <p className="few-note switched">
            {asked.from}–{asked.to ?? "?"}{asked.airline ? ` on ${airlineName(asked.airline)}` : ""} wasn’t flown regularly
            in {site.years.at(-1)} ({MIN_LATEST_YEAR}+ flights in a departure hour), so this shows {from}–{to} on {airlineName(airline)} instead.
          </p>
        )}
      </section>

      {!data ? <p className="notice">{origin?.code === from ? "This airport’s details couldn’t load. Refresh the page to try again." : "Loading the route…"}</p>
        : !ready ? <p className="notice">Fill in the date, departure time and a flight time between 20 and 1,400 minutes to see the estimate.</p>
          : (
            <>
              {model.modelRule && (
                <p className="few-note">
                  The saved model was trained on an earlier definition of late ({model.modelRule}). The past late rates use the
                  current one, so compare them loosely until the model is rerun.
                </p>
              )}
              <dl className="cards">
                <div className="main"><dt>Chance of arriving late</dt><dd>{pct(chance, 0)}</dd></div>
                <div><dt>Compared with the average flight ({pct(model.averageLate, 0)})</dt><dd>{diff >= 0 ? "+" : "−"}{Math.abs(diff)} {Math.abs(diff) === 1 ? "point" : "points"}</dd></div>
                <div><dt>Risk</dt><dd><span className={`risk-badge ${label.toLowerCase()}`}>{label}</span></dd></div>
                <div><dt>Counts as late for this flight</dt><dd>{lateFrom(site, minutes)}+ min</dd></div>
              </dl>
              <p className="risk-sentence">
                <strong>{label} risk:</strong> about {Math.round(100 * chance)} in 100 similar flights arrive late.
                {!ownHours.includes(hour) && ` ${airlineName(airline)} rarely left at ${hourName(hour)} on this route in ${site.years.at(-1)}, so check the departure time.`}
              </p>
              <p className="tip">
                <strong>Safer choice</strong>
                {safer
                  ? <>Leaving around <b>{hourName(safer.hour)}</b> lowers the chance to <b>{pct(safer.chance, 0)}</b> ({Math.round(100 * (chance - safer.chance))} points less).</>
                  : "No other hour this airline flies on this route is clearly safer."}
              </p>

              <div className="risk-layout">
                <section className="chart" aria-labelledby="history-title">
                  <h3 id="history-title">What happened before</h3>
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
                  </dl>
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

              <details className="explain">
                <summary>How to read this</summary>
                <ul>
                  <li><b>Late</b> means arriving {site.lateMinutes}+ minutes late, or {Math.round(100 * site.lateShare)}%+ of the scheduled flight time late, whichever is lower. For this flight, that is {lateFrom(site, minutes)} or more minutes.</li>
                  <li><b>Risk labels:</b> Low is under {pct(low, 0)}, Medium is {pct(low, 0)} to under {pct(medium, 0)}, High is {pct(medium, 0)} and over.</li>
                  <li><b>The estimate</b> comes from a logistic regression on {model.trainYears.join("–")} flights, using airline, airports, month, weekday, departure hour, flight length and the day’s weather at both airports (a fair day unless you choose a forecast above). It is computed in your browser from the model’s published coefficients.</li>
                  <li><b>Limits:</b> it ranks flights by risk and can’t say whether one flight will be late. It uses the weather you enter (a fair day if you leave it), but it doesn’t know air traffic or the incoming plane, and it covers late arrivals only, not cancellations.</li>
                </ul>
              </details>
            </>
          )}
    </>
  );
}
