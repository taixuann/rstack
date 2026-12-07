import { Composition } from "remotion";
import { InitWalkthrough, totalFrames } from "./InitWalkthrough";
import { FullWalkthrough, fullFrames } from "./FullWalkthrough";
import fullLayout from "./config/full-layout.json";
import { layout } from "./theme";

export const Root = () => (
  <>
    <Composition id="InitWalkthrough" component={InitWalkthrough} durationInFrames={totalFrames} fps={layout.fps} width={layout.width} height={layout.height} />
    <Composition id="FullWalkthrough" component={FullWalkthrough} durationInFrames={fullFrames} fps={fullLayout.fps} width={fullLayout.width} height={fullLayout.height} />
  </>
);
