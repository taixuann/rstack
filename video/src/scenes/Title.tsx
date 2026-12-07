import { AbsoluteFill } from "remotion";
import copy from "../config/copy.json";
import { M, S, T, mono, sans, tokens } from "../theme";
import { Reveal, Scene, chipStyle } from "../ui";

export const Title = () => (
  <Scene>
    <AbsoluteFill style={{ justifyContent: "center", padding: S.pad * 2, gap: S.gap * 2 }}>
      <Reveal at={M.fade / 3}>
        <div style={{ fontFamily: sans, fontWeight: 700, fontSize: T.title, color: tokens.colors.ink }}>{copy.title.heading}</div>
      </Reveal>
      <Reveal at={M.fade / 3 + M.reveal} style={{ alignSelf: "flex-start" }}>
        <div style={{ ...chipStyle("explore"), fontFamily: mono, fontSize: T.command, padding: `${S.gap}px ${S.gap * 1.5}px` }}>
          {copy.title.command}
        </div>
      </Reveal>
    </AbsoluteFill>
  </Scene>
);
