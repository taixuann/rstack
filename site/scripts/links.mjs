#!/usr/bin/env node
// Usage: node links.mjs <built-dir> [--base /prefix] [--skip dir]. Exit 1 on any unresolved internal href, src or #anchor.
// --skip: a folder of the built dir whose pages are not read (the demo dashboard builds its links in script); links to it are still checked.
import { readdirSync, readFileSync, existsSync, statSync } from 'node:fs';
import { join, dirname, resolve, extname } from 'node:path';

const args = process.argv.slice(2);
const root = resolve(args[0] ?? '.');
const baseAt = args.indexOf('--base');
const base = baseAt > -1 ? args[baseAt + 1].replace(/\/$/, '') : '';
const walk = d => readdirSync(d).flatMap(n => { const p = join(d, n); return statSync(p).isDirectory() ? walk(p) : [p]; });
const skipAt = args.indexOf('--skip');
const skip = skipAt > -1 ? join(root, args[skipAt + 1]) + '/' : null;
const pages = walk(root).filter(p => extname(p) === '.html' && !(skip && p.startsWith(skip)));
const ids = new Map(pages.map(p => [p, new Set([...readFileSync(p, 'utf8').matchAll(/\sid=["']([^"']+)["']/g)].map(m => m[1]))]));
const bad = [];

for (const page of pages) {
  const html = readFileSync(page, 'utf8');
  for (const [, url] of html.matchAll(/\s(?:href|src)=["']([^"']+)["']/g)) {
    if (/^(https?:|mailto:|tel:|data:|javascript:|\/\/)/.test(url)) continue;
    const [path, hash] = url.split('#');
    let target = page;
    if (path) {
      let p = path.startsWith('/') ? join(root, base && path.startsWith(base) ? path.slice(base.length) : path) : resolve(dirname(page), path);
      p = p.split('?')[0];
      target = [p, join(p, 'index.html'), p + '.html'].find(c => existsSync(c) && statSync(c).isFile());
      if (!target) { bad.push(`${page}: ${url} does not resolve`); continue; }
    }
    if (hash && extname(target) === '.html' && !ids.get(target)?.has(hash)) bad.push(`${page}: ${url} has no #${hash}`);
  }
}
console.log(`${pages.length} pages, ${bad.length} broken`);
bad.forEach(b => console.log(b));
process.exit(bad.length ? 1 : 0);
