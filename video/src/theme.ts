import { Easing, interpolate, useCurrentFrame } from "remotion";
import layout from "./config/layout.json";
import tokens from "./tokens.json";

export { layout, tokens };
export const { type: T, space: S, motion: M } = layout;
export const sans = `"${tokens.font.family}", ${tokens.font.fallback}`;
export const mono = tokens.mono;
const ease = Easing.bezier(M.ease[0], M.ease[1], M.ease[2], M.ease[3]);

/** 0 to 1 over `frames` starting at `at`, eased out. */
export const useProgress = (at: number, frames = M.reveal): number => {
  const frame = useCurrentFrame();
  return interpolate(frame, [at, at + frames], [0, 1], { easing: ease, extrapolateLeft: "clamp", extrapolateRight: "clamp" });
};
