// Fails when anything the FullWalkthrough composition shows is not in the real capture record, or when the record no longer matches a fresh run.
// usage: node scripts/check-stages.mjs [--data <stages.json the composition shows>] [--record <stages.json written by capture-stages.mjs>] [--rerun]
import { spawnSync } from "node:child_process";
import { existsSync, readFileSync, statSync } from "node:fs";
import { resolve } from "node:path";
import { loadConfig, root } from "./config.mjs";
import { stageHash } from "./stage-lib.mjs";
import { beatRows, beatSchedule, folderRows, hostBeats, scenes, shownFromRecord } from "../src/full/select.ts";

const { capture: cfg, "full-layout": L, "full-copy": copy, paths } = loadConfig();
const arg = (flag, dflt) => (process.argv.includes(flag) ? process.argv[process.argv.indexOf(flag) + 1] : dflt);
const dataPath = resolve(root, arg("--data", paths.stages));
const recordPath = resolve(root, arg("--record", paths.stages));
const repo = resolve(root, "..");
const read = (p) => readFileSync(p, "utf8");
const data = JSON.parse(read(dataPath));
const record = JSON.parse(read(recordPath));
const errs = [];

// 1. The record is intact: each stage hash is recomputed from its stored commands and stdout.
for (const st of data.stages) {
  const rec = record.stages.find((s) => s.id === st.id);
  if (!rec) { errs.push(`stage ${st.id} is not in the record`); continue; }
  if (stageHash(cfg, st) !== st.hash) errs.push(`stage ${st.id}: commands, stdout or new paths do not match the stored hash (edited after capture)`);
  if (st.hash !== rec.hash) errs.push(`stage ${st.id}: hash differs from the record`);
}

// 2. Every string shown is in the record.
const shown = shownFromRecord(data, cfg, L);
const stdoutOf = (stage, step) => new Set((record.stages.find((s) => s.id === stage)?.steps.find((s) => s.id === step)?.stdout ?? "").split("\n"));
for (const { stage, step, line } of shown.lines) if (!stdoutOf(stage, step).has(line)) errs.push(`stdout line not in the record (${stage}/${step}): ${JSON.stringify(line)}`);
const recordCmds = new Set(record.stages.flatMap((s) => s.steps.map((x) => x.cmd)));
for (const c of shown.cmds) if (!recordCmds.has(c)) errs.push(`command not in the record: ${JSON.stringify(c)}`);
for (const { stage, path } of shown.paths) if (!record.stages.find((s) => s.id === stage)?.snapshot.includes(path)) errs.push(`path not in the ${stage} snapshot: ${path}`);

// 3. New paths are computed, not typed: each stage's list must equal the difference of two snapshots.
let prev = [];
for (const st of record.stages) {
  const want = st.snapshot.filter((p) => !new Set(prev).has(p));
  if (JSON.stringify(want) !== JSON.stringify(st.newPaths)) errs.push(`stage ${st.id}: newPaths is not the snapshot difference`);
  prev = st.snapshot;
}

for (const st of record.stages) for (const d of st.dirs) if (!st.snapshot.includes(d)) errs.push(`stage ${st.id}: directory ${d} is not in the snapshot`);

// 4. Real names: slash commands, playbooks, template lines, install lines.
for (const { typed, label } of shown.typed) {
  if (typed && !(typed.startsWith("/rstack:") && existsSync(resolve(repo, "skills", typed.slice("/rstack:".length), "SKILL.md")))) errs.push(`slash command has no skill folder: ${typed}`);
  if (label && !existsSync(resolve(repo, "skills/research-mode/playbooks", `${label}.md`))) errs.push(`playbook does not exist: ${label}`);
}
for (const { path, line } of shown.templateLines) {
  if (!read(resolve(repo, path)).split("\n").includes(line)) errs.push(`template line not in ${path}: ${JSON.stringify(line)}`);
}
const readme = read(resolve(repo, "README.md"));
for (const l of copy.install.lines) if (!readme.includes(l)) errs.push(`install line not in README.md: ${JSON.stringify(l)}`);
for (const png of shown.pngs) {
  const f = resolve(root, "public", png);
  if (!existsSync(f) || statSync(f).size < cfg.dashboard.minPngBytes) errs.push(`dashboard screenshot missing or blank: ${png}`);
}

// 5. Nothing private, and every scene fits.
const everything = JSON.stringify([shown, copy, data.stages.map((s) => s.steps)]);
if (everything.includes("/Users/")) errs.push("a home-folder path is in what the video shows or in stages.json");
for (const st of data.stages) {
  const beats = hostBeats(st, cfg);
  const cap = copy.stages[st.id]?.host ?? [];
  if (cap.length !== beats.length) errs.push(`copy.stages.${st.id}.host has ${cap.length} captions for ${beats.length} host scenes`);
  beats.forEach((b, i) => { const r = beatRows(b, L); if (r > L.host.rows) errs.push(`${st.id} host scene ${i}: needs ${r.toFixed(1)} rows, window has ${L.host.rows}`); });
  if (folderRows(st, L).length === 0) errs.push(`${st.id}: folder window would be empty`);
}

// 6. Spec: font floor, contrast, length.
for (const [k, v] of Object.entries(L.type)) if (v < L.minFontPx) errs.push(`type.${k} = ${v} is below ${L.minFontPx}px`);
const tokens = JSON.parse(read(resolve(root, paths.tokens)));
const lum = (hex) => { const c = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255).map((x) => (x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4)); return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]; };
for (const [a, b] of L.contrast) {
  const [x, y] = [a, b].map((p) => lum(p.split(".").reduce((o, k) => o?.[k], tokens))).sort((p, q) => q - p);
  const r = (x + 0.05) / (y + 0.05);
  if (r < L.minContrast) errs.push(`contrast ${a} on ${b} = ${r.toFixed(2)} < ${L.minContrast}`);
}
const list = scenes(data, cfg, copy, L);
const frames = list.reduce((a, s) => a + s.frames, 0);
for (const s of list) if (s.frames - (s.content ?? 0) < L.motion.minHold && s.kind !== "install" && s.kind !== "note") errs.push(`scene ${s.kind}/${s.stage} holds less than ${L.motion.minHold} frames`);

// 7. A fresh rerun of the same commands must give the same stage hashes (run ids and clock times are masked).
if (process.argv.includes("--rerun")) {
  const out = resolve(root, cfg.scratch, "stages-rerun.json");
  const r = spawnSync("node", ["scripts/capture-stages.mjs", "--out", out, "--png-dir", resolve(root, cfg.scratch, "png-rerun")], { cwd: root, encoding: "utf8" });
  if (r.status !== 0) errs.push(`rerun failed:\n${r.stdout}${r.stderr}`);
  else for (const f of JSON.parse(read(out)).stages) { const mine = data.stages.find((s) => s.id === f.id); if (mine && mine.hash !== f.hash) errs.push(`stage ${f.id}: a fresh rerun gives hash ${f.hash.slice(0, 8)}, the record has ${mine.hash.slice(0, 8)}`); }
}

if (errs.length) { console.error(`FAIL (${dataPath} vs ${recordPath}):\n${errs.join("\n")}`); process.exit(1); }
console.log(`ok: ${shown.lines.length} stdout lines, ${shown.cmds.length} commands, ${shown.paths.length} paths, ${shown.templateLines.length} template lines, ${copy.install.lines.length} install lines all in the record;` +
  ` ${data.stages.length} stage hashes${process.argv.includes("--rerun") ? " match a fresh rerun" : " intact"}; ${list.length} scenes, ${frames} frames = ${(frames / L.fps).toFixed(1)} s`);
