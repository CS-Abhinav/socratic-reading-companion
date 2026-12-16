# Run sheet

Everything needed on the day. About 40 minutes per participant.

## Before participants arrive

- [ ] Laptop charged; app running: `cd ~/Projects/socratic-reading-companion && .venv/bin/streamlit run app.py`
- [ ] Open `http://localhost:8501/?study=1&pid=TEST`, send one message, check a reply appears. Then delete the TEST log from `logs/`.
- [ ] Printed: one *The Bet* sheet and one *Gift of the Magi* sheet per participant (`quiz_the_bet.md`, `quiz_gift_of_the_magi.md`). **Not** the answer key.
- [ ] A timer (phone) and a pen.

## Consent script (read aloud)

> Thanks for helping. I'm testing two versions of a tool that helps people read short stories. You'll read
> two stories, one with each version, for about 15 minutes each, then answer a short sheet after each one.
>
> The app records an ID like "R03" (not your name), which version you used, the story, and what you type
> and what the tool replies, with times. Nothing else about you. The answer sheets carry the same ID.
> I'll use the results, anonymously, in a project write-up, and I may quote what you write in the last
> question, without any name. You can stop at any time, and you can skip anything.
>
> Is that OK?

Only continue on a clear yes. The participant clicks **I understand, start the session** themselves.

## Each session

1. Open the participant's link below (the sidebar shows ID, mode and story; turn the laptop so they see only the main page, or collapse the sidebar with the arrow).
2. Say: *"Read the story and use the tool however you like for about 15 minutes. There's no right way to use it."*
   Don't explain what either version does, and call them **Version 1** and **Version 2**, never "companion" or "baseline".
3. At 15 minutes, ask them to finish their thought, then click **End session**.
4. Hand over that story's sheet. Don't let them look back at the screen while answering.
5. Write on the sheet's top: ID, session number, version number.

Short break, then the second session with the second link.

## Schedule and links

Prefix each link with `http://localhost:8501/`. Assign IDs in the order people arrive.

| ID | Schedule | Session 1 | Session 2 |
|---|---|---|---|
| R01 | A | Version 1 · The Bet · `?study=1&pid=R01&mode=companion&text=the_bet` | Version 2 · Gift of the Magi · `?study=1&pid=R01&mode=baseline&text=gift_of_the_magi` |
| R02 | B | Version 1 · The Bet · `?study=1&pid=R02&mode=baseline&text=the_bet` | Version 2 · Gift of the Magi · `?study=1&pid=R02&mode=companion&text=gift_of_the_magi` |
| R03 | C | Version 1 · Gift of the Magi · `?study=1&pid=R03&mode=companion&text=gift_of_the_magi` | Version 2 · The Bet · `?study=1&pid=R03&mode=baseline&text=the_bet` |
| R04 | D | Version 1 · Gift of the Magi · `?study=1&pid=R04&mode=baseline&text=gift_of_the_magi` | Version 2 · The Bet · `?study=1&pid=R04&mode=companion&text=the_bet` |
| R05 | A | Version 1 · The Bet · `?study=1&pid=R05&mode=companion&text=the_bet` | Version 2 · Gift of the Magi · `?study=1&pid=R05&mode=baseline&text=gift_of_the_magi` |
| R06 | B | Version 1 · The Bet · `?study=1&pid=R06&mode=baseline&text=the_bet` | Version 2 · Gift of the Magi · `?study=1&pid=R06&mode=companion&text=gift_of_the_magi` |
| R07 | C | Version 1 · Gift of the Magi · `?study=1&pid=R07&mode=companion&text=gift_of_the_magi` | Version 2 · The Bet · `?study=1&pid=R07&mode=baseline&text=the_bet` |
| R08 | D | Version 1 · Gift of the Magi · `?study=1&pid=R08&mode=baseline&text=gift_of_the_magi` | Version 2 · The Bet · `?study=1&pid=R08&mode=companion&text=the_bet` |
| R09 | A | Version 1 · The Bet · `?study=1&pid=R09&mode=companion&text=the_bet` | Version 2 · Gift of the Magi · `?study=1&pid=R09&mode=baseline&text=gift_of_the_magi` |
| R10 | B | Version 1 · The Bet · `?study=1&pid=R10&mode=baseline&text=the_bet` | Version 2 · Gift of the Magi · `?study=1&pid=R10&mode=companion&text=gift_of_the_magi` |

## Afterwards

- Copy `study/survey_template.csv` to `study/survey.csv`, and add one row per session:
  `participant_id, mode, text_id, quiz_factual, quiz_says_vs_interp, engagement, noticed`.
  Score with `answer_key.md`. `mode` comes from the table above, not from the sheet.
- Check every participant has two log files in `logs/` (`R03_companion_…json`, `R03_baseline_…json`).
- Keep the paper sheets until the write-up is done.
- Note anything that went wrong (crash, interruption, time over/under). It goes in Limitations.
