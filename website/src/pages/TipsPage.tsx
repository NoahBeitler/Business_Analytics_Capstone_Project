// Travel tips: the three patterns that hold on every route, each with one piece of advice.
// Departure hour (from Ron's Time of day page), airlines (late share, all routes) and cancellations by month
// (from Kobi's Delay reasons page; notebooks/04_delay_causes.ipynb, 2023-2024).

import { useEffect, useMemo, useState } from "react";
import { LineChart, type LinePoint } from "../components/LineChart";
import { Ranking, type RankItem } from "../components/Ranking";
import { StackedBars, type StackedRow } from "../components/StackedBars";
import {
  addUpAirlines, addUpDetail, addUpRoutes, airlineName, allFlights, CANCEL_REASONS, hourName, lateColor, lateRate, loadCancellations,
  loadTime, MIN_BAR, MONTHS, num, pct, type Cancellations, type Counts, type Site, type TimeData,
} from "../data";

const HOURS = Array.from({ length: 19 }, (_, i) => i + 5);   // 5 am to 11 pm; earlier hours have very few flights

export function TipsPage({ site }: { site: Site }) {
  const [time, setTime] = useState<TimeData>();
  const [cancellations, setCancellations] = useState<Cancellations>();
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    Promise.all([loadTime(), loadCancellations()]).then(([t, c]) => { setTime(t); setCancellations(c); }, () => setFailed(true));
  }, []);

  const average = useMemo(() => lateRate(addUpRoutes(site, allFlights(site)).total), [site]);
  const airlines = useMemo(() => addUpAirlines(site, allFlights(site)), [site]);

  if (failed) return <p className="notice">The travel tips couldn’t load. Refresh the page to try again.</p>;
  if (!time || !cancellations) return <p className="notice">Loading travel tips…</p>;
  const years = `${site.years[0]}–${site.years.at(-1)}`;

  // 1. Departure hour
  const byHour = new Map<number, Counts>();
  for (const [key, c] of addUpDetail(time.grid, site, allFlights(site))) {
    const h = Math.floor(key / 10);
    const t = byHour.get(h) ?? { scheduled: 0, cancelled: 0, completed: 0, late: 0 };
    t.scheduled += c.scheduled; t.cancelled += c.cancelled; t.completed += c.completed; t.late += c.late;
    byHour.set(h, t);
  }
  const hourPoints: LinePoint[] = HOURS.map((h) => {
    const c = byHour.get(h);
    const rate = c && c.completed >= MIN_BAR ? lateRate(c) : undefined;
    return {
      key: h, label: hourName(h), value: rate, color: rate === undefined ? undefined : lateColor(rate),
      detail: rate === undefined ? `${hourName(h)}: too few flights` : `${hourName(h)}: ${pct(rate)} late of ${num(c!.completed)} arrivals`,
    };
  });
  const shown = hourPoints.filter((p) => p.value !== undefined);
  const earliest = shown[0];
  const worstHour = shown.reduce((w, p) => (p.value! > w.value! ? p : w));

  // 2. Airlines, most reliable first
  const ranked = [...airlines].filter(([, c]) => c.completed >= site.minFlights).sort(([, a], [, b]) => lateRate(a) - lateRate(b));
  const airlineItems: RankItem[] = ranked.map(([code, c]) => ({
    key: code, label: airlineName(code), rate: lateRate(c),
    detail: `${airlineName(code)}: ${pct(lateRate(c))} of ${num(c.completed)} arrivals late`,
  }));
  const most = Math.max(...airlineItems.map((r) => r.rate));

  // 3. Cancellations by month
  const months = cancellations.months;
  const cancelledAll = months.reduce((s, m) => s + m[2], 0);
  const weather = months.reduce((s, m) => s + m[2] * m[3 + 1], 0) / cancelledAll;   // reason 1 = weather (CANCEL_REASONS order)
  const rate = (m: Cancellations["months"][number]) => m[2] / m[1];
  const topMonths = [...months].sort((a, b) => rate(b) - rate(a)).slice(0, 3).map((m) => MONTHS[m[0] - 1]);
  const monthRows: StackedRow[] = months.map((m) => ({
    key: m[0], label: MONTHS[m[0] - 1], values: m.slice(3).map((s) => s * rate(m)), value: pct(rate(m)),
    marked: topMonths.includes(MONTHS[m[0] - 1]),
    detail: `${MONTHS[m[0] - 1]}: ${pct(rate(m))} cancelled (${num(m[2])} of ${num(m[1])}); `
      + CANCEL_REASONS.map((r, i) => `${r.short} ${pct(m[3 + i], 0)}`).join(", "),
  }));

  return (
    <>
      <section aria-labelledby="page-title">
        <h1 id="page-title">Travel tips for every route</h1>
        <p className="lead">Three patterns from {num([...airlines.values()].reduce((s, c) => s + c.completed, 0))} U.S. flights ({years}) that hold whatever the route. To check one flight, use Check a flight.</p>
      </section>

      <section className="tip-section" aria-labelledby="hour-title">
        <h2 id="hour-title">1. Book the earliest flight that works</h2>
        <p className="tip">
          <strong>Tip</strong>
          {earliest.label} departures were late {pct(earliest.value!, 0)} of the time, against {pct(worstHour.value!, 0)} at {worstHour.label}.
          Delays pass from flight to flight during the day, so when it matters (a tight connection, an important meeting), book early.
        </p>
        <LineChart title="Share late by scheduled departure hour" points={hourPoints} labelEnds
          reference={average} referenceLabel={`all flights ${pct(average)}`}
          readout={<>All U.S. flights, {years} · gray line = average</>}
          howToRead="How to read it: each point is one departure hour; lower is better." />
      </section>

      <section className="tip-section" aria-labelledby="airline-title">
        <h2 id="airline-title">2. Some airlines are late far more often</h2>
        <p className="tip">
          <strong>Tip</strong>
          {airlineName(ranked[0][0])} was late {pct(lateRate(ranked[0][1]), 0)} of the time and {airlineName(ranked.at(-1)![0])} {pct(lateRate(ranked.at(-1)![1]), 0)}.
          When two flights suit the customer equally, choose the more reliable airline. Check a flight compares the airlines on each route.
        </p>
        <figure className="chart">
          <Ranking title="Share of flights that arrived late, by operating airline" items={airlineItems} max={most} average={average} />
          <p className="how">
            How to read it: shorter bars are more reliable; the gray tick is the {pct(average)} average. All routes, {years}, airlines
            with {num(site.minFlights)}+ arrivals. Regional airlines (Endeavor, Envoy, PSA, Republic, SkyWest) fly under the big
            airlines’ names, so the ticket may show a different airline.
          </p>
        </figure>
      </section>

      <section className="tip-section" aria-labelledby="cancel-title">
        <h2 id="cancel-title">3. Have a backup plan in {topMonths.join(", ")}</h2>
        <p className="tip">
          <strong>Tip</strong>
          Weather causes {pct(weather, 0)} of cancellations. Winter storms and summer thunderstorms cancel the most flights, so in these
          months suggest an early flight, which leaves time to rebook the same day if it is cancelled.
        </p>
        <figure className="chart">
          <figcaption><h3>Share of flights cancelled, by month and reason</h3></figcaption>
          <StackedBars rows={monthRows} parts={CANCEL_REASONS} max={Math.max(...monthRows.map((r) => r.values.reduce((a, b) => a + b, 0)))}
            idle={`Outlined: the three worst months · hover a bar for the reasons`} />
          <p className="how">How to read it: {num(cancelledAll)} cancellations, {cancellations.years}, all airlines. July 2024 also had a one-off IT outage.</p>
        </figure>
      </section>
    </>
  );
}
