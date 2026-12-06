// Writes the docs pages, the section indexes and the tools page, rewriting repo links to site routes.
import { writeFileSync, mkdirSync, existsSync, rmSync, statSync } from 'node:fs';
import { join, dirname, relative, resolve } from 'node:path';
import { SITE, ROOT, lastChanged } from './source.mjs';
import { copy, docs } from '../validate-config.mjs';

const BASE = (process.env.SITE_BASE ?? '').replace(/\/$/, '');
const REPO = copy.site.repo;
const OUT = join(SITE, 'src/content/docs');

const md = (title, description, text, extra = {}) =>
  `---\n${Object.entries({ title, description, ...extra }).filter(([, v]) => v != null && v !== '').map(([k, v]) => `${k}: ${JSON.stringify(v)}`).join('\n')}\n---\n\n${text}\n`;
const out = (rel, content) => { mkdirSync(dirname(join(OUT, rel)), { recursive: true }); writeFileSync(join(OUT, rel), content); };

// MDX reads { } and < as code, so text from config or the repo is escaped before it goes into an index page.
const mdx = s => s.replace(/[{}<>]/g, c => `\\${c}`);
const COMPONENTS = '../../../components/docs';

export function writeDocs(pages, lists, tools, { names, namedBy }, index) {
  const routes = new Map(pages.map(p => [join(ROOT, p.srcRel), p.section === 'guide' && p.slug === 'index' ? '/guide/' : `/${p.section}/${p.slug}/`]));
  const rewrite = (text, srcRel) => text.replace(/\]\(([^)\s]+)\)/g, (all, href) => {
    if (/^(https?:|mailto:|#)/.test(href)) return all;
    const [path, hash = ''] = href.split('#');
    const abs = resolve(dirname(join(ROOT, srcRel)), path);
    if (routes.has(abs)) return `](${BASE}${routes.get(abs)}${hash ? '#' + hash : ''})`;
    if (!abs.startsWith(ROOT) || !existsSync(abs)) return all.replace(href, `${REPO}/blob/main/${relative(ROOT, abs)}`);
    const kind = statSync(abs).isDirectory() ? 'tree' : 'blob';
    return `](${REPO}/${kind}/main/${relative(ROOT, abs)}${hash ? '#' + hash : ''})`;
  });

  // A closing "Related" section: what the page names and what names it, as links. It is also the text form of the
  // "where it is used" diagram.
  const byKey = new Map(pages.map(p => [`${p.section}/${p.slug}`, p]));
  const link = key => { const p = byKey.get(key); return `[${p.title}](${BASE}${routes.get(join(ROOT, p.srcRel))})`; };
  const related = key => {
    const out = names.get(key), into = namedBy.get(key);
    const lines = [[docs.related.names, Object.entries(out).flatMap(([section, list]) => list.map(n => `${section}/${n}`))], [docs.related.namedBy, into]]
      .filter(([, keys]) => keys.length).map(([label, keys]) => `**${label}:** ${keys.map(link).join(', ')}`);
    return lines.length ? `\n\n## ${docs.related.heading}\n\n${lines.join('\n\n')}` : '';
  };

  rmSync(OUT, { recursive: true, force: true });
  for (const p of pages) {
    const key = `${p.section}/${p.slug}`;
    const usedBy = ['skills', 'principles'].includes(p.section) ? namedBy.get(key).filter(k => k.startsWith('playbooks/')).map(k => k.slice(10)) : undefined;
    out(`${p.section}/${p.slug}.md`, md(p.title, p.description, rewrite(p.text, p.srcRel) + related(key), { source: p.srcRel, commit: lastChanged(p.srcRel), ...p.extra, usedBy, general: p.general || undefined }));
  }

  // Section indexes are MDX: one h2 per group, so the table of contents lists the groups, and a Rows component per group.
  for (const [section, { title, lead }] of Object.entries(lists)) {
    const groups = index[section];
    const imports = [`import Rows from '${COMPONENTS}/index/Rows.astro';`, ...(section === 'playbooks' ? [`import StateLine from '${COMPONENTS}/diagrams/StateLine.astro';`] : [])];
    const text = [imports.join('\n'), mdx(lead), ...(section === 'playbooks' ? ['<StateLine />'] : []),
      ...groups.flatMap(g => [`## ${mdx(g.label)}`, `<Rows section="${section}" group="${g.id}" />`])].join('\n\n');
    out(`${section}/index.mdx`, md(title, lead, text, { source: '.claude-plugin/plugin.json', commit: lastChanged('.claude-plugin/plugin.json') }));
  }

  out(tools.rel, md(tools.title, tools.description, tools.text, { source: tools.srcRel, commit: lastChanged(tools.srcRel) }));
}

export function writeModel(model) {
  mkdirSync(join(SITE, 'src/generated'), { recursive: true });
  writeFileSync(join(SITE, 'src/generated/model.json'), JSON.stringify(model, null, 2));
}
