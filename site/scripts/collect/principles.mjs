import { read, ls, split, sentence, body } from './source.mjs';

// The groups research-mode/SKILL.md lists principles under (**Core**, **Evidence**, ...), and the general ones it
// keeps active in every playbook. A principle no group names gets group null.
const section = read('skills/research-mode/SKILL.md').split('\n## Principles')[1].split('\n## ')[0];
const norm = s => s.toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
const groupOf = new Map();
export const groups = [];
let group = null;
for (const line of section.split('\n')) {
  const g = line.match(/^\*\*(.+)\*\*$/), item = line.match(/^- \*\*(.+?)\.\*\*/);
  if (g) groups.push(group = g[1]);
  else if (item && group) groupOf.set(norm(item[1]), group);
}
const general = new Set([...(section.match(/\*\*General[^\n]*/)?.[0] ?? '').matchAll(/`([\w-]+)`/g)].map(m => m[1]));

export const pages = ls('skills/research-mode/principles', '.md').map(file => {
  const slug = file.replace(/\.md$/, ''), srcRel = `skills/research-mode/principles/${file}`;
  const { fm, body: b } = split(read(srcRel));
  const title = b.match(/^#\s+(.+)$/m)?.[1] ?? slug;
  return { section: 'principles', slug, srcRel, title, description: sentence(fm.description), text: body(b), group: groupOf.get(norm(title)) ?? null, general: general.has(slug) };
});
if (!general.size || pages.every(p => !p.group)) throw new Error('research-mode/SKILL.md no longer lists principle groups or the general principles');
