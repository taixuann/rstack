// Derives src/tokens.json and the font copy from the site's theme.json. No second palette (config-first rule 5).
import { copyFileSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { basename, join, resolve } from "node:path";
import { loadConfig, root } from "./config.mjs";

const { layout, paths } = loadConfig();
const theme = JSON.parse(readFileSync(resolve(root, paths.theme), "utf8"));
const m = layout.theme;
const pick = (v) => (typeof v === "string" ? v : v[m]);

const fontSrc = resolve(root, paths.siteRoot, "src/assets/fonts", basename(theme.fonts.font.file));
mkdirSync(resolve(root, paths.fontsDir), { recursive: true });
copyFileSync(fontSrc, join(resolve(root, paths.fontsDir), basename(fontSrc)));

const tokens = {
  mode: m,
  colors: Object.fromEntries(Object.entries(theme.colors).map(([k, v]) => [k, pick(v)])),
  state: Object.fromEntries(Object.entries(theme.states).map(([k, v]) => [k, { tint: pick(v.tint), ink: pick(v.ink) }])),
  font: { family: theme.fonts.font.family, fallback: theme.fonts.font.fallback, weight: theme.fonts.font.weight, file: `fonts/${basename(fontSrc)}` },
  mono: theme.fonts.mono.fallback,
};

const lum = (hex) => {
  const c = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255).map((x) => (x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4));
  return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
};
const get = (p) => p.split(".").reduce((o, k) => o?.[k], tokens);
const bad = [];
for (const [a, b] of layout.contrast) {
  const [x, y] = [lum(get(a)), lum(get(b))].sort((p, q) => q - p);
  const r = (x + 0.05) / (y + 0.05);
  console.log(`contrast ${a} on ${b}: ${r.toFixed(2)}`);
  if (r < layout.minContrast) bad.push(`${a} on ${b} = ${r.toFixed(2)} < ${layout.minContrast}`);
}
if (bad.length) { console.error(`FAIL contrast:\n${bad.join("\n")}`); process.exit(1); }
writeFileSync(resolve(root, paths.tokens), `${JSON.stringify(tokens, null, 2)}\n`);
console.log(`ok: wrote ${paths.tokens} (${m} mode)`);
