#!/usr/bin/env node
// Checks every playbook's answer card in dist/ against the playbook's own file, then proves the check can fail.
//   1. every name on the Skills and Principles rows is on a labelled line of the source, and "optional" is on a name
//      only when the source puts a condition right after it (and on no other name)
//   2. no row the card should not have (a Writes row) and no unknown row
//   3. each Done when item is a line of the source's list, character for character, and none is missing
//   4. the Reply is a verbatim part of the source (markup removed on both sides)
// Run after `npm run build`. Exit 1 on any failure; the control at the end breaks a card on purpose and must fail.
import { readFileSync, readdirSync } from 'node:fs';
import { join, dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { docs } from './validate-config.mjs';

const SITE = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const SRC = join(SITE, '..', 'skills/research-mode/playbooks');
const DIST = join(SITE, 'dist/playbooks');
const { card: text } = docs;
const ROWS = new Set([text.runsIn, text.skills, text.principles, text.doneWhen, text.reply]);
const LABELLED = /(?:Specific principles|Skills for this playbook|Tools\/skills|Other skills|Skills)\s*:/;
const CONDITION = new RegExp(`^\\(?\\s*(?:${text.conditionWords.join('|')})\\b`, 'i');

const decode = s => s.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#(?:39|x27);/g, "'").replace(/&amp;/g, '&');
const plain = s => decode(s.replace(/<[^>]+>/g, '')).replace(/\s+/g, ' ').trim();
const flat = s => s.replace(/\[([^\]]+)\]\([^)]+\)/g, '$1').replace(/[`*]/g, '').replace(/\s+/g, ' ').trim();

const rowsOf = html => {
  const dl = html.match(/<dl class="card[^>]*>([\s\S]*?)<\/dl>/)?.[1];
  if (dl == null) return null;
  return [...dl.matchAll(/<dt[^>]*>([\s\S]*?)<\/dt>\s*<dd[^>]*>([\s\S]*?)<\/dd>/g)].map(m => ({ label: plain(m[1]), html: m[2] }));
};
const items = html => [...html.matchAll(/<li[^>]*>([\s\S]*?)<\/li>/g)].map(m => ({
  text: plain(m[1].replace(/<span class="opt"[^>]*>[\s\S]*?<\/span>/, '')),
  optional: /<span class="opt"/.test(m[1]),
  raw: decode(m[1].replace(/<[^>]+>/g, '')),
}));

export function check(slug, html) {
  const errs = [];
  const src = readFileSync(join(SRC, `${slug}.md`), 'utf8');
  const rows = rowsOf(html);
  if (!rows) return ['no card'];
  for (const r of rows) if (!ROWS.has(r.label)) errs.push(`unexpected row "${r.label}"`);

  const labelled = src.split('\n').filter(l => LABELLED.test(l)).join('\n');
  for (const [label, prefix] of [[text.skills, ''], [text.principles, 'principle-']]) {
    for (const it of items(rows.find(r => r.label === label)?.html ?? '')) {
      const ticked = `\`${prefix}${it.text}\``, bold = `**${it.text.replace(/-/g, ' ')}**`.toLowerCase();
      const at = labelled.indexOf(ticked) >= 0 ? labelled.indexOf(ticked) + ticked.length : labelled.toLowerCase().indexOf(bold) >= 0 ? labelled.toLowerCase().indexOf(bold) + bold.length : -1;
      if (at < 0) { errs.push(`${label}: "${it.text}" is not on a labelled line`); continue; }
      const says = labelled.split(ticked).slice(1).concat(labelled.toLowerCase().split(bold).slice(1)).some(rest => CONDITION.test(rest.trimStart()));
      if (it.optional !== says) errs.push(`${label}: "${it.text}" is ${it.optional ? '' : 'not '}marked optional but the source ${says ? 'says' : 'does not say'} it is`);
    }
  }

  // and no skill the source names after its Skills label is missing (the text runs to the next label or the sentence end)
  const skills = new Set(readdirSync(join(SITE, '..', 'skills'), { withFileTypes: true }).filter(d => d.isDirectory()).map(d => d.name));
  const onCard = new Set(items(rows.find(r => r.label === text.skills)?.html ?? '').map(i => i.text));
  for (const line of src.split('\n')) {
    const m = line.match(/(?:Skills for this playbook|Tools\/skills|Other skills|Skills)\s*:(.*)$/);
    if (!m) continue;
    const said = m[1].split(/Specific principles\s*:|\.\s+(?=[A-Z*])/)[0];
    for (const [, tick, bold] of said.matchAll(/`([\w-]+)`|\*\*([^*]+)\*\*/g)) {
      const name = tick ?? bold.toLowerCase().replace(/ /g, '-');
      if (skills.has(name) && !onCard.has(name)) errs.push(`${text.skills}: "${name}" is named by the source but not on the card`);
    }
  }

  const done = src.split(/^## Done when\s*$/m)[1]?.split(/^## /m)[0] ?? '';
  const want = done.split('\n').filter(l => /^\s*[-*] /.test(l)).map(l => l.replace(/^\s*[-*] /, '').trim());
  const got = items(rows.find(r => r.label === text.doneWhen)?.html ?? '').map(i => i.raw);
  if (want.length) {
    for (const g of got) if (!want.includes(g)) errs.push(`${text.doneWhen}: "${g}" is not a line of the source list`);
    for (const w of want) if (!got.includes(w)) errs.push(`${text.doneWhen}: "${w}" is missing`);
  }

  const reply = rows.find(r => r.label === text.reply);
  if (reply && !flat(src).includes(plain(reply.html))) errs.push(`${text.reply}: not a verbatim part of the source`);
  return errs;
}

const slugs = readdirSync(SRC).filter(f => f.endsWith('.md')).map(f => f.replace(/\.md$/, '')).sort();
let bad = 0;
const pages = Object.fromEntries(slugs.map(s => [s, readFileSync(join(DIST, s, 'index.html'), 'utf8')]));
for (const slug of slugs) {
  const errs = check(slug, pages[slug]);
  bad += errs.length ? 1 : 0;
  console.log(`${errs.length ? 'FAIL' : 'ok  '} ${slug}${errs.length ? `\n       ${errs.join('\n       ')}` : ''}`);
}

// The control: the same checks must reject a card that is wrong in each way the check claims to catch.
const first = slugs.find(s => /<dt[^>]*>Done when/.test(pages[s]) && /<dt[^>]*>Reply/.test(pages[s]));
const breaks = {
  'a Writes row': h => h.replace(/<\/dl>/, '<dt>Writes</dt><dd><ul><li><code>docs/x.md</code></li></ul></dd></dl>'),
  'a skill the source does not name': h => h.replace(/(<dt[^>]*>Skills<\/dt>\s*<dd[^>]*>\s*<ul[^>]*>)/, '$1<li>not-a-skill</li>'),
  'a Reply that is reworded': h => h.replace(/(<dt[^>]*>Reply<\/dt>\s*<dd[^>]*>)/, '$1Reworded: '),
  'a Done when item that is changed': h => h.replace(/(<dt[^>]*>Done when<\/dt>\s*<dd[^>]*>\s*<ul[^>]*>\s*<li[^>]*><code[^>]*>)/, '$1x '),
  'a skill dropped from the card': h => h.replace(/(<dt[^>]*>Skills<\/dt>\s*<dd[^>]*>\s*<ul[^>]*>)<li[\s\S]*?<\/li>/, '$1'),
  'a missing optional mark': h => h.replace(/<span class="opt"[^>]*>[\s\S]*?<\/span>/, ''),
};
let loose = 0;
for (const [what, mutate] of Object.entries(breaks)) {
  const target = what === 'a missing optional mark' ? slugs.find(s => /<span class="opt"/.test(pages[s])) : first;
  const fails = check(target, mutate(pages[target])).length > 0;
  console.log(`control: ${fails ? 'fails as it should' : 'PASSES, the check is blind'} on ${what} (${target})`);
  loose += fails ? 0 : 1;
}
console.log(`${slugs.length - bad} of ${slugs.length} cards match their source; control ${loose ? 'FAILED' : 'ok'}`);
process.exit(bad || loose ? 1 : 0);
