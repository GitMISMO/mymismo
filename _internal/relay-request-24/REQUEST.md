# Relay Request 24: A Whole Room on One Wifi, and 100+ Name Tag Scanners

For the next relay bundle to IT (Relay Request 15; Relay Request 14 has already gone out). Requested by Jonna, Dec 5, 2026 ("stress test ... how it will react with 200 people in it at the same time" and "make
sure the name tag scanner will work with 100 people or more scanning"). Apply after relay requests 13 to 23:
`relay-request-24-mymismo-room-load.patch` (against index.mjs with 13 to 23 on; from the initiative-hub folder,
`patch -p1 < relay-request-24-mymismo-room-load.patch`), put `test-mymismo24.mjs` beside the other tests, and deploy.
No new settings, keys, secrets, files or library. The Lambda timeout stays at 20 seconds or more (request 18).

`node test-mymismo24.mjs`: 13 checks, all pass (11 of them fail on the relay without this change). Requests 13 to 23's
tests and test-relay.mjs pass as before (test-mymismo17.mjs and test-mymismo18.mjs keep the same failures they had
before this change: they were written before Dec 2, when only platform administrators became "staff" for touchpoints).

## What the Load Test Found

`stress-load.mjs` runs one copy of the relay (the hardest case: every per-copy limit is shared by everyone) against a
stand-in GitHub, S3 and mail flow with real-world delays, GitHub's save limit of about 80 a minute, and every phone on
the same hotel wifi address. Made-up people only.

| What happened at once | Before | After |
| --- | --- | --- |
| 200 attendees sign in within 2 minutes, open the app, turn on alerts | all fine | all fine |
| 200 people browse the directory, save profiles, message each other in 1 minute | all fine | all fine |
| 120 people sign in to Trivia and play the Board at the same time (2,520 requests) | all fine | all fine |
| 200 people send the summit survey in 2 minutes | **34 of 200 kept**: 80 turned away ("Please wait a few minutes", 120 an hour per address) and 86 failed on GitHub's save limit | **200 of 200 kept** |
| 112 scanners (100 helpers, 12 staff) for 3 minutes: 4,965 check-in batches, 12,348 check-ins, 502 Who I Met, 248 touchpoints, plus 600 attendee Who I Met lookups | every check-in, note and touchpoint kept | the same |
| The 15-minute copy of scan/ to GitHub after that | 125 GitHub saves in one run, 113 seconds: past the 20-second timeout and past MyMISMO's 250 saves an hour, so it never caught up | at most 50 saves a run, stops in time, keeps its place; all caught up in 3 runs |

Typical times stayed under 1 second; the slowest request was under 1.3 seconds. Nothing came near the 20-second timeout.

## The Changes

1. **The summit survey's answers are kept in S3** (`survey/` joins the busy files in `MM18_HOT`). Two hundred people
   sending it at once no longer wait on GitHub's save limit. The answers stay in the same file shape; the survey
   results route reads them where they are (S3 first, GitHub for anything not yet moved).
2. **Per-address limits sized for a room on one wifi.** A hotel's wifi is one address for hundreds of phones.
   - Survey: 6,000 an hour per address (was 120), and 10 an hour per phone (new).
   - Alerts and slide checks (`have`): 12,000 an hour per address (was 600). Turning alerts on (`sub`): 6,000 (was 600).
   - Trivia leaderboard and championship reads: 12,000 an hour per address (`t-read-addr`, was 600 shared with
     signed-in reads); signed-in players keep their own 600.
3. **The copy to GitHub for Meeting Trackers and Member 360** (`mm18Mirror`):
   - copies only the files other systems read on GitHub: `scan/<summit>/checkins/*.json` and
     `scan/<summit>/touchpoints.json`. Nobody's Who I Met notes (`scan/<summit>/notes/`) go to GitHub any more; no
     system reads them there.
   - at most 50 GitHub saves a run, the files waiting longest first;
   - stops 14 seconds in (or 4 seconds before the function's timeout, if sooner);
   - records its progress every 10 copies, so a run cut short never repeats work;
   - answers `{ ok, copied, failed, waiting }`, so the log shows what's still to copy.

## Effect on Other Systems

- **Meeting Trackers** still reads `scan/<summit>/checkins/` on GitHub, the same files and shape. In the heaviest
  scanning (100+ scanners at once) a scanner's file can reach GitHub up to about 45 minutes after the scan instead of
  15; everything is there once scanning eases. Nothing for Meeting Trackers to change.
- **Member 360** reads touchpoints through the relay (`/mymismo/scan/touchpoints`), unchanged.
- **MISMO Media** reads survey results through the relay (`/mymismo/staff/survey`), unchanged.

## Turning It Back

Deploy the relay from before this patch. Survey answers sent while it was on stay in S3; the relay from before reads
GitHub only for `survey/`, so copy `survey/` from the bucket to MyMISMO's repository first.
