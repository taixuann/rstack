import { read, ls, body } from './source.mjs';

// The guide README becomes the section's own index page.
export const pages = ls('docs/guide', '.md').map(file => {
  const slug = file === 'README.md' ? 'index' : file.replace(/\.md$/, ''), srcRel = `docs/guide/${file}`, text = read(srcRel);
  return { section: 'guide', slug, srcRel, title: file === 'README.md' ? 'Guide' : text.match(/^#\s+(.+)$/m)?.[1] ?? slug, description: '', text: body(text) };
});
