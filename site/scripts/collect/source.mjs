// Reading the plugin's own files: paths, git facts, frontmatter and the text helpers every section uses.
import { readFileSync, readdirSync } from 'node:fs';
import { join, dirname, resolve } from 'node:path';
import { execSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { parse as yaml } from 'yaml';

export const SITE = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
export const ROOT = resolve(SITE, '..');

export const read = p => readFileSync(join(ROOT, p), 'utf8');
export const ls = (dir, ext) => readdirSync(join(ROOT, dir)).filter(n => n.endsWith(ext)).sort();
const git = (cmd, fallback) => { try { return execSync(cmd, { cwd: ROOT }).toString().trim(); } catch { return fallback; } };
export const commit = git('git rev-parse --short HEAD', 'unknown');
export const dirty = git('git status --porcelain', '') !== '';
export const lastChanged = srcRel => git(`git log -1 --format=%h -- "${srcRel}"`, '') || 'uncommitted';

export function split(text) {
  const m = text.match(/^---\n([\s\S]*?)\n---\n?([\s\S]*)$/);
  if (!m) return { fm: {}, body: text };
  try { return { fm: yaml(m[1]) ?? {}, body: m[2] }; } catch {
    // agents/critic.md has an unquoted colon in its description; read plain "key: value" lines instead
    const fm = Object.fromEntries([...m[1].matchAll(/^([\w-]+):\s*(.*)$/gm)].map(x => [x[1], x[2]]));
    return { fm, body: m[2] };
  }
}

// A set literal from scripts/check_plugin.py (WORKFLOW, IGNORE), so the site and the plugin check share one list.
export const pySet = name => new Set([...(read('scripts/check_plugin.py').match(new RegExp(`^${name} = \\{([\\s\\S]*?)\\}`, 'm'))?.[1] ?? '').matchAll(/"([^"]+)"/g)].map(m => m[1]));
// The id Starlight gives a heading with this text.
export const anchor = text => text.toLowerCase().trim().replace(/[^\p{L}\p{N}\s_-]/gu, '').replace(/\s/g, '-');

export const sentence = (s = '') => {
  const flat = s.replace(/\s+/g, ' ').replace(/[*`]/g, '').trim();
  const cut = flat.match(/^(.{40,200}?[.!?])(\s|$)/);
  return cut ? cut[1] : flat.slice(0, 180);
};

// Headings: the page title comes from frontmatter, so the first heading goes and stray h1s drop a level.
// A title set as ### (the playbooks) lifts the headings under it by the same two levels, never above h2.
export function body(text) {
  let fenced = false, first = true, lift = 0;
  text = text.split('\n').map(line => {
    if (/^```/.test(line)) fenced = !fenced;
    if (fenced || !/^#{1,6}\s/.test(line)) { if (line.trim()) first = false; return line; }
    const level = line.match(/^#+/)[0].length;
    if (first) { first = false; lift = level - 1; return null; }
    return '#'.repeat(Math.max(2, level - lift)) + line.slice(level);
  }).filter(l => l !== null).join('\n').trim();
  return promote(text);
}

// A page whose source has fewer than two h2s gets one from each short bold label that opens a line ("**Reply:** ...",
// "**Changed run**"), so the table of contents has entries. Longer bold openers are sentences and stay as they are.
function promote(text) {
  const lines = text.split('\n');
  let fenced = false;
  if (lines.filter(l => (fenced = /^```/.test(l) ? !fenced : fenced, !fenced && /^## /.test(l))).length >= 2) return text;
  fenced = false;
  return lines.flatMap(line => {
    if (/^```/.test(line)) fenced = !fenced;
    const m = !fenced && line.match(/^\*\*([^*]+?)[.:]?\*\*[.:]?(?:\s+(.*))?$/);
    if (!m || m[1].replace(/`/g, '').split(/\s+/).length > 5) return [line];
    return m[2] ? [`## ${m[1]}`, '', m[2]] : [`## ${m[1]}`];
  }).join('\n');
}
