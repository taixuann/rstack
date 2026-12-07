import type { CSSProperties, ReactNode } from "react";
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { M, S, T, layout, mono, tokens, useProgress } from "./theme";

/** Scene wrapper: solid background, content fades in and out. The last scene holds its final card. */
export const Scene = ({ children, last = false }: { children: ReactNode; last?: boolean }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const opacity = last
    ? interpolate(frame, [0, M.fade], [0, 1], { extrapolateRight: "clamp" })
    : interpolate(frame, [0, M.fade, durationInFrames - M.fade, durationInFrames], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <AbsoluteFill style={{ backgroundColor: tokens.colors.bg, color: tokens.colors.ink }}>
      <AbsoluteFill style={{ opacity }}>{children}</AbsoluteFill>
    </AbsoluteFill>
  );
};

/** Fades and rises into place at frame `at`. */
export const Reveal = ({ at, children, style }: { at: number; children: ReactNode; style?: CSSProperties }) => {
  const p = useProgress(at);
  return <div style={{ opacity: p, translate: `0 ${(1 - p) * M.rise}px`, ...style }}>{children}</div>;
};

/** Terminal block: monospace card sized to the frame. */
export const Terminal = ({ children, height }: { children: ReactNode; height?: number }) => (
  <AbsoluteFill style={{ padding: S.pad, justifyContent: "center" }}>
    <div
      style={{
        backgroundColor: tokens.colors["s-base"],
        border: `${S.border}px solid ${tokens.colors.rule}`,
        borderRadius: S.radius,
        padding: S.inner,
        fontFamily: mono,
        fontSize: T.body,
        lineHeight: S.leading,
        height,
        boxSizing: "border-box",
        overflow: "hidden",
      }}
    >
      {children}
    </div>
  </AbsoluteFill>
);

export const lineHeightPx = T.body * S.leading;

/** One terminal line. Wraps instead of shrinking. */
export const Line = ({ children, color = tokens.colors.ink, style }: { children: ReactNode; color?: string; style?: CSSProperties }) => (
  <div style={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere", minHeight: lineHeightPx, color, ...style }}>{children}</div>
);

/** Shell prompt line: the `$` in accent, the rest in ink. */
export const Prompt = ({ text, chars }: { text: string; chars?: number }) => {
  const shown = chars === undefined ? text : text.slice(0, chars);
  return (
    <Line>
      <span style={{ color: tokens.colors["accent-high"] }}>{shown.slice(0, 1)}</span>
      {shown.slice(1)}
    </Line>
  );
};

export const chipStyle = (state: keyof typeof tokens.state): CSSProperties => ({
  backgroundColor: tokens.state[state].tint,
  color: tokens.state[state].ink,
  borderRadius: S.radius,
  padding: `${S.chipPadY}px ${S.chipPadX}px`,
  fontFamily: mono,
  fontSize: T.chip,
});

export { layout };
