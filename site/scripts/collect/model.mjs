// The model the landing page reads.
import { commit, dirty, sentence } from './source.mjs';
import { counts, install } from './plugin.mjs';
import { PHASES, table, focus } from './playbooks.mjs';
import { count as agents } from './agents.mjs';
import { run } from './run.mjs';

export const model = {
  commit, dirty, counts: { ...counts, agents }, install, run,
  phases: PHASES.map(name => ({
    name,
    focus: focus[name],
    playbooks: table.filter(r => r.phases.includes(name)).map(r => r.name),
    gates: [...new Set(table.filter(r => r.phases.includes(name)).flatMap(r => r.gates))],
  })),
  uses: Object.fromEntries(table.map(r => [r.name, sentence(r.use)])),
  anyPhase: table.filter(r => r.phases.includes('any')).map(r => r.name),
};
