# Study protocol (Phase 1)

On the day, use [RUN_SHEET.md](RUN_SHEET.md): consent script, per-participant links, checklist.
Quizzes: [The Bet](quiz_the_bet.md), [The Gift of the Magi](quiz_gift_of_the_magi.md). Scoring: [answer_key.md](answer_key.md).

Within-subjects: every participant uses both modes, one per story, ~15 minutes each.
Order of mode and story is counterbalanced across four schedules.

| Schedule | First session | Second session |
|---|---|---|
| A | companion · The Bet | baseline · Gift of the Magi |
| B | baseline · The Bet | companion · Gift of the Magi |
| C | companion · Gift of the Magi | baseline · The Bet |
| D | baseline · Gift of the Magi | companion · The Bet |

Assign participants in order: R01→A, R02→B, R03→C, R04→D, R05→A, …

## Session links

Run the app (`streamlit run app.py`) and open, for example, participant R03 (schedule C):

```
http://localhost:8501/?study=1&pid=R03&mode=companion&text=gift_of_the_magi
http://localhost:8501/?study=1&pid=R03&mode=baseline&text=the_bet
```

The participant reads the consent notice, clicks **Start**, and clicks **End session** when done.
Don't tell participants which mode is the "real" one; call them version 1 and version 2.

## After each session

1. Quiz (5 questions, paper or form): 3 factual, 2 that ask whether a statement is something the
   text says or an interpretation. See the quiz files.
2. Engagement, 1–5.
3. "What did the tool help you notice, if anything?"

Enter results in `study/survey.csv` (copy `survey_template.csv`), one row per session.
`quiz_factual` is 0–3, `quiz_says_vs_interp` is 0–2.

## Analysis

```
python scripts/analyze.py --survey study/survey.csv
```

Logs and survey data stay out of git (`logs/*.json` is ignored); publish only the aggregated
`results/by_mode.csv`.
