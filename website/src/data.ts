// Loading and adding up the counts. Same definitions as summarise() in src/analysis/dashboard_tables.py.

export type Counts = { scheduled: number; cancelled: number; completed: number; late: number };
export type RouteRow = [origin: number, dest: number, year: number, airline: number,
  scheduled: number, cancelled: number, completed: number, late: number];
type DetailRow = [key: number, year: number, airline: number,
  scheduled: number, cancelled: number, completed: number, late: number];

export type Site = {
  lateMinutes: number; lateShare: number; minFlights: number;
  years: number[]; airlines: string[];
  airports: [code: string, city: string, state: string, name: string, latitude: number | null, longitude: number | null][];
  rows: RouteRow[];
};
export type OriginData = {
  hours: Record<string, DetailRow[]>; months: Record<string, DetailRow[]>;
  minutes?: Record<string, Record<string, number>>;   // dest -> airline -> typical scheduled minutes
};
export type AirportRow = [airport: number, direction: number, year: number, airline: number,
  scheduled: number, cancelled: number, completed: number, late: number];
type CauseRow = [year: number, airline: number, lateFlights: number, ...minutes: number[]];
export type AirportData = { hours: DetailRow[][]; months: DetailRow[][]; causes: CauseRow[][] };
type HourCauseRow = [hour: number, year: number, airline: number, lateFlights: number, ...minutes: number[]];
/** Page 3. grid key = hour * 10 + day of week (1 Monday ... 7 Sunday). origins only in the all-airports file. */
export type TimeData = { origins?: string[]; grid: DetailRow[]; causes: HourCauseRow[] };
export type Filters = { years: number[]; airline: string };   // airline "" = all
export type Route = Counts & { from: string; to: string };

export const MIN_BAR = 30;   // fewer arrivals than this is too few to draw a bar

export const AIRLINES: Record<string, string> = {
  "9E": "Endeavor Air", AA: "American Airlines", AS: "Alaska Airlines", B6: "JetBlue",
  DL: "Delta Air Lines", F9: "Frontier Airlines", G4: "Allegiant Air", HA: "Hawaiian Airlines",
  MQ: "Envoy Air", NK: "Spirit Airlines", OH: "PSA Airlines", OO: "SkyWest Airlines",
  UA: "United Airlines", WN: "Southwest Airlines", YX: "Republic Airways",
};
export const airlineName = (code: string) => AIRLINES[code] ?? code;

async function getJson<T>(path: string): Promise<T> {
  const response = await fetch(`${import.meta.env.BASE_URL}data/${path}`);
  if (!response.ok) throw new Error(`${path}: ${response.status}`);
  return response.json();
}
const cache = new Map<string, Promise<unknown>>();
function cached<T>(path: string): Promise<T> {
  if (!cache.has(path)) {
    cache.set(path, getJson<T>(path).catch((e) => { cache.delete(path); throw e; }));
  }
  return cache.get(path) as Promise<T>;
}
export const loadSite = () => cached<Site>("routes.json");
export const loadOrigin = (code: string) => cached<OriginData>(`origin/${code}.json`);
export const loadAirports = () => cached<AirportRow[]>("airports.json");
export const loadAirport = (code: string) => cached<AirportData>(`airport/${code}.json`);
export const loadModel = () => cached<Model>("model.json");
export const loadTime =(code = "") => cached<TimeData>(code ? `time/${code}.json` : "time.json");

const empty = (): Counts => ({ scheduled: 0, cancelled: 0, completed: 0, late: 0 });

/** Add up every route (and the total) for the chosen years and airline. */
export function addUpRoutes(site: Site, filters: Filters): { routes: Route[]; total: Counts } {
  const years = new Set(filters.years.map((y) => site.years.indexOf(y)));
  const airline = filters.airline ? site.airlines.indexOf(filters.airline) : -1;
  const routes = new Map<number, Route>();
  const total = empty();
  for (const [o, d, y, a, scheduled, cancelled, completed, late] of site.rows) {
    if (!years.has(y) || (airline >= 0 && a !== airline)) continue;
    const key = o * 10000 + d;
    let r = routes.get(key);
    if (!r) routes.set(key, (r = { from: site.airports[o][0], to: site.airports[d][0], ...empty() }));
    for (const c of [r, total]) {
      c.scheduled += scheduled; c.cancelled += cancelled; c.completed += completed; c.late += late;
    }
  }
  return { routes: [...routes.values()], total };
}

export type Airport = Counts & { code: string; index: number };

/** Add up every airport (and the total) for one direction (0 departing, 1 arriving), years and airline. */
export function addUpAirports(rows: AirportRow[], site: Site, filters: Filters, direction: number) {
  const years = new Set(filters.years.map((y) => site.years.indexOf(y)));
  const airline = filters.airline ? site.airlines.indexOf(filters.airline) : -1;
  const airports = new Map<number, Airport>();
  const total = empty();
  for (const [i, d, y, a, scheduled, cancelled, completed, late] of rows) {
    if (d !== direction || !years.has(y) || (airline >= 0 && a !== airline)) continue;
    let r = airports.get(i);
    if (!r) airports.set(i, (r = { code: site.airports[i][0], index: i, ...empty() }));
    for (const c of [r, total]) {
      c.scheduled += scheduled; c.cancelled += cancelled; c.completed += completed; c.late += late;
    }
  }
  return { airports: [...airports.values()], total };
}

/** Cause order and plain names (BTS delay causes, src/analysis/delay_causes.py). */
/** Colors: blues for the airline's side, grays for outside causes (no red/green), the same on every chart. */
export const CAUSES = [
  { name: "The airline (crew, maintenance, …)", short: "Airline", controllable: true, color: "#0d366b" },
  { name: "Late incoming aircraft", short: "Late aircraft", controllable: true, color: "#5598e7" },
  { name: "Air traffic system", short: "Air traffic", controllable: false, color: "#a5b1bd" },
  { name: "Extreme weather", short: "Weather", controllable: false, color: "#5d6b78" },
  { name: "Security", short: "Security", controllable: false, color: "#d4dbe2" },
];
/** Cancellation reasons (BTS codes A-D) in cancellations.json order, colored like the matching delay cause. */
export const CANCEL_REASONS = [CAUSES[0], CAUSES[3], CAUSES[2], CAUSES[4]];
export type Cancellations = { years: string; months: [month: number, scheduled: number, cancelled: number, ...shares: number[]][] };
export const loadCancellations = () => cached<Cancellations>("cancellations.json");

export type CauseMinutes = { flights: number; minutes: number[] };
/** Cause minutes of the flights 15+ minutes late, per key (departure hour, or airline with byAirline). */
export function addUpCauseMinutes(rows: HourCauseRow[] | undefined, site: Site, filters: Filters, byAirline = false) {
  const years = new Set(filters.years.map((y) => site.years.indexOf(y)));
  const airline = filters.airline ? site.airlines.indexOf(filters.airline) : -1;
  const result = new Map<number, CauseMinutes>();
  for (const [h, y, a, late, ...m] of rows ?? []) {
    if (!years.has(y) || (airline >= 0 && a !== airline)) continue;
    const key = byAirline ? a : h;
    let c = result.get(key);
    if (!c) result.set(key, (c = { flights: 0, minutes: CAUSES.map(() => 0) }));
    c.flights += late;
    m.forEach((x, i) => (c.minutes[i] += x));
  }
  return result;
}
export const sumMinutes = (c?: CauseMinutes) => c ? c.minutes.reduce((a, b) => a + b, 0) : 0;
export const causeShares = (c?: CauseMinutes) => {
  const total = sumMinutes(c);
  return CAUSES.map((_, i) => (total ? c!.minutes[i] / total : NaN));
};

/** Flights 15+ minutes late and each cause's share of their delay minutes. */
export function addUpCauses(rows: CauseRow[] | undefined, site: Site, filters: Filters) {
  const years = new Set(filters.years.map((y) => site.years.indexOf(y)));
  const airline = filters.airline ? site.airlines.indexOf(filters.airline) : -1;
  let flights = 0;
  const minutes = CAUSES.map(() => 0);
  for (const [y, a, late, ...m] of rows ?? []) {
    if (!years.has(y) || (airline >= 0 && a !== airline)) continue;
    flights += late;
    m.forEach((x, i) => (minutes[i] += x));
  }
  const total = minutes.reduce((a, b) => a + b, 0);
  return { flights, shares: minutes.map((m) => (total ? m / total : NaN)) };
}

/** Per departure hour: flights 15+ minutes late and the late incoming aircraft's share of their delay minutes. */
export function addUpLateAircraft(rows: HourCauseRow[] | undefined, site: Site, filters: Filters) {
  const years = new Set(filters.years.map((y) => site.years.indexOf(y)));
  const airline = filters.airline ? site.airlines.indexOf(filters.airline) : -1;
  const LATE_AIRCRAFT = 1;   // position in CAUSES
  const hours = new Map<number, { flights: number; minutes: number; lateAircraft: number }>();
  for (const [h, y, a, late, ...m] of rows ?? []) {
    if (!years.has(y) || (airline >= 0 && a !== airline)) continue;
    let c = hours.get(h);
    if (!c) hours.set(h, (c = { flights: 0, minutes: 0, lateAircraft: 0 }));
    c.flights += late;
    c.minutes += m.reduce((s, x) => s + x, 0);
    c.lateAircraft += m[LATE_AIRCRAFT];
  }
  return hours;
}

/** The final logistic regression, written by scripts/build-data.mjs from models/final_model_coefficients.csv. */
export type Model = {
  intercept: number;
  terms: Record<string, { reference: string; levels: Record<string, number>; infrequent: number | null }>;
  lengthBands: number[]; lengthLabels: string[];
  riskLabels: [limit: number, label: string][];
  averageLate: number; trainYears: number[];
  modelRule: string | null;   // the model's late rule when it differs from the site's, else null
  flown: Record<string, Record<string, string[]>>;   // routes still flown: origin -> dest -> airlines
};
export type Flight = { airline: string; origin: string; dest: string; date: string; hour: number; minutes: number;
  weather?: Record<string, string> };   // e.g. { OriginRain: "heavy" }; weather not given = a fair day (the reference)

/** The weather bands the model uses (config.WEATHER_BANDS in src/config.py); the first is a fair day. */
export const WEATHER_BANDS: Record<string, { label: string; levels: string[]; note: string }> = {
  Rain: { label: "Rain", levels: ["none", "light", "moderate", "heavy", "very heavy"], note: "mm in the day: under 0.1 / 2.5 / 10 / 25 / 25+" },
  Snow: { label: "Snow", levels: ["none", "some", "heavy"], note: "cm in the day: 0 / under 2 / 2+" },
  Gusts: { label: "Wind", levels: ["calm", "windy", "very windy"], note: "strongest gust, km/h: under 40 / 40–60 / 60+" },
};

/** The model's predictors for one planned flight, as src/models/predict.py model_input() makes them. */
export function predictors(model: Model, f: Flight): Record<string, string> {
  const [year, month, day] = f.date.split("-").map(Number);
  const weekday = new Date(Date.UTC(year, month - 1, day)).getUTCDay();   // 0 = Sunday
  const band = model.lengthBands.findLastIndex((edge) => f.minutes >= edge);   // bands include their lower edge
  return {
    Reporting_Airline: f.airline, Origin: f.origin, Dest: f.dest, Month: String(month),
    DayOfWeek: String(((weekday + 6) % 7) + 1),   // BTS: 1 = Monday ... 7 = Sunday
    DepHour: String(f.hour % 24), FlightLength: model.lengthLabels[band],
    ...(f.weather ?? {}),
  };
}

/** Chance of arriving late. Reference level = 0; a level without its own coefficient is "infrequent". */
export function chanceLate(model: Model, f: Flight): number {
  let z = model.intercept;
  for (const [name, value] of Object.entries(predictors(model, f))) {
    const t = model.terms[name];
    if (!t || value === t.reference) continue;
    z += t.levels[value] ?? t.infrequent ?? 0;
  }
  return 1 / (1 + Math.exp(-z));
}

/** Airline or airports with too little training data to have their own coefficient. */
export function rarelySeen(model: Model, f: Flight): string[] {
  const values = predictors(model, f);
  return ["Reporting_Airline", "Origin", "Dest"].filter((name) => {
    const t = model.terms[name];
    return t && values[name] !== t.reference && !(values[name] in t.levels);
  }).map((name) => values[name]);
}

export const riskLabel = (model: Model, chance: number) => model.riskLabels.find(([limit]) => chance < limit)![1];
/** Minutes late that count as late for a flight of this length (whichever bar is lower). */
export const lateFrom = (site: Site, minutes: number) => Math.ceil(Math.min(site.lateMinutes, site.lateShare * minutes) - 1e-9);

/** Add up one route's hours or months: key -> counts. */
export function addUpDetail(rows: DetailRow[] | undefined, site: Site, filters: Filters): Map<number, Counts> {
  const years = new Set(filters.years.map((y) => site.years.indexOf(y)));
  const airline = filters.airline ? site.airlines.indexOf(filters.airline) : -1;
  const result = new Map<number, Counts>();
  for (const [key, y, a, scheduled, cancelled, completed, late] of rows ?? []) {
    if (!years.has(y) || (airline >= 0 && a !== airline)) continue;
    let c = result.get(key);
    if (!c) result.set(key, (c = empty()));
    c.scheduled += scheduled; c.cancelled += cancelled; c.completed += completed; c.late += late;
  }
  return result;
}

export const lateRate = (c: Counts) => (c.completed ? c.late / c.completed : NaN);
export const cancelledShare = (c: Counts) => (c.scheduled ? c.cancelled / c.scheduled : NaN);

export const pct = (x: number, digits = 1) => (Number.isFinite(x) ? `${(100 * x).toFixed(digits)}%` : "–");
export const num = (n: number) => n.toLocaleString("en-US");
export function points(x: number): string {
  if (!Number.isFinite(x)) return "–";
  const text = Math.abs(100 * x).toFixed(1);
  return text === "0.0" ? "0.0 points" : `${x > 0 ? "+" : "−"}${text} points`;
}
/** Dropdown label for an airport: "DCA – Washington, VA". When a city has more than one airport
 *  (DCA and IAD, JFK and LGA, ORD and MDW, ...) a short airport name is added so agents can tell them apart:
 *  "DCA – Washington, VA · Ronald Reagan Washington National". */
const choiceLabels = new WeakMap<Site, Map<string, string>>();
export function airportChoice(site: Site, code: string): string {
  let labels = choiceLabels.get(site);
  if (!labels) {
    const place = (a: Site["airports"][number]) => (a[1] ? `${a[1]}, ${a[2]}` : a[0]);
    const perPlace = new Map<string, number>();
    for (const a of site.airports) perPlace.set(place(a), (perPlace.get(place(a)) ?? 0) + 1);
    const short = (name: string) => name.replace(/\s+International\b/, "").replace(/\s+Airport$/, "").trim();
    labels = new Map(site.airports.map((a) => [a[0],
      `${a[0]} – ${place(a)}${perPlace.get(place(a))! > 1 && a[3] ? ` · ${short(a[3])}` : ""}`]));
    choiceLabels.set(site, labels);
  }
  return labels.get(code) ?? code;
}
export const hourName = (h: number) => `${h % 12 || 12} ${h < 12 ? "am" : "pm"}`;
export const DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];   // BTS DayOfWeek 1 ... 7
export const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
export const lateRule = (s: Site) =>
  `Late = arrived ${s.lateMinutes}+ minutes late, or ${Math.round(100 * s.lateShare)}%+ of the scheduled flight time late, whichever is lower.`;

/** One scale for share late on every page: light = fewer late, dark = more. */
export const SCALE = [
  { upTo: 0.15, color: "#86b6ef", label: "under 15%" },
  { upTo: 0.2, color: "#5598e7", label: "15–20%" },
  { upTo: 0.25, color: "#2a78d6", label: "20–25%" },
  { upTo: 0.3, color: "#1c5cab", label: "25–30%" },
  { upTo: Infinity, color: "#0d366b", label: "30% or more" },
];
export const lateColor = (rate: number) => SCALE.find((s) => rate < s.upTo)!.color;
