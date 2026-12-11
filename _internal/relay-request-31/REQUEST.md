# Relay request 31 (for MBA Relay Request 17): remove check-ins, and Send to Meeting Tracker

Asked by Jonna, Dec 11, 2026: "how do i delete scans we need the ability"; "make sure none of these scans prior to the
summit hit the meeting trackers"; "give the facilitators the ability to 'send to meeting tracker' once they've had a
chance to review and clean up any bad scans or duplicate scans".

App side is live in MyMISMO (Attendance Now, tap a session). Until these routes answer, a removal or a send waits on the
phone and goes on its own once they do (removals always go first).

Patch: `relay-request-31-mymismo-checkins-remove-send.patch`, against GitMISMO/initiative-hub `_dev/aws/index.mjs` at
687ae0d (after request 30). It applies cleanly. No new settings, keys or permissions.

## Routes (MyMISMO's scan sign-ins, the same check as /scan/checkins; helper links can't use them)

- `POST /mymismo/scan/checkins/remove { summit, ids: [..100] }` -> `{ ok, removed }`. MISMO staff (platform
  administrators) can remove anyone's check-ins; everyone else only their own (their own file). Each one is taken out of
  its scanner's file in `scan/<summit>/checkins/`, so it never reaches GitHub or Meeting Trackers, and is kept in
  `scan/<summit>/removed-checkins.json` with `removed` and `removedBy`. An id that isn't there is ignored.
- `POST /mymismo/scan/checkins/send { summit, ses, date, ids: [..1000] }` -> `{ ok, sent }`. A facilitator or staff
  member sends a session's reviewed check-ins to Meeting Trackers. Only ids that are still there, for that session, and
  scanned from the session's own day on (`at >= date 00:00 UTC - 12 h`) are sent, one entry per person, with name, title
  and company from Summit HQ's attendee list. Scans before the summit (tests) are never sent. Written to
  `scan/<summit>/sent/<session>.json` `{ ses, date, summit, at, by, byName, people: [{ id, reg, name, title, company,
  manual, at }], history: [{ at, by, n }] }`; sending again replaces the list and adds to history.
- `GET /mymismo/scan/checkins/sent?summit=` -> `{ items: [{ ses, date, at, byName, n, ids }] }`, for the app's
  "Sent to Meeting Tracker" line.
- The 15-minute copy to GitHub (`mm24Mirrored`) now also copies `scan/<summit>/sent/*.json`, which is what Meeting
  Trackers reads (CN posted for Meeting Trackers).

## Tested (Dec 11, 2026)

On the e2e relay (this patch on top of 687ae0d) with the real app: a facilitator's check-in made before the summit shows
under Test Scans; staff check two people in on the session's day; a staff Remove takes one out of the relay and into
removed-checkins.json; Send to Meeting Tracker writes only the one left (not the removed scan, not the test scan); the
scheduled copy puts `scan/nola/sent/...json` in GitHub; a facilitator gets Remove on their own check-ins only. Before the
routes exist (the live relay today), Remove and Send wait on the phone and nothing is sent anywhere.
