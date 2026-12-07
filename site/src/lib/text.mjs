// The things config and page text may carry: {name} placeholders and inline `code`, **bold** and [text](link) markup.
import { to } from './url.mjs';

export const fill = (template, vars) => template.replace(/\{(\w+)\}/g, (_, k) => vars[k]);
// Site paths go through the deploy base; anchors and absolute URLs pass through.
export const href = link => (/^(https?:|#)/.test(link) ? link : to(link));
const escape = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
export const inline = text => escape(text)
  .replace(/`([^`]+)`/g, '<code>$1</code>')
  .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
  .replace(/\[([^\]]+)\]\(([^)]+)\)/g, (_, label, link) => `<a href="${href(link)}">${label}</a>`);
