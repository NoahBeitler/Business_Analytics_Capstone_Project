import { useEffect, useRef, useState } from "react";
import { hourName, num, pct } from "../data";

export type HourRisk = { hour: number; chance: number; past?: { rate: number; flights: number } };

const HEIGHT = 280;
const PAD = { left: 40, right: 12, top: 16, bottom: 30 };

/** Model chance per departure hour (bars; the chosen hour dark) with the route's past late rate (diamonds). */
export function HourRiskChart({ rows, chosen }: { rows: HourRisk[]; chosen: number }) {
  const box = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(640);
  const [active, setActive] = useState<number>();
  useEffect(() => {
    const observer = new ResizeObserver(([entry]) => setWidth(Math.max(280, entry.contentRect.width)));
    if (box.current) observer.observe(box.current);
    return () => observer.disconnect();
  }, []);

  const most = Math.max(...rows.map((r) => Math.max(r.chance, r.past?.rate ?? 0)));
  const top = Math.max(0.1, Math.ceil(10 * most) / 10);
  const ticks = Array.from({ length: Math.round(top * 10) + 1 }, (_, i) => i / 10).filter((t, i, all) => all.length <= 6 || i % 2 === 0);
  const plotWidth = width - PAD.left - PAD.right;
  const step = plotWidth / rows.length;
  const x = (i: number) => PAD.left + step * (i + 0.5);
  const y = (v: number) => PAD.top + (1 - v / top) * (HEIGHT - PAD.top - PAD.bottom);
  const barWidth = Math.min(36, step * 0.7);
  const focus = rows.find((r) => r.hour === active);

  return (
    <>
      <p className="readout" aria-live="polite">
        {focus
          ? <><strong>{hourName(focus.hour)}: model {pct(focus.chance, 0)}</strong>
            {focus.past ? ` · past ${pct(focus.past.rate, 0)} of ${num(focus.past.flights)} flights late` : " · too few past flights"}</>
          : <>Hover a bar for details</>}
      </p>
      <div ref={box} className="line-box">
        <svg width={width} height={HEIGHT} className="risk-chart" role="img"
          aria-label={rows.map((r) => `${hourName(r.hour)}: ${pct(r.chance, 0)}`).join(", ")} onMouseLeave={() => setActive(undefined)}>
          {ticks.map((t) => (
            <g key={t}>
              <line x1={PAD.left} x2={width - PAD.right} y1={y(t)} y2={y(t)} className="grid" />
              <text x={PAD.left - 8} y={y(t)} className="tick" textAnchor="end" dominantBaseline="middle">{Math.round(100 * t)}%</text>
            </g>
          ))}
          {rows.map((r, i) => (
            <g key={r.hour} onMouseEnter={() => setActive(r.hour)}>
              <rect x={x(i) - step / 2} y={PAD.top} width={step} height={HEIGHT - PAD.top - PAD.bottom} fill="transparent" />
              <rect x={x(i) - barWidth / 2} y={y(r.chance)} width={barWidth} height={y(0) - y(r.chance)} rx={3}
                className={r.hour === chosen ? "risk-bar chosen" : "risk-bar"} />
              {r.past && (
                <path d={`M${x(i)},${y(r.past.rate) - 7}l7,7l-7,7l-7,-7z`} className="past-mark" />
              )}
              {(rows.length <= 12 || i % 2 === 0 || r.hour === chosen) && (
                <text x={x(i)} y={HEIGHT - 8} textAnchor="middle" className={r.hour === chosen ? "tick chosen-tick" : "tick"}>{hourName(r.hour)}</text>
              )}
            </g>
          ))}
        </svg>
      </div>
      <p className="legend">
        <span><i className="key chosen" />Model: your hour</span>
        <span><i className="key" />Model: other hours</span>
        <span><i className="key diamond" />Past late rate, all airlines on this route</span>
      </p>
    </>
  );
}
