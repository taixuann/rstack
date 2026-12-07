import { layout, S, tokens, useProgress } from "../theme";
import type { Capture } from "../parse";
import { readmeSchedule } from "../schedule";
import { Line, Reveal, Scene, Terminal } from "../ui";

export const Readme = ({ capture }: { capture: Capture }) => {
  const t = readmeSchedule(capture, layout);
  const dim = useProgress(t.focus, layout.readme.dim);
  return (
    <Scene>
      <Terminal>
        <Line color={tokens.colors.mute} style={{ marginBottom: S.gap / 2 }}>{capture.readmeName}</Line>
        {capture.readme.map((line, i) => {
          const focus = line === layout.readme.focus;
          return (
            <Reveal key={i} at={t.lineStart[i]}>
              <Line
                color={focus ? tokens.state.explore.ink : tokens.colors.ink}
                style={{
                  opacity: focus ? 1 : 1 - dim * (1 - layout.readme.dimOpacity),
                  backgroundColor: focus ? tokens.state.explore.tint : "transparent",
                  borderRadius: S.radius / 2,
                  paddingInline: focus ? S.gap / 2 : 0,
                  marginInline: focus ? -S.gap / 2 : 0,
                }}
              >
                {line}
              </Line>
            </Reveal>
          );
        })}
      </Terminal>
    </Scene>
  );
};
