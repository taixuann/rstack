// Draws the run cabinet: an isometric filing cabinet whose drawers are runs and whose tabs are the files a run keeps.
// Built at site build time with the vendored anatomy kit (MIT). The drawer geometry is static; the page script only slides drawers.
import * as k from '../../vendor/anatomy/iso-kit.mjs';
import figures from '../../../config/figures.json';
import { fill } from '../text.mjs';

const { drawers: DRAWERS, filled: FILLED, travel: TRAVEL } = figures.cabinet;
// ---------- world ----------
const W = 128, DP = 96;
const CAR_Z = 8;
const SLOT = 32, OPEN_H = 26, OPEN_Z = (n) => 12 + SLOT * (DRAWERS - 1 - n);
const CAR_TOP = OPEN_Z(0) + OPEN_H + 6;
const OX0 = 8, OX1 = W - 8;

const WIDTH = 640, HEIGHT = 540;
const pts = [];
for (const [x, y] of [[0, 0], [W, 0], [0, DP + TRAVEL + 8], [W, DP + TRAVEL + 8]]) {
  pts.push([x, y, -2], [x, y, CAR_TOP + 4]);
}
const P = k.fitProjection(pts, WIDTH, HEIGHT, { pad: 14, azimuth: 42 });
const at = (x, y, z) => k.iso([x, y, z], P);
const S = (paths, style) => k.solidSvg(paths, style);
const L = (d, style) => k.lineSvg(d, style);
const Dt = (points, style) => k.dotsSvg(points, style);
const poly = (list) => k.pathOf(list.map(([x, y, z]) => at(x, y, z)), true);
const front = (x0, x1, z0, z1, y = DP) => poly([[x0, y, z0], [x1, y, z0], [x1, y, z1], [x0, y, z1]]);
const side = (y0, y1, z0, z1, x = W) => poly([[x, y0, z0], [x, y1, z0], [x, y1, z1], [x, y0, z1]]);
const V = k.axisVector(P, [0, 1, 0]);

// ---------- carcass ----------
function floorPlate() {
  const foot = { x: 2, y: 2, w: W - 4, d: DP - 4, r: 3 };
  const out = [`<path class="iso-halo" d="${k.haloOf(foot, 0, 1, P)}" style="filter:blur(10px);opacity:.55"/>`];
  for (let n = 0; n < DRAWERS; n++) {
    out.push(`<g class="sh" data-sh="${n}"><path class="iso-halo" d="${k.haloOf({ x: 16, y: DP - 76, w: W - 32, d: 72, r: 3 }, 0, 1, P)}" style="filter:blur(10px);opacity:.16"/></g>`);
  }
  return out.join("");
}

function carcass(text) {
  const out = [];
  const plinth = { x: 4, y: 4, w: W - 8, d: DP - 8, r: 2 };
  out.push(S(k.slabOf(plinth, 0, CAR_Z, P, 4, 0.5), { tone: "lo" }));
  // toe-kick shadow line and feet screws
  out.push(L(k.lineOnTop([6, DP - 4.2], [W - 6, DP - 4.2], 0.1, P), { tone: "faint" }));
  const body = { x: 0, y: 0, w: W, d: DP, r: 2.2 };
  out.push(S(k.slabOf(body, CAR_Z, CAR_TOP - CAR_Z, P, 5, 1), { tone: "mid" }));
  // top panel: inset tray + label plate + screws
  out.push(L(k.planOutline(k.insetPlan(body, 4), CAR_TOP, P), { tone: "lo" }));
  const plate = { x: 22, y: 30, w: 84, d: 30, r: 2 };
  out.push(S(k.slabOf(plate, CAR_TOP, 0.8, P, 3), { tone: "lo", crease: "none" }));
  out.push(L(k.planOutline(k.insetPlan(plate, 2), CAR_TOP + 0.8, P), { tone: "faint" }));
  out.push(faceTop(text.plate, plate.x + 6, plate.y + 12, 4.4));
  out.push(faceTop(text.plateSub, plate.x + 6, plate.y + 21, 3.2, "lo"));
  for (const [x, y] of k.corners(body, 8)) out.push(Dt([at(x, y, CAR_TOP)], { size: 0.55 }));
  // side (+x) panel
  out.push(L(side(8, DP - 8, CAR_Z + 8, CAR_TOP - 8), { tone: "lo" }));
  out.push(L(side(14, DP - 14, CAR_Z + 14, CAR_TOP - 14), { tone: "faint" }));
  for (let i = 0; i < 4; i++) {
    const z = CAR_Z + 28 + i * 26;
    out.push(L(k.pathOf([at(W, 20, z), at(W, DP - 20, z)]), { tone: "faint" }));
  }
  const rivets = [];
  for (const y of [11, DP - 11]) for (const z of [CAR_Z + 11, CAR_TOP - 11]) rivets.push(at(W, y, z));
  out.push(Dt(rivets, { size: 0.5 }));
  return out.join("");
}

function faceTop(text, x, y, size, tone = "mid") {
  return k.faceTextSvg(k.topMatrix([x, y], CAR_TOP + 0.8, P, "x"), text, { size, tone });
}

// front face: openings, recess, jambs, bars
function openings() {
  const out = [];
  // bars between drawers: seam lines and rivets
  for (let n = 0; n < DRAWERS; n++) {
    const z0 = OPEN_Z(n), z1 = z0 + OPEN_H;
    out.push(`<path class="cv-void" d="${front(OX0, OX1, z0, z1)}"/>`);
    out.push(`<g clip-path="url(#fc-${n})"><path class="cv-jamb" d="${poly([[OX0, DP, z0], [OX0, DP - 14, z0], [OX0, DP - 14, z1], [OX0, DP, z1]])}"/>`);
    out.push(`<path class="cv-floor" d="${poly([[OX0, DP, z0], [OX1, DP, z0], [OX1, DP - 14, z0], [OX0, DP - 14, z0]])}"/></g>`);
    out.push(L(front(OX0, OX1, z0, z1), { tone: "lo" }));
    out.push(L(front(OX0 - 1.6, OX1 + 1.6, z0 - 1.6, z1 + 1.6), { tone: "faint" }));
    const rv = [];
    for (const x of [OX0 - 4, OX1 + 4]) rv.push(at(x, DP, z0 + OPEN_H / 2));
    out.push(Dt(rv, { size: 0.5 }));
  }
  return out.join("");
}

// ---------- drawer ----------
const cardPlan = (x, y, w) => ({ x, y, w, d: 0.8, r: 0 });

function drawer(n, files, filled, text) {
  const z0 = OPEN_Z(n), z1 = z0 + OPEN_H;
  const out = [];
  const BX0 = 14, BX1 = W - 14, BY0 = DP - 76, BY1 = DP - 2.2, FLOORZ = z0 + 2.5, WALL = z0 + 15, T = 1.8;
  // box: far wall, left wall (x small), floor
  out.push(S(k.slabOf({ x: BX0, y: BY0, w: BX1 - BX0, d: T, r: 0 }, FLOORZ, WALL - FLOORZ, P, 2, 0.3), { tone: "mid" }));
  out.push(S(k.slabOf({ x: BX0, y: BY0, w: T, d: BY1 - BY0, r: 0 }, FLOORZ, WALL - FLOORZ, P, 2, 0.3), { tone: "mid" }));
  out.push(S(k.slabOf({ x: BX0 + T, y: BY0 + T, w: BX1 - BX0 - 2 * T, d: BY1 - BY0 - T, r: 0 }, FLOORZ, 0.9, P, 2), { tone: "lo", crease: "none" }));
  // hanging-folder rails along the walls
  out.push(L(k.lineOnTop([BX0 + T + 1, BY0 + T], [BX0 + T + 1, BY1], WALL - 2.5, P), { tone: "faint" }));
  // cards, back to front; file 0 sits at the front
  const cards = [];
  const N = files.length;
  const span = 56;
  for (let i = N - 1; i >= 0; i--) {
    const y = BY1 - 14 - (i * span) / (N - 1);
    const top = z0 + 21 + i * 0.7;
    const col = i % 6;
    const tx = BX0 + 6 + col * 15.4;
    const card = S(k.slabOf(cardPlan(BX0 + T + 2, y, BX1 - BX0 - 2 * T - 4), FLOORZ + 0.9, top - FLOORZ - 0.9, P, 2, 0.2), { tone: "hi" });
    const tab = S(k.slabOf(cardPlan(tx, y, 13), top, 3.4, P, 2, 0.25), { tone: "hi" });
    const guide = L(k.lineOnTop([BX0 + T + 3, y + 0.8], [BX1 - T - 3, y + 0.8], top - 0.01, P), { tone: "faint" });
    cards.push(`<g class="file" data-i="${i}" data-name="${files[i]}" aria-hidden="true">${card}${guide}${tab}</g>`);
  }
  out.push(`<g class="cards"${filled ? "" : ' data-empty=""'}>${cards.join("")}</g>`);
  // right wall (x large) in front of the cards, then the near wall is the front slab
  out.push(S(k.slabOf({ x: BX1 - T, y: BY0, w: T, d: BY1 - BY0, r: 0 }, FLOORZ, WALL - FLOORZ, P, 2, 0.3), { tone: "mid" }));
  out.push(L(k.lineOnTop([BX1 - T - 0.0, BY0 + 3], [BX1 - T - 0.0, BY1 - 3], WALL, P), { tone: "faint" }));
  // front slab, pull and label holder
  const fz0 = z0 + 1.2, fz1 = z1 - 1.2, fx0 = OX0 + 1.4, fx1 = OX1 - 1.4;
  const FY0 = DP - 3.4, FY1 = DP + 1.4;
  const fr = [];
  fr.push(S(k.slabOf({ x: fx0, y: FY0, w: fx1 - fx0, d: FY1 - FY0, r: 1.2 }, fz0, fz1 - fz0, P, 4, 0.9), { tone: "hi" }));
  const holder = { x: W / 2 - 17, w: 34, z: z0 + 12.4, h: 8.6 };
  fr.push(L(front(holder.x - 1.6, holder.x + holder.w + 1.6, holder.z - 1.6, holder.z + holder.h + 1.6, FY1), { tone: "lo" }));
  fr.push(`<path class="cv-card" d="${front(holder.x, holder.x + holder.w, holder.z, holder.z + holder.h, FY1)}"/>`);
  fr.push(L(front(holder.x, holder.x + holder.w, holder.z, holder.z + holder.h, FY1), { tone: "mid" }));
  fr.push(`<g class="lab" data-lab="${n}"${filled ? "" : ' style="display:none"'}>${k.faceTextSvg(k.sideMatrix([holder.x + 4, FY1], holder.z + 2.4, P, "left"), fill(text.drawer, { n: n + 1 }), { size: 4.6, tone: "hi" })}</g>`);
  // pull: two posts and a bar
  const bz = z0 + 5.4;
  for (const x of [W / 2 - 13, W / 2 + 13]) {
    fr.push(S(k.slabOf({ x: x - 1, y: FY1, w: 2, d: 3.4, r: 0.4 }, bz, 2.6, P, 2, 0.2), { tone: "mid", crease: "none" }));
  }
  fr.push(S(k.slabOf({ x: W / 2 - 15, y: FY1 + 3.4, w: 30, d: 2.4, r: 1 }, bz - 0.2, 3, P, 4, 0.4), { tone: "hi" }));
  const rv = [];
  for (const [x, z] of [[fx0 + 4, fz0 + 3.4], [fx1 - 4, fz0 + 3.4], [fx0 + 4, fz1 - 3.4], [fx1 - 4, fz1 - 3.4]]) rv.push(at(x, FY1, z));
  fr.push(Dt(rv, { size: 0.5 }));
  fr.push(L(front(fx0 + 3, fx1 - 3, fz0 + 2.4, fz1 - 2.4, FY1), { tone: "faint" }));
  out.push(`<g class="front" role="button" tabindex="0" aria-expanded="false" aria-label="${fill(text.drawerLabel, { n: n + 1 })}">${fr.join("")}</g>`);
  return out.join("");
}

// clip: the opening face plus everything in front of it (swept along +y)
function clipFor(n) {
  const z0 = OPEN_Z(n), z1 = z0 + OPEN_H;
  const face = [[OX0, z0], [OX1, z0], [OX1, z1], [OX0, z1]].map(([x, z]) => at(x, DP, z));
  const moved = face.map(([x, y]) => [x + V[0] * 90, y + V[1] * 90]);
  const all = [...face, ...moved];
  return hull(all);
}
function hull(points) {
  const p = [...points].sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const cross = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const lower = [];
  for (const q of p) { while (lower.length >= 2 && cross(lower.at(-2), lower.at(-1), q) <= 0) lower.pop(); lower.push(q); }
  const upper = [];
  for (const q of [...p].reverse()) { while (upper.length >= 2 && cross(upper.at(-2), upper.at(-1), q) <= 0) upper.pop(); upper.push(q); }
  return [...lower.slice(0, -1), ...upper.slice(0, -1)];
}


export function cabinet(files, text) {
  const defs = [];
  const drawerSvg = [];
  for (let n = DRAWERS - 1; n >= 0; n--) {
    { const z0 = OPEN_Z(n); defs.push(`<clipPath id="fc-${n}"><path d="${front(OX0, OX1, z0, z0 + OPEN_H)}"/></clipPath>`); }
    defs.push(`<clipPath id="clip-${n}"><path d="${k.pathOf(clipFor(n), true)}"/></clipPath>`);
    drawerSvg.push(`<g clip-path="url(#clip-${n})"><g class="dr" data-drawer="${n}">${drawer(n, files, n < FILLED, text)}</g></g>`);
  }
  const body = [`<defs>${defs.join("")}</defs>`, floorPlate(), carcass(text), openings(), ...drawerSvg].join("");
  const svg = k.figureSvg({ width: WIDTH, height: HEIGHT, label: text.label, body }).replace('role="img"', 'role="group"');
  return { svg, vector: V };
}

// the kit's own drawing rules, without its page and plate chrome
export const ISO_RULES = k.ISO_CSS.slice(k.ISO_CSS.indexOf('.iso-svg{'), k.ISO_CSS.indexOf('.iso-figure{'));
