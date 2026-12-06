// plugin.json states the counts; the README's Install section lists one command per host.
import { read } from './source.mjs';

const plugin = JSON.parse(read('.claude-plugin/plugin.json'));
const stated = k => Number(plugin.description.match(new RegExp(`(\\d+) ${k}`))[1]);
export const counts = { playbooks: stated('playbooks'), principles: stated('principles'), domainSkills: stated('bundled domain skills') };

const installBlock = read('README.md').split('\n## Install\n')[1]?.split('## Get started')[0] ?? '';
export const install = [...installBlock.matchAll(/```(?:bash)?\n(.+?)(?:\s+#\s*(.+))?\n```/g)]
  .map(m => ({ command: m[1].trim(), host: (m[2] ?? '').replace(/\s*\(.*$/, '').trim() })).filter(i => i.host);
if (install.length < 4) throw new Error('README Install section no longer lists four hosts with a "# Host" comment');
