# Presentation Scripts — 10 minutes, Monday Dec 28

**Written:** 2026-12-24 by Nadav (drafted with Claude Code). One script per person, each about 2½ minutes when
spoken at a normal pace (about 300 words). Each person presents the part of the project they did. Timing and the
demo set-up are in `docs/presentation_demo_runbook.md`; the slides are
`reports/presentation/Flight_Delay_Guide_Business_Pitch.pptx`.

Learn the ideas, not the exact words: say it in your own way, but keep the numbers exactly as written (every number
here is in the final report). Lines in *italics* are actions, not words to say.

| Person | Their work in the project | Slides | Time |
|---|---|---|---|
| Ron | Analysis and visualization: the EDA, delay causes, the weather predictors | 1–3, 6–7 | 0:00–1:15, 2:45–4:00 |
| Kobi | Data and cleaning: the data sources, the cleaning rules, the late rule; built the deck | 4–5, 14 | 1:15–2:45, 9:00–10:00 |
| Nadav | Modeling lead: the model, the testing, the results | 8–10, 13 | 4:00–5:45, 8:15–9:00 |
| Noach | Lead developer: the code and the dashboard | 11 + live demo | 5:45–8:15 |

---

## Ron — opening and what we found (2½ minutes)

**Slide 1 — Flight Delay Guide**

Good morning. We are Nadav, Kobi, Noach and Ron, and our project is the Flight Delay Guide. In one sentence: we
help a travel agency steer its customers toward flights that are less likely to arrive late.

**Slide 2 — 1 in 4 flights arrives late**

Here is the problem. In 2025, 24.4 percent of U.S. flights arrived late. That is one in four. And when a customer
misses a connection or a meeting, they don't blame the airline. They blame whoever sold them the ticket: the travel
agent.

**Slide 3 — Score every flight before booking**

So our idea is simple. Before booking, the agent sees a score for every flight: Low, Medium or High risk. Low: book
it. Medium: warn the customer. High: switch to a safer flight. And every score comes with a reason, so the agent can
explain it.

Kobi will now show you the data behind it.

*— Kobi, slides 4–5 —*

**Slide 6 — Time of day matters most**

Thanks, Kobi. My part was the analysis: what actually makes a flight late. The biggest factor is the time of day.
Flights leaving at 5 or 6 in the morning are late only 10 to 11 percent of the time. At 7 or 8 in the evening, it is
32 to 33 percent. Why? Delays pile up. About 40 percent of all delay minutes come from a plane that arrived late from
its earlier flight. A plane that starts late rarely catches up. So the first advice is: book the earliest flight that
works.

**Slide 7 — Weather matters second**

The second factor is the weather. I added the daily rain, snow and wind at both airports to the model. Heavy snow at
the departure airport gives 2.7 times the odds of a late arrival, and heavy rain 1.8 times. With the weather, the
model's score went from 0.639 to 0.675. Nadav will explain what that score means.

---

## Kobi — the data, and the close (2½ minutes)

**Slide 4 — 20.9 million real flights**

My part was the data. Our main source is the U.S. Bureau of Transportation Statistics, a government agency: every
U.S. airline reports every domestic flight, with its scheduled and actual times. We took three years, 2023 to 2025:
20.9 million flights, 15 airlines, 362 airports. Not a sample; every flight. The second source is Open-Meteo, a free
weather archive: the daily rain, snow and wind at each airport, joined to each flight by airport and date.

**Slide 5 — What counts as "late"?**

Then we had to decide what "late" means. The government uses 15 minutes for every flight. But 10 minutes late on a
one-hour flight can ruin a connection, while on a five-hour flight nobody notices. So my rule is: a flight is late if
it arrives 15 minutes late, or 10 percent of its flight time late, whichever is lower. On a one-hour flight, 6 minutes
counts. On a two-hour flight, 12. From two and a half hours, 15 minutes, the same as the government.

In cleaning we removed zero flights: cancelled and diverted flights stay in, labelled, and the model leaves them out
because they never arrived. And nothing known only after takeoff goes into the model.

Ron, back to you for what we found.

*— Ron, Nadav, Noach, Nadav —*

**Slide 14 — Travel agencies first**

So who pays for this? Travel agencies first. They feel the pain: they get blamed for late flights, and they can act
on a warning. We have not proven the pricing yet; that is an assumption to test. So our ask is a pilot: three to five
agencies, scoring real bookings for one season, to see if agents act on the warnings.

The advice is simple: book early, check the weather, warn the customer. The live dashboard, the white paper, the
report and all our code are in the email we sent you. Thank you. We are happy to take questions.

---

## Nadav — the model and the proof (2½ minutes)

**Slide 8 — A simple model we can explain**

My part was the model. We used logistic regression with 13 things the model knows before takeoff: 7 about the
schedule (the airline, the two airports, the month, the day of the week, the departure hour and the flight length)
and 6 about the weather. No cheating: nothing from after takeoff goes in, and a test fails if it does.

Why logistic regression and not something fancier? Because every number can be explained to a customer, for example
"a 7 pm flight has 3.9 times the odds of being late compared with a 6 am flight." We also tried a more complex model,
gradient-boosted trees. It was barely better: 0.681 against 0.676. Not worth losing the explanation.

**Slide 9 — Tested on a year it never saw**

How did we test it? The way it would really be used: learn from the past, predict the future. We trained on 2023 and
2024, and tested once on 2025, a year the model had never seen.

**Slide 10 — The riskiest flights really are risky**

The result. Our score, called AUC, is 0.675; 0.5 would be a coin flip. What does that mean in practice? We sorted
the 2025 flights by risk. In the riskiest tenth, 50.6 percent arrived late. In the safest tenth, only 10.2 percent.
That is a five-times difference an agent can act on. When we flag flights over 32 percent risk, 43 percent of the
flagged flights really are late.

Noach will now show it live.

*— Noach, demo —*

**Slide 13 — What it can't do**

Now, honestly, what it can't do. It ranks risk; it does not guarantee any single flight. Weather and luck happen.
There are two scores: 0.675 close to departure, when the weather is known, and 0.639 at booking, from the schedule
alone. And it predicts late arrivals, not cancellations; cancellations are shown separately on the dashboard.

Kobi will close.

---

## Noach — the live demo (2½ minutes)

*Before the talk: the site is open on the presenting laptop with Delta, Atlanta → Boston, July 4, 2027, 5:30 pm,
and under More options rain "none", snow "none", wind "calm". See the runbook.*

**Slide 11 — See it work**

My part was building the code and the dashboard. It's live on the web, and anyone can use it. Let me show you.

*Switch to the browser.*

**The risky flight.** This is what an agent sees. A customer wants Delta from Atlanta to Boston, July 4th, at 5:30 in
the evening. The chance of arriving late is about 35 percent: High risk. The page compares it with the average flight
and tells the agent what to suggest: a safer departure hour.

**The safer hour.** *Change the time to 6:00 am.* Same airline, same route, same day, just in the morning. Now it's
about 13 percent: Low risk. That is advice an agent can give at the moment of booking.

**The weather recheck.** *Change back to 5:30 pm; set rain to heavy and wind to windy.* A few days before the flight,
the agent adds the forecast. Heavy rain and wind: now it's about 49 percent, almost one in two. This is when the agent
calls the customer and offers the morning flight.

*Only if it is before 8:00:* **Travel tips.** *Click Travel tips.* The second page has three tips a customer can act
on: the time of day, the airline, and the worst months for cancellations.

The site has no login. The link is on the slide and in our email.

*Switch back to the slides.* Nadav?

---

## Q&A: who answers what

The person whose work it is answers first, in one or two sentences, then stops. The appendix slides are the backup.

| Question | Answers | Slide |
|---|---|---|
| Why not just use the government's 15 minutes? | Kobi | 15 |
| Isn't using the real weather cheating? | Ron | 16 |
| Is 0.675 actually useful? | Nadav | 17 |
| Why flag flights at 32%? Why F0.5? | Nadav | 18 |
| Did you overfit? Why split by year? | Nadav | 19 |
| Did you use AI? | Nadav | 20 |
| How would someone rebuild it? How does the code work? | Noach | white paper |
