# Relay Request 28: The MISMO Team Edits the Summit Survey Questions

For MBA Relay Request 16. Approved by Jonna, Dec 8, 2026. Apply after relay requests 13 to 27:
`relay-request-28-mymismo-survey-questions.patch`, put `test-mymismo28.mjs` beside the other tests, and deploy. No new
settings, keys, secrets or library. The questions are kept in GitMISMO/mymismo-data at `survey-def/<summit>.json`
(GitHub, which the relay already writes to; not the S3 bucket).

`node test-mymismo28.mjs`: 37 checks, all pass (it fails on the code without this change). test-mymismo21 (the survey),
24, 25, 26, 27 and test-mymismo-final pass as before.

## What Changes

- `GET /mymismo/survey/questions?summit=<id>` (no sign-in): both surveys' questions for that summit, with the summit's
  name filled in. A summit nobody has edited gets the questions MISMO asked in 2026, word for word.
- `GET /mymismo/staff/survey/questions?summit=<id>` (people on the mymismo entry's alertSenders, with a MISMO Resources
  sign-in): the same, as stored (with `{summit}` placeholders), plus how many answers each survey has and whether it is
  locked.
- `POST /mymismo/staff/survey/questions` `{ summit, survey: 'sessions' | 'experience', title, lead, qs }`
  (alertSenders): saves one survey's questions for that summit. Each summit has its own copy; editing one never changes
  another. Question kinds: one, several (with max), yesno, rate (1 to 5 per row, or N/A), text, top3 (Tuesday's
  General Sessions, from the agenda), draw (the gift card drawing, at most one). Choices and rating rows carry ids.
  `when: [question id, choice id]` shows a question only after that answer (the virtual-only question uses it). Up to
  30 questions, 20 choices, 12 rating rows.
- Locked after a survey's first answer: 409 LOCKED for anything but wording (title, lead, question text, choice and
  row labels). Adding, removing, reordering, or changing kinds, choices, required or "show only when" is refused.
- `POST /mymismo/survey/answer`: once a summit has its own copy, answers are checked against it (choice ids, pick
  limits, rating rows, known questions). A summit with no edited copy takes answers exactly as before.
- `GET /mymismo/staff/survey`: now also returns `questions: { sessions, experience }` and `edited`, so MISMO Media's
  charts and CSV files follow the questions.
- Unchanged: the gift card drawing (kept apart from the answers), anonymous answers, the open and close dates, and one
  answer per phone.
