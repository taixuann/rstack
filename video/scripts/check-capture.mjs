// Fails when any line the composition shows is not in the original capture, or when a reveal does not fit its scene.
// usage: node scripts/check-capture.mjs [--data <copy used by the composition>] [--capture <original capture>]
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { loadConfig, root } from "./config.mjs";
import { parseCapture } from "../src/parse.ts";
import { fits } from "../src/schedule.ts";

const { layout, paths } = loadConfig();
const arg = (flag, dflt) => (process.argv.includes(flag) ? process.argv[process.argv.indexOf(flag) + 1] : dflt);
const dataPath = resolve(root, arg("--data", paths.data));
const capturePath = resolve(root, arg("--capture", paths.capture));
const read = (p) => readFileSync(p, "utf8");

const shown = parseCapture(read(dataPath), layout.readme.lines);
const original = read(capturePath);
const originalSet = new Set(original.split("\n"));
const reference = parseCapture(original, layout.readme.lines);

const errs = [];
const lines = [shown.command, shown.created, shown.skipped, shown.findCommand, ...shown.tree, ...shown.readme];
for (const l of lines) if (l !== "" && !originalSet.has(l)) errs.push(`line not in capture: ${JSON.stringify(l)}`);
if (JSON.stringify(shown.tree) !== JSON.stringify(reference.tree)) errs.push(`tree differs from capture (${shown.tree.length} vs ${reference.tree.length} lines)`);
if (!shown.readme.includes(layout.readme.focus)) errs.push(`focus line ${JSON.stringify(layout.readme.focus)} is not in the README excerpt`);
errs.push(...fits(shown, layout));

if (errs.length) { console.error(`FAIL (${dataPath} vs ${capturePath}):\n${errs.join("\n")}`); process.exit(1); }
console.log(`ok: ${lines.length} shown lines all in the capture; tree ${shown.tree.length} lines in ${shown.groups.length} groups; reveals fit their scenes`);
