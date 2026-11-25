import { useState } from "react";
import { lateColor, lateRate, MIN_BAR, num, pct, type Counts } from "../data";

type Props = {
  title: string; howToRead: string; average: number;
  bars: { key: number; label: string; counts?: Counts }[];
};

/** Share late per hour or month, with the all-flights average as a gray line. */
export function BarChart({ title, howToRead, average, bars }: Props) {
  const [active, setActive] = useState<number>();
  const enough = (c?: Counts): c is Counts => !!c && c.completed >= MIN_BAR;
  const shown = bars.filter((b) => enough(b.counts));
  const hidden = bars.filter((b) => b.counts && b.counts.completed > 0 && !enough(b.counts));
  const top = Math.max(0.1, Math.ceil(10 * Math.max(average, ...shown.map((b) => lateRate(b.counts!)))) / 10);
  const ticks = Array.from({ length: Math.round(top * 10) + 1 }, (_, i) => i / 10);
  const height = (x: number) => `${(100 * x) / top}%`;
  const focus = bars.find((b) => b.key === active);

  return (
    <figure className="chart">
      <figcaption><h3>{title}</h3></figcaption>
      {shown.length === 0 ? <p className="notice">Too few flights on this route for this chart.</p> : (
        <>
          <p className="readout" aria-live="polite">
            {focus?.counts && enough(focus.counts)
              ? <><strong>{focus.label}: {pct(lateRate(focus.counts))} late</strong> of {num(focus.counts.completed)} arrivals</>
              : <>Average of all flights: <strong>{pct(average)}</strong> (gray line)</>}
          </p>
          <div className="plot">
            <div className="ticks" aria-hidden="true">
              {ticks.map((t) => <span key={t} style={{ bottom: height(t) }}>{Math.round(100 * t)}%</span>)}
            </div>
            <div className="plot-area" onMouseLeave={() => setActive(undefined)}>
              {ticks.map((t) => <div key={t} className="grid-line" style={{ bottom: height(t) }} />)}
              <ul className="bars" style={{ gridTemplateColumns: `repeat(${bars.length}, minmax(0, 1fr))` }}>
                {bars.map((b) => {
                  const rate = enough(b.counts) ? lateRate(b.counts) : undefined;
                  return (
                    <li key={b.key} tabIndex={rate === undefined ? undefined : 0}
                      aria-label={rate === undefined ? `${b.label}: too few flights` : `${b.label}: ${pct(rate)} late`}
                      onMouseEnter={() => setActive(b.key)} onFocus={() => setActive(b.key)} onBlur={() => setActive(undefined)}>
                      {rate !== undefined && (
                        <div className="bar" style={{ height: height(rate), background: lateColor(rate) }} />
                      )}
                      <span className="bar-label" aria-hidden="true">{b.label}</span>
                    </li>
                  );
                })}
              </ul>
              <div className="average-line" style={{ bottom: height(average) }} aria-hidden="true" />
            </div>
          </div>
        </>
      )}
      <p className="how">{howToRead}</p>
      {hidden.length > 0 && <p className="how">Not shown, fewer than {MIN_BAR} arrivals: {hidden.map((b) => b.label).join(", ")}.</p>}
    </figure>
  );
}
