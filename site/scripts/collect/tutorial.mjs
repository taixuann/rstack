import { read, ls, body, sentence } from './source.mjs';

// The tutorial README becomes the section's own index page, as the guide's does.
// A chapter ends with "**Next** [label](path)". The pager under the page follows that line, so the last chapter
// leads to the guide chapter it names, not to the guide's overview, which is merely the next page in the sidebar.
const BASE = (process.env.SITE_BASE ?? '').replace(/\/$/, '');
const nextLine = text => {
  const m = text.match(/^\*\*Next\*\*\s+\[([^\]]+)\]\(([^)\s]+)\)/m);
  return m && { label: m[1], link: BASE + new URL(m[2].replace(/\.md$/, '/'), 'http://x/tutorial/').pathname };
};

export const pages = ls('docs/tutorial', '.md').map(file => {
  const slug = file === 'README.md' ? 'index' : file.replace(/\.md$/, ''), srcRel = `docs/tutorial/${file}`, text = read(srcRel);
  const next = nextLine(text), lead = body(text).split(/\n\n/)[0];
  return { section: 'tutorial', slug, srcRel, title: text.match(/^#\s+(.+)$/m)?.[1] ?? slug, description: sentence(lead), text: body(text), extra: next ? { next } : {} };
});
