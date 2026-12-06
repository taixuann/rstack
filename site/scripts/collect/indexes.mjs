// The rows of each section index, grouped: playbooks by project state, skills by kind, principles by the group
// research-mode lists them under, the agent by its modes. Index pages read this from model.json by section and group.
import { anchor, sentence } from './source.mjs';
import { PHASES, table, focus, inState } from './playbooks.mjs';
import { groups as principleOrder } from './principles.mjs';
import { docs } from '../validate-config.mjs';

// sentence() stops at 180 characters mid-word when a description has no early full stop; end such a cut on a word.
const clip = s => (s.length >= 180 && !/[.!?]$/.test(s) ? `${s.replace(/\s+\S*$/, '')}…` : s);

export function indexes(pages, { namedBy }) {
  const page = (section, slug) => pages.find(p => p.section === section && p.slug === slug);
  const inPlaybooks = key => namedBy.get(key).filter(k => k.startsWith('playbooks/')).length;
  const group = (label, rows, extra = {}) => ({ id: anchor(label), label, rows, ...extra });
  const text = docs.indexes;

  const playbook = slug => {
    const p = page('playbooks', slug), row = table.find(r => r.name === slug);
    return { href: `playbooks/${slug}/`, name: p.title, use: clip(sentence(row.use)), phases: row.phases, steps: p.extra.steps.reduce((n, g) => n + g.items.length, 0), gates: row.gates };
  };
  const counted = (p, extra = {}) => ({ href: `${p.section}/${p.slug}/`, name: p.title, use: clip(p.description), uses: inPlaybooks(`${p.section}/${p.slug}`), ...extra });

  const principles = pages.filter(p => p.section === 'principles');
  const principleGroups = [...principleOrder, null].filter(g => principles.some(p => p.group === g));
  const critic = page('agents', 'critic');

  return {
    playbooks: [...PHASES, 'any'].map(state => group(state === 'any' ? docs.phaseStrip.any : state, inState(state).map(playbook), { phase: state, lead: focus[state] ?? '' })),
    skills: ['workflow', 'domain'].map(kind => group(text.skills[kind], pages.filter(p => p.section === 'skills' && p.kind === kind).map(p => counted(p)))),
    principles: principleGroups.map(g => group(g ?? text.principles.rest, principles.filter(p => p.group === g).map(p => counted(p, { general: p.general })))),
    agents: [group(critic.title, critic.modes.map(m => ({ href: `agents/critic/#${anchor(m.heading)}`, name: m.name, use: m.use })), { lead: critic.description })],
  };
}
