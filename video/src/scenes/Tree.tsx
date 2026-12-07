import { Easing, interpolate, useCurrentFrame } from "remotion";
import type { Capture } from "../parse";
import { treeSchedule } from "../schedule";
import { layout, M, S, tokens } from "../theme";
import { Line, Prompt, Reveal, Scene, Terminal, lineHeightPx } from "../ui";

const { visibleLines, scroll } = layout.tree;
// shortcut: a name with an extension is a file, anything else a folder. Empty folders carry no marker, so the capture has no better signal.
const isFolder = (line: string) => line === "." || !/\.[A-Za-z0-9]+$/.test(line);

export const Tree = ({ capture }: { capture: Capture }) => {
  const frame = useCurrentFrame();
  const { start } = treeSchedule(capture, layout);
  const ease = Easing.bezier(M.ease[0], M.ease[1], M.ease[2], M.ease[3]);
  // Each line past the window scrolls the list up by one line, eased, so the newest folder stays in view.
  const offset = start.reduce(
    (sum, s, i) => (i < visibleLines ? sum : sum + interpolate(frame, [s, s + scroll], [0, 1], { easing: ease, extrapolateLeft: "clamp", extrapolateRight: "clamp" })),
    0,
  ) * lineHeightPx;
  return (
    <Scene>
      <Terminal>
        <Prompt text={capture.findCommand} />
        <div style={{ height: visibleLines * lineHeightPx, overflow: "hidden", marginTop: S.gap / 2 }}>
          <div style={{ translate: `0 ${-offset}px` }}>
            {capture.tree.map((line, i) => (
              <Reveal key={line} at={start[i]}>
                <Line color={isFolder(line) ? tokens.colors["accent-high"] : tokens.colors.ink}>{line}</Line>
              </Reveal>
            ))}
          </div>
        </div>
      </Terminal>
    </Scene>
  );
};
