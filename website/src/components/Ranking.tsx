import { lateColor, pct } from "../data";

export type RankItem = { key: string; label: string; rate: number; detail: string };

/** Horizontal bars of share late, with the average as a gray tick on every track. */
export function Ranking({ title, items, max, average }: {
  title: string; items: RankItem[]; max: number; average: number;
}) {
  return (
    <div className="ranking">
      <h3>{title}</h3>
      <ol>
        {items.map((r) => (
          <li key={r.key} className="rank-row" title={r.detail}>
            <span className="code">{r.label}</span>
            <span className="track">
              <span className="fill" style={{ width: `${(100 * r.rate) / max}%`, background: lateColor(r.rate) }} />
              <span className="avg-tick" style={{ left: `${(100 * average) / max}%` }} aria-hidden="true" />
            </span>
            <span className="value">{pct(r.rate)}</span>
          </li>
        ))}
      </ol>
    </div>
  );
}
