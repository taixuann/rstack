// The answer card on a playbook page, read from the page's own text. Every part is optional and is left out when the
// source does not have it. Nothing is written by hand and no sentence is reworded:
//   runsIn    the states in docs/references/playbooks.md
//   uses      the names after "Skills:", "Skills for this playbook:", "Tools/skills:" or "Other skills:" (skills) and after
//             "Specific principles:" (principles). A name that is a page of the site carries its route. A name the
//             source marks as conditional ("optional", "only if", "when") is flagged optional.
//   checks    the lines of the "Done when" list, as written; doneWhen is its prose, kept only when there is no list
//   reply     the text after "Reply:"
// Files a playbook writes are not read: the sentence that names them is free prose, so reading it would be a guess.
import { PHASES } from './playbooks.mjs';
import { docs } from '../validate-config.mjs';

const LABEL = /\b(Specific principles|Skills for this playbook|Tools\/skills|Other skills|Skills)\s*:/g;
const NAME = /^[\w-]+$/;
// The words that open a condition after a name: "(optional ...)", "only if ...", "when ...".
const CONDITION = new RegExp(`^\\(?\\s*(?:${docs.card.conditionWords.join('|')})\\b`, 'i');

// Where the lead ends: the first h2 or the first numbered step.
const STEP = /^\d+[a-z]?\. /;
export const leadEnd = lines => { const i = lines.findIndex(l => /^## /.test(l) || STEP.test(l)); return i < 0 ? lines.length : i; };

// The text of a section "## Name", or of a bold opener "**Name.** text" up to the next blank line.
const section = (lines, name) => {
  const i = lines.findIndex(l => l.replace(/^#+\s*/, '').toLowerCase() === name.toLowerCase() && /^## /.test(l));
  if (i < 0) return null;
  const rest = lines.slice(i + 1), end = rest.findIndex(l => /^## /.test(l));
  return (end < 0 ? rest : rest.slice(0, end)).join('\n').trim();
};
const opener = (lines, name) => {
  const re = new RegExp(`^\\*\\*${name}[.:]?\\*\\*[.:]?\\s*(.*)$`, 'i');
  for (let i = 0; i < lines.length; i++) {
    const m = lines[i].match(re);
    if (!m) continue;
    const out = [m[1]];
    while (lines[i + 1]?.trim()) out.push(lines[++i]);
    return out.join(' ').trim();
  }
  return null;
};

// The text each label governs: up to the next label, or to the end of its sentence.
const governed = text => {
  const hits = [...text.matchAll(LABEL)];
  return hits.map((m, i) => {
    const from = m.index + m[0].length, to = hits[i + 1]?.index ?? text.length;
    const seg = text.slice(from, to), stop = seg.search(/\.\s+(?=[A-Z*])/);
    return { label: m[1], text: stop < 0 ? seg : seg.slice(0, stop) };
  });
};
// The names in a text: `code` and **Bold Title** (a bold title is a page's name with spaces for hyphens). Prose in
// parentheses is not read, but a name inside them counts when it is a page of the site: "Inquiry (`qmd`)" names a
// skill, "(the `nature-single` preset)" does not. A name is optional when the words after it open a condition.
const ticked = (s, known) => {
  const out = [];
  let depth = 0;
  for (const m of s.matchAll(/`([^`]+)`|\*\*([^*]+)\*\*|[()]/g)) {
    if (m[0] === '(') depth++;
    else if (m[0] === ')') depth = Math.max(0, depth - 1);
    else {
      const name = m[1] ?? m[2].toLowerCase().replace(/ /g, '-');
      if ((m[1] && !depth) || known(name)) out.push({ name, optional: CONDITION.test(s.slice(m.index + m[0].length).trimStart()) });
    }
  }
  return out;
};
// A name said twice is one item, optional only when every mention is.
const once = list => [...list.reduce((m, x) => m.set(x.name, { name: x.name, optional: (m.get(x.name)?.optional ?? true) && x.optional }), new Map()).values()];

export function card(page, { skills, principles }) {
  const lines = page.text.split('\n');
  // The labelled lines can sit after the first step (experiment-log), so every line is read except steps, their
  // continuations, list items and the Reply and Done when text, which may name the same words in passing.
  let skip = false;
  const prose = lines.filter(l => {
    if (/^## /.test(l)) skip = /^## (Reply|Done when)\b/i.test(l);
    return !skip && !STEP.test(l) && !/^(\s|[-*] |\*\*Reply)/.test(l);
  }).join('\n').replace(/\n(?!\n)/g, ' ');
  const rules = governed(prose);
  const item = (x, set, section) => ({ ...x, ...(set.has(x.name) ? { href: `${section}/${x.name}/` } : {}) });

  const sk = once(rules.filter(r => /skills/i.test(r.label)).flatMap(r => ticked(r.text, n => skills.has(n))).filter(x => NAME.test(x.name)));
  const pr = once(rules.filter(r => r.label === 'Specific principles').flatMap(r => ticked(r.text, n => principles.has(n.replace(/^principle-/, '')))).filter(x => NAME.test(x.name) && x.name.startsWith('principle-')).map(x => ({ ...x, name: x.name.slice(10) })));
  const done = section(lines, 'Done when') ?? opener(lines, 'Done when');
  const checks = (done ?? '').split('\n').filter(l => /^\s*[-*] /.test(l)).map(l => l.replace(/^\s*[-*] /, '').trim());
  const doneText = done?.split('\n').filter(l => !/^\s*[-*] /.test(l)).join('\n').replace(/\s*\n\s*/g, ' ').trim();
  const reply = section(lines, 'Reply') ?? opener(lines, 'Reply');

  return {
    runsIn: page.extra.phase === 'any' ? ['any'] : (page.extra.phase ?? '').split(',').map(s => s.trim()).filter(p => PHASES.includes(p)),
    ...((sk.length || pr.length) && { uses: { skills: sk.map(x => item(x, skills, 'skills')), principles: pr.map(x => item(x, principles, 'principles')) } }),
    ...(checks.length ? { checks } : doneText ? { doneWhen: doneText } : {}),
    ...(reply && { reply: reply.replace(/\s*\n\s*/g, ' ') }),
  };
}

// Puts a card on every playbook page. A line on stderr says how many pages have each part. A playbook whose card has
// nothing but its states fails the build: the card is the point of the page.
export function attachCards(pages) {
  const set = section => new Set(pages.filter(p => p.section === section).map(p => p.slug));
  const known = { skills: set('skills'), principles: set('principles') };
  const playbooks = pages.filter(p => p.section === 'playbooks');
  for (const p of playbooks) {
    p.extra.card = card(p, known);
    if (Object.keys(p.extra.card).every(k => k === 'runsIn')) throw new Error(`playbooks/${p.slug}: no card, the page has no skills, principles, done-when or reply to show`);
  }
  const count = part => playbooks.filter(p => p.extra.card[part]).length;
  const parts = ['runsIn', 'uses', 'checks', 'doneWhen', 'reply'];
  process.stderr.write(`cards: ${playbooks.length} playbooks; ${parts.map(k => `${k} ${count(k)}`).join(', ')}; skills ${playbooks.filter(p => p.extra.card.uses?.skills.length).length}, principles ${playbooks.filter(p => p.extra.card.uses?.principles.length).length}\n`);
}
