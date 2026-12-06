import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';

export default defineConfig({
  site: process.env.SITE_URL,
  base: process.env.SITE_BASE || '/',
  integrations: [
    starlight({
      title: 'rstack',
      description: 'Research playbooks for your AI assistant. Every number checked against a file.',
      components: { PageSidebar: './src/components/Margin.astro', Footer: './src/components/Foot.astro', PageTitle: './src/components/PhaseStrip.astro' },
      customCss: ['./src/styles/phases.css', './src/styles/docs.css'],
      social: [{ icon: 'github', label: 'GitHub', href: 'https://github.com/taixuann/rstack' }],
      sidebar: [
        { label: 'Guide', items: [{ autogenerate: { directory: 'guide' } }] },
        { label: 'Playbooks', collapsed: true, items: [{ autogenerate: { directory: 'playbooks' } }] },
        { label: 'Principles', collapsed: true, items: [{ autogenerate: { directory: 'principles' } }] },
        { label: 'Skills', collapsed: true, items: [{ autogenerate: { directory: 'skills' } }] },
        { label: 'Agents', items: [{ autogenerate: { directory: 'agents' } }] },
        { label: 'Tools', slug: 'tools' },
      ],
    }),
  ],
});
