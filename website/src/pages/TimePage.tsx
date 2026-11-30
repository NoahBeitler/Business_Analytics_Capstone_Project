import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Heatmap } from "../components/Heatmap";
import { LineChart, type LinePoint } from "../components/LineChart";
import {
  addUpDetail, addUpLateAircraft, airlineName, hourName, lateColor, lateRate, loadTime, MIN_BAR, num, pct, SCALE,
  type Counts, type Filters, type Site, type TimeData,
} from "../data";

const HOURS = Array.from({ length: 19 }, (_, i) => i + 5);   // 5 am to 11 pm; earlier hours have very few flights
const add = (a: Counts, b: Counts) => {
  a.scheduled += b.scheduled; a.cancelled += b.cancelled; a.completed += b.completed; a.late += b.late;
};
const empty = (): Counts => ({ scheduled: 0, cancelled: 0, completed: 0, late: 0 });

export function TimePage({ site, filters }: { site: Site; filters: Filters }) {
  const [params, setParams] = useSearchParams();
  const [all, setAll] = useState<TimeData>();
  const [failed, setFailed] = useState(false);
  const [detail, setDetail] = useState<{ code: string; data?: TimeData }>();

  const byCode = useMemo(() => new Map(site.airports.map((a, i) => [a[0], i])), [site]);
  const asked = params.get("airport")?.toUpperCase() ?? "";
  const code = all?.origins?.includes(asked) ? asked : "";
  const place = (c: string) => {
    const a = site.airports[byCode.get(c) ?? -1];
    return a?.[1] ? `${a[1]}, ${a[2]}` : c;
  };

  useEffect(() => { loadTime().then(setAll, () => setFailed(true)); }, []);
  useEffect(() => {
    if (!code) return;
    let current = true;
    loadTime(code).then((data) => current && setDetail({ code, data }), () => current && setDetail({ code }));
    return () => { current = false; };
  }, [code]);

  const average = useMemo(() => {
    if (!all) return NaN;
    const total = empty();
    for (const c of addUpDetail(all.grid, site, filters).values()) add(total, c);
    return lateRate(total);
  }, [all, site, filters]);

  if (failed) return <p className="notice">The time-of-day data couldn’t load. Refresh the page to try again.</p>;
  if (!all) return <p className="notice">Loading times of day…</p>;

  const ready = code ? (detail?.code === code ? detail : undefined) : { code, data: all };
  const data = ready?.data;
  const cells = addUpDetail(data?.grid, site, filters);
  const byHour = new Map<number, Counts>();
  for (const [key, c] of cells) {
    const h = Math.floor(key / 10);
    if (!byHour.has(h)) byHour.set(h, empty());
    add(byHour.get(h)!, c);
  }
  const total = empty();
  for (const c of byHour.values()) add(total, c);
  const outside = empty();   // midnight to 4:59 am
  for (const [h, c] of byHour) if (!HOURS.includes(h)) add(outside, c);
  const causes = addUpLateAircraft(data?.causes, site, filters);
  const causeTotal = [...causes.values()].reduce((s, c) => ({ minutes: s.minutes + c.minutes, lateAircraft: s.lateAircraft + c.lateAircraft }),
    { minutes: 0, lateAircraft: 0 });
  const lateAircraftShare = causeTotal.minutes ? causeTotal.lateAircraft / causeTotal.minutes : NaN;

  const who = filters.airline ? airlineName(filters.airline) : "all airlines";
  const scope = code ? `flights leaving ${code}` : "all flights";
  const hourPoints: LinePoint[] = HOURS.map((h) => {
    const c = byHour.get(h);
    const rate = c && c.completed >= MIN_BAR ? lateRate(c) : undefined;
    return {
      key: h, label: hourName(h), value: rate, color: rate === undefined ? undefined : lateColor(rate),
      detail: rate === undefined ? `${hourName(h)}: too few flights` : `${hourName(h)}: ${pct(rate)} late of ${num(c!.completed)} arrivals`,
    };
  });
  const causePoints: LinePoint[] = HOURS.map((h) => {
    const c = causes.get(h);
    const share = c && c.flights >= MIN_BAR && c.minutes ? c.lateAircraft / c.minutes : undefined;
    return {
      key: h, label: hourName(h), value: share,
      detail: share === undefined ? `${hourName(h)}: too few late flights`
        : `${hourName(h)}: ${pct(share, 0)} of delay minutes from a late incoming aircraft (${num(c!.flights)} flights 15+ min late)`,
    };
  });
  const shown = hourPoints.filter((p) => p.value !== undefined);
  const earliest = shown[0];
  const worst = shown.reduce<LinePoint | undefined>((w, p) => (!w || p.value! > w.value! ? p : w), undefined);
  const skipped = hourPoints.filter((p) => p.value === undefined && byHour.get(p.key)?.completed);
  const origins = all.origins ?? [];

  return (
    <>
      <section className="picker" aria-labelledby="page-title">
        <h1 id="page-title">What time should my customer fly?</h1>
        <div className="picker-row time-row">
          <label className="field">Departing from
            <select id="airport" value={code} onChange={(e) => setParams(e.target.value ? { airport: e.target.value } : {}, { preventScrollReset: true })}>
              <option value="">All airports</option>
              {origins.map((c) => <option key={c} value={c}>{c} – {place(c)}</option>)}
            </select>
          </label>
        </div>
        <p className="how">Airline and years are set at the top of the page ({who}, {filters.years.join(", ")}).</p>
      </section>

      {!ready ? <p className="notice">Loading {code}…</p>
        : !data ? <p className="notice">This airport’s details couldn’t load. Refresh the page to try again.</p>
          : !total.completed ? (
            <p className="notice">No {who} flights leaving {code} in {filters.years.join(", ")}. Change the airline or years at the top, or pick another airport.</p>
          ) : (
            <>
              <p className="tip">
                <strong>Agent tip</strong>
                {earliest && worst && worst.value! > earliest.value!
                  ? `For ${scope} (${who}), ${earliest.label} departures were late ${pct(earliest.value!)} of the time, against ${pct(worst.value!)} at ${worst.label}. `
                  : ""}
                When it matters (a tight connection, an important meeting), book the earliest flight that works.
              </p>
              {code && total.completed < site.minFlights && (
                <p className="few-note">Few flights, less reliable: only {num(total.completed)} arrivals match your choices.</p>
              )}

              <LineChart title="Share late by scheduled departure hour" points={hourPoints} labelEnds
                reference={average} referenceLabel={`all flights ${pct(average)}`}
                readout={<>{scope[0].toUpperCase() + scope.slice(1)}: <strong>{pct(lateRate(total))} late</strong> of {num(total.completed)} arrivals · gray line = average of all flights</>}
                howToRead="How to read it: delays build up during the day, so early flights are late least often.">
                {(skipped.length > 0 || outside.completed > 0) && (
                  <p className="how">
                    Not shown{outside.completed > 0 && `: midnight to 4 am (${pct(outside.completed / total.completed)} of flights)`}
                    {skipped.length > 0 && `${outside.completed > 0 ? ";" : ":"} fewer than ${MIN_BAR} arrivals at ${skipped.map((p) => p.label).join(", ")}`}.
                  </p>
                )}
              </LineChart>

              <section className="chart" aria-labelledby="heat-title">
                <h3 id="heat-title">Share late by departure hour and day of week (%)</h3>
                <Heatmap cells={cells} hours={HOURS} />
                <div className="scale" aria-label="Color scale: share that arrived late">
                  <span>Share late</span>
                  {SCALE.map((s) => <span key={s.label}><i style={{ background: s.color }} />{s.label}</span>)}
                  <span><i className="empty-key" />fewer than {MIN_BAR} arrivals</span>
                </div>
                <p className="how">How to read it: each square is one hour on one day of the week; lighter squares are the best times to fly.</p>
              </section>

              <LineChart title="Why it builds up: delay passed on by a late incoming aircraft" points={causePoints}
                reference={lateAircraftShare} referenceLabel={`all hours ${pct(lateAircraftShare, 0)}`}
                readout={<>Share of delay minutes caused by the plane arriving late from its previous flight</>}
                howToRead="How to read it: late planes pass their delay on to the next flight, so evening flights inherit the day’s delays. BTS records causes only for flights 15+ minutes late, so this chart uses that rule instead of ours." />
            </>
          )}
    </>
  );
}
