import { loadConfig } from "./config.mjs";
try { loadConfig(process.argv[2]); console.log("ok: config valid"); } catch (e) { console.error(e.message); process.exit(1); }
