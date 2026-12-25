# Presentation Script — word for word, 10 minutes, Monday Dec 28

**Written:** 2026-12-24 by Nadav (drafted with Claude Code). This is the full talk in the order it is given, word
for word. Each person says exactly the text under their name. Each part is about 2½ minutes at a normal pace.
Timing and the demo set-up are in `docs/presentation_demo_runbook.md`; the slides are
`reports/presentation/Flight_Delay_Guide_Business_Pitch.pptx`.

**How to read this:** plain text is spoken, exactly as written. Text in [square brackets] is an action: do it, don't
say it. **Cue** tells you the last words before you start. Every number is in the final report; never round or
change one.

| Order | Person | Their work in the project | Slides | Time |
|---|---|---|---|---|
| 1 | Ron | Analysis and visualization: EDA, delay causes, weather predictors | 1–3 | 0:00–1:15 |
| 2 | Kobi | Data and cleaning: data sources, cleaning rules, the late rule | 4–5 | 1:15–2:45 |
| 3 | Ron | | 6–7 | 2:45–4:00 |
| 4 | Nadav | Modeling lead: the model, the testing, the results | 8–10 | 4:00–5:45 |
| 5 | Noach | Lead developer: the code and the dashboard | 11 + live demo | 5:45–8:15 |
| 6 | Nadav | | 13 | 8:15–9:00 |
| 7 | Kobi | | 14 | 9:00–10:00 |

Totals: Ron 2:30 · Kobi 2:30 · Nadav 2:30 · Noach 2:30.

---

## 1. Ron — opening (slides 1–3, 0:00–1:15)

[Slide 1 is on the screen. Ron stands in front; the others stand to the side.]

Good morning, Professor. We are Nadav, Kobi, Noach and Ron, and our project is the Flight Delay Guide. In one
sentence: we help a travel agency steer its customers toward flights that are less likely to arrive late.

[Click to slide 2.]

Here is the problem. In 2025, twenty-four point four percent of U.S. flights arrived late. That is one flight in
four. And when a customer misses a connection or a meeting, they don't blame the airline. They blame whoever sold
them the ticket: the travel agent.

[Click to slide 3.]

So our idea is simple. Before booking, the agent sees a score for every flight: Low, Medium or High risk. Low means
book it. Medium means warn the customer. High means switch to a safer flight. And every score comes with a reason,
so the agent can explain it to the customer.

To build this, we needed a lot of data. Kobi will show you where it comes from.

[Step aside. Kobi steps forward.]

---

## 2. Kobi — the data (slides 4–5, 1:15–2:45)

**Cue:** Ron says "Kobi will show you where it comes from."

[Click to slide 4.]

Thank you, Ron. My part of the project was the data.

Our main source is the U.S. Bureau of Transportation Statistics. It is a government agency, and every U.S. airline
must report every domestic flight to it, with the scheduled time and the actual time. We took three full years, from
January 2023 to December 2025. That is twenty point nine million flights, fifteen airlines and three hundred
sixty-two airports. It is not a sample. It is every flight.

Our second source is Open-Meteo, a free weather archive: the daily rain, snow and wind at every airport, joined to
each flight by airport and date.

[Click to slide 5.]

Then we had to decide what "late" means. The government uses fifteen minutes for every flight. But ten minutes late
on a one-hour flight can ruin a connection, while on a five-hour flight nobody notices. So we use this rule: a flight
is late if it arrives fifteen minutes late, or ten percent of its flight time late, whichever is lower. On a one-hour
flight, six minutes counts as late. On a two-hour flight, twelve minutes. From two and a half hours and up, fifteen
minutes, the same as the government.

In cleaning, we removed zero flights. Cancelled and diverted flights stay in the data with a label, and the model
leaves them out because they never arrived. And nothing that is known only after takeoff goes into the model.

So what did the data show? Ron will tell you.

[Step aside. Ron steps forward.]

---

## 3. Ron — what we found (slides 6–7, 2:45–4:00)

**Cue:** Kobi says "Ron will tell you."

[Click to slide 6.]

Thanks, Kobi. My part was the analysis: finding out what actually makes a flight late.

The biggest factor is the time of day. Flights that leave at five or six in the morning are late only ten to eleven
percent of the time. At seven or eight in the evening, it is thirty-two to thirty-three percent. Why? Because delays
pile up during the day. About forty percent of all delay minutes come from a plane that arrived late from its
previous flight, and a plane that starts the day late rarely catches up. So the first advice is: book the earliest
flight that works.

[Click to slide 7.]

The second factor is the weather. I added the daily rain, snow and wind at both airports to the model. Heavy snow at
the departure airport gives two point seven times the odds of arriving late, and heavy rain gives one point eight
times. With the weather added, the model's score went up from zero point six three nine to zero point six seven
five.

What does that score mean, and can we trust it? Nadav will explain.

[Step aside. Nadav steps forward.]

---

## 4. Nadav — the model (slides 8–10, 4:00–5:45)

**Cue:** Ron says "Nadav will explain."

[Click to slide 8.]

Thank you, Ron. My part was the model.

We used logistic regression with thirteen things that are known before takeoff. Seven are about the schedule: the
airline, the departure airport, the arrival airport, the month, the day of the week, the departure hour and the
length of the flight. Six are about the weather. And there is no cheating: nothing from after takeoff goes into the
model, and our code stops with an error if it does.

Why logistic regression, and not something fancier? Because every number in it can be explained to a customer. For
example: a seven p.m. flight has three point nine times the odds of being late compared with a six a.m. flight. We
also tried a more complex model, called gradient-boosted trees. It was barely better, so it was not worth losing
the explanation.

[Click to slide 9.]

We tested it the way it would really be used: we trained on 2023 and 2024, and tested only once, on 2025, a year
the model had never seen.

[Click to slide 10.]

Here is the result. Our score, called AUC, is zero point six seven five. Zero point five would be a coin flip. What
does that mean in practice? We sorted all the 2025 flights by their risk. In the riskiest ten percent, fifty point
six percent really arrived late. In the safest ten percent, only ten point two percent. That is a five-times
difference that an agent can act on. And when we flag flights above thirty-two percent risk, forty-three percent of
the flagged flights really do arrive late.

Now Noach will show you the dashboard, live.

[Step aside. Noach goes to the laptop.]

---

## 5. Noach — live demo (slide 11 + website, 5:45–8:15)

**Before the talk:** the website is open in a second tab on the presenting laptop, already set to: From **ATL**,
To **BOS**, airline **Delta**, date **July 4, 2027**, time **5:30 pm**, and under **More options**, for **Atlanta** only: rain
**none**, snow **none**, wind **calm** (leave Boston on "typical for the month").

**Cue:** Nadav says "Now Noach will show you the dashboard, live."

[Click to slide 11.]

Thank you, Nadav. My part was building the code and the dashboard. The dashboard is live on the web, and anyone can
use it without a login. Let me show you how an agent would use it.

[Switch to the browser tab with the website.]

A customer wants to fly Delta from Atlanta to Boston on July fourth, leaving at five thirty in the evening. Here is
what the agent sees. The chance of arriving late is thirty-five percent, and the risk is High. The page compares it
with the average flight, and under "What to suggest" it tells the agent which departure hour would be safer.

[Change the time to 6:00 am.]

Now watch. Same airline, same route, same day, but leaving at six in the morning. The chance drops to thirteen
percent, and the risk is Low. That is advice the agent can give the customer at the moment of booking.

[Change the time back to 5:30 pm. Open More options. Set Atlanta's rain to "heavy" and wind to "windy".]

Now a few days before the flight, the agent adds the weather forecast. If heavy rain and wind are expected, the
chance jumps to forty-nine percent. Almost one in two. That is the moment the agent calls the customer and offers the
morning flight.

[Only if the clock shows less than 8:00. Otherwise skip to the last line.]

[Click "Travel tips".]

The second page gives three tips a customer can act on: the best time of day to fly, how the airlines compare, and
the worst months for cancellations.

[Last line, always:]

The link to the dashboard is on the slide and in the email we sent you.

[Switch back to the slides.]

Nadav, back to you.

[Noach steps aside. Nadav steps forward.]

---

## 6. Nadav — honest limits (slide 13, 8:15–9:00)

**Cue:** Noach says "Nadav, back to you."

[Click past slide 12 to slide 13. Slide 12 is the backup if the website did not work.]

Thank you, Noach. Now, honestly, what the model cannot do.

First, it ranks risk. It does not guarantee any single flight. Weather and luck happen.

Second, there are two scores. Zero point six seven five is close to departure, when the weather is known. At
booking, weeks ahead, without the weather, it is zero point six three nine.

And third, it predicts late arrivals, not cancellations. Cancellations are shown separately on the dashboard.

Kobi will close.

[Step aside. Kobi steps forward.]

---

## 7. Kobi — who pays and our ask (slide 14, 9:00–10:00)

**Cue:** Nadav says "Kobi will close."

[Click to slide 14.]

So what happens next? Three steps.

[Point to card 1.]

Step one: who pays. Travel agencies. They get blamed when a customer's flight is late, and they are the ones who can
act on a warning.

[Point to card 2.]

Step two, our ask: a pilot with three to five agencies, for one season, using the score on their real bookings.

[Point to card 3.]

Step three: we measure whether agents actually act on the High-risk warnings, and only then do we set a price. We
have not proven the pricing yet; it is still an assumption to test.

The live dashboard, the white paper, the final report and all of our code are in the email we sent you. Thank you
for listening. We are happy to take your questions.

[Everyone stands together for the questions.]

---

## Q&A — answers word for word

The person named answers, says the answer below, and stops. Slides 15–19 are hidden: they never show unless you
type the slide number and press Enter during the slideshow (for example 16, Enter). Do that only if it helps.

**"Why not just use the government's fifteen minutes?"** — Kobi (slide 15)

A ten-minute delay on a one-hour flight can ruin a connection, but on a five-hour flight nobody notices. Our rule
scales with the length of the flight. The government's rule does not. For flights of two and a half hours or more,
the two rules are the same.

**"Isn't using the real weather cheating?"** — Ron (slide 16)

No, because the weather can be forecast before takeoff. But we trained on the weather that really happened, so zero
point six seven five is the best case, like a perfect forecast. At booking, without the weather, the honest score is
zero point six three nine.

**"Is zero point six seven five actually useful?"** — Nadav (slide 17)

Yes. Look at the extremes. In 2025, the riskiest ten percent of flights were late fifty point six percent of the
time, and the safest ten percent only ten point two percent. That is a five-times difference an agent can act on.

**"Why flag flights at thirty-two percent?"** — Nadav (slide 18)

Because false alarms cost trust. If we warn too often, agents stop listening. So when choosing the cut-off, a
correct warning counted twice as much as catching every late flight. That is called F zero point five. We chose the
cut-off on 2024 and locked it before testing on 2025.

**"Did you overfit? Why split by year?"** — Nadav (slide 19)

Real use is past to future, so we tested that way: trained on 2023 and 2024, tested once on 2025. A random split
gives a higher score, zero point six eight eight, because it peeks at the same year. Our honest score is zero point
six seven five, on a year the model never saw.

**"Did you use AI?"** — Nadav (slide 20)

Yes, and we cited it. We used Claude Code to help write the code, the tests, the notebooks, the documentation, the
dashboard and drafts of the report, and Kobi used Muse, from Meta, for his cleaning notebook. The team made the decisions, and we checked every number against the model's
outputs. Every use is listed in our AI usage log.

**"How would someone rebuild this? How does the code work?"** — Noach

Everything is on GitHub. The README and section 3 of the white paper give the commands, step by step: download the
data, clean it, build the predictors, and run the model. Rerunning the model reproduces our 2025 score of zero point
six seven five, and Kobi confirmed that on another computer.
