# MyMISMO Data Inventory

What personal data MyMISMO holds, where it is, and how long it stays. Written Dec 6, 2026 for CN-243 (To Rock Solid
item mymismo-inventory), following GitMISMO/mismo-connections `DATA-RETENTION.md` (Jonna, Dec 5, 2026: cleared after
5 years without activity; 2 years for email-only contacts). Writing this changed no data and cleared nothing.

## The Short Answer

- **People the rule would clear today: 0.** No one has 5 years without activity, and MyMISMO has no email-only contacts.
- **Why it's so small:** the attendee data store, GitMISMO/mymismo-data, is still empty (no files at all on Dec 6, 2026).
  Sign-in, profiles, messages, Trivia accounts, alerts and scanning all go through the save relay's MyMISMO routes in
  Relay Request 14, which MBA IT deployed on Dec 7, 2026 (trivia, survey, scan and photos switched on the same day,
  CN-356). From then on the files below start to fill.
- The app itself is newer than 5 years (first built Nov 2026), so nothing it keeps can be 5 years old before 2031.

## What It Holds Today

| Where | What | Whose | Kept today |
| --- | --- | --- | --- |
| GitMISMO/mymismo `data/faces.json` (public) | Name, title, company, role and a link to the photo already on mismo.org | 35 people: MISMO's 7 staff and 28 Board members, copied from mismo.org's About MISMO and MISMO Leadership pages | Rewritten twice a day by `.github/workflows/guide.yml`, so someone taken off mismo.org drops off the next run. Earlier copies stay in the repository's history |
| GitMISMO/mymismo `index.html` | MISMO's President's name and photo link (MISMO Matters) | 1 staff member (also in faces.json) | Until the code changes |
| GitMISMO/mymismo-data (private) | Nothing yet | No one | Empty |

`data/programs.json` and `data/providers.json` list certified companies (names, logos, websites), not people.
Everything else in `data/` is agenda, venue, workgroup and website content. The `_internal/relay-request-*/` test
files use made-up records only.

## What It Holds Now Relay Request 14 Is Live (from Dec 7, 2026)

Written only by the save relay's MyMISMO routes, into GitMISMO/mymismo-data, or into the relay's S3 bucket for the
busy files (relay request 18). File names are as in `_internal/relay-request-*/REQUEST.md`.

| File | What | Kept by the design today |
| --- | --- | --- |
| `att/codes.json` | Sign-in codes, as sha-256 hashes only | 15 minutes, one use |
| `att/<summit>/people.json` | Each signed-in attendee: name, title, company (from their registration), the few sentences and LinkedIn they add, whether they're listed, who they've blocked. The id is a hash, so no email address | No end date |
| `att/<summit>/messages.json` | Messages between attendees (ids, text, time) | No end date |
| `att/<summit>/reports.json` | Messages reported to staff | No end date |
| `trivia/players.json`, `plays.json`, `seen.json`, `contacts.json`, `h2h.json` | Trivia players (first name and last initial; no email kept), scores, boards in progress, questions seen, Head to Head contacts and games | Until the player deletes their account in the app (removes name, the last 12 months of scores and question history, and them from everyone's contacts); finished Head to Head games 30 days; waiting games 48 hours or 7 days; a sign-in 180 days |
| `trivia/codes.json` | Trivia sign-in codes, hashed | 15 minutes |
| `scan/<summit>/checkins.json` | Who checked in to which session (registration id), from staff and helpers' name tag scans | No end date (Meeting Trackers and Member 360 read it) |
| `scan/<summit>/touchpoints.json` | MISMO staff's touchpoints: name, title, company, email, rating, note, who logged it | No end date (also sent to Member 360, which keeps its own copy under its own inventory) |
| `scan/<summit>/notes/` (S3) | A person's own Who I Met notes, saved so they follow them to a new phone | No end date |
| `photos/<summit>/` (S3) | Summit photos people send, with their status and reviewer notes | No end date; picked ones are sent to MISMO Media |
| `survey/` (S3) | Summit survey answers (no name); the $50 gift card drawing's email, kept apart from the answers | No end date |
| `push/subs.json`, `push/alerts.json`, `push/news.json`, `push/wg-sent.json` | Phones' alert addresses (no name, email or IP) and what was sent | Until the phone turns alerts off or the push service drops the address; `wg-sent` 3 days |

An attendee's sign-in lasts 90 days and renews each time they open the app (relay request 23).

## What Counts as Activity in MyMISMO

Signing in, or opening the app while signed in (which renews the sign-in); editing one's profile or listing choice;
sending a message; playing a Trivia round or Head to Head; being checked in to a session or added as a touchpoint at a
summit; sending a summit photo or survey. Registering for a summit (in Summit HQ) is activity too, under the shared rule.

**Email-only contacts:** MyMISMO keeps no email list. The only emails it will keep are staff touchpoints (which come from a
meeting at a summit, so they're activity) and the survey drawing's email (given while answering, so also activity).
None of them is email-only, so the 2-year rule clears no one here.

## What Stays on the Phone Only

Starred sessions, the dashboard's tile choice, Who I Met pictures, touchpoint pictures waiting to send, Trivia practice
scores and the rough location for the weather are kept in the phone's own browser storage. MISMO never receives them
(except a staff touchpoint's picture, sent with the touchpoint), so the rule has nothing to clear there; deleting the app
removes them.

## What's Not MyMISMO's to Clear

- Summit HQ's attendee list (`summit-hq-data` `data/feed-mymismo-attendees.json`), which the relay reads to know who may
  sign in. It's in Summit HQ's inventory.
- Member 360's copy of touchpoints, and MISMO Media's copy of picked photos and survey results: each in its own inventory.

## Before a Clean-Up Job

Nothing is cleared until Jonna has seen the first list (DATA-RETENTION.md). When a clean-up job is built, the files above
with "No end date" are the ones it would look at, by each person's last activity. Note: GitHub and the S3 bucket
(versioning on) both keep earlier copies; trimming those is the separate step in DATA-RETENTION.md.
