import { useCurrentFrame } from "remotion";
import type { Capture } from "../parse";
import { commandSchedule } from "../schedule";
import { layout, M, tokens } from "../theme";
import { Line, Prompt, Reveal, Scene, Terminal } from "../ui";

export const Command = ({ capture }: { capture: Capture }) => {
  const frame = useCurrentFrame();
  const t = commandSchedule(capture, layout);
  const chars = Math.max(0, Math.floor((frame - t.typeStart) * M.charsPerFrame));
  return (
    <Scene>
      <Terminal>
        <Prompt text={capture.command} chars={chars} />
        <Reveal at={t.created}>
          <Line>{capture.created}</Line>
        </Reveal>
        <Reveal at={t.skipped}>
          <Line color={tokens.colors.mute}>{capture.skipped}</Line>
        </Reveal>
      </Terminal>
    </Scene>
  );
};
