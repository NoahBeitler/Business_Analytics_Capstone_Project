import { geoAlbersUsa, geoPath } from "d3-geo";
import { useMemo, useState } from "react";
import { feature, mesh } from "topojson-client";
import type { GeometryCollection, Topology } from "topojson-specification";
import states from "us-atlas/states-albers-10m.json";
import { lateColor, num, pct } from "../data";

export type MapPoint = { code: string; label: string; latitude: number; longitude: number; flights: number; rate: number; few: boolean };

// us-atlas draws its states with geoAlbersUsa at this scale and offset, so airports use the same one
const projection = geoAlbersUsa().scale(1300).translate([487.5, 305]);
const WIDTH = 975, HEIGHT = 610;
const topology = states as unknown as Topology<{ states: GeometryCollection; nation: GeometryCollection }>;
const path = geoPath();
const statePaths = path(mesh(topology, topology.objects.states, (a, b) => a !== b)) ?? "";
const nationPath = path(feature(topology, topology.objects.nation)) ?? "";

/** U.S. map: one circle per airport, size = flights, color = share late. */
export function UsMap({ points, selected, minFlights, onPick }: {
  points: MapPoint[]; selected: string; minFlights: number; onPick: (code: string) => void;
}) {
  const [hover, setHover] = useState<string>();
  const { placed, offMap } = useMemo(() => {
    const most = Math.max(1, ...points.map((p) => p.flights));
    const placed: (MapPoint & { x: number; y: number; r: number })[] = [];
    const offMap: string[] = [];
    for (const p of points) {
      const xy = projection([p.longitude, p.latitude]);
      if (xy) placed.push({ ...p, x: xy[0], y: xy[1], r: 2 + 22 * Math.sqrt(p.flights / most) });
      else offMap.push(p.code);
    }
    placed.sort((a, b) => b.r - a.r);   // big circles first, so small ones stay on top and clickable
    return { placed, offMap };
  }, [points]);
  const shown = placed.find((p) => p.code === (hover ?? selected));

  return (
    <figure className="map">
      <div className="map-frame">
        <svg viewBox={`0 0 ${WIDTH} ${HEIGHT}`} role="img" aria-label="Map of U.S. airports by share of flights that arrived late">
          <path d={nationPath} className="land" />
          <path d={statePaths} className="borders" />
          {placed.map((p) => (
            <circle key={p.code} cx={p.x} cy={p.y} r={p.r} onClick={() => onPick(p.code)}
              className={p.code === selected ? "dot picked" : p.few ? "dot few-dot" : "dot"}
              fill={p.few ? "var(--paper)" : lateColor(p.rate)} stroke={p.few ? lateColor(p.rate) : undefined}
              onMouseEnter={() => setHover(p.code)} onMouseLeave={() => setHover(undefined)}>
              <title>{`${p.label}: ${pct(p.rate)} late of ${num(p.flights)} flights`}</title>
            </circle>
          ))}
        </svg>
        {shown && (
          <p className="map-label" style={{ left: `${(100 * shown.x) / WIDTH}%`, top: `${(100 * shown.y) / HEIGHT}%` }} aria-hidden="true">
            <strong>{shown.code}</strong> {pct(shown.rate)} late · {num(shown.flights)} flights
          </p>
        )}
      </div>
      <figcaption className="how">
        How to read it: big dark circles are busy airports with many late flights. Hollow circles have under {num(minFlights)} arrivals.
        Click a circle to see that airport at the top of the page.{offMap.length > 0 && ` Not on the map: ${offMap.join(", ")}.`}
      </figcaption>
    </figure>
  );
}
