import { airlineName, type Filters, type Site } from "../data";

type Props = { site: Site; filters: Filters; onChange: (f: Filters) => void };

/** Years and airline, shared by every page. At least one year always stays on. */
export function FilterBar({ site, filters, onChange }: Props) {
  function toggle(year: number) {
    const years = filters.years.includes(year) ? filters.years.filter((y) => y !== year) : [...filters.years, year].sort();
    if (years.length) onChange({ ...filters, years });
  }
  const airlines = [...site.airlines].sort((a, b) => airlineName(a).localeCompare(airlineName(b)));
  return (
    <div className="filters">
      <div className="shell filters-inner">
        <div className="years" role="group" aria-label="Years">
          {site.years.map((y) => {
            const on = filters.years.includes(y);
            return (
              <button key={y} type="button" aria-pressed={on} onClick={() => toggle(y)}
                title={on && filters.years.length === 1 ? "At least one year stays on" : undefined}>{y}</button>
            );
          })}
        </div>
        <label className="inline-field">Airline
          <select id="airline" value={filters.airline} onChange={(e) => onChange({ ...filters, airline: e.target.value })}>
            <option value="">All airlines</option>
            {airlines.map((a) => <option key={a} value={a}>{airlineName(a)}</option>)}
          </select>
        </label>
      </div>
    </div>
  );
}
