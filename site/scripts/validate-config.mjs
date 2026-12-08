#!/usr/bin/env node
// Loads and checks site/config/*.json. Importing this module validates; run it directly to check only.
// A missing or unknown key fails with its file and path, so a typo cannot ship as a blank on the page.
import { readFileSync, existsSync } from 'node:fs';
import { join, dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { z } from 'astro/zod';

const SITE = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const obj = shape => z.object(shape).strict();
const str = z.string().min(1);
const strs = keys => obj(Object.fromEntries(keys.map(k => [k, str])));
const pair = strs(['light', 'dark']);
const num = z.number().nonnegative();
const link = strs(['text', 'href']);

const schemas = {
  theme: obj({
    colors: z.record(pair),
    states: z.record(obj({ tint: pair, ink: pair })),
    isoscope: z.record(z.union([str, pair])),
    fonts: z.record(obj({ family: str.optional(), fallback: str, file: str.optional(), weight: str.optional(), style: z.enum(['normal', 'italic']).optional(), unicodeRange: str.optional() })),
    layout: z.record(str),
    type: z.record(str),
    starlight: obj({ all: z.record(str) }),
  }),
  copy: obj({
    site: strs(['name', 'repo']),
    head: strs(['title', 'description']),
    skip: str,
    nav: obj({ label: str, links: z.array(link).min(1), repo: str }),
    theme: strs(['label', 'auto', 'light', 'dark']),
    hero: strs(['heading', 'lead', 'cta', 'ctaHref', 'demo', 'demoHref']),
    install: strs(['legend', 'copy', 'copied', 'failed']),
    ledger: obj({ label: str, items: z.array(obj({ count: z.enum(['playbooks', 'principles', 'agents', 'domainSkills']), text: str, href: str })).min(1) }),
    claims: obj({ heading: str, items: z.array(obj({ icon: z.enum(['folder', 'checks', 'pen']), heading: str, text: str })).min(1) }),
    sections: obj({ trail: strs(['eyebrow', 'heading', 'text']), states: strs(['eyebrow', 'heading', 'text']) }),
    next: obj({ eyebrow: str, heading: str, items: z.array(strs(['heading', 'text'])).length(2) }),
    cta: strs(['heading', 'text', 'primary', 'primaryHref', 'demo', 'demoHref']),
    stateNotes: strs(['anyState', 'picker', 'sourceLabel', 'source']),
    footer: strs(['label', 'licence', 'built', 'dirty']),
    cabinet: obj({ ...strs(['eyebrow', 'heading', 'lead', 'filesLabel', 'again', 'full', 'status', 'caption']).shape, svg: strs(['label', 'plate', 'plateSub', 'drawer', 'drawerLabel']) }),
    trace: obj({
      ...strs(['legend', 'before', 'after', 'hint', 'draft', 'report', 'caption']).shape,
      steps: strs(['draft', 'report', 'run', 'raw']),
      numbers: z.array(strs(['label', 'report', 'run', 'raw'])).min(1),
    }),
    track: obj({
      ...strs(['legend', 'here', 'panelLabel', 'checkpoints', 'move', 'readme', 'state', 'logHeading', 'logEmpty', 'caption']).shape,
      svg: strs(['label', 'playbook', 'playbooks']),
      script: strs(['moving', 'reviewRunning', 'reviewDone', 'okAfter', 'okWaiting', 'approve', 'notYet', 'stayed', 'here', 'hereForward', 'hereBack', 'hereFirst',
        'ask', 'reviewStarted', 'reviewFinished', 'skip', 'why', 'moveBack', 'approved', 'movingFrom', 'arrived']),
    }),
  }),
  docs: obj({
    title: str, description: str,
    social: strs(['icon', 'label']),
    tableOfContents: obj({ minHeadingLevel: z.number().int().min(1).max(6), maxHeadingLevel: z.number().int().min(1).max(6) }),
    sidebar: z.array(z.union([obj({ label: str, directory: str, collapsed: z.boolean().optional(), grouped: z.boolean().optional() }), obj({ label: str, slug: str })])).min(1),
    overview: str,
    crumb: strs(['label', 'home', 'sep']),
    copyPage: strs(['label', 'done', 'failed']),
    provenance: strs(['source', 'at']),
    phaseStrip: strs(['any', 'anyLabel']),
    card: obj({ ...strs(['label', 'runsIn', 'skills', 'principles', 'doneWhen', 'reply', 'optional']).shape, conditionWords: z.array(str).min(1) }),
    lead: strs(['summary']),
    indexes: obj({
      playbooks: strs(['title', 'lead', 'steps', 'gate']),
      principles: strs(['title', 'lead', 'rest', 'general', 'uses', 'usesOne']),
      skills: strs(['title', 'lead', 'workflow', 'domain', 'uses', 'usesOne']),
      agents: strs(['title', 'lead']),
    }),
    stateLine: strs(['label', 'count', 'sep', 'note']),
    steps: strs(['label', 'heading', 'checkpoint']),
    usedBy: strs(['label', 'general', 'none']),
    related: strs(['heading', 'names', 'namedBy']),
    tools: obj({ title: str, description: str, intro: str, columns: z.array(str).length(4) }),
  }),
  figures: obj({
    cabinet: obj({ drawers: z.number().int().min(1), filled: z.number().int().nonnegative(), open: z.number().int().nonnegative(), travel: num, ease: z.number().gt(0).max(1) }),
    track: obj({ start: str, gap: num, gateLift: num, liftMs: num, rollMs: num, fastHop: z.number().gt(0), reviewMs: num }),
    steps: obj({ checkpoint: z.array(str).min(1) }),
  }),
};

const errors = [];
const config = {};
for (const [name, schema] of Object.entries(schemas)) {
  const file = `config/${name}.json`;
  let data;
  try { data = JSON.parse(readFileSync(join(SITE, file), 'utf8')); } catch (e) { errors.push(`${file}: ${e.message}`); continue; }
  const result = schema.safeParse(data);
  if (result.success) config[name] = result.data;
  else errors.push(...result.error.issues.map(i => `${file}: ${i.path.join('.') || '(root)'}: ${i.message}`));
}
if (!errors.length) {
  const { theme, figures, copy } = config;
  for (const [where, h] of [['hero.heading', copy.hero.heading], ['sections.trail.heading', copy.sections.trail.heading], ['sections.states.heading', copy.sections.states.heading], ['cabinet.heading', copy.cabinet.heading], ['next.heading', copy.next.heading], ['cta.heading', copy.cta.heading]]) {
    if (!/\*[^*]+\*/.test(h)) errors.push(`config/copy.json: ${where} has no *accent* word`);
  }
  if (!theme.states[figures.track.start]) errors.push(`config/figures.json: track.start "${figures.track.start}" is not a state in theme.json`);
  if (figures.cabinet.filled > figures.cabinet.drawers) errors.push('config/figures.json: cabinet.filled is more than cabinet.drawers');
  if (figures.cabinet.open >= figures.cabinet.drawers) errors.push('config/figures.json: cabinet.open is not a drawer');
  for (const f of Object.values(theme.fonts)) if (f.file && !existsSync(join(SITE, f.file))) errors.push(`config/theme.json: font file ${f.file} does not exist`);
}
if (errors.length) {
  console.error(`site config is invalid:\n  ${errors.join('\n  ')}`);
  process.exit(1);
}

export const { theme, copy, docs, figures } = config;
