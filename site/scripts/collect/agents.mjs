import { read, ls, split, sentence, body } from './source.mjs';

export const count = ls('agents', '.md').length;

const critic = split(read('agents/critic.md'));
const text = body(critic.body);
// Its modes are the "## Mode: <name>" sections. A row's line is the mode's note in the description ("source analysis
// (a paper's Source Analysis, ...)"), else the section's first plain paragraph.
const noted = Object.fromEntries([...String(critic.fm.description).matchAll(/([a-z ]+) \(([^)]+)\)/g)].map(m => [m[1].trim(), m[2]]));
const modes = text.split(/^## /m).filter(s => s.startsWith('Mode: ')).map(s => {
  const [heading, ...rest] = s.split('\n'), name = heading.slice(6);
  const para = rest.join('\n').split(/\n\n+/).map(x => x.trim()).find(x => x && !/^(Skills:|\*\*|\d+\.|- )/.test(x)) ?? '';
  return { heading, name, use: noted[name] ?? para.replace(/`/g, '').match(/^(.+?)[.!?:](\s|$)/)?.[1] ?? sentence(para) };
});
export const pages = [{ section: 'agents', slug: 'critic', srcRel: 'agents/critic.md', title: 'critic', description: sentence(critic.fm.description), text, modes }];
