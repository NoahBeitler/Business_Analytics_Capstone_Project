# Presentation & Live Demo Runbook — updated Dec 22

For the 15–20 minute final presentation. Deck:
`reports/presentation/Flight_Delay_Guide_Business_Pitch.pptx` (20 slides;
1–14 main, 15–19 professor Q&A appendix, 20 use of generative AI;
speaker notes are on every slide). Dashboard:
https://business-analytics-capstone-project.vercel.app (two pages:
Check a flight, Travel tips). The professor wants the actual dashboard
shown running, not just slides about it — the demo below is built into
the timing, not added at the end.

## Who says what

| Person | Owns | Slides |
|---|---|---|
| Ron (lead) | Opening, problem, idea, findings, close; keeps time; hands off | 1–3, 6–7, 14 |
| Kobi (data) | Data sources, late definition, cleaning | 4–5 |
| Nadav (modeling lead) | Model choice, testing, proof, limits | 8–10, 13 |
| Noach (lead developer) | Live demo at the keyboard; reproducibility if asked | 11–12 (demo), white paper |
| Everyone | Q&A: answer your own part first (appendix 15–20 is the backup; 20 is the AI-use statement) | 15–20 |

Rule for Q&A: the person whose work it is answers first, in one or two
sentences, then stops. Nadav adds only if the answer is incomplete.
Nobody bluffs a number — every number below is in the report.

## Timing (about 15 minutes + Q&A)

| Min | Who | What |
|---|---|---|
| 0–1 | Ron | Slide 1: Flight Delay Guide, one sentence — "We predict which flights arrive late, from the schedule and the weather, so a travel agency can steer customers to safer flights." |
| 2–4 | Kobi | Slides 4–5: BTS + Open-Meteo, 20,928,579 flights 2023–2025; cleaning removed 0 flights (cancelled/diverted kept and labelled, excluded only at the model stage: 340,445); late = 15+ min or 10%+ of scheduled time, whichever is lower; nothing known after departure is a predictor. |
| 6–8 | Nadav | Slides 8–9: logistic regression, 13 predictors (7 schedule + 6 weather), trees tested and slightly better on AUC but kept out for interpretable odds ratios; fit 2023, compare 2024, test once on 2025 — split by time, not shuffled. |
| 1–2 | Ron | Slides 2–3, 6–7: one in four flights late, delays cascade through the day, risk is visible in the schedule hours before takeoff; product = score at booking, recheck with the forecast before takeoff. |
| 9–12 | Noach (demo) | Slides 11–12 as the frame, then the live demo below. Ron narrates the customer story, Noach clicks. |
| 12–14 | Nadav | Slides 10, 13: 2025 holdout AUC 0.675 with weather vs. 0.639 schedule-only; riskiest tenth 50.6% late vs. safest 10.2%; honest limits (actual-weather training = near-departure number; ranks risk, does not predict fate; late arrivals only, not cancellations). |
| 14–15 | Ron | Slide 14: agencies first, pilot in 3–5 agencies for one season, the ask. Close by naming the deliverables: live dashboard, white paper, final report, code — links already emailed to the professor. |
| 15+ | All | Q&A with appendix slides 15–20 ready (why not BTS 15 min; is weather leakage; is 0.675 useful; why flag at 32% / F0.5; overfit / why split by year; slide 20: use of generative AI). |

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

Slide 12 matches the live site (updated Dec 24): Delta ATL → BOS, date **July 4, 2027**, with More options set to
rain none, snow none, wind calm ("fair weather"): **6:00 am → 13% Low**, **1:00 pm → 27% Medium**; then 5:30 pm with
rain heavy and wind windy → **49% High**. To make the screen match the slide, set that date and those inputs. With the
page's default date (two weeks out) and "typical for the month" weather, the numbers differ: say "same pattern, today's date".

## Backup if the site or network fails

In order; do not debug in front of the room for more than ~20 seconds.

1. **Refresh once.** The page shows a plain "couldn't load, refresh"
   notice if the model or data fails; one refresh fixes most cases.
2. **Slide 12.** It has the three-answer example (ATL → BOS: 13.2%, 30.3%,
   45.1%). Present from it and say the site is live at the URL on slide 11.
   The deck has no screenshots of the site, so step 3 matters.
3. **Local copy.** Before the talk, Noach saves the built site (or at
   minimum screenshots of both pages at the demo settings) on the
   presenting laptop, plus the deck as PDF. The model runs in the browser
   from published coefficients, so a saved copy scores flights offline.
4. **Phone hotspot** as the network fallback; the professor email already
   contains the dashboard, repo, white paper, report, and presentation
   links, so he can open it himself either way.

## Rehearsal checklist (once, together, timed)

- [ ] Full run at about 15 minutes with the demo clicks above; Ron calls time at
      minutes 7, 13, and 15.
- [ ] Each person says their part without notes; anyone unsure about a
      number checks the report/Q&A appendix now, not on the day.
- [ ] Demo rehearsed on the presenting laptop and projector resolution;
      site pre-loaded, deck PDF and screenshots saved locally.
- [ ] Decide the demo date (default two-weeks-out vs. July 3, 2026 to
      match slide 12) and write the expected percentages here after
      rehearsal: ______% (5:30 pm fair), ______% (7 am), ______% (weather).
- [ ] Appendix 15–20: each question assigned an owner (Kobi: 15;
      Ron: 16; Nadav: 17–20, including the slide 20 AI-use statement;
      Noach: reproducibility/code questions).
- [ ] Professor email sent by Nadav before the presentation (draft in
      `docs/final_submission_requirements.md`).
