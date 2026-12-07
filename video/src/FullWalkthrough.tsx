import { loadFont } from "@remotion/fonts";
import { useEffect, useMemo, useState } from "react";
import { Series, staticFile, useDelayRender } from "remotion";
import copy from "./config/full-copy.json";
import capture from "./config/capture.json";
import layout from "./config/full-layout.json";
import data from "./data/stages.json";
import { Browser, Folder, Host, Install, Note, Template } from "./full/scenes";
import { scenes, type CaptureCfg, type Copy, type Data, type Layout, type Scene } from "./full/select";
import tokens from "./tokens.json";

const plan = (): Scene[] => scenes(data as unknown as Data, capture as unknown as CaptureCfg, copy as unknown as Copy, layout as unknown as Layout);
export const fullFrames = plan().reduce((a, s) => a + s.frames, 0);

const pick = (s: Scene) => {
  switch (s.kind) {
    case "install": return <Install />;
    case "note": return <Note />;
    case "host": return <Host stage={s.stage} beat={s.beat} />;
    case "template": return <Template stage={s.stage} />;
    case "folder": return <Folder stage={s.stage} />;
    case "browser": return <Browser stage={s.stage} />;
  }
};

export const FullWalkthrough = () => {
  const list = useMemo(plan, []);
  const { delayRender, continueRender, cancelRender } = useDelayRender();
  const [handle] = useState(() => delayRender("Loading font"));
  useEffect(() => {
    loadFont({ family: tokens.font.family, url: staticFile(tokens.font.file), weight: tokens.font.weight }).then(() => continueRender(handle)).catch(cancelRender);
  }, [handle, continueRender, cancelRender]);
  return (
    <Series>
      {list.map((s, i) => (
        <Series.Sequence key={`${s.kind}-${s.stage}-${i}`} durationInFrames={s.frames}>{pick(s)}</Series.Sequence>
      ))}
    </Series>
  );
};
