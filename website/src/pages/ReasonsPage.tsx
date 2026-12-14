// Page 4 (approved by Kobi, Dec 14): why flights are late or cancelled.
// Delay causes follow the filters (years, airline, departing airport); cancellation reasons come from
// notebooks/04_delay_causes.ipynb and cover 2023-2024 for all airlines (no filters).

import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { CauseChart } from "../components/CauseChart";
import { StackedBars, type StackedRow } from "../components/StackedBars";
import {
  airportChoice, addUpCauseMinutes, airlineName, CANCEL_REASONS, CAUSES, causeShares, hourName, loadAirports, loadCancellations, loadTime,
  MIN_BAR, MONTHS, num, pct, points, type AirportRow, type Cancellations, type CauseMinutes, type Filters,
  type Site, type TimeData,
} from "../data";

const HOURS = Array.from({ length: 19 }, (_, i) => i + 5);   // 5 am to 11 pm, as on page 3
const OUTSIDE = { short: "Outside the airline", color: "#a5b1bd" };
const total = (parts: Iterable<CauseMinutes>): CauseMinutes => {
  const sum = { flights: 0, minutes: CAUSES.map(() => 0) };
  for (const c of parts) { sum.flights += c.flights; c.minutes.forEach((m, i) => (sum.minutes[i] += m)); }
  return sum;
};

export function ReasonsPage({ site, filters }: { site: Site; filters: Filters }) {
  const [params, setParams] = useSearchParams();
  const [all, setAll] = useState<TimeData>();
  const [airportRows, setAirportRows] = useState<AirportRow[]>();
  const [cancellations, setCancellations] = useState<Cancellations>();
  const [failed, setFailed] = useState(false);
  const [detail, setDetail] = useState<{ code: string; data?: TimeData }>();

  useEffect(() => {
    Promise.all([loadTime(), loadAirports(), loadCancellations()])
      .then(([t, a, c]) => { setAll(t); setAirportRows(a); setCancellations(c); }, () => setFailed(true));
  }, []);
  const asked = params.get("airport")?.toUpperCase() ?? "";
  const code = all?.origins?.includes(asked) ? asked : "";
  useEffect(() => {
    if (!code) return;
    let current = true;
    loadTime(code).then((data) => current && setDetail({ code, data }), () => current && setDetail({ code }));
    return () => { current = false; };
  }, [code]);

  if (failed) return <p className="notice">The delay-reason data couldn’t load. Refresh the page to try again.</p>;
  if (!all || !airportRows || !cancellations) return <p className="notice">Loading delay reasons…</p>;

  const ready = code ? (detail?.code === code ? detail : undefined) : { code, data: all };
  const data = ready?.data;
  const who = filters.airline ? airlineName(filters.airline) : "all airlines";
  // "Delta Air Lines flights leaving ORD", "all flights leaving ORD (all airlines)", "all flights (all airlines)"
  const scope = filters.airline
    ? `${who} flights${code ? ` leaving ${code}` : ""}`
    : `${code ? `flights leaving ${code}` : "all flights"} (all airlines)`;
  const everyone = { years: filters.years, airline: "" };

  // Delay causes for the choice, and for all airports and airlines (the comparison ticks)
  const byHour = addUpCauseMinutes(data?.causes, site, filters);
  const chosen = total(byHour.values());
  const shares = causeShares(chosen);
  const average = causeShares(total(addUpCauseMinutes(all.causes, site, everyone).values()));
  const own = shares[0] + shares[1];

  // Arrivals and cancellations (departing flights) for the choice and for everyone
  const yearSet = new Set(filters.years.map((y) => site.years.indexOf(y)));
  const airportIndex = code ? site.airports.findIndex((a) => a[0] === code) : -1;
  const airlineIndex = filters.airline ? site.airlines.indexOf(filters.airline) : -1;
  const flightsByAirline = new Map<number, { scheduled: number; cancelled: number; completed: number }>();
  const everyoneCounts = { scheduled: 0, cancelled: 0 };
  for (const [i, d, y, a, scheduled, cancelled, completed] of airportRows) {
    if (d !== 0 || !yearSet.has(y)) continue;
    everyoneCounts.scheduled += scheduled; everyoneCounts.cancelled += cancelled;
    if (airportIndex >= 0 && i !== airportIndex) continue;
    const c = flightsByAirline.get(a) ?? { scheduled: 0, cancelled: 0, completed: 0 };
    c.scheduled += scheduled; c.cancelled += cancelled; c.completed += completed;
    flightsByAirline.set(a, c);
  }
  const mine = [...flightsByAirline].filter(([a]) => airlineIndex < 0 || a === airlineIndex).map(([, c]) => c);
  const scheduled = mine.reduce((s, c) => s + c.scheduled, 0);
  const completed = mine.reduce((s, c) => s + c.completed, 0);
  const cancelledShare = scheduled ? mine.reduce((s, c) => s + c.cancelled, 0) / scheduled : NaN;
  const averageCancelled = everyoneCounts.cancelled / everyoneCounts.scheduled;

  // Through the day: each hour's cause mix
  const hourRows: StackedRow[] = HOURS.flatMap((h) => {
    const c = byHour.get(h);
    if (!c || c.flights < MIN_BAR) return [];
    const s = causeShares(c);
    return [{
      key: h, label: hourName(h), values: s, value: pct(s[1], 0),
      detail: `${hourName(h)}: ${CAUSES.map((cause, i) => `${cause.short} ${pct(s[i], 0)}`).join(", ")} (${num(c.flights)} flights 15+ min late)`,
    }];
  });

  // Airlines: delay minutes per arriving flight, split into the airline's own, late aircraft and outside
  const perAirline = addUpCauseMinutes(data?.causes, site, everyone, true);
  const airlineRows: StackedRow[] = [...perAirline].flatMap(([a, c]) => {
    const arrived = flightsByAirline.get(a)?.completed ?? 0;
    if (arrived < site.minFlights) return [];
    const [carrier, late, ...outside] = c.minutes.map((m) => m / arrived);
    const values = [carrier, late, outside.reduce((x, y) => x + y, 0)];
    return [{
      key: site.airlines[a], label: airlineName(site.airlines[a]), values, value: `${carrier.toFixed(1)} min`, marked: a === airlineIndex,
      detail: `${airlineName(site.airlines[a])}: ${values.reduce((x, y) => x + y, 0).toFixed(1)} delay minutes per flight; `
        + `${carrier.toFixed(1)} the airline’s own, ${late.toFixed(1)} late aircraft, ${values[2].toFixed(1)} outside (${num(arrived)} arrivals)`,
    }];
  }).sort((a, b) => a.values[0] - b.values[0]);
  const widest = Math.max(...airlineRows.map((r) => r.values.reduce((x, y) => x + y, 0)));

  // Cancellations (2023-2024, no filters)
  const months = cancellations.months;
  const cancelledAll = months.reduce((s, m) => s + m[2], 0);
  const reasonShares = CANCEL_REASONS.map((_, i) => months.reduce((s, m) => s + m[2] * m[3 + i], 0) / cancelledAll);
  const rate = (m: Cancellations["months"][number]) => m[2] / m[1];
  const topMonths = [...months].sort((a, b) => rate(b) - rate(a)).slice(0, 3).map((m) => MONTHS[m[0] - 1]);
  const monthRows: StackedRow[] = months.map((m) => ({
    key: m[0], label: MONTHS[m[0] - 1], values: m.slice(3).map((s) => s * rate(m)), value: pct(rate(m)),
    marked: topMonths.includes(MONTHS[m[0] - 1]),
    detail: `${MONTHS[m[0] - 1]}: ${pct(rate(m))} cancelled (${num(m[2])} of ${num(m[1])}); `
      + CANCEL_REASONS.map((r, i) => `${r.short} ${pct(m[3 + i], 0)}`).join(", "),
  }));
  const weather = reasonShares[1];

  return (
    <>
      <section className="picker" aria-labelledby="page-title">
        <h1 id="page-title">Why are flights late or cancelled?</h1>
        <div className="picker-row time-row">
          <label className="field">Departing from
            <select value={code} onChange={(e) => setParams(e.target.value ? { airport: e.target.value } : {}, { preventScrollReset: true })}>
              <option value="">All airports</option>
              {(all.origins ?? []).map((c) => <option key={c} value={c}>{airportChoice(site, c)}</option>)}
            </select>
          </label>
        </div>
        <p className="how">Airline and years are set at the top of the page ({who}, {filters.years.join(", ")}).</p>
      </section>

      {!ready ? <p className="notice">Loading {code}…</p>
        : !data ? <p className="notice">This airport’s details couldn’t load. Refresh the page to try again.</p>
          : !chosen.flights ? (
            <p className="notice">No {who} flights 15+ minutes late leaving {code || "any airport"} in {filters.years.join(", ")}. Change the airline or years at the top, or pick another airport.</p>
          ) : (
            <>
              <dl className="cards">
                <div className="main"><dt>Delay minutes on the airline’s side</dt><dd>{pct(own, 0)}</dd></div>
                <div><dt>Outside the airline (air traffic, weather, security)</dt><dd>{pct(1 - own, 0)}</dd></div>
                <div><dt>Flights 15+ minutes late</dt><dd>{num(chosen.flights)}<small className="sub">{pct(chosen.flights / completed)} of {num(completed)} arrivals</small></dd></div>
                <div><dt>Share cancelled (average {pct(averageCancelled)})</dt><dd>{pct(cancelledShare)}<small className="sub">{points(cancelledShare - averageCancelled)} vs. average</small></dd></div>
              </dl>
              <p className="tip">
                <strong>Agent tip</strong>
                {`For ${scope}, ${pct(own, 0)} of delay minutes come from the airline’s side: its own operations and planes arriving late from an earlier flight. `}
                {1 - own >= 0.3
                  ? `Another ${pct(1 - own, 0)} comes from air traffic and weather, which no airline can avoid here, so allow extra connection time. `
                  : "Choosing a reliable airline and an early flight (before delays pass from plane to plane) helps most. "}
                {`Across all airlines (${cancellations.years}), weather causes ${pct(weather, 0)} of cancellations, most in ${topMonths.join(", ")}: in those months, have a backup flight in mind.`}
              </p>

              <div className="charts">
                <figure className="chart">
                  <figcaption><h3>What causes the delay minutes</h3></figcaption>
                  <p className="readout">Share of delay minutes, {num(chosen.flights)} flights 15+ min late{code || filters.airline ? " · gray tick = all airports, all airlines" : ""}</p>
                  <CauseChart causes={CAUSES} shares={shares} average={code || filters.airline ? average : undefined} />
                  <p className="how">How to read it: the two blue causes are on the airline’s side; gray ones are outside its control.</p>
                </figure>
                <figure className="chart">
                  <figcaption><h3>How the causes change through the day</h3></figcaption>
                  <StackedBars rows={hourRows} parts={CAUSES} max={1} idle="Each bar is one departure hour’s delay minutes (100%); number = late aircraft share" />
                  <p className="how">How to read it: late incoming aircraft grow through the day, so evening flights inherit earlier delays.
                    {hourRows.length < HOURS.length && ` Hours with fewer than ${MIN_BAR} late flights are left out.`}</p>
                </figure>
              </div>

              <section className="chart" aria-labelledby="airlines-title">
                <h2 id="airlines-title">Airlines compared: delay minutes per flight</h2>
                <p className="how">
                  {code ? `Flights leaving ${code}` : "All flights"}, {filters.years.join(", ")}; airlines with {num(site.minFlights)}+ arrivals, sorted by
                  the airline’s own minutes (the fairest comparison, since it leaves out weather and air traffic). On-time flights count as 0 minutes.
                  {filters.airline && ` ${airlineName(filters.airline)} is outlined.`}
                </p>
                {airlineRows.length < 2
                  ? <p className="notice">Too few airlines with {num(site.minFlights)}+ arrivals to compare. Choose all airports or more years.</p>
                  : <StackedBars rows={airlineRows} parts={[CAUSES[0], CAUSES[1], OUTSIDE]} max={widest}
                    idle="Number = the airline’s own delay minutes per flight · hover a bar for the full split" />}
              </section>
            </>
          )}

      <section className="chart" aria-labelledby="cancel-title">
        <h2 id="cancel-title">Why flights are cancelled</h2>
        <p className="few-note">
          {cancellations.years}, all airlines and airports: these charts don’t change with the filters above. A cancelled flight
          has one reason (BTS codes A–D) and no “late aircraft” reason.
        </p>
        <div className="charts">
          <figure className="chart">
            <figcaption><h3>Reasons for {num(cancelledAll)} cancellations</h3></figcaption>
            <CauseChart causes={CANCEL_REASONS} shares={reasonShares} />
            <p className="how">How to read it: weather is a small part of delay minutes ({pct(average[3], 0)}) but the main reason flights are cancelled.</p>
          </figure>
          <figure className="chart">
            <figcaption><h3>Share cancelled by month</h3></figcaption>
            <StackedBars rows={monthRows} parts={CANCEL_REASONS} max={Math.max(...monthRows.map((r) => r.values.reduce((a, b) => a + b, 0)))}
              idle={`Outlined: the three worst months (${topMonths.join(", ")})`} />
            <p className="how">How to read it: winter storms and summer thunderstorms cancel the most flights. July 2024 also had a one-off IT outage.</p>
          </figure>
        </div>
      </section>
    </>
  );
}
