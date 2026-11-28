# Relay Request 20: MyMISMO Workgroup Meeting Reminders (for Perry)

Requested by Jonna, Nov 28, 2026. Apply after relay requests 13 to 19:
`relay-request-20-mymismo-wg-reminders.patch` (against index.mjs with 13 to 19 on; from the initiative-hub folder,
`patch -p1 < relay-request-20-mymismo-wg-reminders.patch`), add `test-mymismo20.mjs` beside the other tests, and deploy.

`node test-mymismo20.mjs`: 25 checks, all pass. Requests 13 to 19's tests and test-relay.mjs still pass unchanged, and
test-mymismo20 passes with the S3 store too (run-suites-in-s3.mjs's way).

## What Jonna Decided

- A third switch in MyMISMO's Settings, **Workgroup Meeting Reminders**. Off until a person turns it on.
- With it on, 15 minutes before a meeting of a workgroup that person follows (the star on the group's page), the phone
  gets "<Group> starts in 15 minutes", with the time. Tapping it opens the group in the app (with the Join link).
- Nothing else is ever sent on this switch, and nothing goes to anyone who didn't turn it on.

## Setup (one time)

1. **EventBridge:** a second rule on the same function, **every 5 minutes**, input `{"mymismoWgRemind": true}`
   (the same way as request 18's 15-minute `{"mymismoMirror": true}` rule).
2. **projects.json**, the `mymismo` entry: add `"wgRemind": true`. Optional `"wgSchedule"` (an https address on
   resources.mismo.org); without it the relay reads `https://resources.mismo.org/meeting-trackers/schedule.json`
   (Meeting Trackers' public schedule, the same file MyMISMO's Join a Workgroup reads). Until `wgRemind` is there, the
   job does nothing and the app's switch stays greyed out.

## What the Patch Changes

| Route or job | Change |
| --- | --- |
| `POST /mymismo/push/subscribe` | Takes `wg: [group keys]` (the groups the phone follows, up to 80; `[]` is on with none yet). A phone can have reminders only, or with summit alerts and MISMO news. Turning on one list keeps the others. |
| `POST /mymismo/push/unsubscribe` | `what: 'wg'` turns reminders off and keeps the other lists. |
| `GET /mymismo/push/ready` | Adds `wgRemind: true or false`, so the app knows whether to offer the switch. |
| Job `{"mymismoWgRemind": true}` | Reads the schedule, finds meetings starting in the next 15 minutes (Eastern time), and sends the reminder to phones that follow that group. Each meeting is sent once (`push/wg-sent.json`, kept 3 days, holding only group keys and dates). |

The meeting rules and group keys are the same as the app's: cadence ("2nd & 4th Thursday", "Every Monday",
"Kickoff: Thursday, Nov 19, 2026", "On hold"), time ("2–3pm ET"), and `cancelled` dates. A group on hold, a cancelled
meeting, or a group with no time gets no reminder. All 33 groups in today's schedule give the same key in the app and
the relay.

## Where Things Live

`push/subs.json` entries gain `wg: [group keys]` (no name, email or IP, as before). `push/wg-sent.json`:
`{ sent: { "<group key>:<date>": <time sent> } }`. Both in MyMISMO's live store (S3 with request 18, or GitHub).

**Update, Nov 28, 2026:** each reminder also carries `kind: 'workgroup'`, so MyMISMO shows the workgroup icon beside it. It only adds a field.
