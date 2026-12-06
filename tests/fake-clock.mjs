// Sets the clock for a test run (CN-289, recommendation 7: tests never depend on today's date).
// Usage: TEST_NOW=2027-01-31T23:59:30Z node --import ./tests/fake-clock.mjs tests/test-ratelimit.mjs
// The clock starts at TEST_NOW and keeps running from there, so timers and waits behave as usual.
const at = process.env.TEST_NOW;
if (at) {
  const start = Date.parse(at);
  if (Number.isNaN(start)) throw new Error('TEST_NOW is not a date: ' + at);
  const Real = Date, realNow = Real.now.bind(Real), t0 = realNow();
  const now = () => start + (realNow() - t0);
  class FakeDate extends Real {
    constructor(...a) { if (a.length) super(...a); else super(now()); }
    static now() { return now(); }
  }
  globalThis.Date = FakeDate;
}
