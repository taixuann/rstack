// Loads and validates every config file. Every script calls loadConfig() first (config-first rule 4).
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

export const root = join(dirname(fileURLToPath(import.meta.url)), "..");

const schemas = {
  "copy.json": { title: { heading: "string", command: "string" }, closing: { heading: "string" } },
  "layout.json": {
    width: "number", height: "number", fps: "number", theme: "string", minFontPx: "number", minContrast: "number",
    scenes: { title: "number", command: "number", tree: "number", readme: "number", closing: "number" },
    motion: { fade: "number", reveal: "number", rise: "number", ease: "numbers", charsPerFrame: "number", commandDelay: "number", outputGap: "number", lineStagger: "number", minHold: "number" },
    type: { title: "number", command: "number", heading: "number", body: "number", chip: "number" },
    space: { pad: "number", inner: "number", gap: "number", radius: "number", leading: "number", border: "number", chipPadY: "number", chipPadX: "number" },
    tree: { visibleLines: "number", firstDelay: "number", lineStagger: "number", groupGap: "number", scroll: "number" },
    readme: { lines: "number", lineStagger: "number", focus: "string", focusGap: "number", dim: "number", dimOpacity: "number" },
    render: { crf: "number", posterFrame: "number" },
    contrast: "pairs",
  },
  "capture.json": {
    scratch: "string", project: "string", pluginLink: "string", pluginTarget: "string", snapshot: "string", dirs: "string",
    redact: { $list: { pattern: "string", to: "string" } },
    mask: { $list: { pattern: "string", to: "string" } },
    toolVersions: { $list: { name: "string", cmd: "string" } },
    dashboard: { width: "number", height: "number", settleMs: "number", timeoutMs: "number", minPngBytes: "number", outDir: "string" },
    stages: { $list: { id: "string", dashboard: { route: "text" }, templates: { $list: { path: "string", pick: "numbers" } },
      beats: { $list: { typed: "text", label: "text", steps: { $list: { id: "string", visible: "bool", cmd: "string", only: "strings" } } } } } },
  },
  "full-layout.json": {
    width: "number", height: "number", fps: "number", minFontPx: "number", minContrast: "number",
    type: { index: "number", body: "number", chip: "number", caption: "number", title: "number", note: "number", install: "number" },
    space: { pad: "number", inner: "number", gap: "number", radius: "number", leading: "number", border: "number", dot: "number", dotGap: "number", titlebar: "number", indexBar: "number", captionH: "number", chipPadY: "number", chipPadX: "number", blockGap: "number", cursor: "number" },
    window: { width: "number", height: "number" },
    host: { rows: "number", cols: "number", exitCols: "number" },
    browser: { imageWidth: "number" },
    folder: { visibleRows: "number", headerRows: "number", rowsPerSecond: "number", indent: "number", hide: "strings", collapse: "strings" },
    motion: { fade: "number", reveal: "number", rise: "number", ease: "numbers", typeCharsPerFrame: "number", cmdCharsPerFrame: "number", lineStagger: "number", beatDelay: "number", minHold: "number", dashHold: "number", noteWordsPerSecond: "number", installHold: "number", installGap: "number" },
    render: { crf: "number", posterFrame: "number" },
    contrast: "pairs",
  },
  "full-copy.json": {
    hostTitle: "string", terminalTitle: "string", exampleChip: "string", newChip: "string", exitLabel: "string", countLabel: "string", moreFiles: "string", templateCaption: "string", templateTitle: "string", note: "string", noteExtra: "string", prompt: { host: "string", shell: "string" },
    index: { install: "string", init: "string", explore: "string", design: "string", analysis: "string", write: "string" },
    install: { title: "string", caption: "string", tabs: "strings", lines: "strings" },
    stages: {
      init: { title: "string", host: "strings", folder: "string", dashboard: "string" },
      explore: { title: "string", host: "strings", template: "string", folder: "string", dashboard: "string" },
      design: { title: "string", host: "strings", template: "string", folder: "string", dashboard: "string" },
      analysis: { title: "string", host: "strings", folder: "string", dashboard: "string" },
      write: { title: "string", host: "strings", template: "string", folder: "string", dashboard: "string" },
    },
  },
  "paths.json": { capture: "string", data: "string", theme: "string", siteRoot: "string", tokens: "string", fontsDir: "string", video: "string", poster: "string", stages: "string", fullVideo: "string", fullPoster: "string" },
};

const isNum = (x) => typeof x === "number" && Number.isFinite(x);
const leaf = {
  text: (x) => typeof x === "string",
  bool: (x) => typeof x === "boolean",
  strings: (x) => Array.isArray(x) && x.every((a) => typeof a === "string"),
  number: isNum,
  string: (x) => typeof x === "string" && x.length > 0,
  numbers: (x) => Array.isArray(x) && x.length > 0 && x.every(isNum),
  pairs: (x) => Array.isArray(x) && x.every((a) => Array.isArray(a) && a.length === 2 && a.every((s) => typeof s === "string")),
};

const check = (v, s, path, file, errs) => {
  if (s.$list) {
    if (!Array.isArray(v)) return void errs.push(`${file}: ${path} must be a list`);
    return void v.forEach((item, i) => check(item, s.$list, `${path}[${i}]`, file, errs));
  }
  if (typeof s === "string") return void (leaf[s](v) || errs.push(`${file}: ${path} must be ${s}`));
  if (typeof v !== "object" || v === null || Array.isArray(v)) return void errs.push(`${file}: ${path} must be an object`);
  for (const k of Object.keys(s)) k in v ? check(v[k], s[k], `${path}.${k}`, file, errs) : errs.push(`${file}: missing key ${path}.${k}`);
  for (const k of Object.keys(v)) k in s || errs.push(`${file}: unknown key ${path}.${k}`);
};

export const loadConfig = (dir = join(root, "src/config")) => {
  const errs = [];
  const out = {};
  for (const [file, schema] of Object.entries(schemas)) {
    try {
      out[file.replace(".json", "")] = JSON.parse(readFileSync(join(dir, file), "utf8"));
      check(out[file.replace(".json", "")], schema, "$", `${dir}/${file}`, errs);
    } catch (e) {
      errs.push(`${dir}/${file}: ${e.message}`);
    }
  }
  if (errs.length) throw new Error(errs.join("\n"));
  return out;
};
