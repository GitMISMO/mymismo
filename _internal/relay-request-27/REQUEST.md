# Relay Request 27: One Phone's Bad Key Doesn't Stop Notifications for Everyone

For MBA Relay Request 16. Found in MyMISMO's end-to-end go-live test (Dec 8, 2026): when any one phone on the list has a
saved key that can't be used (the right length, but not a point on the curve), the relay stops with an error while
building that phone's message, so nobody gets the Summit Alert, the MISMO news notification or the workgroup reminder.
Now that one phone is skipped and dropped from the list (as if it had turned notifications off), and everyone else gets
it. Apply after relay requests 13 to 26: `relay-request-27-mymismo-push-bad-key.patch`, put `test-mymismo27.mjs` beside
the other tests, and deploy. No new settings, keys, files or library.

`node test-mymismo27.mjs`: 5 checks, all pass (it fails on the code without this change). Every other relay test runs as
before (test-mymismo17 and test-mymismo18 have the same 2 and 4 out-of-date checks they had before requests 25 to 27:
they expect any MyMISMO admin to log touchpoints, and the scheduled copy to copy every scan/ file, both changed on
purpose in December).
