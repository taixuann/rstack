import { AbsoluteFill } from "remotion";
import copy from "../config/copy.json";
import { layout, M, S, T, sans, tokens } from "../theme";
import { Reveal, Scene, chipStyle } from "../ui";

export const Closing = () => (
  <Scene last>
    <AbsoluteFill style={{ justifyContent: "center", padding: S.pad * 2, gap: S.gap * 2 }}>
      <Reveal at={M.fade / 3}>
        <div style={{ fontFamily: sans, fontWeight: 700, fontSize: T.heading, color: tokens.colors.ink }}>{copy.closing.heading}</div>
      </Reveal>
      <Reveal at={M.fade / 3 + M.reveal} style={{ alignSelf: "flex-start" }}>
        <div style={chipStyle("explore")}>{layout.readme.focus}</div>
      </Reveal>
    </AbsoluteFill>
  </Scene>
);
