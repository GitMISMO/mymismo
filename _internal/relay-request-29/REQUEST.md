# Relay Request 29: Session Reminders and Starred-Session Counts

For MBA Relay Request 16. Approved by Jonna, Dec 8, 2026 ("Shouldn't there be a slider for session reminder and making
sure everything default on"; "I'd like to see in the stats on sessions that are starred, who've had the most, who had the
least"). Apply after relay requests 13 to 28: `relay-request-29-mymismo-session-reminders.patch`, put
`test-mymismo29.mjs` beside the other tests, and deploy.

**No new settings, keys, secrets, schedules or library.** Session reminders run inside the existing 5-minute schedule
(`{"mymismoWgRemind": true}`, MBA Relay Request 14). Phones' starred lists are kept in the S3 bucket like the survey
answers (`survey/stars-<summit>.json`), and the reminders' sent record in GitHub (`push/ses-sent.json`).
MISMO switches reminders on itself with `"sesRemind": true` on the mymismo project.

`node test-mymismo29.mjs`: 41 checks, all pass (it fails on the code without this change). test-mymismo15, 19 to 28 and
test-mymismo-final pass as before.

## What Changes

- `POST /mymismo/push/subscribe` also takes `ses: [{ id, at, t, room? }]`: the sessions a phone starred (start time in
  milliseconds, title, room; up to 60). Sending again replaces the list. Turning on another switch keeps it.
  `POST /mymismo/push/unsubscribe { endpoint, what: 'ses' }` turns Session Reminders off and keeps the phone's other
  switches. `GET /mymismo/push/ready` also says `sesRemind`.
- The 5-minute run sends each starred session's reminder once, 10 minutes before it starts, to that phone only
  ("<title> starts in 10 minutes", the room, and a tap opens the session). A phone that's gone is removed.
  The run now returns `{ ...workgroups, ses }`.
- `POST /mymismo/stars { summit, device, ids }` (no sign-in; on with "survey": true): a phone's starred sessions for the
  team's counts. Sending again replaces that phone's list; an empty list removes it. The file holds a hash of the phone,
  nothing about the person.
- `GET /mymismo/staff/stars?summit=<id>` (MISMO staff and facilitators, the same as Attendance Now):
  `{ counts: { <session id>: phones }, phones, now }`.
