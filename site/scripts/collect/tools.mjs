// The tools table, read from research-mode's tools.yaml.
import { parse as yaml } from 'yaml';
import { read } from './source.mjs';
import { docs } from '../validate-config.mjs';

const srcRel = 'skills/research-mode/references/tools.yaml';
const tools = yaml(read(srcRel)).tools;
const esc = s => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const { title, description, intro, columns } = docs.tools;
// An HTML table, so each cell can carry its column's name: below the phone breakpoint a row stacks and shows it.
const cells = t => [`<a href="${esc(t.url)}">${esc(t.name)}</a>`, esc(t.used_for), `<code>${esc(t.install)}</code>`, esc(t.license)];
const row = (tag, list) => `<tr>${list.map((c, i) => `<${tag}${tag === 'td' ? ` data-label="${esc(columns[i])}"` : ''}>${c}</${tag}>`).join('')}</tr>`;
export const page = {
  rel: 'tools.md', srcRel, title, description,
  text: `${intro}\n\n<table class="tools">\n<thead>${row('th', columns)}</thead>\n<tbody>\n${tools.map(t => row('td', cells(t))).join('\n')}\n</tbody>\n</table>`,
};
