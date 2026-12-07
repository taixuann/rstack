// Shared pieces of the FullWalkthrough: tokens, window frame, index bar, caption, easing. No literal colour, size or sentence.
import type { CSSProperties, ReactNode } from "react";
import { AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import capture from "../config/capture.json";
import copy from "../config/full-copy.json";
import layout from "../config/full-layout.json";
import tokens from "../tokens.json";
import { mono, sans } from "../theme";

export { capture, copy, layout, mono, sans, tokens };
export const { type: T, space: S, motion: M, window: W } = layout;
const ease = Easing.bezier(M.ease[0], M.ease[1], M.ease[2], M.ease[3]);

/** 0 to 1 over `frames` from frame `at`, eased out. */
export const useP = (at: number, frames = M.reveal): number => {
  const f = useCurrentFrame();
  return interpolate(f, [at, at + frames], [0, 1], { easing: ease, extrapolateLeft: "clamp", extrapolateRight: "clamp" });
};
export const useEase = (from: number, to: number, a: number, b: number): number => {
  const f = useCurrentFrame();
  if (b <= a) return to;
  return interpolate(f, [a, b], [from, to], { easing: ease, extrapolateLeft: "clamp", extrapolateRight: "clamp" });
};

export const fill = (tpl: string, vars: Record<string, string | number>): string => Object.entries(vars).reduce((t, [k, v]) => t.replace(`{${k}}`, String(v)), tpl);

const stageOrder = Object.keys(copy.index) as (keyof typeof copy.index)[];

const Dots = () => (
  <div style={{ display: "flex", gap: S.dotGap }}>
    {[tokens.state.design.ink, tokens.state.write.ink, tokens.state.analysis.ink].map((c) => (
      <div key={c} style={{ width: S.dot, height: S.dot, borderRadius: S.dot, backgroundColor: c }} />
    ))}
  </div>
);

/** A generic window: three dots, a title, then content. No logo. */
export const Window = ({ title, right, children, width = W.width, height = W.height }: { title: ReactNode; right?: ReactNode; children: ReactNode; width?: number; height?: number }) => (
  <div style={{ width, height, boxSizing: "border-box", display: "flex", flexDirection: "column", border: `${S.border}px solid ${tokens.colors.rule}`, borderRadius: S.radius, backgroundColor: tokens.colors["s-base"], overflow: "hidden" }}>
    <div style={{ height: S.titlebar, flexShrink: 0, display: "flex", alignItems: "center", gap: S.inner, padding: `0 ${S.inner}px`, borderBottom: `${S.border}px solid ${tokens.colors.rule}`, fontFamily: sans, fontSize: T.body, color: tokens.colors.mute }}>
      <Dots />
      <div style={{ flexGrow: 1, color: tokens.colors.ink, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>{title}</div>
      {right}
    </div>
    <div style={{ flexGrow: 1, minHeight: 0, position: "relative" }}>{children}</div>
  </div>
);

export const Chip = ({ children, state, style }: { children: ReactNode; state: keyof typeof tokens.state; style?: CSSProperties }) => (
  <span style={{ backgroundColor: tokens.state[state].tint, color: tokens.state[state].ink, borderRadius: S.radius, padding: `${S.chipPadY}px ${S.chipPadX}px`, fontFamily: mono, fontSize: T.chip, whiteSpace: "nowrap", ...style }}>{children}</span>
);

/** Stage index (Install, Init, ...): the current stage is a filled pill. A chip on the right says the data is example data. */
export const IndexBar = ({ stage }: { stage: string }) => (
  <div style={{ position: "absolute", left: S.pad, right: S.pad, top: S.gap, height: S.indexBar, display: "flex", alignItems: "center", gap: S.gap, fontFamily: sans, fontSize: T.index }}>
    {stageOrder.map((k) => (
      <div key={k} style={{ padding: `${S.chipPadY}px ${S.chipPadX}px`, borderRadius: S.radius, backgroundColor: k === stage ? tokens.colors["accent-low"] : "transparent", color: k === stage ? tokens.colors["accent-high"] : tokens.colors.mute }}>
        {copy.index[k]}
      </div>
    ))}
    <div style={{ flexGrow: 1 }} />
    <Chip state="closed">{copy.exampleChip}</Chip>
  </div>
);

/** Scene shell: index bar, a centred content area that fades in and out, then the title and caption lines. */
export const Shell = ({ stage, title, caption, children }: { stage: string; title: string; caption: string; children: ReactNode }) => {
  const f = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const opacity = interpolate(f, [0, M.fade, durationInFrames - M.fade, durationInFrames], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <AbsoluteFill style={{ backgroundColor: tokens.colors.bg, color: tokens.colors.ink, fontFamily: sans }}>
      <IndexBar stage={stage} />
      <AbsoluteFill style={{ top: S.indexBar + S.gap * 2, height: layout.height - (S.indexBar + S.gap * 3 + S.captionH), alignItems: "center", justifyContent: "center", opacity }}>{children}</AbsoluteFill>
      <div style={{ position: "absolute", left: S.pad, right: S.pad, bottom: S.gap, height: S.captionH, opacity, fontSize: T.caption, lineHeight: S.leading }}>
        <div style={{ color: tokens.colors.ink, fontWeight: tokens.font.weight.split(" ")[1] }}>{title}</div>
        <div style={{ color: tokens.colors.mute }}>{caption}</div>
      </div>
    </AbsoluteFill>
  );
};
