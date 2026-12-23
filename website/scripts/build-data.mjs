// Turns the project's CSV tables into small JSON files the website loads.
//   reports/tables/dashboard/*.csv (Ron), data/reference/airports.csv, src/config.py, src/analysis/metrics.py
//   -> public/data/routes.json          every route, per year and airline (counts)
//   -> public/data/origin/<CODE>.json   hours and months of the routes leaving one airport, and typical minutes
//   -> public/data/airports.json        every airport, departing and arriving, per year and airline (counts)
//   -> public/data/time.json            all airports: departure hour x day of week (Travel tips)
//   -> public/data/model.json           the final model's coefficients (models/final_model_coefficients.csv)
//                                       and every airport's daily weather bands (data/reference/weather_daily.csv)
//   -> public/data/cancellations.json   cancellations by month and reason (Travel tips)
// Runs automatically before "npm run dev" and "npm run build".

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const site = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const root = path.resolve(site, "..");
const out = path.join(site, "public", "data");
const read = (file) => fs.readFileSync(path.join(root, file), "utf8");

function csv(file) {
  const text = read(file).replace(/^﻿/, "");
  if (text.includes('"')) throw new Error(`${file}: quoted fields are not supported`);
  const [head, ...lines] = text.trim().split(/\r?\n/);
  const names = head.split(",");
  return lines.map((line) => {
    const values = line.split(",");
    if (values.length !== names.length) throw new Error(`${file}: bad line: ${line}`);
    return Object.fromEntries(names.map((n, i) => [n, values[i]]));
  });
}

/** A Python list setting, e.g. FLIGHT_LENGTH_BANDS = [0, 60, 120] -> [0, 60, 120]. */
function listSetting(file, name) {
  const match = read(file).match(new RegExp(`^${name}\\s*=\\s*(\\[.*\\])`, "m"));
  if (!match) throw new Error(`${name} not found in ${file}`);
  return JSON.parse(match[1].replace(/\(/g, "[").replace(/\)/g, "]"));
}

function setting(file, name) {
  const match = read(file).match(new RegExp(`^${name}\\s*=\\s*([\\d.]+)`, "m"));
  if (!match) throw new Error(`${name} not found in ${file}`);
  return Number(match[1]);
}

const tables = "reports/tables/dashboard";
const route = csv(`${tables}/route.csv`);
const airports = csv("data/reference/airports.csv");
const airlines = [...new Set(route.map((r) => r.Reporting_Airline))].sort();
const years = [...new Set(route.map((r) => Number(r.Year)))].sort();
const codes = [...new Set(route.flatMap((r) => [r.Origin, r.Dest]))].sort();
const place = Object.fromEntries(airports.map((a) => [a.code, a]));
const airlineIndex = new Map(airlines.map((a, i) => [a, i]));
const codeIndex = new Map(codes.map((c, i) => [c, i]));
const counts = (r) => [r.scheduled, r.cancelled, r.completed, r.late].map(Number);

fs.rmSync(out, { recursive: true, force: true });
for (const dir of ["origin"]) fs.mkdirSync(path.join(out, dir), { recursive: true });

fs.writeFileSync(path.join(out, "routes.json"), JSON.stringify({
  lateMinutes: setting("src/config.py", "DELAY_THRESHOLD_MIN"),
  lateShare: setting("src/config.py", "LATE_SHARE"),
  minFlights: setting("src/analysis/metrics.py", "MIN_FLIGHTS"),
  years,
  airlines,
  // [code, city, state, airport name, latitude, longitude]
  airports: codes.map((c) => [c, place[c]?.city ?? "", place[c]?.state ?? "", place[c]?.name ?? "",
    place[c]?.latitude ? Number(place[c].latitude) : null, place[c]?.longitude ? Number(place[c].longitude) : null]),
  // [origin, dest, year, airline, scheduled, cancelled, completed, late] (first four are positions in the lists)
  rows: route.map((r) => [codeIndex.get(r.Origin), codeIndex.get(r.Dest), years.indexOf(Number(r.Year)),
    airlineIndex.get(r.Reporting_Airline), ...counts(r)]),
}));

// One file per origin, so choosing a route downloads a few KB instead of 20 MB
const byOrigin = {};
for (const [key, column, file] of [["hours", "DepHour", "route_hour"], ["months", "Month", "route_month"]]) {
  for (const r of csv(`${tables}/${file}.csv`)) {
    const origin = (byOrigin[r.Origin] ??= { hours: {}, months: {} });
    (origin[key][r.Dest] ??= []).push([Number(r[column]), years.indexOf(Number(r.Year)),
      airlineIndex.get(r.Reporting_Airline), ...counts(r)]);
  }
}
// typical scheduled minutes per destination and airline (page 5), from src/data/dashboard_tables.py
for (const r of csv(`${tables}/route_minutes.csv`)) {
  const origin = (byOrigin[r.Origin] ??= { hours: {}, months: {} });
  ((origin.minutes ??= {})[r.Dest] ??= {})[r.Reporting_Airline] = Number(r.minutes);
}
for (const [code, data] of Object.entries(byOrigin)) {
  fs.writeFileSync(path.join(out, "origin", `${code}.json`), JSON.stringify(data));
}

// Airports: direction 0 = departing (hours are scheduled departure), 1 = arriving (scheduled arrival)
const direction = (r) => ["Departing", "Arriving"].indexOf(r.Direction);
const position = (r) => {
  const i = codeIndex.get(r.Airport);
  if (i === undefined) throw new Error(`Airport ${r.Airport} is not in route.csv`);
  return i;
};
const airportRows = csv(`${tables}/airport.csv`);
fs.writeFileSync(path.join(out, "airports.json"), JSON.stringify(
  // [airport, direction, year, airline, scheduled, cancelled, completed, late]
  airportRows.map((r) => [position(r), direction(r), years.indexOf(Number(r.Year)), airlineIndex.get(r.Reporting_Airline), ...counts(r)])));

// Time of day (Travel tips). grid key = hour * 10 + day of week (1 Monday ... 7 Sunday), all airports added up
// grid: [key, year, airline, scheduled, cancelled, completed, late]
const grid = new Map();
for (const r of csv(`${tables}/hour_day.csv`)) {
  const row = [Number(r.DepHour) * 10 + Number(r.DayOfWeek), years.indexOf(Number(r.Year)), airlineIndex.get(r.Reporting_Airline), ...counts(r)];
  const key = row.slice(0, 3).join();
  const old = grid.get(key);
  if (old) row.forEach((x, i) => { if (i >= 3) old[i] += x; });
  else grid.set(key, row);
}
fs.writeFileSync(path.join(out, "time.json"), JSON.stringify({ grid: [...grid.values()] }));

// Check a flight: the final logistic regression (src/models/logit.py). Each predictor: one coefficient per level,
// 0 for the reference level, and the "infrequent" coefficient for rare or unseen levels (if the model has one).
const terms = {};
let intercept;
for (const r of csv("models/final_model_coefficients.csv")) {
  if (r.predictor === "Intercept") { intercept = Number(r.coef); continue; }
  const t = (terms[r.predictor] ??= { reference: r.reference, levels: {}, infrequent: null });
  if (r.level === "(all infrequent)") t.infrequent = Number(r.coef);
  else t.levels[r.level] = Number(r.coef);
}
// Still flown (as still_flown in the archived prototype, archive/streamlit_dashboard/components/risk.py): the airline scheduled 20+ flights in at least
// one departure hour of the latest year. origin -> dest -> airlines
const MIN_LATEST_YEAR = 20;
const flown = {};
for (const [origin, data] of Object.entries(byOrigin)) {
  for (const [dest, rows] of Object.entries(data.hours)) {
    const perHour = new Map();
    for (const [hour, year, airline, scheduled] of rows) {
      if (year !== years.length - 1) continue;
      const key = `${airline}-${hour}`;
      perHour.set(key, (perHour.get(key) ?? 0) + scheduled);
    }
    const ok = new Set([...perHour].filter(([, n]) => n >= MIN_LATEST_YEAR).map(([key]) => airlines[Number(key.split("-")[0])]));
    if (ok.size) (flown[origin] ??= {})[dest] = [...ok].sort();
  }
}

// Daily weather bands at every airport, for the typical weather of a month when the agent enters no forecast
// (src/models/predict.py typical_weather). One character per day from `start`: code = rain*9 + snow*3 + gusts,
// written as String.fromCharCode(35 + code); a space = no weather that day. The band edges are
// config.WEATHER_BANDS in src/config.py (a value v is in band i when edge_i <= v < edge_i+1).
const WEATHER_EDGES = { precipitation_mm: [0, 0.1, 2.5, 10, 25], snowfall_cm: [0, 0.01, 2], wind_gusts_kmh: [0, 40, 60] };
const band = (value, edges) => edges.filter((e) => Number(value) >= e).length - 1;
const weatherRows = csv("data/reference/weather_daily.csv");
const weatherStart = weatherRows.reduce((a, r) => (r.date < a ? r.date : a), weatherRows[0].date);
const dayIndex = (d) => Math.round((Date.parse(d) - Date.parse(weatherStart)) / 86400000);
const weatherDays = weatherRows.reduce((m, r) => Math.max(m, dayIndex(r.date)), 0) + 1;
const weatherCodes = {};
for (const r of weatherRows) {
  const days = (weatherCodes[r.airport] ??= new Array(weatherDays).fill(" "));
  const code = band(r.precipitation_mm, WEATHER_EDGES.precipitation_mm) * 9
    + band(r.snowfall_cm, WEATHER_EDGES.snowfall_cm) * 3 + band(r.wind_gusts_kmh, WEATHER_EDGES.wind_gusts_kmh);
  days[dayIndex(r.date)] = String.fromCharCode(35 + code);
}
for (const code of Object.keys(weatherCodes)) weatherCodes[code] = weatherCodes[code].join("");

const metrics = JSON.parse(read("models/model_metrics.json"));
const lateMinutes = setting("src/config.py", "DELAY_THRESHOLD_MIN");
const lateShare = setting("src/config.py", "LATE_SHARE");
const currentRule = `${lateMinutes}+ min late, or ${Math.round(100 * lateShare)}%+ of the scheduled flight time late (whichever is lower)`;
fs.writeFileSync(path.join(out, "model.json"), JSON.stringify({
  intercept, terms,
  lengthBands: listSetting("src/config.py", "FLIGHT_LENGTH_BANDS"),
  lengthLabels: listSetting("src/config.py", "FLIGHT_LENGTH_LABELS"),
  riskLabels: listSetting("src/models/predict.py", "RISK_LABELS"),   // [upper limit, label]
  averageLate: metrics.training.late_rate,
  trainYears: metrics.training.years,
  modelRule: metrics.late_rule === currentRule ? null : (metrics.late_rule ?? "unknown"),   // null = same rule as the site
  flown,
  weather: { start: weatherStart, codes: weatherCodes },
}));

// Travel tips: cancellation reasons by month (notebooks/04_delay_causes.ipynb; 2023-2024, all airlines, no filters)
// [month, scheduled, cancelled, share airline, share weather, share air traffic system, share security]
const cancelYears = csv("reports/tables/delay_causes/data_checks.csv")[0].check.match(/\((.*)\)/)?.[1] ?? "";
fs.writeFileSync(path.join(out, "cancellations.json"), JSON.stringify({
  years: cancelYears,
  months: csv("reports/tables/delay_causes/cancellations_by_month.csv").map((r) => [Number(r.Month),
    Number(r.scheduled_flights), Number(r.cancelled_flights),
    ...["Carrier", "Weather", "National Air System", "Security"].map((c) => Number(r[c]))]),
}));

console.log(`Website data: ${route.length} route rows, ${Object.keys(byOrigin).length} origin files, `
  + `${airportRows.length} airport rows, ${grid.size} time rows`);
