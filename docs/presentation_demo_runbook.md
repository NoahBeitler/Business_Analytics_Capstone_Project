# Presentation & Live Demo Runbook — Dec 21

For the 15–20 minute final presentation. Deck:
`reports/presentation/Flight_Delay_Guide_Business_Pitch.pptx` (25 slides;
1–18 main, 19–23 professor Q&A appendix, 24–25 data-source appendix;
speaker notes are on every slide). Dashboard:
https://business-analytics-capstone-project.vercel.app (two pages:
Check a flight, Travel tips). The professor wants the actual dashboard
shown running, not just slides about it — the demo below is built into
the timing, not added at the end.

## Who says what

| Person | Owns | Slides |
|---|---|---|
| Ron (lead) | Opening, problem, product, close; keeps time; hands off | 1, 6–9, 15–18 |
| Kobi (data) | Sources, cleaning, late definition, leakage guard | 2–3 (+ 24–25 if asked) |
| Nadav (modeling lead) | Model choice, validation, proof, limits | 4–5, 12–14 |
| Noach (lead developer) | Live demo at the keyboard; reproducibility if asked | 10–11 (demo), white paper |
| Everyone | Q&A: answer your own part first (appendix 19–23 is the backup) | 19–23 |

Rule for Q&A: the person whose work it is answers first, in one or two
sentences, then stops. Nadav adds only if the answer is incomplete.
Nobody bluffs a number — every number below is in the report.

## Timing (18 minutes + Q&A; cut to 15 by trimming slides 15–17)

| Min | Who | What |
|---|---|---|
| 0–1 | Ron | Slide 1: Flight Delay Guide, one sentence — "We predict which flights arrive late, from the schedule and the weather, so a travel agency can steer customers to safer flights." |
| 1–4 | Kobi | Slides 2–3: BTS + Open-Meteo, 20,928,579 flights 2023–2025; cleaning removed 0 flights (cancelled/diverted kept and labelled, excluded only at the model stage: 340,445); late = 15+ min or 10%+ of scheduled time, whichever is lower; nothing known after departure is a predictor. |
| 4–7 | Nadav | Slides 4–5: logistic regression, 13 predictors (7 schedule + 6 weather), trees tested and slightly better on AUC but kept out for interpretable odds ratios; fit 2023, compare 2024, test once on 2025 — split by time, not shuffled. |
| 7–9 | Ron | Slides 6–9: one in four flights late, delays cascade through the day, risk is visible in the schedule hours before takeoff; product = score at booking, recheck with the forecast before takeoff. |
| 9–13 | Noach (demo) | Slides 10–11 as the frame, then the live demo below. Ron narrates the customer story, Noach clicks. |
| 13–15 | Nadav | Slides 12–14: 2025 holdout AUC 0.675 with weather vs. 0.639 schedule-only; riskiest tenth 50.6% late vs. safest 10.2%; honest limits (actual-weather training = near-departure number; ranks risk, does not predict fate; late arrivals only, not cancellations). |
| 15–18 | Ron | Slides 15–18: agencies first, pilot in 3–5 agencies for one season, the ask. Close by naming the deliverables: live dashboard, white paper, final report, code — links already emailed to the professor. |
| 18+ | All | Q&A with appendix slides 19–23 ready (why not BTS 15 min; is weather leakage; is 0.675 useful; why flag at 32% / F0.5; overfit / why split by year). |

## Live demo script (Noach clicks, Ron narrates, ~4 minutes)

Before the talk: open the site in a fresh tab, leave it on Check a flight.
The page defaults to ATL → BOS, Delta, 5:30 pm, date two weeks out — that
is the demo flight; do not change the route live.

1. **The risky flight (1 min).** Point at the three cards: chance of
   arriving late, risk label, points vs. the average flight. Say the late
   definition out loud once ("15 minutes or 10% of the flight time,
   whichever is lower — for this flight, about 15 minutes"). Read the
   "What to suggest" box.
2. **The safer hour (1 min).** Change Scheduled departure from 5:30 pm to
   7:00 am. The chance drops by roughly half. "Same flight, same airline —
   the schedule itself carries the risk. This is the advice an agent can
   give at booking." Scroll to Risk by departure hour to show the climb
   through the day, and This route for the route's own past late rate and
   cancellation share.
3. **The other airlines (30 sec).** Scroll to Other airlines on this route:
   every airline at its departure closest to yours, safest first, with its
   safest hour and past late rate. Click one airline name to show the page
   re-scores instantly.
4. **The weather recheck (1 min).** Back to 5:30 pm. Open More options and
   set Rain at ATL to "heavy" and Wind at ATL to "very windy." The chance
   jumps into High. "At booking we use the schedule; close to departure we
   recheck with the forecast — that is where the weather predictors earn
   their keep." Reset both to "typical for the month" (the default: with no forecast the page averages the usual weather for that route and month).
5. **Travel tips (30 sec).** Click Travel tips. Three tips only: book
   early (late share by hour), airlines differ (ranked bars), backup plan
   in the worst cancellation months (by month and reason). "Everything
   else we found is in the report; the customer sees only what they can
   act on — that was the simplification you asked for."

Numbers will differ from slide 11 (13.2% / 30.3% / 45.1%): that slide is a
fixed scenario (Delta ATL → BOS, Friday July 4). The live page defaults to
a date two weeks out, so say "same pattern, today's date" and read the
live numbers, or set the date to Friday, July 3, 2026 in rehearsal if the
team wants the slide and the screen to match. Do not promise the slide's
exact percentages live.

## Backup if the site or network fails

In order; do not debug in front of the room for more than ~20 seconds.

1. **Refresh once.** The page shows a plain "couldn't load, refresh"
   notice if the model or data fails; one refresh fixes most cases.
2. **Slide 10 screenshot.** The deck already contains a screenshot of the
   live Check a flight page (ATL → BOS) and slide 11 has the three-answer
   scenario. Present from those and say the site is live at the URL on
   slide 10.
3. **Local copy.** Before the talk, Noach saves the built site (or at
   minimum screenshots of both pages at the demo settings) on the
   presenting laptop, plus the deck as PDF. The model runs in the browser
   from published coefficients, so a saved copy scores flights offline.
4. **Phone hotspot** as the network fallback; the professor email already
   contains the dashboard, repo, white paper, report, and presentation
   links, so he can open it himself either way.

## Rehearsal checklist (once, together, timed)

- [ ] Full run at 18 minutes with the demo clicks above; Ron calls time at
      minutes 7, 13, and 15.
- [ ] Each person says their part without notes; anyone unsure about a
      number checks the report/Q&A appendix now, not on the day.
- [ ] Demo rehearsed on the presenting laptop and projector resolution;
      site pre-loaded, deck PDF and screenshots saved locally.
- [ ] Decide the demo date (default two-weeks-out vs. July 3, 2026 to
      match slide 11) and write the expected percentages here after
      rehearsal: ______% (5:30 pm fair), ______% (7 am), ______% (weather).
- [ ] Appendix Q&A 19–23: each question assigned an owner (Kobi: 19;
      Ron: 20; Nadav: 21–23; Noach: reproducibility/code questions).
- [ ] Professor email sent by Nadav before the presentation (draft in
      `docs/final_submission_requirements.md`).
