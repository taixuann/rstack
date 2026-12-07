// Reads the plugin's own files and writes the site's content and model. Nothing here is typed by hand twice.
import { docs } from './validate-config.mjs';
import { commit } from './collect/source.mjs';
import { counts } from './collect/plugin.mjs';
import { pages as playbooks } from './collect/playbooks.mjs';
import { pages as principles } from './collect/principles.mjs';
import { pages as skills } from './collect/skills.mjs';
import { pages as guide } from './collect/guide.mjs';
import { pages as tutorial } from './collect/tutorial.mjs';
import { pages as agents } from './collect/agents.mjs';
import { page as tools } from './collect/tools.mjs';
import { model } from './collect/model.mjs';
import { crossRefs } from './collect/refs.mjs';
import { indexes } from './collect/indexes.mjs';
import { attachCards } from './collect/card.mjs';
import { writeDocs, writeModel } from './collect/writer.mjs';

const pages = [...playbooks, ...principles, ...skills, ...tutorial, ...guide, ...agents];
// Section index pages: title and lead from config/docs.json, with {n} the count plugin.json states.
const lists = Object.fromEntries(Object.entries(docs.indexes).map(([section, { title, lead }]) => [section, { title, lead: lead.replace('{n}', counts[section]) }]));
attachCards(pages);
const refs = crossRefs(pages);
const index = indexes(pages, refs);
writeDocs(pages, lists, tools, refs, index);
writeModel({ ...model, index });
console.log(`collected ${pages.length} pages from commit ${commit}`);
