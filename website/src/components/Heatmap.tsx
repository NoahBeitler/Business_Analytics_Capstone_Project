import { useState } from "react";
import { DAYS, hourName, lateColor, lateRate, MIN_BAR, num, pct, type Counts } from "../data";

const shortHour = (h: number) => `${h % 12 || 12}${h < 12 ? "a" : "p"}`;
const cellName = (day: number, hour: number) => `${DAYS[day - 1]} ${hourName(hour)}`;

/** Share late for each departure hour (columns) and day of week (rows); key = hour * 10 + day. */
export function Heatmap({ cells, hours }: { cells: Map<number, Counts>; hours: number[] }) {
  const [active, setActive] = useState<number>();
  const ok = (c?: Counts): c is Counts => !!c && c.completed >= MIN_BAR;
  const ranked = [...cells].filter(([key, c]) => ok(c) && hours.includes(Math.floor(key / 10)))
    .sort(([, a], [, b]) => lateRate(a) - lateRate(b));
  if (ranked.length === 0) return <p className="notice">Too few flights for this chart.</p>;
  const [bestKey, best] = ranked[0];
  const [worstKey, worst] = ranked.at(-1)!;
  const name = (key: number) => cellName(key % 10, Math.floor(key / 10));
  const focus = active === undefined ? undefined : cells.get(active);

  return (
    <>
      <p className="readout" aria-live="polite">
        {active !== undefined
          ? (ok(focus)
            ? <><strong>{name(active)}: {pct(lateRate(focus))} late</strong> of {num(focus.completed)} arrivals</>
            : <><strong>{name(active)}:</strong> too few flights</>)
          : <>Best: <strong>{name(bestKey)}, {pct(lateRate(best))}</strong> of {num(best.completed)} · Worst: <strong>{name(worstKey)}, {pct(lateRate(worst))}</strong> of {num(worst.completed)} (outlined)</>}
      </p>
      <div className="heat-scroll">
        <div className="heat" style={{ gridTemplateColumns: `44px repeat(${hours.length}, minmax(30px, 1fr))` }}
          role="table" aria-label="Share late by departure hour and day of week" onMouseLeave={() => setActive(undefined)}>
          <div role="row" className="heat-row">
            <span role="columnheader" />
            {hours.map((h) => <span key={h} role="columnheader" className="heat-hour">{shortHour(h)}</span>)}
          </div>
          {DAYS.map((day, d) => (
            <div role="row" className="heat-row" key={day}>
              <span role="rowheader" className="heat-day">{day}</span>
              {hours.map((h) => {
                const key = h * 10 + d + 1;
                const c = cells.get(key);
                const rate = ok(c) ? lateRate(c) : undefined;
                return (
                  <span key={h} role="cell" tabIndex={0}
                    className={`heat-cell${rate === undefined ? " empty" : ""}${rate !== undefined && rate >= 0.25 ? " dark" : ""}${key === bestKey || key === worstKey ? " marked" : ""}`}
                    style={rate === undefined ? undefined : { background: lateColor(rate) }}
                    aria-label={rate === undefined ? `${cellName(d + 1, h)}: too few flights` : `${cellName(d + 1, h)}: ${pct(rate)} late`}
                    onMouseEnter={() => setActive(key)} onFocus={() => setActive(key)} onBlur={() => setActive(undefined)}>
                    {rate === undefined ? "" : Math.round(100 * rate)}
                  </span>
                );
              })}
            </div>
          ))}
        </div>
      </div>
    </>
  );
}
