// The playbook table in docs/references/playbooks.md, the playbook pages, and what each project state is for.
import { read, ls, sentence, body } from './source.mjs';
import { theme, figures } from '../validate-config.mjs';

export const PHASES = ['explore', 'design', 'analysis', 'write', 'closed'];
for (const p of PHASES) if (!theme.states[p]) throw new Error(`config/theme.json has no tint for state "${p}"`);

export const table = read('docs/references/playbooks.md').split('\n')
  .filter(l => /^\| [a-z]/.test(l) && !l.startsWith('| playbook'))
  .map(l => l.split('|').slice(1, 4).map(c => c.trim()))
  .map(([name, phase, use]) => ({ name, phases: phase.split(',').map(p => p.trim()), use, gates: [...use.matchAll(/gate `([\w-]+)`/g)].map(m => m[1]) }));
for (const row of table) for (const p of row.phases) if (p !== 'any' && !PHASES.includes(p)) throw new Error(`playbooks.md: unknown phase "${p}" for ${row.name}`);

// The numbered top-level steps ("3. **Run.** ..."), each with an id the step diagram links to. A list that restarts at 1
// opens a new group, titled by a heading only when it sits right above the list. A step with no bold name is named by
// its first clause, cut at six words. Ids count in page order because numbering restarts and skips (2a, 9b).
const STEP = /^(\d+[a-z]?)\. (?:\*\*(.+?)\*\*)?(.*)$/;
const clause = s => { const words = s.replace(/`/g, '').split(/[.;:](?:\s|$)|\(/)[0].trim().split(/\s+/); return words.length > 6 ? `${words.slice(0, 6).join(' ')}…` : words.join(' '); };
const checkpoint = new RegExp(`\\b(?:${figures.steps.checkpoint.join('|')})`, 'i');
const steps = text => {
  const groups = [];
  let i = 0, heading = '';
  const marked = text.split('\n').map(line => {
    const m = line.match(STEP);
    if (/^#{2,3} /.test(line)) heading = line.replace(/^#+ /, '');
    else if (line.trim() && !m) heading = '';
    if (!m) return line;
    if (m[1] === '1' || !groups.length) groups.push({ label: heading, items: [] });
    const name = m[2] ? m[2].replace(/`/g, '').replace(/[.,:]\s*$/, '') : clause(m[3]);
    groups.at(-1).items.push({ n: m[1], name, id: `step-${++i}`, checkpoint: checkpoint.test(name) });
    return line.replace(`${m[1]}. `, `${m[1]}. <span id="step-${i}"></span>`);
  }).join('\n');
  return { groups, marked };
};

export const pages = ls('skills/research-mode/playbooks', '.md').map(file => {
  const slug = file.replace(/\.md$/, ''), srcRel = `skills/research-mode/playbooks/${file}`, text = read(srcRel);
  const row = table.find(r => r.name === slug);
  const title = text.match(/^#{1,3}\s+(.+)$/m)?.[1] ?? slug;
  const para = text.split('\n').find(l => l.trim() && !l.startsWith('#')) ?? '';
  const { groups, marked } = steps(body(text));
  return { section: 'playbooks', slug, srcRel, title, description: row ? sentence(row.use) : sentence(para), text: marked, extra: { phase: row?.phases.join(', '), gates: row?.gates, steps: groups } };
});

// what each state is for, from the phase table in research-mode/SKILL.md
// and the order its playbooks run in ("Playbooks, in order"), with "any" for the state-free ones
const phaseRows = read('skills/research-mode/SKILL.md').split('\n')
  .filter(l => /^\| (explore|design|analysis|write|closed|any) \|/.test(l))
  .map(l => l.split('|').slice(1, 4).map(c => c.trim()));
export const focus = Object.fromEntries(phaseRows.filter(([name]) => name !== 'any').map(([name, f]) => [name, f]));
for (const name of PHASES) if (!focus[name]) throw new Error(`research-mode/SKILL.md has no Focus for phase "${name}"`);
const toSlug = t => t.replace(/\(.*?\)/g, '').trim().toLowerCase().replace(/\s+/g, '-');
const listed = Object.fromEntries(phaseRows.map(([name, , list]) => [name, list.split(',').map(toSlug)]));
// The playbooks in a state, in the order SKILL.md runs them; any the table leaves out follow by name.
export const inState = name => {
  const here = table.filter(r => r.phases.includes(name)).map(r => r.name);
  const ordered = (listed[name] ?? []).filter(s => here.includes(s));
  return [...ordered, ...here.filter(s => !ordered.includes(s)).sort()];
};
