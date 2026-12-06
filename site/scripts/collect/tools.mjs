// The tools table, read from research-mode's tools.yaml.
import { parse as yaml } from 'yaml';
import { read } from './source.mjs';
import { docs } from '../validate-config.mjs';

const srcRel = 'skills/research-mode/references/tools.yaml';
const tools = yaml(read(srcRel)).tools;
const cell = s => String(s ?? '').replace(/\|/g, '\\|');
const { title, description, intro, columns } = docs.tools;
export const page = {
  rel: 'tools.md', srcRel, title, description,
  text: `${intro}\n\n| ${columns.join(' | ')} |\n${'|---'.repeat(columns.length)}|\n` +
    tools.map(t => `| [${t.name}](${t.url}) | ${cell(t.used_for)} | \`${cell(t.install)}\` | ${cell(t.license)} |`).join('\n'),
};
