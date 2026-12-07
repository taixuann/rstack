import { loadFont } from "@remotion/fonts";
import { useEffect, useMemo, useState } from "react";
import { Series, staticFile, useDelayRender } from "remotion";
import raw from "./data/init-capture.txt";
import { parseCapture } from "./parse";
import { Closing } from "./scenes/Closing";
import { Command } from "./scenes/Command";
import { Readme } from "./scenes/Readme";
import { Title } from "./scenes/Title";
import { Tree } from "./scenes/Tree";
import { layout, tokens } from "./theme";

export const totalFrames = Object.values(layout.scenes).reduce((a, b) => a + b, 0);

export const InitWalkthrough = () => {
  const capture = useMemo(() => parseCapture(raw, layout.readme.lines), []);
  const { delayRender, continueRender, cancelRender } = useDelayRender();
  const [handle] = useState(() => delayRender("Loading font"));
  useEffect(() => {
    loadFont({ family: tokens.font.family, url: staticFile(tokens.font.file), weight: tokens.font.weight }).then(() => continueRender(handle)).catch(cancelRender);
  }, [handle, continueRender, cancelRender]);
  const s = layout.scenes;
  return (
    <Series>
      <Series.Sequence durationInFrames={s.title}><Title /></Series.Sequence>
      <Series.Sequence durationInFrames={s.command}><Command capture={capture} /></Series.Sequence>
      <Series.Sequence durationInFrames={s.tree}><Tree capture={capture} /></Series.Sequence>
      <Series.Sequence durationInFrames={s.readme}><Readme capture={capture} /></Series.Sequence>
      <Series.Sequence durationInFrames={s.closing}><Closing /></Series.Sequence>
    </Series>
  );
};
