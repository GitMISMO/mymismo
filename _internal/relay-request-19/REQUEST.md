# Relay Request 19: MyMISMO Messages and Year-Round Updates (for Perry)

Requested by Jonna, Nov 28, 2026. Apply after relay requests 13 to 18:
`relay-request-19-mymismo-messages.patch` (against index.mjs with 13 to 18 on; from the initiative-hub folder,
`patch -p1 < relay-request-19-mymismo-messages.patch`), add `test-mymismo19.mjs` beside the other tests, and deploy.
No new settings, keys, files or library. It can go in with 18 or right after it.

`node test-mymismo19.mjs`: 33 checks, all pass. Requests 13 to 18's tests and test-relay.mjs still pass unchanged, and
test-mymismo19 passes with the S3 store too (run-suites-in-s3.mjs's way).

## What Jonna Decided

- A notification can come with a **message**: a full, email-style page that MyMISMO opens when the notification is
  tapped, and keeps in its Notifications list. The phone's own notification stays the short title and line (phones
  allow nothing more).
- Messages go out **all year**, not just at summits: a third kind of MISMO news, `update` (webinars, new standards,
  membership and other news from the MISMO team), to the same opt-in list as MISMO Matters and Mic'd Up. In MyMISMO
  that switch is now called **MISMO News and Updates**.
- MISMO Media writes and sends them (it already has Summit Alerts and Push to MyMISMO), with a preview like MISMO
  Matters has. Nothing is ever sent unless a person presses Send.

## What the Patch Changes

| Route | Change |
| --- | --- |
| `POST /mymismo/push/send` | Takes an optional `msg`. With one, the notification opens the message (`&msg=<id>` on its link). |
| `GET /mymismo/push/alerts` | Each alert carries `msg` (or `null`). |
| `POST /mymismo/push/news` | `kind` may also be `update`. Takes an optional `msg`, the same as alerts. |
| `GET /mymismo/push/news` | Each item carries `msg` (or `null`). |

Everything else is as before: the same sign-in, `alertSenders`, limits and files (`push/alerts.json`,
`push/news.json`). Pushes without a message work exactly as they do now.

## The Message: Blocks, Never HTML

```
msg: { color?: 'navy'|'sky'|'orange'|'gold'|'green'|'magenta', image?: <https picture>, blocks: [
  { t: 'h', text }               a heading (120)
  { t: 'p', text }               a paragraph (3,000); **bold** and [words](https://...) links; a blank line starts a new paragraph
  { t: 'img', src, alt }         a picture (a description is required, 200)
  { t: 'btn', label, url }       a button to a web page (label 40; https only)
  { t: 'go', label, page }       a button to a place in the app: dash, home, agenda, mine, people, explore, webinars,
                                 news, matters, micdup, groups, certs, trivia, sponsors, map,
                                 survey-sessions, survey-experience (opens that summit survey)
  { t: 'list', items: [text] }   a bulleted list (1 to 12 items, 300 each)
  { t: 'quote', text, by? }      a pull quote (600; who said it 80)
  { t: 'hr' } ] }                a divider
```

The relay checks every message (`mm19msg`) and answers 400 with plain-language problems if anything is off:

- Only these block kinds. Anything else (HTML, scripts, styles) is refused, and unknown fields are dropped.
- Pictures only from MISMO's own sites: resources.mismo.org, www.mismo.org, the website's Higher Logic picture store
  (higherlogicdownload.s3.amazonaws.com) and YouTube thumbnails (i.ytimg.com).
- Links and buttons must start with `https://`. A `javascript:` or `http:` link is refused.
- At most 40 blocks and 30,000 characters in all. Control characters are taken out.

MyMISMO escapes every word before showing it, so the message can never run code even if something got past the
relay.

**Update, Nov 28, 2026:** each alert now also carries a `kind` field (`'summit'` for Summit Alerts, and `matters`, `micdup` or `update` for news pushes). MyMISMO uses it to show the icon from that message's header beside the alert. It only adds a field; nothing else changes, and older phones simply ignore it.
