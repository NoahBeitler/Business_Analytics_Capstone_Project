import { pct } from "../data";

type Cause = { name: string; controllable: boolean; color?: string };

/** Each cause's share as a bar, largest first; optional gray ticks for a comparison (e.g. all airports). */
export function CauseChart({ causes, shares, average, empty = "No flights 15+ minutes late to explain." }: {
  causes: Cause[]; shares: number[]; average?: number[]; empty?: string;
}) {
  if (!shares.some((s) => s > 0)) return <p className="notice">{empty}</p>;
  const order = causes.map((c, i) => ({ ...c, share: shares[i], average: average?.[i] })).sort((a, b) => b.share - a.share);
  const max = Math.max(...order.map((c) => Math.max(c.share, c.average ?? 0)));
  return (
    <ol className="causes">
      {order.map((c) => (
        <li key={c.name}>
          <span className="cause-name">{c.name}<small>{c.controllable ? "Airline’s side" : "Outside the airline"}</small></span>
          <span className="track">
            <span className={c.color ? "fill" : c.controllable ? "fill own" : "fill outside"}
              style={{ width: `${(100 * c.share) / max}%`, background: c.color }} />
            {c.average !== undefined && (
              <span className="avg-tick" style={{ left: `${(100 * c.average) / max}%` }} title={`Average: ${pct(c.average, 0)}`} />
            )}
          </span>
          <span className="value">{pct(c.share, 0)}</span>
        </li>
      ))}
    </ol>
  );
}
