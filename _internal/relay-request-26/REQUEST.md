# Relay Request 26: Staff and Contractors Use Their Own Sign-In for My Profile

For MBA Relay Request 16 (MBA Relay Request 15 went to IT Dec 7, 2026). Requested by Jonna, Dec 8, 2026 ("if i'm staff
or contractor why do i still have to sign into my profile"). Apply after relay requests 13 to 25:
`relay-request-26-mymismo-staff-attendee.patch` (against index.mjs with 13 to 25 on; from the initiative-hub folder,
`patch -p1 < relay-request-26-mymismo-staff-attendee.patch`), put `test-mymismo26.mjs` beside the other tests, and
deploy. No new settings, keys, secrets, files or library.

`node test-mymismo26.mjs`: 12 checks, all pass. test-mymismo, test-mymismo14, test-mymismo23 and test-mymismo25 pass
as before.

## What Changes

One new route, `POST /mymismo/att/session` with `{ summit }`. MISMO staff, facilitators and contractors already signed in
to MyMISMO (a MISMO Resources sign-in, or MyMISMO's own staff session from request 23), checked against People & Access
like every other staff route, get their attendee sign-in for that summit with no emailed code, when they are registered
for it. The registration is matched the way an emailed code matches it (the staff roster address and its registration
are one person), and an @mismo.org address also matches the same name at @mba.org, and the reverse. Answer: the same as
`/att/verify` (`{ token, me, expiresAt }`, 90 days, renewed by /att/renew). Not registered, or sign-in not open for that
summit: 404 NOT_REGISTERED. Only from MISMO's own site; the usual sign-in limit per address applies. Nothing is emailed.

Until this is live the route answers 404 and the app shows the attendee sign-in with the emailed code, as it does today.
