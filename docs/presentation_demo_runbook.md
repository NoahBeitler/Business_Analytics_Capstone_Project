# Presentation & Live Demo Runbook — updated Dec 24 for a 10-minute slot

For the **10-minute** final presentation (Monday, Dec 28). Deck:
`reports/presentation/Flight_Delay_Guide_Business_Pitch.pptx` (20 slides;
1–14 main, 15–19 Q&A backup slides (**hidden**: skipped in the slideshow and left out of the PDF), 20 use of generative AI;
speaker notes are on every slide; word-for-word scripts per person are in
`docs/presentation_scripts.md`). Dashboard:
https://business-analytics-capstone-project.vercel.app (two pages:
Check a flight, Travel tips). The professor wants the actual dashboard
shown running, so the demo gets a full quarter of the talk.

**What changes for 10 minutes:** slide 12 is skipped (the live demo shows
the same thing; it stays as the backup), the demo is cut to three changes
plus a glance at Travel tips, and each person speaks for about 2½ minutes, and the Q&A slides 15–19 are hidden unless
asked. Everyone gets about 40 seconds per slide: one point each, no lists.

## Who says what (2½ minutes each)

| Person | Owns | Slides | Time |
|---|---|---|---|
| Ron (lead) | Opening, problem, idea, what we found; keeps time | 1–3, 6–7 | 2:30 |
| Kobi (data) | Data sources, late definition, who pays and the ask (close) | 4–5, 14 | 2:30 |
| Nadav (modeling lead) | Model, testing, proof, limits | 8–10, 13 | 2:30 |
| Noach (lead developer) | Live demo at the keyboard, narrating it himself | 11, then the demo (12 only if the site fails) | 2:30 |
| Everyone | Q&A: answer your own part first (hidden slides 15–19 are the backup; 20 is the AI-use statement) | 15–20 | |

Rule for Q&A: the person whose work it is answers first, in one or two
sentences, then stops. Nadav adds only if the answer is incomplete.
Nobody bluffs a number — every number below is in the report.

**Showing a hidden Q&A slide:** during the slideshow, type its number and press Enter (15 = why our late rule,
16 = is weather cheating, 17 = is 0.675 useful, 18 = why 32%, 19 = overfitting). Press Esc or type 14 and Enter to
go back. If nobody asks, the slides never appear.

## Timing (10 minutes, then Q&A)

| Time | Who | Slides | Say this (one point per slide) |
|---|---|---|---|
| 0:00–1:15 | Ron | 1–3 | "We help a travel agency steer customers to flights less likely to be late." One in four flights is late (24.4% in 2025), and the customer blames whoever sold the ticket. Our idea: score every flight Low / Medium / High before booking, with a reason. |
| 1:15–2:45 | Kobi | 4–5 | 20.9 million real U.S. flights, 2023–2025, from the government (BTS), plus daily rain, snow and wind at both airports (Open-Meteo). Late = 15+ minutes, or 10% of the flight time, whichever is lower: 6 minutes counts on a 1-hour flight. |
| 2:45–4:00 | Ron | 6–7 | Time of day matters most: 10–11% late at 5–6 am vs 32–33% at 7–8 pm, because delays pile up through the day. Weather is second: it lifts the score from 0.639 to 0.675. |
| 4:00–5:45 | Nadav | 8–10 | Logistic regression, 13 predictors all known before takeoff, explainable as odds. Trained on 2023–2024, tested once on 2025, a year it never saw. The riskiest tenth was late 50.6% of the time, the safest 10.2%: a 5× difference. |
| 5:45–8:15 | Noach | 11 + live demo | See the demo script below. |
| 8:15–9:00 | Nadav | 13 | It ranks risk; it does not guarantee any single flight. 0.675 is with real weather (near departure); 0.639 at booking. It does not predict cancellations. |
| 9:00–10:00 | Kobi | 14 | Travel agencies first: they get blamed for late flights. Our ask: pilot it on real bookings with 3–5 agencies. Close: "The dashboard, white paper, report and code are all in the email we sent you." |

Ron keeps time with a hand signal at **5:45** (demo starts) and **8:15**
(demo must end).

## Live demo script (Noach clicks and narrates, 2½ minutes)

**Before the talk:** open the site in a fresh tab on the presenting laptop.
Set it up so the screen matches slide 12: From **ATL**, To **BOS**, airline
**Delta**, date **July 4, 2027**, time **5:30 pm**. Open **More options**.
It has weather boxes for **both** airports: set only **Atlanta's** (the first
three) to rain **none**, snow **none**, wind **calm**, and leave **Boston's** on
"typical for the month". Leave the page there. (Setting Boston to fair too
gives 30% Medium instead of 35% High.) Check the
numbers below appear; if not, use whatever the screen shows.

1. **The risky flight (45 sec).** At 5:30 pm, fair weather the page shows
   about **35%, High**. Point at the chance, the risk label and the
   points vs. the average flight, then read the "What to suggest" box
   (it suggests leaving around 7 am: 16%).
2. **The safer hour (45 sec).** Change the time to **6:00 am**: about
   **13%, Low**. "Same flight, same airline: the schedule itself carries
   the risk. This is advice an agent can give at booking."
3. **The weather recheck (45 sec).** Back to **5:30 pm**, set Atlanta's rain
   **heavy** and wind **windy**: about **49%, High**. "Close to departure
   we recheck with the forecast; this is when the agent warns the customer
   and offers the morning flight."
4. **Travel tips (15 sec, skip if past 8:00).** Click Travel tips: "the
   customer sees only what they can act on — the hour, the airline, the
   worst cancellation months."

Expected numbers (checked on the live site Dec 24): 6:00 am fair 13% Low;
1:00 pm fair 27% Medium; 5:30 pm fair 35% High; 5:30 pm heavy rain +
windy 49% High (all with Atlanta's weather set and Boston's on "typical"). Slide 12
shows the 6 am, 1 pm and 5:30 pm storm rows; slide 11 has a screenshot of the 5:30 pm
fair-weather screen.

## Backup if the site or network fails

In order; do not debug in front of the room for more than ~20 seconds.

1. **Refresh once.** The page shows a plain "couldn't load, refresh"
   notice if the model or data fails; one refresh fixes most cases.
2. **Slide 12.** It has the three-answer example (ATL → BOS, July 4: 13% Low,
   27% Medium, 49% High). Present from it and say the site is live at the URL on slide 11.
   Slide 11 has screenshots of both pages (the demo flight at 5:30 pm, 35% High, and
   Travel tips), so you can point at them while talking through the demo.
3. **Local copy.** Before the talk, Noach saves the built site (or at
   minimum screenshots of both pages at the demo settings) on the
   presenting laptop, plus the deck as PDF. The model runs in the browser
   from published coefficients, so a saved copy scores flights offline.
4. **Phone hotspot** as the network fallback; the professor email already
   contains the dashboard, repo, white paper, report, and presentation
   links, so he can open it himself either way.

## Rehearsal checklist (at least twice, timed with a stopwatch)

- [ ] Full run in **10 minutes** with the demo clicks above; Ron signals at
      5:45 and 8:15; each person checks they stay near 2½ minutes. If over time, cut words, not the demo.
- [ ] Each person says their part without notes; anyone unsure about a
      number checks the report or Q&A appendix now, not on the day.
- [ ] Demo rehearsed on the presenting laptop and projector; site
      pre-loaded with the demo flight, deck PDF and screenshots saved locally.
- [ ] Appendix 15–20: each question assigned an owner (Kobi: 15;
      Ron: 16; Nadav: 17–20, including the slide 20 AI-use statement;
      Noach: reproducibility/code questions).
- [ ] Professor email sent by Nadav before the presentation (draft in
      `docs/final_submission_requirements.md`).
