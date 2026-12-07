// Builds a scratch example project and runs the plugin's REAL scripts on it, stage by stage. Nothing here invents output.
// For each stage it records every command, exit code and stdout, a find snapshot, the new paths (computed), and a screenshot of the real dashboard.
// usage: node scripts/capture-stages.mjs [--out <stages.json>] [--png-dir <dir>]
import { spawnSync } from "node:child_process";
import { existsSync, mkdirSync, readdirSync, readFileSync, rmSync, symlinkSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { loadConfig, root } from "./config.mjs";
import { shootDashboard } from "./dashboard-shot.mjs";
import { normalise, redact, sha, stageHash } from "./stage-lib.mjs";

const { capture: cfg, paths } = loadConfig();
const arg = (flag, dflt) => (process.argv.includes(flag) ? process.argv[process.argv.indexOf(flag) + 1] : dflt);
const outJson = resolve(root, arg("--out", paths.stages));
const pngDir = resolve(root, arg("--png-dir", cfg.dashboard.outDir));
const scratch = resolve(root, cfg.scratch);
const project = join(scratch, cfg.project);
const repo = resolve(root, "..");

const sh = (cmd, cwd = scratch) => {
  const r = spawnSync("sh", ["-c", cmd], { cwd, encoding: "utf8", env: { ...process.env, PYTHONDONTWRITEBYTECODE: "1" } });
  return { exit: r.status ?? 1, stdout: r.stdout + r.stderr };
};

// Fresh scratch project. tools/ (the figrecipe virtualenv, see the report) stays; everything else is rebuilt.
if (!existsSync(join(scratch, "tools/figrecipe/.venv/bin/python"))) throw new Error(`${scratch}/tools/figrecipe/.venv is missing; install figrecipe there first`);
rmSync(project, { recursive: true, force: true });
rmSync(join(scratch, cfg.pluginLink), { force: true });
symlinkSync(cfg.pluginTarget, join(scratch, cfg.pluginLink));
mkdirSync(pngDir, { recursive: true });

const snapshot = () => sh(cfg.snapshot, project).stdout.split("\n").filter(Boolean);
const dirsOf = () => sh(cfg.dirs, project).stdout.split("\n").filter(Boolean);
const stripBlank = (t) => t.split("\n").filter((l) => l.trim() !== "");

const stages = [];
let prev = [];
for (const st of cfg.stages) {
  const steps = [];
  for (const beat of st.beats) {
    for (const step of beat.steps) {
      const r = sh(step.cmd);
      steps.push({ id: step.id, beat: st.beats.indexOf(beat), visible: step.visible, cmd: step.cmd, exit: r.exit, stdout: redact(cfg, stripBlank(r.stdout).join("\n")) });
      console.log(`${st.id}/${step.id}: exit ${r.exit}`);
    }
  }
  const snap = existsSync(project) ? snapshot() : [];
  const dirs = existsSync(project) ? dirsOf() : [];
  const before = new Set(prev);
  const newPaths = snap.filter((p) => !before.has(p));
  prev = snap;

  const templates = st.templates.map((t) => {
    const lines = readFileSync(join(repo, t.path), "utf8").split("\n");
    return { path: t.path, pick: t.pick, lines: t.pick.map((n) => lines[n - 1]) };
  });

  const html = join(project, "dashboard/rstack.html");
  const png = `${st.id}-dashboard.png`;
  const shot = await shootDashboard(html, st.dashboard.route, join(pngDir, png), cfg.dashboard);
  console.log(`${st.id}: dashboard ${shot.bytes} bytes, route "${shot.route}", title "${shot.title}"`);

  const stage = { id: st.id, steps, snapshot: snap, dirs, newPaths, templates, dashboard: { route: shot.route, title: shot.title, png: `stages/${png}`, bytes: shot.bytes } };
  stage.hash = stageHash(cfg, stage);
  stages.push(stage);
}

// Provenance of the capture: what ran, with what, on what.
const first = (cmd) => sh(cmd).stdout.trim().split("\n")[0];
const scriptPaths = [...new Set(cfg.stages.flatMap((s) => s.beats.flatMap((b) => b.steps.flatMap((x) => x.cmd.match(/skills\/\S+\.(?:py|mjs)/g) ?? []))))];
const chromeDir = join(root, "node_modules/.remotion/chrome-headless-shell");
const pkg = JSON.parse(readFileSync(join(root, "package.json"), "utf8"));
const plugin = JSON.parse(readFileSync(join(repo, ".claude-plugin/plugin.json"), "utf8"));
const git = (a) => spawnSync("git", ["-C", repo, ...a], { encoding: "utf8" }).stdout.trim();
const meta = {
  date: new Date().toISOString().slice(0, 10),
  versions: { ...Object.fromEntries(cfg.toolVersions.map((t) => [t.name, first(t.cmd)])), remotion: pkg.dependencies.remotion, rstack: plugin.version, chrome: readdirSync(chromeDir).find((d) => /^\d/.test(d)) ?? "unknown" },
  repo: { head: git(["rev-parse", "--short", "HEAD"]), dirtyFiles: git(["status", "--porcelain"]).split("\n").filter(Boolean).length },
  scripts: Object.fromEntries(scriptPaths.map((p) => [p, sha(readFileSync(join(repo, p), "utf8"))])),
  snapshotCommand: cfg.snapshot,
  dirsCommand: cfg.dirs,
  redactions: cfg.redact.map((r) => `${r.pattern} -> ${r.to}`),
};

mkdirSync(dirname(outJson), { recursive: true });
writeFileSync(outJson, `${JSON.stringify({ meta, stages }, null, 2)}\n`);
console.log(`ok: wrote ${outJson}`);
