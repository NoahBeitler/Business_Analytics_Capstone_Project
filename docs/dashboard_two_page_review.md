# Two-Page Dashboard Review — Kobi, 2026-12-21

Review of the Dec 21 simplification (professor's request: keep only what is
useful to the customer), answering the open TODO item "Ron and Kobi: look over
the two pages and say if something important is missing." Reviewed
`website/src/pages/CheckFlightPage.tsx`, `website/src/pages/TipsPage.tsx`,
`website/src/main.tsx`, `website/src/data.ts`, and the live site
(https://business-analytics-capstone-project.vercel.app, loads, HTTP 200;
it is a JavaScript app, so the check was code + live data files, not a
visual click-through).

## Verdict

**Nothing important is missing for a travel-agency customer or for the
professor demo. Ship it as is.** The two pages keep every number a customer
can act on and drop the analysis-only views, which still live in the
notebooks and the final report.

What survived the cut, and where:

- **Check a flight** (home): the model's late chance, risk label, and points
  vs. the average flight; a "What to suggest" box (safer hour on the same
  airline, a better airline on the route, worst-month warning); the route's
  own history (past late rate overall and at the chosen hour, worst months,
  cancellation share vs. average, airport warnings when an endpoint is
  clearly worse than average); risk by departure hour with past rates; and
  the other airlines on the route, safest first. This folds in the old
  Routes, Airports, and Delay risk pages where they matter — per route,
  not as network-wide rankings.
- **Travel tips**: late share by departure hour (old Time of day page),
  airlines ranked by late share, and cancellations by month and reason
  (the cancellation half of my old Delay reasons page).
- Old links still work: `/risk?from=…&to=…` lands on the home page with the
  route kept, `/time` and `/reasons` redirect to Travel tips, anything else
  falls back to the home page. No dead links to removed pages in the code.

## What was removed, and whether it matters

- **Route/airport rankings, map, route table, hour×weekday heatmap:** not
  customer-actionable. A customer asks about *their* flight, which Check a
  flight answers with the route's own history. Fine to lose.
- **Delay-cause breakdown for late arrivals** (airline vs. late aircraft vs.
  air traffic vs. weather vs. security — the main chart on my old page 4):
  the one real loss. It explains *why* flights are late, but a customer
  cannot act on it, and the professor asked for customer-useful only. The
  cancellation-reason breakdown is still on Travel tips, and the full cause
  analysis is in `notebooks/04_delay_causes.ipynb` and the report's EDA /
  delay-cause section, so it can be shown from there if he asks. Acceptable.
- **Year/airline filters:** everything is now 2023–2025 pooled. A customer
  does not need them; the only cost is that a recent trend (e.g. an airline
  getting worse in 2025) is averaged away. Acceptable for the demo; worth
  knowing if asked.
- **Day-of-week pattern:** the model uses weekday, but no page shows it (the
  heatmap is gone). Minor: "fly Tuesday instead of Friday" is advice an
  agent could give. Not worth a third page; mention it as a known limit if
  asked.

## Checks that passed

- Live data reconciles exactly with the report: `routes.json` sums to
  20,928,579 scheduled, 287,134 cancelled, 20,588,134 completed
  (2023–2025), matching the cleaning audit.
- The model file is the final model: 13 predictors (7 schedule + 6 weather),
  trained 2023–2024, `modelRule` is null (no stale-definition warning),
  risk labels Low < 15%, Medium < 32.0%, High above — the Medium/High line
  is the team's F0.5 cut-off 0.320.
- Sample flight behaves sensibly: ATL–BOS on Delta, fair weather, January
  weekday — about 6% late at 6 am, 12% at noon, 19% at 5 pm. The
  safer-hour suggestion only appears when another hour the airline actually
  flies (20+ flights in that hour in 2025) is 2+ points safer, and route /
  month / airport callouts require 30+ past flights and a 2+ point gap, so
  the page does not dress up noise as advice.
- Honest limits are on the page: "How to read this" states the late
  definition, that blank weather means typical weather for the route and month unless a forecast is added, and
  that the model ranks risk, does not know air traffic or the incoming
  plane, and covers late arrivals only, not cancellations.

## Minor issues found (none block the demo)

1. **Two slightly different "averages."** Check a flight compares against
   the average *training* flight (23.0%, 2023–2024); Travel tips' gray line
   is the all-years late rate (23.5%, 2023–2025). Both are labeled, but a
   sharp professor could ask why they differ. One-sentence answer: training
   years vs. all years.
2. **Travel tips lead count.** "Three patterns from 20,588,134 U.S. flights"
   counts completed arrivals, not scheduled flights (20,928,579). The
   airline chart itself correctly says "arrivals." Wording only.
3. **Cancellation years.** The cancellation chart is 2023–2024 (delay-cause
   data), while the rest of the site is 2023–2025. It is disclosed under
   the chart ("2023–2024, all airlines"), just not in the tip text above
   it. Know it before presenting.
4. **Edge-case notice bug.** If a shared link has only an invalid airline
   (e.g. `/?airline=XX`), the "wasn't flown regularly" notice prints
   "undefined–?" for the route. Cosmetic; normal use never hits it.
5. **Past dates accepted.** The date picker allows a date in the past; the
   model only uses month and weekday, so the number is still meaningful,
   but the demo should use a future date.
6. **Other-airlines table uses one flight time** (the chosen airline's
   typical minutes) for every airline. Flight-length bands are coarse, so
   this almost never changes a band; noted for honesty.

## Bottom line

The simplification does what the professor asked: a customer (or the
professor, live) gets a risk number, a safer alternative, and three
general tips, with the analysis one click away in the report instead of on
the site. My page 4's cancellation content survived on Travel tips; the
late-arrival cause breakdown is the only substantive cut, and it is covered
in the report. No changes needed before the presentation.
