// The files a run keeps, read from the analysis-run playbook so the cabinet cannot drift from it.
import { read } from './source.mjs';

const runText = read('skills/research-mode/playbooks/analysis-run.md');
const runStep = runText.split('**Run.**')[1]?.split('4. **What the runner rejects')[0] ?? '';
const files = [...new Set([...runStep.matchAll(/`([\w.]+\/?)`/g)].map(m => m[1]).filter(n => /\/$|\.(yaml|txt|json)$/.test(n)))];
const notes = {};
for (const name of files) {
  const esc = name.replace(/[.\/]/g, '\\$&');
  const m = runStep.match(new RegExp('`' + esc + '` \\(([^)]+)\\)')) ?? runStep.match(new RegExp('`' + esc + '`: ([^\\n]+)'));
  if (m) notes[name] = m[1].replace(/`/g, '').trim();
}
const folder = runText.match(/`(\.rstack\/provenance\/[^`]+)`/)?.[1];
if (!folder || files.length < 8) throw new Error('analysis-run.md no longer lists the provenance folder and its files');

export const run = { folder, files, notes };
