# Relay request 30 (next, CN-446): Stop Waiting in Head to Head

App side is live (index.html, `data-h2-stop`). Until the route exists the app says "Stopping a game isn't switched on yet."

`POST /mymismo/trivia/h2h/cancel` `{ game }` (player token, same guards as h2h/decline): only the starter (`g.a === who.id`) of a game whose
status is `open` (waiting for an opponent, nobody matched) or `first`. Set `status: 'cancelled'`, `ended: now`; it must never match `find`
(find only takes `status === 'open'`), is left out of `GET /h2h` games and of the won/lost/tied tally. Answer `{ ok: true }`.
If someone matched it first (status `theirs`/later) answer 409 `NOT_WAITING` "Someone just took this game."
Add `'/trivia/h2h/cancel': 'POST'` to the route table and a test. Wait for the next MBA Relay Request; do not edit any request marked pending.sent.
