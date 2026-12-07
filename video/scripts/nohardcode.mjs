#!/usr/bin/env node
// Usage: node nohardcode.mjs <dir> [--rules <rules.json>]
// Every rule lives in the rules file. The script holds no pattern of its own.
import { readFileSync, readdirSync, statSync } from "node:fs";
import { join, extname, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const args = process.argv.slice(2);
const root = args.find((a) => !a.startsWith("--"));
const ri = args.indexOf("--rules");
const rulesPath = ri >= 0 ? args[ri + 1] : join(dirname(fileURLToPath(import.meta.url)), "..", "rules.default.json");
if (!root) { console.error("usage: nohardcode.mjs <dir> [--rules <rules.json>]"); process.exit(2); }

let cfg;
try { cfg = JSON.parse(readFileSync(rulesPath, "utf8")); } catch (e) { console.error(`${rulesPath}: ${e.message}`); process.exit(2); }
for (const k of ["skipDirs", "waiver", "rules"]) if (!(k in cfg)) { console.error(`${rulesPath}: missing key "${k}"`); process.exit(2); }
const rules = cfg.rules.map((r) => {
  for (const k of ["id", "exts", "pattern", "message"]) if (!(k in r)) { console.error(`${rulesPath}: rule ${r.id ?? "?"} missing key "${k}"`); process.exit(2); }
  return { ...r, re: new RegExp(r.pattern) };
});

const files = (d) => readdirSync(d).flatMap((n) => {
  if (cfg.skipDirs.includes(n)) return [];
  const p = join(d, n);
  return statSync(p).isDirectory() ? files(p) : [p];
});

const hits = [];
for (const f of files(root)) {
  const ext = extname(f).slice(1);
  const active = rules.filter((r) => r.exts.includes(ext));
  if (!active.length) continue;
  readFileSync(f, "utf8").split("\n").forEach((line, i) => {
    if (line.includes(cfg.waiver)) return;
    for (const r of active) if (r.re.test(line)) hits.push(`${f}:${i + 1} [${r.id}] ${r.message}`);
  });
}
if (hits.length) { console.error(hits.join("\n")); console.error(`FAIL: ${hits.length} hardcoded value(s)`); process.exit(1); }
console.log("ok: no hardcoded values");
