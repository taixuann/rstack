import { readdirSync, existsSync } from 'node:fs';
import { join } from 'node:path';
import { ROOT, read, split, sentence, body, pySet } from './source.mjs';
import { counts } from './plugin.mjs';

// Workflow or domain, from the WORKFLOW set check_plugin.py counts plugin.json's domain skills with.
const WORKFLOW = pySet('WORKFLOW');

export const pages = readdirSync(join(ROOT, 'skills')).sort().filter(dir => existsSync(join(ROOT, `skills/${dir}/SKILL.md`))).map(dir => {
  const srcRel = `skills/${dir}/SKILL.md`;
  const { fm, body: b } = split(read(srcRel));
  return { section: 'skills', slug: dir, srcRel, title: fm.name ?? dir, description: sentence(fm.description), text: body(b), kind: WORKFLOW.has(dir) ? 'workflow' : 'domain' };
});
const domain = pages.filter(p => p.kind === 'domain').length;
if (domain !== counts.domainSkills) throw new Error(`skills: ${domain} domain skills, plugin.json states ${counts.domainSkills}`);
