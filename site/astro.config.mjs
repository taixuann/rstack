import { readFileSync } from 'node:fs';
import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';
import { docs, copy } from './scripts/validate-config.mjs';

// Written by scripts/collect.mjs, which every npm script runs before Astro.
const model = JSON.parse(readFileSync(new URL('./src/generated/model.json', import.meta.url), 'utf8'));

// A "grouped" section lists its index, then the index's groups as subgroups (playbooks by project state, skills by
// kind, principles by group), each page once under its first group; a state group tints its links with data-phase.
const grouped = directory => {
  const seen = new Set();
  const groups = model.index[directory].map(g => ({
    label: g.label,
    items: g.rows.filter(r => !seen.has(r.href) && seen.add(r.href)).map(r => ({ slug: r.href.replace(/\/$/, ''), attrs: g.phase && g.phase !== 'any' ? { 'data-phase': g.phase } : {} })),
  })).filter(g => g.items.length);
  return [{ slug: directory, label: docs.overview }, ...groups];
};

// Sidebar groups come from config/docs.json: a "directory" entry lists that folder's pages, a "slug" entry is one page.
const sidebar = docs.sidebar.map(({ label, directory, collapsed, slug, grouped: byGroup }) =>
  directory ? { label, ...(collapsed && { collapsed }), items: byGroup ? grouped(directory) : [{ autogenerate: { directory } }] } : { label, slug });

export default defineConfig({
  site: process.env.SITE_URL,
  base: process.env.SITE_BASE || '/',
  integrations: [
    starlight({
      title: docs.title,
      description: docs.description,
      components: {
        ThemeSelect: './src/components/docs/overrides/ThemeSelect.astro',
        Footer: './src/components/docs/overrides/Footer.astro',
        PageTitle: './src/components/docs/overrides/PageTitle.astro',
      },
      customCss: ['./src/styles/generated/tokens.css', './src/styles/docs-frame.css', './src/styles/docs.css'],
      social: [{ ...docs.social, href: copy.site.repo }],
      tableOfContents: docs.tableOfContents,
      sidebar,
    }),
  ],
});
