// Which skills, principles and playbooks each page names, and the reverse. A page names a skill by `name`, /name or
// rstack:name (bare backticked words check_plugin.py ignores count only on a "Skills ...:" line), a principle by
// `principle-<name>`, an agent by `name`, and a playbook by its title in bold.
import { pySet } from './source.mjs';

const IGNORE = pySet('IGNORE');

export function crossRefs(pages) {
  const slugs = section => new Set(pages.filter(p => p.section === section).map(p => p.slug));
  const skills = slugs('skills'), principles = slugs('principles'), playbooks = slugs('playbooks'), agents = slugs('agents');
  const names = new Map(pages.map(p => {
    const key = `${p.section}/${p.slug}`;
    const declared = new Set(p.text.split('\n').filter(l => /\bSkills\b[^:\n]*:/.test(l)).flatMap(l => [...l.matchAll(/`([\w-]+)`/g)].map(m => m[1])));
    const ticked = [...p.text.matchAll(/`\/?(?:rstack:)?([\w-]+)`|(?:^|[\s(])\/(?:rstack:)?([a-z][\w-]+)/gm)].map(m => m[1] ?? m[2]);
    const sk = [...new Set(ticked)].filter(n => skills.has(n) && (!IGNORE.has(n) || declared.has(n)) && `skills/${n}` !== key);
    const pr = [...new Set([...p.text.matchAll(/principle-([\w-]+)/g)].map(m => m[1]))].filter(n => principles.has(n) && `principles/${n}` !== key);
    const pb = [...new Set([...p.text.matchAll(/\*\*([A-Z][\w ]+?)\*\*/g)].map(m => m[1].toLowerCase().replace(/ /g, '-')))].filter(n => playbooks.has(n) && `playbooks/${n}` !== key);
    const ag = [...new Set(ticked)].filter(n => agents.has(n) && `agents/${n}` !== key);
    return [key, { playbooks: pb.sort(), skills: sk.sort(), principles: pr.sort(), agents: ag.sort() }];
  }));
  const namedBy = new Map(pages.map(p => [`${p.section}/${p.slug}`, []]));
  for (const [from, to] of names) for (const [section, list] of Object.entries(to)) for (const n of list) namedBy.get(`${section}/${n}`)?.push(from);
  return { names, namedBy };
}
