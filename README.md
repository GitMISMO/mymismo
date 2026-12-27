# MyMISMO

MISMO's own app, at **resources.mismo.org/mymismo/**. It is a web app that installs on a phone like any other app (Add to Home Screen on iPhone, Install on Android), and it is the code that will later be packaged for the Apple App Store and Google Play. Owner: Jonna Critchley.

This first part is the **summit section**: it replaces what MISMO uses the shared MBA Events app for. It works in portrait and landscape (in landscape on a phone the tab bar becomes a rail down the left).

## What It Does

| Page | What people can do |
| --- | --- |
| My Dashboard | Opens first. Each person picks their tiles the first time (stored on the phone): MISMO Summit (with the summit's sponsors in a strip along its foot), MISMO Matters, News, MISMO Mic'd Up, Join a Workgroup, Certifications, Webinars, Submit an Idea, Open for Comment, MISMO Trivia, Membership for Lenders, Membership for Industry, Sponsor a Summit, mismo.org and MISMO on LinkedIn. Tiles show live content and open the thing. Sponsor a Summit (CN-072) opens the Sponsorship Portal's phone prospectus (resources.mismo.org/Sponsorship-Prospectus/app/?from=mymismo) in the same window, so the phone's Back (and the page's own back arrow on its first step) returns to MyMISMO; a Sponsor a Summit button also sits beside See All Sponsors in the sponsor band (Explore, Home and the summit pages). Join a Workgroup opens a phone version of the website's Workgroup Meeting Schedule: who's meeting now and next, the next two weeks day by day, every group with search and topics, and each group's dates, leaders, current work, summit sessions, Join and Add to Calendar. It reads Meeting Trackers' published schedule.json, leadership.json, agendas.json and calendars/feeds.json, the website's group pages (data/workgroups.json) and the schedule page's sponsor tags (data/wg-sponsors.json, from the guide job). The S in the top bar comes back here. |
| Home | The summit at a glance (countdown, or Day 2 of 4 during the summit), figure boxes, what is on now and next, the General Sessions and the top-tier sponsors |
| Agenda | Every session of the week by day, filtered by type or searched across all four days; a session opens in a panel with its room, time, sponsor, what else is on at the same time, Add to Schedule and Add to Calendar |
| My Schedule | The sessions a person starred, by day, with overlaps flagged, Add All to Calendar (with a reminder 15 minutes before each), and sessions worth adding |
| People | Speakers (everyone in the General Sessions and Workshop running orders, with photo, title, company and what they speak on) and Attendees (live since Relay Request 14, Dec 7, 2026): the attendees who chose to be listed, with Message, LinkedIn and Block |
| Messages and My Profile | Live since Relay Request 14 (Dec 7, 2026): sign in with the registration email and a 6-digit code, choose whether to be listed, edit title, company, a few sentences about you and your work, and LinkedIn, and message other attendees |
| Explore | The hotel and room block (Book Your Room, Directions), Getting Here and Around, Where to Eat and Things to Do from the website's Hotel and Travel page; the summit's sponsors by tier (logo, website, sponsored sessions and breaks); MISMO Mic'd Up episodes played in the app; MISMO Matters; Submit an Idea; and mismo.org links |

## Where the Information Comes From

Nothing is typed into this app. It reads only public feeds already on resources.mismo.org:

- `/summit-agenda/agenda.json`: Summit HQ's website agenda (the week from the Summit HQ Schedule, once Show on the Website Agenda is on for that summit, and the General Sessions (`gs`) and Workshop (`wk`) running orders with speakers and headshots; CN-439: the app builds both, each Workshop session is its own Agenda row and its speakers are on People). Built by `GitMISMO.github.io/summit-agenda/build-agenda.mjs`. The Champions Lounge row at the top of each Agenda day comes from its `summits.<id>.lounges` (title, room, days, desc; CN-070) (CN-071: a missing `lounges` field means no lounges). `data/agenda-extras.json` no longer holds any lounge, lunch or break rows: the feed has carried them all since Dec 17, 2026.
- `/sponsors/<season>-<year>.json` (for example `winter-2027.json`): the Sponsorship Portal's approved sponsors, with tier, logo, website and sponsored sessions.
- `/sponsors/prospectus-app.json`: which sponsorship programs the Sponsorship Portal publishes on MyMISMO (`{"pages": {"series-winter", "spring", "fall", "spring-fall": true or false}, "updated"}`), written by the website's sponsors job (CN-072). Sponsor a Summit shows while any page is true, and also while the file doesn't exist yet (Series + Winter is on until the Portal first saves a box); with every page false it is hidden.
- `data/guide.json`: the website's Hotel and Travel page (www.mismo.org/events/hotel), copied by `tools/build_guide.py`: every 5 minutes by `.github/workflows/website-watch.yml` (saved only when a page changed), and morning and afternoon by `.github/workflows/guide.yml`, which also takes the website pictures and reads Membership. Shown only when its dates match the summit's. If the page can't be read, nothing is written and the job fails.
- `/media/next-summit.json`: MISMO Media's Next Summit Announcement (`{source, updated, summit, announced, announceAt}`, CN-098/CN-099). When its `summit` is the agenda feed's `upcoming.id`, its `announced` and `announceAt` decide when the next summit shows to attendees; until the file exists (or if it can't be read), the feed's `upcoming.announced` and `upcoming.announceAt` are used. Name, dates, venue and Registration Link still come from `upcoming` in the agenda feed. Read with the agenda feed and every two minutes while it isn't announced yet.
- `/podcast/micdup.json`: MISMO Media's Mic'd Up episode list (YouTube ids, titles, dates).
- `data/event.json`: the Summit page's welcome (www.mismo.org/events/summit): title, subtitle, paragraphs, At a Glance, Register Now. Same job as the guide.
- `data/agenda-tags.json`: the website agenda's session logos (Sponsored by, Presented by, Powered by) and each group's Learn More video. Same job as the guide.
- `data/programs.json`: each organization certification and everyone who holds it, from the website's directory pages (eClose, RON, eVault, Product, FRAME Advisory Partner, Certified Consultant). `data/providers.json`: each certified company's page (logo, About, certifications held, website). `data/peeks/`: pictures of sponsors' and providers' home pages. All made by `tools/build_providers.py` in the same job; a page that can't be read keeps its last good copy. MISMO Media reads `providers[slug].logo` (an https link) from the public `data/providers.json` for company logos on its LinkedIn New Certifications graphics (CN-153, CN-155, read only): keep that field and the file where they are, and post a notice for MISMO Media before renaming or moving either.
- `data/membership.json` (the Membership pages' levels, prices, benefits and IIF fee, from mismo.org, twice a day by the guide job) and `data/connect.json` (each workgroup's MISMO Connect link, twice a day by the MyMISMO Connect Links job in GitMISMO/mismo-connections).
- `data/news.json`: the website's News page releases, copied every 5 minutes by `.github/workflows/news.yml` (`tools/build_news.py`), for the News tile, window and tickers. `/media/inthenews.json`: MISMO Media's In the News stories for the News window. The MISMO on LinkedIn tile opens MISMO's LinkedIn page itself (CN-341).
- `/mismo-standards/docs/standards.json` (MMS's comment periods, for Open for Comment) and `/member-directory/members.json` (Member 360's member directory; only the lender and industry counts are kept, for the two Membership tiles).
- `/webinars/webinars.json` (upcoming MISMO webinars), `/media/matters/editions.json` (MISMO Matters editions, CN-615; the old `/marketing-hq/` copy is only a fallback), `/certified/new-certifications.json` and `/certified/individuals.json` (certifications): read only, for the dashboard.
- The General Sessions live stream plays MISMO's YouTube channel's live stream in the app, from 30 minutes before the General Sessions until they end.

Attendee sign-in, the directory and messages go through the save relay's MyMISMO routes. They came with Relay Request 14, the one relay bundle (relay requests 12 and 13 were folded into it) that MBA IT deployed on Dec 7, 2026 (relay /version be81a3fd; Jonna runs the save relay, its owner since Dec 2, 2026). On Dec 7, 2026 (CN-356, CN-357) the mymismo entry in the relay's projects.json also got trivia, survey, scan and photos set to true, so MISMO Trivia's ranked board (`/mymismo/trivia/ready`, `/board`), the Summit Survey (`/mymismo/survey/answer`), name tag check-ins, Who I Met, Log a Touchpoint (`/mymismo/scan/*`) and Summit Photos (`/mymismo/photos*`) answer on the live relay (checked without a sign-in: ready, INVALID or SIGN_IN, no longer NOT_FOUND). Since then (Dec 7 to 9, 2026) Summit Photos' reviewers and inbox (mediaReviewers, mediaInbox; CN-360), the push keys (Relay Request 15; `/mymismo/push/ready` answers, CN-428), Workgroup Meeting Reminders (wgRemind, CN-372) and Session Reminders (sesRemind, with MBA Relay Request 16) were also set, and MBA Relay Request 17 is live (checked Dec 17, 2026, CN-622). `_internal/relay-request-13/` stays as the record of what MyMISMO put into it (CN-217). The app asks `/mymismo/att/ready` first and shows none of that until the relay answers, so the app works the same wherever a route is still off. The relay reads who may sign in from Summit HQ's attendee list (`summit-hq-data` `data/feed-mymismo-attendees.json`). The only email ever sent is the sign-in code, to the person who asked for it.

The app shows the next summit whose last day hasn't passed. A person's starred sessions stay on their own phone (browser storage key `tools:mymismo:schedule:<summit>`); nothing about them is sent anywhere.

## Testing

- Add `?now=2027-01-12T10:30` to the address to see the app as it would look at that date and time in the summit's own time zone (Day 2, what's on now).
- Add `?page=agenda` (or `mine`, `people`, `explore`) to open on a page.
- No holidays: MyMISMO is left out of the holidays entirely, December included (no santa hat, snow or Santa; Jonna, Nov 28, 2026, CN-104). The app keeps no holiday code of its own, and the shared `/assets/holiday.js` (which `/assets/session.js` still loads) does nothing on /mymismo/, even with `?holiday=`.
- Touchpoint pictures (CN-106): `node tests/test-touchpic.mjs` runs 28 checks on sending them (sent once after the touchpoint, 409 tried again, 404 kept on the phone, remove, staff only, the shrink). A staff touchpoint's picture is kept twice on the phone: the small square with the scan (localStorage) and the copy to send in IndexedDB `mymismo-touchpics`.
- GitHub's hourly limit (CN-014, CN-117): every call to the save relay goes through `relayFetch` in `index.html`. Messages, Attendance Now and Summit Photo Submissions re-read every 2 minutes (3 when no one has touched the app for 5 minutes), nothing in a hidden tab, one catch-up read when it shows again; names for scanned tags that can't be found are asked for at most every 15 minutes. A rate-limit answer (HTTP 429, error RATE_LIMITED, or "rate limit exceeded") pauses all relay reads for 5 minutes or until the reset time it gives, and a save that hits it (or is made in the pause) is kept on the page, with a quiet line saying it will save shortly, and sent once the pause is over. `node tests/test-ratelimit.mjs` runs 36 checks, including a forced 429 that keeps the change and saves it after. MyMISMO has no GitHub jobs that use a MISMOGH key.
- Accessibility scan (CN-488, mymismo-a11y): `tests/test-a11y.mjs` opens Support, Privacy, Delete Account and the app's Dashboard, Agenda, People and Explore pages in Chrome (outside network blocked) and scans each with axe-core (WCAG 2 A and AA: labels, contrast, keyboard use). It fails on any problem not listed in `tests/a11y-known.json` (today: the news ticker's colour contrast and Privacy's viewport tag, to fix) and on any page error. Checks.yml installs puppeteer-core and axe-core and runs it on every change; locally `NODE_PATH=<folder with them> node tests/test-a11y.mjs`. The page errors seen in that browser fail the Checks job, which the Failure Watcher sees; errors on people's own screens (CN-489): index.html reports each kind once per page load to POST /mymismo/errors on the save relay (ignored while it answers NOT_FOUND; the route is live with MBA Relay Request 17, checked Dec 17, 2026, CN-622), the relay keeps them in mymismo-data health/errors.json, and the hourly "Page errors" workflow (tools/check_errors.mjs, optional secret MYMISMO_DATA_TOKEN for the private repo) fails naming the page and message when one was seen in the last day.
- Page safety list (CN-243): every page (`index.html`, `support/`, `privacy/`, `delete-account/`) has a Content-Security-Policy line at the top of `<head>` naming the only places it may load code from or send data to. The app may run only its own scripts and resources.mismo.org's (no outside script hosts, no eval), send data only to resources.mismo.org, the save relay and Open-Meteo (weather), and frame only resources.mismo.org, YouTube and LinkedIn posts; pictures may come from any https address (sponsor logos, headshots). Adding a new outside address the app fetches or frames means adding it to that line too. `node tools/check_csp.mjs` (63 checks) fails if a page's line is missing or loosened, or if the app fetches or frames an address the line doesn't allow. `.github/workflows/checks.yml` runs it, the test files below and the storage watch on every change.
- Storage watch (CN-289): `node tools/check_storage.mjs data` fails, naming the file and its size, if any file MyMISMO saves is over 716,800 bytes (70% of the save relay's 1 MB). It runs on every change (checks.yml) and after each Hotel and Travel Guide run (twice a day), so the Failure Watcher picks it up. MyMISMO has no logs that only grow (News keeps at most 24 releases). `node tests/test-storage.mjs` checks the check. It doesn't read mymismo-data, which is written only by the save relay.
- Tests never depend on today's date (CN-289): checks.yml runs every test again with the clock at Jan 31, Dec 31 and Feb 29 (`TEST_NOW=2026-12-31T23:59:30Z node --import ./tests/fake-clock.mjs tests/<file>`).
- GitHub keys (CN-289): the MyMISMO jobs (Checks, News, Website Watch, Hotel and Travel Guide, Android) use only this repository's built-in key (GITHUB_TOKEN). The one exception is Page errors, which can use the optional secret MYMISMO_DATA_TOKEN to read the private mymismo-data.
- Personal data: `DATA-INVENTORY.md` lists what MyMISMO holds, where, what counts as activity and how long it's kept (MISMO's rule: DATA-RETENTION.md in GitMISMO/mismo-connections). Update it when a new file of personal data is added.
- Offline: open it once with a connection; after that it opens and shows the last agenda without one (`sw.js`).

## Files

| File | What it is |
| --- | --- |
| `index.html` | The whole app: styles, pages and script |
| `manifest.webmanifest` | Name, icon and colors used when it is installed on a phone |
| `sw.js` | Offline support: keeps the app and the last copy of the feeds on the phone |
| `icons/` | The app icon (the MISMO S on navy, matching mismo.org's icon) |
| `_internal/relay-request-13/` | The record of the attendee routes MyMISMO put into Relay Request 14 (deployed by MBA IT Dec 7, 2026; Jonna runs the relay): REQUEST.md, the patch and its 58 checks |
| `tests/test-ratelimit.mjs` | Checks for waiting out GitHub's hourly limit (CN-117): `node tests/test-ratelimit.mjs`, no browser needed |
| `tests/test-touchpic.mjs` | Checks for touchpoint pictures going to Member 360 (CN-106): `node tests/test-touchpic.mjs`, no browser needed |
| `tools/check_storage.mjs` | The storage watch (CN-289): `node tools/check_storage.mjs data` |
| `tests/test-storage.mjs`, `tests/fake-clock.mjs` | Checks for the storage watch, and the clock setter for date-proof test runs (CN-289) |
| `tools/check_csp.mjs` | The page safety list check (CN-243): `node tools/check_csp.mjs`, no browser needed |
| `.github/workflows/checks.yml` | Runs the safety list check, the tests (also with the clock at a month-end and Dec 31) and the storage watch on every change |
| `DATA-INVENTORY.md` | What personal data MyMISMO holds and how long (CN-243) |
| `CHANGELOG.md` | One line per change people would notice, newest first |

## Rules

- MISMO navy and sky, Title Case, squared-off buttons and tags (never pill shapes; circles are fine), no monospace type, no big empty spaces.
- Every page has the one shared icon line in `<head>` pointing at `https://resources.mismo.org/assets/favicon-48x48.png`.
- Back button: the shared `/assets/back.js`; each bottom tab is a page and each open panel is a layer.
- Stay in your lane: this app only reads other systems' public feeds. If it needs something new from Summit HQ or the Sponsorship Portal, ask that system's Claude to add it to its feed.

## MISMO Trivia: How It Will Work (decided by Jonna, Nov 25, 2026)

- **Questions:** draft set in `data/trivia-draft.json` (96, each with a public source and a level: 1 Easy, 2 Medium, 3 Hard). No Wikipedia sources. Reviewed in Jonna's question review doc before going live.
- **Live (Dec 7, 2026):** Solo and Head to Head are open to everyone, with the questions served by the save relay (CN-356). The Test Run (MISMO staff signed in, a `?trivia=test` link or the reviewer code in Settings, scores on the phone) was for before the relay was on.
- **Scoring:** like Kahoot. A right answer is worth up to 1,000 points (times 1, 1.5 or 2 for Easy, Medium, Hard), less the slower it comes but never below half; two or more right in a row add 100 (times the level). Study rounds have no clock and no points.
- **Monthly leaderboard:** starts over on the 1st of every month. Ranks each player's single best round, and only Hard rounds of Mixed questions count. The questions must be well mixed and drawn from a big enough Hard pool that players can't memorize them.
- **Quarterly Championship:** the three monthly champions play a harder Championship Board. If someone wins two months in one quarter, that later month's next-highest scorer takes the spot. Each plays on their own phone during a set championship window; once they start, a set time runs until they finish (no pausing, no restarting). The highest score is recognized at the next MISMO Summit and wins a prize.
- **Quarterly Championship:** the leaderboard is live on the relay; the championship stays off until a championship window is set (MISMO Media, MyMISMO, MISMO Trivia).

- **Who can play (Nov 25, 2026):** anyone can download MyMISMO (it is headed for the Apple App Store and Google Play). What's public on mismo.org stays public in the app; what needs a website sign-in still needs one. Practice rounds are open to everyone; ranked rounds need a sign-in with an emailed six-digit code, and players can delete their account in the app. Relay request 15 (_internal/relay-request-15) has the patch and 57 checks.

## Store Privacy Answers and Permission Messages (Nov 28, 2026)
- **Location (weather by the date):** asked only after someone taps Show Weather; rounded to about a mile, kept on the phone, sent to Open-Meteo for the forecast. Apple App Privacy: Coarse Location, App Functionality, not linked to the user, not used for tracking. Google Play Data safety: Approximate location, collected, optional, App functionality, not shared. Privacy policy wording: CN-080.
- **Permission messages for the iPhone build:** NSCameraUsageDescription "MyMISMO uses the camera to scan name tags, take summit photos and add pictures to Who I Met." and NSLocationWhenInUseUsageDescription "MyMISMO uses your rough location to show the weather where you are."
- **Touchpoint pictures (CN-106):** only MISMO staff send them, with the touchpoint, to Member 360 (MISMO's own system); the same Photos answer as Summit Photos covers it. Who I Met pictures stay on the phone.
- **Payments:** Pay the Fund, Apply for Membership and Sponsor a Summit open MISMO's own pages for memberships and sponsorships used outside the app, so no in-app purchase is involved.

## Screen Orientation (Jonna, Nov 27, 2026)
- **Phones: any way up (Jonna, Nov 28, 2026).** The Android app (store/android/twa-manifest.json, takes effect with the next Android build) and the installed web app (manifest.webmanifest) are set to any. On its side a phone shows the same layout as upright: one phone-width column in the middle, with the top bar, tab bar and pop-ups lined up with it (no rail, no four-across tiles). Wide layouts need a screen at least 541 pixels tall.
- **Tablets: any way up.** Android 16 and later let large screens turn whatever the app asks, and the iPhone build must list iPad as supporting all four orientations (Apple requires it for iPad multitasking). For the iPhone build: UISupportedInterfaceOrientations = portrait only; UISupportedInterfaceOrientations~ipad = all four.
- The landscape layout stays in the page for anyone using it in a browser or on a tablet.

## Changing the Home Screen Icon

Phones that already have MyMISMO only pick up a new icon when the icon's address changes. Whenever the icon pictures in
`icons/` change, also change the `?v=` on the three icons in `manifest.webmanifest` and on the apple-touch-icon link in
`index.html` (now `?v=c2`, the option C icon from Nov 27, 2026). Android: Chrome notices the next time MyMISMO is opened
(newer Chrome offers it as an app update the person accepts; older Chrome shows a dialog). iPhone: the Home Screen icon is
fixed when it's added, so people remove MyMISMO from the Home Screen and add it again.
