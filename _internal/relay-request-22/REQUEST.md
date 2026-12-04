# Relay Request 22: Who Scans as Staff or a Facilitator (for Perry)

Requested by Jonna, Nov 28, 2026; updated Dec 2, 2026. Apply after relay requests 13 to 21:
`relay-request-22-mymismo-scan-mba.patch` (against index.mjs with 13 to 21 on; from the initiative-hub folder,
`patch -p1 < relay-request-22-mymismo-scan-mba.patch`), put `test-mymismo22.mjs` beside the other tests, and deploy.
Nothing to set up in projects.json.

`test-mymismo22.mjs` is request 17's scanning test plus two checks for this change; all pass, with the S3 store too
(`run-suites-in-s3.mjs` with test-mymismo22 in place of test-mymismo17), and requests 13 to 21's tests still pass
unchanged.

## What Jonna Decided

- Only MISMO staff and facilitators check people in to sessions. Only MISMO staff log touchpoints. Everyone else uses
  Who I Met like any attendee (it stays on their phone and never reaches the relay), and can check people in for one
  session through a helper link, as today.
- MBA colleagues (an @mba.org sign-in, such as the meetings team, who have Summit HQ) are treated as members in MyMISMO,
  whatever tools they have. Their sign-in still works everywhere else; in MyMISMO it only shows their account chip so
  they can reach their other tools and change their password.

## The Change

One function, `mm17Staff` (who may scan, and as what): it now also refuses an @mba.org sign-in. Who counts as staff
(MyMISMO and Summit HQ at admin or staff, or a platform administrator) and as a facilitator (MyMISMO and Meeting
Trackers at admin or staff) is unchanged. Helper links are unchanged. No routes, files or data shapes change.

## Updated Dec 2, 2026

- MISMO staff are the platform administrators (all seven are). They scan as staff (check-in, Who I Met, Log a
  Touchpoint), including Perry, whose address is @mba.org.
- Everyone else with MyMISMO or Meeting Trackers at admin or staff level scans as a facilitator (check-in and Who I
  Met). Facilitators no longer need both. Summit HQ no longer decides staff.
- Other @mba.org sign-ins (the meetings team) are still members in MyMISMO and check people in only through a helper
  link.
- `test-mymismo22.mjs` covers each case (62 checks); requests 19 to 21's tests and the S3 run still pass.

## Updated Dec 3, 2026

- Jonna set the Board's round clock to 2 minutes (it was 3). One constant: `MM16_ROUND_MS = 2 * 60_000 + 3_000`.
  The app's clock and wording match.
- `test-mymismo-final.mjs` (in this folder) now expects the 2-minute clock; 20 checks pass. `test-mymismo22.mjs`,
  `test-mymismo16.mjs`, `test-mymismo-h2h.mjs` and the S3 run still pass.
