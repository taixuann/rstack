// Pure selector shared by the scenes and by scripts/check-stages.mjs: turns stages.json plus config into the exact strings the composition shows,
// and the frame schedule. Erasable TypeScript only, so node can import it. Nothing here holds a literal line, colour or size.

export type Step = { id: string; beat: number; visible: boolean; cmd: string; exit: number; stdout: string };
export type Stage = {
  id: string;
  steps: Step[];
  snapshot: string[];
  dirs: string[];
  newPaths: string[];
  templates: { path: string; pick: number[]; lines: string[] }[];
  dashboard: { route: string; title: string; png: string; bytes: number };
  hash: string;
};
export type Data = { meta: Record<string, unknown>; stages: Stage[] };
export type CaptureCfg = { project: string; stages: { id: string; beats: { typed: string; label: string; steps: { id: string; visible: boolean; only: string[] }[] }[] }[] };
export type Layout = {
  fps: number;
  host: { rows: number; cols: number; exitCols: number };
  window: { width: number; height: number };
  space: { leading: number; titlebar: number; inner: number; blockGap: number };
  type: { body: number };
  folder: { visibleRows: number; rowsPerSecond: number; hide: string[]; collapse: string[] };
  motion: Record<"fade" | "reveal" | "typeCharsPerFrame" | "cmdCharsPerFrame" | "lineStagger" | "beatDelay" | "minHold" | "dashHold" | "noteWordsPerSecond" | "installHold" | "installGap", number>;
};
export type Copy = {
  note: string;
  noteExtra: string;
  install: { lines: string[] };
  stages: Record<string, { host: string[] }>;
};

export type Block = { id: string; cmd: string; exit: number; lines: string[] };
export type HostBeat = { typed: string; label: string; blocks: Block[] };

const keep = (lines: string[], only: string[]): string[] => {
  if (only.length === 0) return lines;
  const res = only.map((p) => new RegExp(p));
  return lines.filter((l) => res.some((r) => r.test(l)));
};

/** What the host window shows for one stage: the typed command, then each visible step with its selected real stdout lines. */
export const hostBeats = (stage: Stage, cfg: CaptureCfg): HostBeat[] => {
  const planned = cfg.stages.find((s) => s.id === stage.id);
  if (!planned) throw new Error(`stage ${stage.id} is not in capture.json`);
  return planned.beats.map((beat, bi) => ({
    typed: beat.typed,
    label: beat.label,
    blocks: beat.steps
      .filter((s) => s.visible)
      .map((s) => {
        const rec = stage.steps.find((x) => x.id === s.id && x.beat === bi);
        if (!rec) throw new Error(`stage ${stage.id}: step ${s.id} is missing from stages.json`);
        return { id: s.id, cmd: rec.cmd, exit: rec.exit, lines: keep(rec.stdout === "" ? [] : rec.stdout.split("\n"), s.only) };
      }),
  }));
};

const wrapRows = (text: string, cols: number): number => Math.max(1, Math.ceil(text.length / cols));
/** Rows one beat needs in the host window: typed line, then per block the command, the output lines and a gap counted as a fraction of a row. */
export const beatRows = (b: HostBeat, L: Layout): number => {
  const gap = L.space.blockGap / (L.type.body * L.space.leading);
  let rows = b.typed ? 1 : 0;
  for (const k of b.blocks) rows += wrapRows(`$ ${k.cmd}`, L.host.cols - L.host.exitCols) + k.lines.reduce((a, l) => a + wrapRows(l, L.host.cols), 0) + gap;
  return rows;
};

export type FolderRow = { path: string; name: string; depth: number; isDir: boolean; isNew: boolean; more: number; isMore: boolean };
/** Folder window rows: every new path plus its parent folders, in snapshot order. Paths matching `hide` are dropped; paths under a `collapse` prefix become one count row. */
export const folderRows = (stage: Stage, L: Layout): FolderRow[] => {
  const hide = L.folder.hide.map((p) => new RegExp(p));
  const collapse = L.folder.collapse.map((p) => new RegExp(p));
  const isNew = new Set(stage.newPaths);
  const all = stage.snapshot.filter((p) => !hide.some((r) => r.test(p)));
  const dirs = new Set(stage.dirs);
  const wanted = new Set<string>();
  for (const p of all) {
    if (!isNew.has(p)) continue;
    wanted.add(p);
    let up = p;
    while (up.includes("/")) {
      up = up.slice(0, up.lastIndexOf("/"));
      wanted.add(up);
    }
  }
  const rows: FolderRow[] = [];
  const tail = new Map<string, number>();
  for (const p of all) {
    if (!wanted.has(p) || p === ".") continue;
    const prefix = collapse.map((r) => p.match(r)?.[0]).find((m) => m !== undefined);
    if (prefix && p !== prefix) {
      tail.set(prefix, (tail.get(prefix) ?? 0) + 1);
      continue;
    }
    const parts = p.replace(/^\.\//, "").split("/");
    rows.push({ path: p, name: parts[parts.length - 1], depth: parts.length - 1, isDir: dirs.has(p), isNew: isNew.has(p), more: 0, isMore: false });
  }
  return rows.flatMap((r) => {
    const n = tail.get(r.path);
    return n ? [r, { path: `${r.path}/…`, name: "", depth: r.depth + 1, isDir: false, isNew: r.isNew, more: n, isMore: true }] : [r];
  });
};

/** Items in the snapshot and new items; the root `.` is not counted. */
export const itemCount = (stage: Stage): number => stage.snapshot.filter((p) => p !== ".").length;
export const newCount = (stage: Stage): number => stage.newPaths.filter((p) => p !== ".").length;

// ---- frame schedules -------------------------------------------------------------------------------------------------

export type BeatSchedule = { typedEnd: number; blocks: { cmdStart: number; cmdEnd: number; lineStart: number[] }[]; end: number };
export const beatSchedule = (b: HostBeat, L: Layout): BeatSchedule => {
  const M = L.motion;
  let t = M.beatDelay;
  if (b.typed) t += Math.ceil((b.typed.length + (b.label ? b.label.length + 1 : 0)) / M.typeCharsPerFrame) + M.lineStagger;
  const typedEnd = t;
  const blocks = b.blocks.map((k) => {
    const cmdStart = t;
    const cmdEnd = t + Math.ceil(k.cmd.length / M.cmdCharsPerFrame);
    const lineStart = k.lines.map((_, i) => cmdEnd + M.lineStagger * (i + 1));
    t = (lineStart[lineStart.length - 1] ?? cmdEnd) + M.reveal;
    return { cmdStart, cmdEnd, lineStart };
  });
  return { typedEnd, blocks, end: t };
};

export const folderSchedule = (rows: FolderRow[], L: Layout) => {
  const hidden = Math.max(0, rows.length - L.folder.visibleRows);
  const scroll = Math.ceil((hidden / L.folder.rowsPerSecond) * L.fps);
  const start = L.motion.beatDelay + L.motion.reveal;
  return { scrollStart: start, scrollEnd: start + scroll, hidden, end: start + scroll };
};

export type Scene =
  | { kind: "install"; stage: "install"; frames: number }
  | { kind: "note"; stage: "install"; frames: number }
  | { kind: "host"; stage: string; beat: number; frames: number; content: number }
  | { kind: "template"; stage: string; frames: number; content: number }
  | { kind: "folder"; stage: string; frames: number; content: number }
  | { kind: "browser"; stage: string; frames: number; content: number };

/** Every scene in order with its frame count: content time + the minimum hold + a fade out. */
export const scenes = (data: Data, cfg: CaptureCfg, copy: Copy, L: Layout): Scene[] => {
  const M = L.motion;
  const out: Scene[] = [];
  const typed = Math.max(...copy.install.lines.map((l) => l.length));
  const installFrames = M.beatDelay + copy.install.lines.length * (Math.ceil(typed / M.typeCharsPerFrame) + M.installGap) + M.installHold + M.fade;
  out.push({ kind: "install", stage: "install", frames: installFrames });
  out.push({ kind: "note", stage: "install", frames: Math.ceil((`${copy.note} ${copy.noteExtra}`.split(/\s+/).length / M.noteWordsPerSecond) * L.fps) + M.reveal + M.fade });
  for (const st of data.stages) {
    hostBeats(st, cfg).forEach((b, i) => {
      const content = beatSchedule(b, L).end;
      out.push({ kind: "host", stage: st.id, beat: i, content, frames: content + M.minHold + M.fade });
    });
    if (st.templates.length) {
      const lines = st.templates.reduce((a, t) => a + t.lines.length + 1, 0);
      const content = M.beatDelay + lines * M.lineStagger + M.reveal;
      out.push({ kind: "template", stage: st.id, content, frames: content + M.minHold + M.fade });
    }
    const content = folderSchedule(folderRows(st, L), L).end;
    out.push({ kind: "folder", stage: st.id, content, frames: content + M.minHold + M.fade });
    out.push({ kind: "browser", stage: st.id, content: M.reveal, frames: M.reveal + M.dashHold + M.fade });
  }
  return out;
};

/** Every string the composition draws that comes from the record, for the check to compare against it. */
export const shownFromRecord = (data: Data, cfg: CaptureCfg, L: Layout) => {
  const cmds: string[] = [];
  const typed: { typed: string; label: string }[] = [];
  const lines: { stage: string; step: string; line: string }[] = [];
  const paths: { stage: string; path: string }[] = [];
  const templateLines: { path: string; line: string }[] = [];
  const pngs: string[] = [];
  for (const st of data.stages) {
    hostBeats(st, cfg).forEach((b) => {
      typed.push({ typed: b.typed, label: b.label });
      b.blocks.forEach((k) => {
        cmds.push(k.cmd);
        k.lines.forEach((line) => lines.push({ stage: st.id, step: k.id, line }));
      });
    });
    folderRows(st, L).forEach((r) => r.isMore || paths.push({ stage: st.id, path: r.path }));
    st.templates.forEach((t) => t.lines.forEach((line) => templateLines.push({ path: t.path, line })));
    pngs.push(st.dashboard.png);
  }
  return { cmds, typed, lines, paths, templateLines, pngs };
};
