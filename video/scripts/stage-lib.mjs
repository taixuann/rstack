// Shared by capture-stages.mjs and check-stages.mjs: redaction, masking, hashing. Patterns come from src/config/capture.json.
import { createHash } from "node:crypto";

export const sha = (text) => createHash("sha256").update(text).digest("hex");
const apply = (rules, text) => rules.reduce((t, r) => t.replace(new RegExp(r.pattern, "g"), r.to), text);

/** A local path becomes <capture>/..., so the video never shows a home folder. */
export const redact = (cfg, text) => apply(cfg.redact, text);
/** Run ids and clock times differ per run; the hash ignores them, the shown text keeps them. */
export const normalise = (cfg, text) => apply(cfg.mask, text);

/** One hash per stage: every command, exit code, stdout and the new paths, masked. */
export const stageHash = (cfg, stage) =>
  sha(JSON.stringify({ steps: stage.steps.map((s) => [s.cmd, s.exit, normalise(cfg, s.stdout)]), newPaths: stage.newPaths.map((p) => normalise(cfg, p)) }));
