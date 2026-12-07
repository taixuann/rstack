// Renders the MP4 and the poster still. Every number comes from src/config.
import { execFileSync } from "node:child_process";
import { loadConfig, root } from "./config.mjs";

const { layout, paths } = loadConfig();
const run = (args) => execFileSync("npx", ["remotion", ...args], { cwd: root, stdio: "inherit" });
const common = ["InitWalkthrough", "--license-key=free-license", "--is-production=false"];
run(["render", common[0], paths.video, "--codec=h264", "--pixel-format=yuv420p", `--crf=${layout.render.crf}`, ...common.slice(1)]);
run(["still", common[0], paths.poster, `--frame=${layout.render.posterFrame}`, ...common.slice(1)]);
