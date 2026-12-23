import { useState } from "react";
import { pct } from "../data";

export type StackedRow = { key: number | string; label: string; values: number[]; value: string; detail: string; marked?: boolean };
type Part = { short: string; color: string };

/** One horizontal bar per row, split into parts (e.g. cancellation reasons). Bars are scaled to `max`. */
export function StackedBars({ rows, parts, max, idle }: { rows: StackedRow[]; parts: Part[]; max: number; idle: string }) {
  const [active, setActive] = useState<StackedRow>();
  return (
    <>
      <p className="readout" aria-live="polite">{active ? <strong>{active.detail}</strong> : idle}</p>
      <ul className="stacked" onMouseLeave={() => setActive(undefined)}>
        {rows.map((r) => (
          <li key={r.key} className={r.marked ? "marked" : undefined} tabIndex={0} aria-label={r.detail}
            onMouseEnter={() => setActive(r)} onFocus={() => setActive(r)} onBlur={() => setActive(undefined)}>
            <span className="stacked-label">{r.label}</span>
            <span className="stacked-track">
              {r.values.map((v, i) => v > 0 && (
                <span key={i} style={{ width: `${(100 * v) / max}%`, background: parts[i].color }} title={`${parts[i].short}: ${pct(v / r.values.reduce((a, b) => a + b, 0), 0)}`} />
              ))}
            </span>
            <span className="stacked-value">{r.value}</span>
          </li>
        ))}
      </ul>
      <p className="legend">
        {parts.map((p) => <span key={p.short}><i className="key" style={{ background: p.color }} />{p.short}</span>)}
      </p>
    </>
  );
}
