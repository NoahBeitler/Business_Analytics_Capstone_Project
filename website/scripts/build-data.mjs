// Turns the project's CSV tables into small JSON files the website loads.
//   reports/tables/dashboard/*.csv (Ron), data/reference/airports.csv, src/config.py, src/analysis/metrics.py
//   -> public/data/routes.json          every route, per year and airline (counts)
//   -> public/data/origin/<CODE>.json   hours and months of the routes leaving one airport
//   -> public/data/airports.json        every airport, departing and arriving, per year and airline (counts)
//   -> public/data/airport/<CODE>.json  one airport's hours, months and delay causes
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
for (const dir of ["origin", "airport"]) fs.mkdirSync(path.join(out, dir), { recursive: true });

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

const byAirport = {};
const forAirport = (r) => (byAirport[r.Airport] ??= { hours: [[], []], months: [[], []], causes: [[], []] });
for (const [key, column, file] of [["hours", "Hour", "airport_hour"], ["months", "Month", "airport_month"]]) {
  for (const r of csv(`${tables}/${file}.csv`)) {
    forAirport(r)[key][direction(r)].push([Number(r[column]), years.indexOf(Number(r.Year)), airlineIndex.get(r.Reporting_Airline), ...counts(r)]);
  }
}
const CAUSES = ["carrier", "late_aircraft", "nas", "weather", "security"];
for (const r of csv(`${tables}/airport_causes.csv`)) {
  // [year, airline, flights 15+ min late, minutes per cause in CAUSES order]
  forAirport(r).causes[direction(r)].push([years.indexOf(Number(r.Year)), airlineIndex.get(r.Reporting_Airline),
    Number(r.late_15min_flights), ...CAUSES.map((c) => Math.round(Number(r[c])))]);
}
for (const [code, data] of Object.entries(byAirport)) {
  fs.writeFileSync(path.join(out, "airport", `${code}.json`), JSON.stringify(data));
}
console.log(`Website data: ${route.length} route rows, ${Object.keys(byOrigin).length} origin files, `
  + `${airportRows.length} airport rows, ${Object.keys(byAirport).length} airport files`);
