// Loading and adding up the counts. Same definitions as summarise() in src/analysis/dashboard_tables.py.

export type Counts = { scheduled: number; cancelled: number; completed: number; late: number };
type RouteRow = [origin: number, dest: number, year: number, airline: number,
  scheduled: number, cancelled: number, completed: number, late: number];
type DetailRow = [key: number, year: number, airline: number,
  scheduled: number, cancelled: number, completed: number, late: number];

export type Site = {
  lateMinutes: number; lateShare: number; minFlights: number;
  years: number[]; airlines: string[];
  airports: [code: string, city: string, state: string, name: string][];
  rows: RouteRow[];
};
export type OriginData = {
  hours: Record<string, DetailRow[]>; months: Record<string, DetailRow[]>;
  minutes?: Record<string, Record<string, number>>;   // dest -> airline -> typical scheduled minutes
};
export type AirportRow = [airport: number, direction: number, year: number, airline: number,
  scheduled: number, cancelled: number, completed: number, late: number];
/** Travel tips. grid key = hour * 10 + day of week (1 Monday ... 7 Sunday), all airports. */
export type TimeData = { grid: DetailRow[] };
export type Route = Counts & { from: string; to: string };

export const MIN_BAR = 30;   // fewer arrivals than this is too few to draw a bar

const AIRLINES: Record<string, string> = {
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
export const loadModel = () => cached<Model>("model.json");
export const loadTime = () => cached<TimeData>("time.json");

const empty = (): Counts => ({ scheduled: 0, cancelled: 0, completed: 0, late: 0 });

/** Add up every route (and the total) over all years and airlines. */
export function addUpRoutes(site: Site): { routes: Route[]; total: Counts } {
  const routes = new Map<number, Route>();
  const total = empty();
  for (const [o, d, , , scheduled, cancelled, completed, late] of site.rows) {
    const key = o * 10000 + d;
    let r = routes.get(key);
    if (!r) routes.set(key, (r = { from: site.airports[o][0], to: site.airports[d][0], ...empty() }));
    for (const c of [r, total]) {
      c.scheduled += scheduled; c.cancelled += cancelled; c.completed += completed; c.late += late;
    }
  }
  return { routes: [...routes.values()], total };
}

type Airport = Counts & { code: string };

/** Add up every airport (and the total) for one direction (0 departing, 1 arriving). */
export function addUpAirports(rows: AirportRow[], site: Site, direction: number) {
  const airports = new Map<number, Airport>();
  const total = empty();
  for (const [i, d, , , scheduled, cancelled, completed, late] of rows) {
    if (d !== direction) continue;
    let r = airports.get(i);
    if (!r) airports.set(i, (r = { code: site.airports[i][0], ...empty() }));
    for (const c of [r, total]) {
      c.scheduled += scheduled; c.cancelled += cancelled; c.completed += completed; c.late += late;
    }
  }
  return { airports: [...airports.values()], total };
}

/** Every airline's counts, over all routes and years. */
export function addUpAirlines(site: Site): Map<string, Counts> {
  const result = new Map<string, Counts>();
  for (const [, , , a, scheduled, cancelled, completed, late] of site.rows) {
    const code = site.airlines[a];
    let c = result.get(code);
    if (!c) result.set(code, (c = empty()));
    c.scheduled += scheduled; c.cancelled += cancelled; c.completed += completed; c.late += late;
  }
  return result;
}

/** Cancellation reasons (BTS codes A-D) in cancellations.json order: blue for the airline, grays for outside causes. */
export const CANCEL_REASONS = [
  { short: "Airline", color: "#0d366b" },
  { short: "Weather", color: "#5d6b78" },
  { short: "Air traffic", color: "#a5b1bd" },
  { short: "Security", color: "#d4dbe2" },
];
export type Cancellations = { years: string; months: [month: number, scheduled: number, cancelled: number, ...shares: number[]][] };
export const loadCancellations = () => cached<Cancellations>("cancellations.json");

/** The final logistic regression, written by scripts/build-data.mjs from models/final_model_coefficients.csv. */
export type Model = {
  intercept: number;
  terms: Record<string, { reference: string; levels: Record<string, number>; infrequent: number | null }>;
  lengthBands: number[]; lengthLabels: string[];
  riskLabels: [limit: number, label: string][];
  averageLate: number; trainYears: number[];
  modelRule: string | null;   // the model's late rule when it differs from the site's, else null
  flown: Record<string, Record<string, string[]>>;   // routes still flown: origin -> dest -> airlines
  weather?: { start: string; codes: Record<string, string> };   // daily weather bands per airport (build-data.mjs)
};
export type Flight = { airline: string; origin: string; dest: string; date: string; hour: number; minutes: number;
  weather?: Record<string, string> };   // e.g. { OriginRain: "heavy" }; weather not given = typical for the month

/** The weather bands the model uses (config.WEATHER_BANDS in src/config.py); the first is a fair day. */
export const WEATHER_BANDS: Record<string, { label: string; levels: string[]; note: string }> = {
  Rain: { label: "Rain", levels: ["none", "light", "moderate", "heavy", "very heavy"], note: "mm in the day: under 0.1 / 2.5 / 10 / 25 / 25+" },
  Snow: { label: "Snow", levels: ["none", "some", "heavy"], note: "cm in the day: 0 / under 2 / 2+" },
  Gusts: { label: "Wind", levels: ["calm", "windy", "very windy"], note: "strongest gust, km/h: under 40 / 40–60 / 60+" },
};

/** The model's predictors for one planned flight, as src/models/predict.py model_input() makes them. */
function predictors(model: Model, f: Flight): Record<string, string> {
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

const WEATHER_KEYS = ["OriginRain", "OriginSnow", "OriginGusts", "DestRain", "DestSnow", "DestGusts"];

const typicalCache = new Map<string, Record<string, string>[]>();
/** Every past day of the flight's month with weather at both airports, as the 6 weather predictors
 *  (src/models/predict.py typical_weather). Empty when either airport has no weather data. */
function typicalWeather(model: Model, origin: string, dest: string, month: number): Record<string, string>[] {
  const key = `${origin}-${dest}-${month}`;
  const hit = typicalCache.get(key);
  if (hit) return hit;
  const o = model.weather?.codes[origin], d = model.weather?.codes[dest];
  const days: Record<string, string>[] = [];
  if (o && d && model.weather) {
    const start = Date.parse(model.weather.start);
    const decode = (c: string, end: string) => {
      const code = c.charCodeAt(0) - 35;
      return { [`${end}Rain`]: WEATHER_BANDS.Rain.levels[Math.floor(code / 9)],
               [`${end}Snow`]: WEATHER_BANDS.Snow.levels[Math.floor(code / 3) % 3],
               [`${end}Gusts`]: WEATHER_BANDS.Gusts.levels[code % 3] };
    };
    for (let i = 0; i < Math.min(o.length, d.length); i++) {
      if (o[i] === " " || d[i] === " " || new Date(start + i * 86400000).getUTCMonth() + 1 !== month) continue;
      days.push({ ...decode(o[i], "Origin"), ...decode(d[i], "Dest") });
    }
  }
  typicalCache.set(key, days);
  return days;
}

function chanceFor(model: Model, values: Record<string, string>): number {
  let z = model.intercept;
  for (const [name, value] of Object.entries(values)) {
    const t = model.terms[name];
    if (!t || value === t.reference) continue;
    z += t.levels[value] ?? t.infrequent ?? 0;
  }
  return 1 / (1 + Math.exp(-z));
}

/** Chance of arriving late. Reference level = 0; a level without its own coefficient is "infrequent".
 *  Weather not given is the typical weather for that route and month: the chance is averaged over every
 *  past day of that month with each day's real weather at both airports (a fair day if there is none). */
export function chanceLate(model: Model, f: Flight): number {
  const values = predictors(model, f);
  const given = f.weather ?? {};
  if (WEATHER_KEYS.every((k) => k in given)) return chanceFor(model, values);
  const days = typicalWeather(model, f.origin, f.dest, Number(values.Month));
  if (!days.length) return chanceFor(model, values);
  return days.reduce((sum, day) => sum + chanceFor(model, { ...values, ...day, ...given }), 0) / days.length;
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

/** Add up the rows of each key over all years and airlines: key -> counts. */
export function addUpDetail(rows: DetailRow[]): Map<number, Counts> {
  const result = new Map<number, Counts>();
  for (const [key, , , scheduled, cancelled, completed, late] of rows) {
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
const choiceLabels = new WeakMap<Site, Map<string, string>>();
/** Dropdown label for an airport: "DCA – Washington, VA". When a city has more than one airport
 *  (DCA and IAD, JFK and LGA, ORD and MDW, ...) a short airport name is added so agents can tell them apart:
 *  "DCA – Washington, VA · Ronald Reagan Washington National". */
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
export const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
export const lateRule = (s: Site) =>
  `Late = arrived ${s.lateMinutes}+ minutes late, or ${Math.round(100 * s.lateShare)}%+ of the scheduled flight time late, whichever is lower.`;

/** One scale for share late on every page: light = fewer late, dark = more. */
const SCALE = [
  { upTo: 0.15, color: "#86b6ef" },
  { upTo: 0.2, color: "#5598e7" },
  { upTo: 0.25, color: "#2a78d6" },
  { upTo: 0.3, color: "#1c5cab" },
  { upTo: Infinity, color: "#0d366b" },
];
export const lateColor = (rate: number) => SCALE.find((s) => rate < s.upTo)!.color;
