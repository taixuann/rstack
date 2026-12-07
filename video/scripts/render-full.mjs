// Renders the FullWalkthrough MP4 and poster. Own entry so InitWalkthrough's outputs are never touched. Every number comes from src/config.
import { execFileSync } from "node:child_process";
import { loadConfig, root } from "./config.mjs";

const { paths, "full-layout": full } = loadConfig();
const run = (args) => execFileSync("npx", ["remotion", ...args], { cwd: root, stdio: "inherit" });
const id = "FullWalkthrough";
const flags = ["--license-key=free-license", "--is-production=false"];
run(["render", id, paths.fullVideo, "--codec=h264", "--pixel-format=yuv420p", `--crf=${full.render.crf}`, ...flags]);
run(["still", id, paths.fullPoster, `--frame=${full.render.posterFrame}`, ...flags]);
