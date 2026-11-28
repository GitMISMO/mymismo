# Relay Request 22: Name Tag Scanning for Everyone Given MyMISMO (for Perry)

Requested by Jonna, Nov 28, 2026. Apply after relay requests 13 to 21:
`relay-request-22-mymismo-scan-for-everyone.patch` (against index.mjs with 13 to 21 on; from the initiative-hub folder,
`patch -p1 < relay-request-22-mymismo-scan-for-everyone.patch`), put `test-mymismo22.mjs` beside the other tests, and
deploy. Nothing to set up in projects.json.

`test-mymismo22.mjs` is request 17's scanning test with this change: it replaces `test-mymismo17.mjs` (whose "view-only
MyMISMO can't scan" check no longer holds). All of its checks pass, with the S3 store too, and requests 13 to 21's tests
still pass unchanged.

## What Jonna Decided

Anyone given MyMISMO in People & Access, at any level, can scan name tags to check people in to sessions and keep
Who I Met. That takes in MBA staff who help with the summits (the meetings team, who have Summit HQ, and MBA colleagues
with view-only access), without also giving them Meeting Trackers.

Log a Touchpoint stays as it was: MyMISMO plus Summit HQ at admin or staff (or a platform administrator).

## The Change

One function, `mm17Staff` (who may scan, and as what):

| Before | After |
| --- | --- |
| MyMISMO at admin or staff, and Summit HQ (staff) or Meeting Trackers (facilitator); anyone else refused | MyMISMO at any level (admin, staff or view): Summit HQ at admin or staff makes them staff, everyone else is a facilitator |

No routes, files or data shapes change.
