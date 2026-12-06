// Reads the plugin's own files and writes the site's content and model. Nothing here is typed by hand twice.
import { readFileSync, writeFileSync, mkdirSync, readdirSync, existsSync, rmSync, statSync } from 'node:fs';
import { join, dirname, relative, resolve, basename } from 'node:path';
import { execSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { parse as yaml } from 'yaml';

const SITE = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const ROOT = resolve(SITE, '..');
const BASE = (process.env.SITE_BASE ?? '').replace(/\/$/, '');
const REPO = 'https://github.com/taixuann/rstack';
const OUT = join(SITE, 'src/content/docs');
const PHASES = ['explore', 'design', 'analysis', 'write', 'closed'];

const read = p => readFileSync(join(ROOT, p), 'utf8');
const commit = (() => { try { return execSync('git rev-parse --short HEAD', { cwd: ROOT }).toString().trim(); } catch { return 'unknown'; } })();
const lastChanged = srcRel => { try { return execSync(`git log -1 --format=%h -- "${srcRel}"`, { cwd: ROOT }).toString().trim() || 'uncommitted'; } catch { return 'uncommitted'; } };
const dirty = (() => { try { return execSync('git status --porcelain', { cwd: ROOT }).toString().trim() !== ''; } catch { return false; } })();
const ls = (dir, ext) => readdirSync(join(ROOT, dir)).filter(n => n.endsWith(ext)).sort();

function split(text) {
  const m = text.match(/^---\n([\s\S]*?)\n---\n?([\s\S]*)$/);
  if (!m) return { fm: {}, body: text };
  try { return { fm: yaml(m[1]) ?? {}, body: m[2] }; } catch {
    // agents/critic.md has an unquoted colon in its description; read plain "key: value" lines instead
    const fm = Object.fromEntries([...m[1].matchAll(/^([\w-]+):\s*(.*)$/gm)].map(x => [x[1], x[2]]));
    return { fm, body: m[2] };
  }
}

const sentence = (s = '') => {
  const flat = s.replace(/\s+/g, ' ').replace(/[*`]/g, '').trim();
  const cut = flat.match(/^(.{40,200}?[.!?])(\s|$)/);
  return cut ? cut[1] : flat.slice(0, 180);
};

// Headings: the page title comes from frontmatter, so the first heading goes and stray h1s drop a level.
function body(text) {
  let fenced = false, first = true;
  return text.split('\n').map(line => {
    if (/^```/.test(line)) fenced = !fenced;
    if (fenced || !/^#{1,6}\s/.test(line)) { if (line.trim()) first = false; return line; }
    if (first) { first = false; return null; }
    return /^# /.test(line) ? '#' + line : line;
  }).filter(l => l !== null).join('\n').trim();
}

const routes = new Map(); // absolute source path -> route
const pages = [];         // everything the site renders from the repo

function add(section, slug, srcRel, title, description, text, extra = {}) {
  const route = `/${section}/${slug}/`;
  routes.set(join(ROOT, srcRel), route);
  pages.push({ section, slug, srcRel, title, description, text, extra });
}

const rewrite = (md, srcRel) => md.replace(/\]\(([^)\s]+)\)/g, (all, href) => {
  if (/^(https?:|mailto:|#)/.test(href)) return all;
  const [path, hash = ''] = href.split('#');
  const abs = resolve(dirname(join(ROOT, srcRel)), path);
  if (routes.has(abs)) return `](${BASE}${routes.get(abs)}${hash ? '#' + hash : ''})`;
  if (!abs.startsWith(ROOT) || !existsSync(abs)) return all.replace(href, `${REPO}/blob/main/${relative(ROOT, abs)}`);
  const kind = statSync(abs).isDirectory() ? 'tree' : 'blob';
  return `](${REPO}/${kind}/main/${relative(ROOT, abs)}${hash ? '#' + hash : ''})`;
});

// --- sources of truth -------------------------------------------------------
const plugin = JSON.parse(read('.claude-plugin/plugin.json'));
const stated = k => Number(plugin.description.match(new RegExp(`(\\d+) ${k}`))[1]);
const counts = { playbooks: stated('playbooks'), principles: stated('principles'), domainSkills: stated('bundled domain skills') };

const playbookTable = read('docs/references/playbooks.md').split('\n')
  .filter(l => /^\| [a-z]/.test(l) && !l.startsWith('| playbook'))
  .map(l => l.split('|').slice(1, 4).map(c => c.trim()))
  .map(([name, phase, use]) => ({ name, phases: phase.split(',').map(p => p.trim()), use, gates: [...use.matchAll(/gate `([\w-]+)`/g)].map(m => m[1]) }));
for (const row of playbookTable) for (const p of row.phases) if (p !== 'any' && !PHASES.includes(p)) throw new Error(`playbooks.md: unknown phase "${p}" for ${row.name}`);

for (const file of ls('skills/research-mode/playbooks', '.md')) {
  const slug = file.replace(/\.md$/, ''), srcRel = `skills/research-mode/playbooks/${file}`, text = read(srcRel);
  const row = playbookTable.find(r => r.name === slug);
  const title = text.match(/^#{1,3}\s+(.+)$/m)?.[1] ?? slug;
  const para = text.split('\n').find(l => l.trim() && !l.startsWith('#')) ?? '';
  add('playbooks', slug, srcRel, title, row ? sentence(row.use) : sentence(para), body(text), { phase: row?.phases.join(', '), gates: row?.gates });
}

for (const file of ls('skills/research-mode/principles', '.md')) {
  const slug = file.replace(/\.md$/, ''), srcRel = `skills/research-mode/principles/${file}`;
  const { fm, body: b } = split(read(srcRel));
  add('principles', slug, srcRel, b.match(/^#\s+(.+)$/m)?.[1] ?? slug, sentence(fm.description), body(b));
}

for (const dir of readdirSync(join(ROOT, 'skills')).sort()) {
  const srcRel = `skills/${dir}/SKILL.md`;
  if (!existsSync(join(ROOT, srcRel))) continue;
  const { fm, body: b } = split(read(srcRel));
  add('skills', dir, srcRel, fm.name ?? dir, sentence(fm.description), body(b));
}

for (const file of ls('docs/guide', '.md')) {
  const slug = file === 'README.md' ? 'index' : file.replace(/\.md$/, ''), srcRel = `docs/guide/${file}`, text = read(srcRel);
  add('guide', slug, srcRel, file === 'README.md' ? 'Guide' : text.match(/^#\s+(.+)$/m)?.[1] ?? slug, '', body(text));
}
routes.set(join(ROOT, 'docs/guide/README.md'), '/guide/');

const critic = read('agents/critic.md');
add('agents', 'critic', 'agents/critic.md', 'critic', sentence(split(critic).fm.description), body(split(critic).body));

// --- write ------------------------------------------------------------------
rmSync(OUT, { recursive: true, force: true });
const md = (title, description, text, extra = {}) =>
  `---\n${Object.entries({ title, description, ...extra }).filter(([, v]) => v != null && v !== '').map(([k, v]) => `${k}: ${JSON.stringify(v)}`).join('\n')}\n---\n\n${text}\n`;
const out = (rel, content) => { mkdirSync(dirname(join(OUT, rel)), { recursive: true }); writeFileSync(join(OUT, rel), content); };

for (const p of pages) {
  const slug = p.section === 'guide' && p.slug === 'index' ? 'index' : p.slug;
  out(`${p.section}/${slug}.md`, md(p.title, p.description, rewrite(p.text, p.srcRel), { source: p.srcRel, commit: lastChanged(p.srcRel), ...p.extra }));
}

const lists = {
  playbooks: ['Playbooks', `${counts.playbooks} playbooks. Open one by name, or start with research-mode and let it choose from the project state.`],
  principles: ['Principles', `${counts.principles} principles. Name one to steer the work.`],
  skills: ['Skills', 'Every bundled skill, workflow and domain.'],
  agents: ['Agents', 'The critic agent, in six modes.'],
};
for (const [section, [title, lead]] of Object.entries(lists)) {
  const rows = pages.filter(p => p.section === section).map(p => `- [${p.title}](${BASE}/${section}/${p.slug}/)${p.description ? `. ${p.description}` : ''}`);
  out(`${section}/index.md`, md(title, lead, `${lead}\n\n${rows.join('\n')}`, { source: '.claude-plugin/plugin.json', commit: lastChanged('.claude-plugin/plugin.json') }));
}

const tools = yaml(read('skills/research-mode/references/tools.yaml')).tools;
const cell = s => String(s ?? '').replace(/\|/g, '\\|');
out('tools.md', md('Tools', 'External tools rstack calls. They install outside rstack.',
  `Without one of these, only the step that uses it is skipped. \`/rstack:setup-research\` lists which are missing.\n\n| Tool | Used for | Install | Licence |\n|---|---|---|---|\n` +
  tools.map(t => `| [${t.name}](${t.url}) | ${cell(t.used_for)} | \`${cell(t.install)}\` | ${cell(t.license)} |`).join('\n'),
  { source: 'skills/research-mode/references/tools.yaml', commit: lastChanged('skills/research-mode/references/tools.yaml') }));

// --- model the landing page reads ---------------------------------------------
const readme = read('README.md');
const installBlock = readme.split('\n## Install\n')[1]?.split('## Get started')[0] ?? '';
const install = [...installBlock.matchAll(/```(?:bash)?\n(.+?)(?:\s+#\s*(.+))?\n```/g)]
  .map(m => ({ command: m[1].trim(), host: (m[2] ?? '').replace(/\s*\(.*$/, '').trim() })).filter(i => i.host);
if (install.length < 4) throw new Error('README Install section no longer lists four hosts with a "# Host" comment');

// what each state is for, from the phase table in research-mode/SKILL.md
const focus = Object.fromEntries(read('skills/research-mode/SKILL.md').split('\n')
  .filter(l => /^\| (explore|design|analysis|write|closed) \|/.test(l))
  .map(l => { const [name, f] = l.split('|').slice(1, 3).map(c => c.trim()); return [name, f]; }));
for (const name of PHASES) if (!focus[name]) throw new Error(`research-mode/SKILL.md has no Focus for phase "${name}"`);
const agents = ls('agents', '.md').length;

// the files a run keeps, read from the analysis-run playbook so the figure cannot drift from it
const runText = read('skills/research-mode/playbooks/analysis-run.md');
const runStep = runText.split('**Run.**')[1]?.split('4. **What the runner rejects')[0] ?? '';
const runFiles = [...new Set([...runStep.matchAll(/`([\w.]+\/?)`/g)].map(m => m[1]).filter(n => /\/$|\.(yaml|txt|json)$/.test(n)))];
const runNotes = {};
for (const name of runFiles) {
  const esc = name.replace(/[.\/]/g, '\\$&');
  const m = runStep.match(new RegExp('`' + esc + '` \\(([^)]+)\\)')) ?? runStep.match(new RegExp('`' + esc + '`: ([^\\n]+)'));
  if (m) runNotes[name] = m[1].replace(/`/g, '').trim();
}
const runFolder = runText.match(/`(\.rstack\/provenance\/[^`]+)`/)?.[1];
if (!runFolder || runFiles.length < 8) throw new Error('analysis-run.md no longer lists the provenance folder and its files');

const model = {
  commit, dirty, counts: { ...counts, agents }, install, run: { folder: runFolder, files: runFiles, notes: runNotes },
  phases: PHASES.map(name => ({
    name,
    focus: focus[name],
    playbooks: playbookTable.filter(r => r.phases.includes(name)).map(r => r.name),
    gates: [...new Set(playbookTable.filter(r => r.phases.includes(name)).flatMap(r => r.gates))],
  })),
  uses: Object.fromEntries(playbookTable.map(r => [r.name, sentence(r.use)])),
  anyPhase: playbookTable.filter(r => r.phases.includes('any')).map(r => r.name),
};
mkdirSync(join(SITE, 'src/generated'), { recursive: true });
writeFileSync(join(SITE, 'src/generated/model.json'), JSON.stringify(model, null, 2));
console.log(`collected ${pages.length} pages from commit ${commit}`);
