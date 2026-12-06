// Draws the state line: a track with five stations, four gates and a cart that carries the README.
// Built at site build time with the vendored anatomy kit (MIT). Geometry is static; the page script slides the cart and lifts the gates.
import * as k from '../../vendor/anatomy/iso-kit.mjs';
import figures from '../../../config/figures.json';
import model from '../../generated/model.json';
import { fill } from '../text.mjs';

const { gap: GAP } = figures.track;
const L = GAP * model.phases.length;
const stationX = (i) => GAP * i + GAP / 2;
const gateX = (j) => GAP * (j + 1);

const WIDTH = 1100, HEIGHT = 400;
const P = k.fitProjection(
  [[-12, -38, -3], [L + 12, -38, -3], [-12, 36, -3], [L + 12, 36, -3], [-12, -38, 72], [L + 12, -38, 72]],
  WIDTH, HEIGHT, { pad: 10, azimuth: 70 },
);
const at = (x, y, z) => k.iso([x, y, z], P);
const S = (paths, style) => k.solidSvg(paths, style);
const L_ = (d, style) => k.lineSvg(d, style);
const poly = (list) => k.pathOf(list.map(([x, y, z]) => at(x, y, z)), true);
const front = (x0, x1, z0, z1, y) => poly([[x0, y, z0], [x1, y, z0], [x1, y, z1], [x0, y, z1]]);
const sideFace = (y0, y1, z0, z1, x) => poly([[x, y0, z0], [x, y1, z0], [x, y1, z1], [x, y0, z1]]);
const slab = (x, y, w, d, z, h, tone = 'mid', extra = {}, r = 0.4, bevel = 0.3) =>
  S(k.slabOf({ x, y, w, d, r }, z, h, P, 3, bevel), { tone, ...extra });

export const vectors = { x: k.axisVector(P, [1, 0, 0]), z: k.axisVector(P, [0, 0, 1]) };

function bedAndRails() {
  const out = [];
  out.push(S(k.slabOf({ x: -10, y: -12, w: L + 20, d: 24, r: 2 }, -3, 3, P, 4, 0.6), { tone: 'lo' }));
  for (let x = 4; x < L - 2; x += 9) out.push(slab(x, -9, 3.4, 18, 0, 1.2, 'mid', { crease: 'none' }, 0.2, 0));
  out.push(slab(-2, -6.8, L + 4, 1.6, 1.2, 1.5, 'mid', {}, 0.2, 0.2));
  out.push(slab(-2, 5.2, L + 4, 1.6, 1.2, 1.5, 'mid', {}, 0.2, 0.2));
  for (const x of [-12, L + 4]) out.push(slab(x, -8, 8, 16, 0, 9, 'lo', {}, 1, 0.5));
  return out.join('');
}

function billboard(i, name, count, text) {
  const c = stationX(i), x0 = c - 40, x1 = c + 40, y = -34, d = 3, h = 46;
  const out = [];
  out.push(slab(x0 + 6, y - 2, 6, 6, 0, 4, 'lo', {}, 0.6, 0.3), slab(x1 - 12, y - 2, 6, 6, 0, 4, 'lo', {}, 0.6, 0.3));
  out.push(S(k.slabOf({ x: x0, y, w: x1 - x0, d, r: 1.6 }, 4, h, P, 4, 0.8), { tone: 'mid', className: 'bb' }));
  const fy = y + d;
  out.push(`<path class="tint tint-${name}" d="${front(x0 + 3, x1 - 3, 7, 4 + h - 3, fy)}"/>`);
  out.push(L_(front(x0 + 3, x1 - 3, 7, 4 + h - 3, fy), { tone: 'lo' }));
  out.push(k.faceTextSvg(k.sideMatrix([c, fy], 4 + h - 12, P, 'left'), `${i + 1}  ${name}`, { size: 10, tone: 'hi', anchor: 'middle' }).replace('class="iso-face-text"', `class="iso-face-text ink-${name}"`));
  out.push(k.faceTextSvg(k.sideMatrix([c, fy], 4 + h - 22, P, 'left'), fill(count === 1 ? text.playbook : text.playbooks, { n: count }), { size: 5.4, tone: 'mid', anchor: 'middle' }));
  out.push(k.dotsSvg([[x0 + 6, 4 + h - 6], [x1 - 6, 4 + h - 6]].map(([x, z]) => at(x, fy, z)), { size: 0.55 }));
  // lamp on top: lit while the project is in this state
  out.push(S(k.cylinder(c, y + d / 2, 3.2, 4 + h, 1.6, P, 20, 0.2), { tone: 'mid', className: 'lamp', lit: false }));
  return `<g class="stn" data-i="${i}" data-name="${name}">${out.join('')}</g>`;
}

function platform(i, name) {
  const c = stationX(i), plan = { x: c - 44, y: 14, w: 88, d: 20, r: 2 };
  const out = [];
  out.push(S(k.slabOf(plan, 0, 5, P, 4, 0.8), { tone: 'mid', className: 'pf' }));
  out.push(`<path class="tint tint-${name}" d="${k.planOutline(k.insetPlan(plan, 3), 5, P)}"/>`);
  out.push(L_(k.planOutline(k.insetPlan(plan, 3), 5, P), { tone: 'lo' }));
  out.push(L_(k.lineOnTop([plan.x + 4, plan.y + 3.4], [plan.x + plan.w - 4, plan.y + 3.4], 5, P), { tone: 'mid' }));
  out.push(S(k.cylinder(c, 26, 6, 5, 0.8, P, 28, 0.2), { tone: 'lo', crease: 'none' }));
  out.push(k.faceTextSvg(k.topMatrix([c, 28.4], 5.8, P, 'x'), String(i + 1), { size: 7, tone: 'hi', anchor: 'middle' }).replace('class="iso-face-text"', `class="iso-face-text ink-${name}"`));
  return `<g class="stn" data-i="${i}" data-name="${name}">${out.join('')}</g>`;
}

function gateBack(j) {
  const x = gateX(j);
  return `<g class="gb" data-gate="${j}">${slab(x - 2.2, -17, 4.4, 3.4, 0, 70, 'mid', {}, 0.6, 0.5)}${slab(x - 3.2, -18, 6.4, 5.4, 0, 3, 'lo', {}, 0.6, 0.3)}</g>`;
}

function gateFront(j) {
  const x = gateX(j), out = [];
  const doorY = [-13.6, 13.6];
  out.push(`<g class="door" data-gate="${j}">`);
  out.push(slab(x - 1, doorY[0], 2, doorY[1] - doorY[0], 4, 28, 'hi', {}, 0.3, 0.4));
  out.push(`<path class="ink-fill" d="${poly([[x + 1, 0, 25], [x + 1, 6.5, 18], [x + 1, 0, 11], [x + 1, -6.5, 18]])}"/>`);
  out.push(L_(sideFace(-11, 11, 6.5, 29.5, x + 1), { tone: 'faint' }));
  out.push(`</g>`);
  out.push(slab(x - 2.2, 13.6, 4.4, 3.4, 0, 70, 'mid', {}, 0.6, 0.5), slab(x - 3.2, 12.6, 6.4, 5.4, 0, 3, 'lo', {}, 0.6, 0.3));
  out.push(slab(x - 3, -18, 6, 36.4, 66, 7, 'mid', {}, 1, 0.6));
  out.push(k.dotsSvg([at(x + 0.2, -14, 71), at(x + 0.2, 14, 71)], { size: 0.5 }));
  return `<g class="gf" data-gate="${j}">${out.join('')}</g>`;
}

function cart(startIndex, startName, text) {
  const f = 1.35, out = [];
  const sl = (x, y, w, d, z, h, tone, extra, r, bevel) => slab(x * f, y * f, w * f, d * f, z * f, h * f, tone, extra, r, bevel);
  for (const bx of [-15, 5]) out.push(sl(bx, -4.8, 10, 9.6, 2.0, 2.6, 'mid', {}, 0.8, 0.3));
  out.push(sl(-21, -6.8, 42, 13.6, 4.6, 4.2, 'hi', {}, 1.4, 0.7));
  out.push(sl(-19, -5.6, 3, 11.2, 8.8, 2.2, 'mid', {}, 0.5, 0.2), sl(16, -5.6, 3, 11.2, 8.8, 2.2, 'mid', {}, 0.5, 0.2));
  out.push(S(k.cylinder(21.6 * f, 0, 2.2 * f, 4.8 * f, 2 * f, P, 16, 0.2), { tone: 'mid', lit: true }));
  out.push(sl(-17, -1.6, 34, 1.4, 8.8, 17, 'hi', {}, 0.4, 0.4));
  const fy = -0.2 * f;
  out.push(k.faceTextSvg(k.sideMatrix([-14.6 * f, fy], 21.8 * f, P, 'left'), text.readme, { size: 2.8 * f, tone: 'lo' }));
  out.push(k.faceTextSvg(k.sideMatrix([-14.6 * f, fy], 15.2 * f, P, 'left'), fill(text.state, { state: startName }), { size: 3 * f, tone: 'hi' }).replace('<text ', '<text data-state-text '));
  out.push(L_(front(-15 * f, 15 * f, 11.8 * f, 17.9 * f, fy), { tone: 'faint' }));
  return `<g class="cart" data-start="${startIndex}">${out.join('')}</g>`;
}

export function track(phases, startName, text) {
  const startIndex = phases.findIndex((p) => p.name === startName);
  const parts = [];
  phases.forEach((p, i) => parts.push(billboard(i, p.name, p.playbooks.length, text.svg)));
  parts.push(bedAndRails());
  phases.forEach((p, i) => parts.push(platform(i, p.name)));
  for (let j = 0; j < phases.length - 1; j++) parts.push(gateBack(j));
  parts.push(`<g class="live">${cart(startIndex, startName, text)}${Array.from({ length: phases.length - 1 }, (_, j) => gateFront(j)).join('')}</g>`);
  return k.figureSvg({ width: WIDTH, height: HEIGHT, label: text.svg.label, body: parts.join('') }).replace('role="img"', 'aria-hidden="true"');
}
