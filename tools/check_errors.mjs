// Reads the page errors people's screens sent (CN-489): mymismo-data health/errors.json, written by the save relay.
// Fails (so the Failure Watcher sees it) naming the page and message when any error was last seen in the past day.
// Usage: node tools/check_errors.mjs [file.json]   (no file: reads GitMISMO/mymismo-data with gh; a missing file is fine)
import { readFileSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
export function recent(doc, now = Date.now()) {
  return ((doc && doc.errors) || []).filter(e => now - Date.parse(e.last) < 864e5);
}
if (import.meta.url === `file://${process.argv[1]}`) {
  let doc;
  try {
    doc = JSON.parse(process.argv[2] ? readFileSync(process.argv[2], 'utf8')
      : execFileSync('gh', ['api', '-H', 'Accept: application/vnd.github.raw', 'repos/GitMISMO/mymismo-data/contents/health/errors.json'], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }));
  } catch (e) { console.log('No health/errors.json to read yet (relay route not live or no errors).'); process.exit(0); }
  const r = recent(doc);
  console.log(`${r.length} kind(s) of page error on people's screens in the last day.`);
  for (const e of r) console.log(`- ${e.page}: ${e.msg} (${e.src}:${e.line}) x${e.count}, version ${e.ver}, last ${e.last}`);
  process.exit(r.length ? 1 : 0);
}
