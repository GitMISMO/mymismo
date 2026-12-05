# Relay Request 23: Staying Signed In to MyMISMO, and Sign-In Codes at the Registration Desk

Requested by Jonna, Dec 5, 2026. Apply after relay requests 13 to 22: `relay-request-23-mymismo-stay-signed-in.patch`
(against index.mjs with 13 to 22 on; from the initiative-hub folder, `patch -p1 < relay-request-23-mymismo-stay-signed-in.patch`),
put `test-mymismo23.mjs` and `run-s3-23.mjs` beside the other tests, and deploy. No new settings, keys, secrets, files or
library. Nothing to set up in projects.json: the routes follow the `attendees: true` switch MyMISMO already has.

`node test-mymismo23.mjs`: 52 checks, all pass. `node run-s3-23.mjs` runs it with the S3 store too, beside requests 13 to
22's suites; all pass. test-relay.mjs and requests 14 to 22's tests still pass unchanged.

## What Jonna Decided

MyMISMO should stay signed in the way other phone apps do, instead of asking staff for a password every 8 hours and
signing attendees out 3 days after a summit.

- **MISMO staff and facilitators.** A MISMO Resources sign-in still lasts 8 hours in every tool. In MyMISMO only, the
  phone keeps a "MyMISMO pass" after a full sign-in. When the 8 hours are up, the app trades the pass for a MyMISMO-only
  staff session without asking for the password. The pass lasts 30 days from its last use and never more than 90 days
  after the password was typed. Then the full sign-in is asked for again. Sign Out on the phone forgets it.
- **Attendees.** An attendee sign-in lasts 90 days, and the app renews it each time it's opened. So it ends only after
  90 days without opening MyMISMO, or when they sign out (it used to end 3 days after the summit's last day).
- **The registration desk.** Like Cvent's code lookup: staff with Summit HQ (edit) or platform administrators can make
  a sign-in code for a registered attendee whose email didn't arrive, and read it to them. It works once, for 15
  minutes, and nothing is emailed.

## Routes (all under /mymismo, only from MISMO's own site)

| Route | Who | What |
| --- | --- | --- |
| `POST /staff/keep` | a full MISMO Resources sign-in | `{ pass, passExpiresAt }`. Only for people with a platform administrator flag, MyMISMO, Meeting Trackers or Summit HQ in People & Access. A pass can't make another pass. |
| `POST /staff/resume` | `{ pass }` | `{ token, expiresAt, me: { name, email, platformAdmin, access }, pass, passExpiresAt }`: a MyMISMO staff session (8 hours) and the pass renewed (30 days, capped at 90 days from the password). |
| `GET /staff/feed?f=attendees` or `?f=checkin` | full sign-in or MyMISMO session, with Summit HQ access or platform administrator | Summit HQ's `feed-mymismo-attendees.json` or `feed-mymismo-checkin.json`, the same answer `/summit-hq/file/...` gives (`{ content: base64 }`). No other file. |
| `POST /staff/code` | full sign-in or MyMISMO session; platform administrator or Summit HQ at edit | `{ summit, email }` → `{ code, name, expiresAt }` for someone on the summit's registration list. Stored hashed like an emailed code; works once, 15 minutes. Nothing emailed. 60 an hour per staff member. |
| `POST /att/renew` | an attendee's sign-in | `{ renewed, token, expiresAt }`: another 90 days. Refused once the attendee has deleted their account. |

## Why It's Safe

- The pass and the MyMISMO staff session are signed with keys of their own (`keyFor('mymismo-staff-pass')` and
  `keyFor('mymismo-staff-session')`), so neither one passes `authenticate`, any `/auth` route, any `/file` route or any
  route that checks a MISMO Resources sign-in. They open only MyMISMO's scanning routes (`mm17Staff`) and the three
  `/staff/` routes above. The tests check that a session and a pass are refused by `/summit-hq/file/...` and `/auth/me`.
- Every use re-reads People & Access, so an archived or expired account, lost access, or a password changed since the
  pass's sign-in ends it at once. Unlocking a locked account resets the password, so that ends it too.
- `mm17Staff` keeps request 22's rules (staff, facilitators, the @mba.org rule) whichever sign-in reaches it.
- Rate limits: keep 60 an hour per person; resume 120 an hour per person; feeds 240 an hour per person; desk codes 60 an
  hour per person; renew 120 an hour per attendee.

## The App Side

MyMISMO is already published with this (mymismo-2026-12-07r). Until the relay has request 23, those calls answer 404
and the app behaves exactly as before: the 8-hour staff sign-in, and attendees signed out 3 days after the summit.
