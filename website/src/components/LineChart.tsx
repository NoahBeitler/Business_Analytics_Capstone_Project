import { useEffect, useRef, useState, type ReactNode } from "react";
import { pct } from "../data";

export type LinePoint = { key: number; label: string; value?: number; detail: string; color?: string };

const HEIGHT = 260;
const PAD = { left: 40, right: 20, top: 28, bottom: 30 };

/** One line over the hours, with a gray reference line. Missing values (too few flights) leave a gap. */
export function LineChart({ title, readout, howToRead, points, reference, referenceLabel, labelEnds = false, children }: {
  title: string; readout: ReactNode; howToRead: string; points: LinePoint[];
  reference: number; referenceLabel: string; labelEnds?: boolean; children?: ReactNode;
}) {
  const box = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(640);
  const [active, setActive] = useState<number>();
  useEffect(() => {
    const observer = new ResizeObserver(([entry]) => setWidth(Math.max(280, entry.contentRect.width)));
    if (box.current) observer.observe(box.current);
    return () => observer.disconnect();
  }, []);

  const shown = points.filter((p) => p.value !== undefined);
  if (shown.length === 0) {
    return (
      <figure className="chart"><figcaption><h3>{title}</h3></figcaption>
        <p className="notice">Too few flights for this chart. Choose all airports, all airlines or more years.</p></figure>
    );
  }
  const top = Math.max(0.1, Math.ceil(10 * Math.max(reference, ...shown.map((p) => p.value!))) / 10);
  const step = top > 0.5 ? 0.2 : 0.1;
  const ticks = Array.from({ length: Math.round(top / step) + 1 }, (_, i) => i * step);
  const plotWidth = width - PAD.left - PAD.right;
  const x = (i: number) => PAD.left + (points.length > 1 ? (i * plotWidth) / (points.length - 1) : plotWidth / 2);
  const y = (v: number) => PAD.top + (1 - v / top) * (HEIGHT - PAD.top - PAD.bottom);
  const labelEvery = plotWidth / points.length < 38 ? 2 : 1;

  // the line, broken where a value is missing
  let d = "";
  points.forEach((p, i) => {
    if (p.value === undefined) return;
    d += `${i > 0 && points[i - 1].value !== undefined ? "L" : "M"}${x(i).toFixed(1)},${y(p.value).toFixed(1)}`;
  });
  const first = points.findIndex((p) => p.value !== undefined);
  const last = points.findLastIndex((p) => p.value !== undefined);
  const focus = active === undefined ? undefined : points[active];

  return (
    <figure className="chart line-chart">
      <figcaption><h3>{title}</h3></figcaption>
      <p className="readout" aria-live="polite">{focus ? <strong>{focus.detail}</strong> : readout}</p>
      <div ref={box} className="line-box">
        <svg width={width} height={HEIGHT} role="img" aria-label={`${title}. ${shown.map((p) => `${p.label}: ${pct(p.value!)}`).join(", ")}`}
          onMouseLeave={() => setActive(undefined)}>
          {ticks.map((t) => (
            <g key={t}>
              <line x1={PAD.left} x2={width - PAD.right} y1={y(t)} y2={y(t)} className="grid" />
              <text x={PAD.left - 8} y={y(t)} className="tick" textAnchor="end" dominantBaseline="middle">{Math.round(100 * t)}%</text>
            </g>
          ))}
          {points.map((p, i) => i % labelEvery === 0 && (
            <text key={p.key} x={x(i)} y={HEIGHT - 8} className="tick" textAnchor="middle">{p.label}</text>
          ))}
          <line x1={PAD.left} x2={width - PAD.right} y1={y(reference)} y2={y(reference)} className="reference" />
          <text x={PAD.left + 6} y={y(reference) - 6} className="reference-label">{referenceLabel}</text>
          {focus && <line x1={x(active!)} x2={x(active!)} y1={PAD.top} y2={HEIGHT - PAD.bottom} className="cursor" />}
          <path d={d} className="line" />
          {points.map((p, i) => p.value !== undefined && (
            <circle key={p.key} cx={x(i)} cy={y(p.value)} r={active === i ? 6 : 4} fill={p.color ?? "var(--navy)"} className="point" />
          ))}
          {labelEnds && [first, last].map((i) => {
            // below the point when the line comes in from above, so the label never sits on the line
            const next = points[i === first ? i + 1 : i - 1]?.value;
            const below = next !== undefined && next > points[i].value!;
            return (
              <text key={i} x={x(i)} y={y(points[i].value!) + (below ? 22 : -12)} className="end-label" textAnchor={i === first ? "start" : "end"}>
                {points[i].label}: {pct(points[i].value!, 0)}
              </text>
            );
          })}
          {points.map((p, i) => p.value !== undefined && (
            <rect key={p.key} x={x(i) - plotWidth / points.length / 2} y={PAD.top} width={plotWidth / points.length}
              height={HEIGHT - PAD.top - PAD.bottom} fill="transparent" onMouseEnter={() => setActive(i)} />
          ))}
        </svg>
      </div>
      <p className="how">{howToRead}</p>
      {children}
    </figure>
  );
}
