import { read, ls, body } from './source.mjs';

// The tutorial README becomes the section's own index page, as the guide's does.
export const pages = ls('docs/tutorial', '.md').map(file => {
  const slug = file === 'README.md' ? 'index' : file.replace(/\.md$/, ''), srcRel = `docs/tutorial/${file}`, text = read(srcRel);
  return { section: 'tutorial', slug, srcRel, title: text.match(/^#\s+(.+)$/m)?.[1] ?? slug, description: '', text: body(text) };
});
