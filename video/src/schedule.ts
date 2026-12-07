// Frame schedules for the scenes that reveal line by line. Pure, so check-capture.mjs can assert they fit.
import type { Capture } from "./parse.ts";

type Layout = {
  motion: { reveal: number; charsPerFrame: number; commandDelay: number; outputGap: number; lineStagger: number; minHold: number };
  tree: { firstDelay: number; lineStagger: number; groupGap: number };
  readme: { lineStagger: number; focusGap: number; dim: number };
  scenes: { command: number; tree: number; readme: number };
};

export const commandSchedule = (c: Capture, L: Layout) => {
  const typed = L.motion.commandDelay + Math.ceil(c.command.length / L.motion.charsPerFrame);
  const created = typed + L.motion.outputGap;
  const skipped = created + L.motion.lineStagger;
  return { typeStart: L.motion.commandDelay, typed, created, skipped, end: skipped + L.motion.reveal };
};

export const treeSchedule = (c: Capture, L: Layout) => {
  const start: number[] = [];
  let t = L.tree.firstDelay;
  for (const g of c.groups) {
    g.lines.forEach((_, k) => start.push(t + k * L.tree.lineStagger));
    t += (g.lines.length - 1) * L.tree.lineStagger + L.tree.groupGap;
  }
  return { start, end: start[start.length - 1] + L.motion.reveal };
};

export const readmeSchedule = (c: Capture, L: Layout) => {
  const lineStart = c.readme.map((_, i) => L.tree.firstDelay + i * L.readme.lineStagger);
  const focus = lineStart[lineStart.length - 1] + L.motion.reveal + L.readme.focusGap;
  return { lineStart, focus, end: focus + L.readme.dim };
};

export const fits = (c: Capture, L: Layout): string[] => {
  const out: string[] = [];
  const need = (name: string, end: number, scene: number) => {
    if (end + L.motion.minHold > scene) out.push(`${name}: finishes at frame ${end}, scene is ${scene} frames, needs ${L.motion.minHold} hold`);
  };
  need("command", commandSchedule(c, L).end, L.scenes.command);
  need("tree", treeSchedule(c, L).end, L.scenes.tree);
  need("readme", readmeSchedule(c, L).end, L.scenes.readme);
  return out;
};
