import { recent } from '../tools/check_errors.mjs';
const now = Date.parse('2026-12-12T12:00:00Z');
const doc = { errors: [{ last: '2026-12-12T01:00:00Z' }, { last: '2026-12-10T01:00:00Z' }] };
if (recent(doc, now).length !== 1 || recent(null, now).length !== 0) { console.error('FAIL'); process.exit(1); }
console.log('ok');
