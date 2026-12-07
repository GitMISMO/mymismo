# Relay Request 25: Trivia Uses the Sign-In You Already Have

For the next relay bundle to IT (MBA Relay Request 15; MBA Relay Request 14 went live Dec 7, 2026). Requested by Jonna, Dec 7, 2026
("why would i have to sign in again for the trivia if i'm already signed in, these things make no sense"). Apply after
relay requests 13 to 24: `relay-request-25-mymismo-trivia-session.patch` (against index.mjs with 13 to 24 on; from the
initiative-hub folder, `patch -p1 < relay-request-25-mymismo-trivia-session.patch`), put `test-mymismo25.mjs` beside
the other tests, and deploy. No new settings, keys, secrets, files or library.

`node test-mymismo25.mjs`: 13 checks, all pass. test-mymismo15, test-mymismo-h2h, test-mymismo23, test-mymismo24 and
test-relay.mjs pass as before.

## What Changes

One new route, `POST /mymismo/trivia/session` (on only while the mymismo entry has `trivia: true`, like the other
Trivia routes). Someone already signed in to MyMISMO sends that sign-in and gets a Trivia player token back, with no
second emailed code:

- a summit attendee (the attendee sign-in from the emailed attendee code), or
- MISMO staff, a facilitator or a contractor (a MISMO Resources sign-in, or MyMISMO's own staff session from request 23),
  checked against People & Access the same way as every other staff route (unknown or expired people are refused).

Body: `{ first?, last? }` (optional: the name to show; otherwise first name and last initial from the sign-in). Answer:
the same as `/trivia/verify`: `{ token, me: { id, name }, expiresAt }` (180 days). The player is the same one an emailed
Trivia code for that address gives, so scores, Head to Head games and contacts carry over. Only from MISMO's own site;
the usual Trivia sign-in limit per address applies (1,500 an hour, so a room on one wifi is fine). Nothing is emailed.
The emailed Trivia code stays for everyone who isn't signed in to MyMISMO.

Until this is live the route answers 404 and the app asks for the emailed Trivia code, as it does today.
