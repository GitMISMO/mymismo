# Relay Request 21: The Summit Survey in MyMISMO (for Perry)

Requested by Jonna, Nov 28, 2026. Apply after relay requests 13 to 20:
`relay-request-21-mymismo-survey.patch` (against index.mjs with 13 to 20 on; from the initiative-hub folder,
`patch -p1 < relay-request-21-mymismo-survey.patch`), add `test-mymismo21.mjs` beside the other tests, and deploy.
Then add `"survey": true` to the `mymismo` entry in projects.json. Nothing else to set up.

`node test-mymismo21.mjs`: 24 checks, all pass. Requests 13 to 20's tests and test-relay.mjs still pass unchanged, and
test-mymismo21 passes with the S3 store too.

## What Jonna Decided

- The summit surveys move from SurveyMonkey into MyMISMO, with the same questions MISMO asked at the Winter and Fall
  2026 Summits: the General Sessions "Top 3" survey (opens Tuesday once the General Sessions end; people pick from
  Tuesday's actual sessions) and the Summit Experience survey (in person and virtual in one; the virtual question shows
  only for people who attended virtually). Both open the summit's third day at the latest and close 14 days after it.
- Results are seen in MISMO Media. The $50 gift card drawing is a checkbox with an email, kept apart from the answers.

## Routes

| Route | Who | What |
| --- | --- | --- |
| `POST /mymismo/survey/answer` | none | `{ summit, survey: 'sessions' or 'experience', device, answers, drawing? }`. One answer per phone per survey (sending again replaces it). Answers: text (2,000), a choice, up to 3 picks, or ratings 1 to 5 or 'NA'; 30 questions at most. Open from the day before the summit to 14 days after. 120 an hour from one address. |
| `GET /mymismo/staff/survey?summit=` | staff, `alertSenders` | `{ summit, sessions: { count, responses }, experience: { count, responses }, drawing: [emails] }` for MISMO Media. |

## Where Things Live

`survey/<summit>/sessions.json`, `survey/<summit>/experience.json` (`{ docs: { <hash of summit and phone>: { answers, at } } }`,
no name, email, device id or IP) and `survey/<summit>/drawing.json` (`{ docs: { <same key>: { email, at } } }`, only for
people who ticked the drawing). In mymismo-data on GitHub: a few hundred saves over the survey window, inside
MyMISMO's own GitHub budget (request 17).
