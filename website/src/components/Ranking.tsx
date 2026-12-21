import { lateColor, pct } from "../data";

export type RankItem = { key: string; label: string; sub?: string; rate: number; detail: string };   // sub: small second line, e.g. the city

/** Horizontal bars of share late, with the average as a gray tick on every track. */
export function Ranking({ title, items, max, average, onPick }: {
  title: string; items: RankItem[]; max: number; average: number; onPick?: (key: string) => void;   // without onPick the rows are not clickable
}) {
  const row = (r: RankItem) => (
    <>
      <span className="code">{r.label}{r.sub && <small>{r.sub}</small>}</span>
      <span className="track">
        <span className="fill" style={{ width: `${(100 * r.rate) / max}%`, background: lateColor(r.rate) }} />
        <span className="avg-tick" style={{ left: `${(100 * average) / max}%` }} aria-hidden="true" />
      </span>
      <span className="value">{pct(r.rate)}</span>
    </>
  );
  return (
    <div className="ranking">
      <h3>{title}</h3>
      <ol>
        {items.map((r) => (
          <li key={r.key}>
            {onPick
              ? <button type="button" className="rank-row" onClick={() => onPick(r.key)} title={r.detail}>{row(r)}</button>
              : <div className="rank-row" title={r.detail}>{row(r)}</div>}
          </li>
        ))}
      </ol>
    </div>
  );
}
