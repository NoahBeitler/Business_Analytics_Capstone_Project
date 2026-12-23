# Final Submission Requirements (from the professor)

**Added:** 2026-12-14 by Nadav · Notes on the professor's explanation of the final project submission and presentation.

The main point: he wants us to show not only that we built something, but that we understand it and can explain how someone else could reproduce our work.

## 1. Presentation: show the actual dashboard

During the presentation we need to:

- Show the dashboard running on the screen.
- Demonstrate what it actually does.
- Show the audience what the dashboard looks like and how it works.
- Give the professor access to the dashboard, if possible.
- Send him an email with the access details.

**Important:** don't just show slides about the project. He wants to see the working product, even if it is not perfect.

## 2. White paper: technical documentation

This is a separate document from the business presentation. It is written for technical people (data scientists, programmers, analysts) who want to understand and reproduce the project.

It should explain:

- What data we used and where we got it.
- How we collected the data.
- How we cleaned and prepared the data.
- What methods, algorithms or statistical models we used.
- How the code works.
- How someone can reproduce our results.
- How someone can modify or improve our work.

The documentation must be clear enough that another technical person can reproduce the project without needing us to explain it in person.

## 3. Code: include everything

All our code must be available. There are two ways to present it:

- Include relevant code snippets throughout the white paper to explain specific processes.
- Put the complete code in an appendix at the end of the white paper.

Python files (.py), R files (.R), Jupyter notebooks and RStudio notebooks are all fine.

**Don't just dump code into a file without comments.** The code should:

- Have comments explaining the important sections.
- Be organized and readable.
- Explain what the different functions and processes do.
- Be something we actually understand, not AI-generated code we cannot explain.

## 4. What he is grading

He is **not** expecting a perfect commercial product. For example, it's fine if:

- The forecasting model's predictions are not very accurate.
- The dataset is not good enough.
- The algorithm has limitations.
- The final dashboard is not as advanced as originally planned.

What he **does** expect:

1. **Understanding:** we understand what we built.
2. **Explanation:** we clearly explain what we did and why.
3. **Technical accuracy:** we don't claim to have built one thing when we actually built something different.
4. **Completeness:** we don't leave important steps unexplained.
5. **Reproducibility:** another technical person can take our documentation and code and recreate our work.

He judges each team on its own project. He is not comparing algorithms across teams or expecting identical results.

## 5. Final deliverables checklist

### A. Business presentation

- [x] Explain the business problem and project objectives (pitch deck slides 2–3)
- [x] Present the dashboard on screen (presentation day)
- [x] Demonstrate how the dashboard works (presentation day, live demo)
- [x] Show actual results and outputs (pitch deck slides 10 and 12; final report)
- [x] Give the professor access to the dashboard (public link, no login needed)
- [x] Email the professor the access details (draft ready below for Nadav to send)

### B. Technical white paper

All in `docs/white_paper.pdf` (checked Dec 22):

- [x] Project overview and technical objectives (section 1)
- [x] Data sources and data collection
- [x] Data cleaning and preprocessing
- [x] Methods and statistical models
- [x] Technical implementation
- [x] Results and limitations (section 16)
- [x] Instructions to reproduce the project (section 3)
- [x] Instructions to modify or extend the project (section 14)

### C. Code appendix

- [x] Include all project code (GitHub repository; white paper Appendix D walks through every file)
- [x] Organize files and folders
- [x] Add comments explaining important code
- [x] Include necessary libraries and dependencies (`requirements.txt`, pinned Dec 21)
- [x] Explain how to run the code (README, white paper section 3, report appendix)
- [x] Verify that another person can reproduce the results (Kobi's fresh-clone test, Dec 16: 2025 AUC 0.6754 reproduced)

## Email to the professor (draft, Dec 21)

To be sent by Nadav from his own email. Nothing in it needs a login: the dashboard is public and the repository is public.

> **Subject:** IDS 3000-241 capstone – Flight Delay Guide: dashboard, code and documents
>
> Dear Professor,
>
> Here is everything for our final project (Nadav Ohayon, Kobi Luzhanskiy, Noach Beitler, Ron Meir Edery):
>
> - Dashboard (live, no login): https://business-analytics-capstone-project.vercel.app
> - Code, data pipeline and notebooks: https://github.com/NoahBeitler/Business_Analytics_Capstone_Project
> - Technical white paper: https://github.com/NoahBeitler/Business_Analytics_Capstone_Project/blob/main/docs/white_paper.pdf
> - Final report: https://github.com/NoahBeitler/Business_Analytics_Capstone_Project/blob/main/reports/final_report.pdf
> - Presentation: https://github.com/NoahBeitler/Business_Analytics_Capstone_Project/blob/main/reports/presentation/Flight_Delay_Guide_Business_Pitch.pdf
>
> The README explains how to rebuild the data and rerun the model; the white paper (section 3) gives the full step-by-step recipe.
>
> Best regards,
> Nadav Ohayon, on behalf of the team

## 6. Summary

| Deliverable | Main purpose |
|---|---|
| Presentation | Show what we built |
| White paper | Explain how we built it |
| Code appendix | Allow someone to reproduce it |

The dashboard, the technical documentation and the code must all describe the same system.
