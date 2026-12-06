// Checks for the storage watch (CN-289): node tests/test-storage.mjs
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path'; import { execFileSync } from 'node:child_process';
import { overLimit, LIMIT } from '../tools/check_storage.mjs';
let pass = 0, fail = 0; const ok = (c, m) => { if (c) pass++; else { fail++; console.error('FAIL: ' + m); } };
const d = fs.mkdtempSync(path.join(os.tmpdir(), 'mm-storage-'));
fs.mkdirSync(path.join(d, 'sub'));
fs.writeFileSync(path.join(d, 'small.json'), '{}');
fs.writeFileSync(path.join(d, 'sub', 'edge.json'), Buffer.alloc(LIMIT));
let r = overLimit([d]);
ok(LIMIT === 716800, 'the limit is 70% of 1 MB');
ok(r.files === 2 && r.over.length === 0, 'a file of exactly 716,800 bytes passes');
fs.writeFileSync(path.join(d, 'sub', 'big.json'), Buffer.alloc(LIMIT + 1));
r = overLimit([d]);
ok(r.over.length === 1 && r.over[0].file.endsWith('big.json') && r.over[0].size === LIMIT + 1, 'one byte over is caught, with its name and size');
let out = '', code = 0;
try { execFileSync('node', [path.join(path.dirname(new URL(import.meta.url).pathname), '..', 'tools', 'check_storage.mjs'), d], { stdio: 'pipe' }); } catch (e) { code = e.status; out = String(e.stderr); }
ok(code === 1 && /big\.json is 716,801 bytes/.test(out), 'the check fails with a plain message naming the file and size');
ok(overLimit([path.join(d, 'missing')]).files === 0, 'a missing folder is skipped');
fs.rmSync(d, { recursive: true, force: true });
console.log(`${pass} checks pass` + (fail ? `, ${fail} fail` : ''));
process.exit(fail ? 1 : 0);
