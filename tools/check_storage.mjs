// Storage watch (CN-289, recommendation 6): no file MyMISMO saves may near the save relay's 1 MB ceiling.
// Every file under the folders given (default: data/, everything MyMISMO's own jobs save) is checked against
// 70% of 1 MB (716,800 bytes). A file over it fails this check with its name and size, so the job fails and the
// Failure Watcher picks it up (never a banner, never an email). Usage: node tools/check_storage.mjs [folder ...]
import fs from 'node:fs';
import path from 'node:path';

export const LIMIT = 716800;

export function overLimit(dirs, limit = LIMIT) {
  const over = []; let n = 0;
  const walk = d => {
    for (const e of fs.readdirSync(d, { withFileTypes: true })) {
      if (e.name === '.git') continue;
      const p = path.join(d, e.name);
      if (e.isDirectory()) walk(p);
      else if (e.isFile()) { n++; const s = fs.statSync(p).size; if (s > limit) over.push({ file: p, size: s }); }
    }
  };
  for (const d of dirs) if (fs.existsSync(d)) walk(d);
  return { files: n, over };
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const dirs = process.argv.slice(2).length ? process.argv.slice(2) : ['data'];
  const { files, over } = overLimit(dirs);
  const kb = b => (b / 1024).toLocaleString('en-US', { maximumFractionDigits: 0 }) + ' KB';
  if (over.length) {
    for (const o of over) console.error(`Too big: ${o.file} is ${o.size.toLocaleString('en-US')} bytes (${kb(o.size)}); the limit is ${LIMIT.toLocaleString('en-US')} bytes (70% of the relay's 1 MB). Split it or roll it into one file per month.`);
    process.exit(1);
  }
  console.log(`Storage watch: all ${files} files in ${dirs.join(', ')} are under ${LIMIT.toLocaleString('en-US')} bytes (70% of 1 MB).`);
}
