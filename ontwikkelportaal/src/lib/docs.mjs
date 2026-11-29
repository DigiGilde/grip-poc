// Where the Markdown lives and which page each file becomes. Shared by the
// content collections, the remark plugin and the pages, so a link and the
// page it points at cannot disagree.
import { existsSync, readFileSync, statSync } from 'node:fs';
import { dirname, join, posix, relative, resolve, sep } from 'node:path';

// The npm scripts run in ontwikkelportaal/; the Markdown sits next to it. Resolved from
// the working directory because the build bundles this module elsewhere.
export const DOCS_ROOT = resolve(process.cwd(), '../docs');
export const REPO_ROOT = resolve(DOCS_ROOT, '..');

/** Markdown outside docs/ that gets a page of its own, by path from the repository root. */
export const REPO_PAGES = {
  'README.md': { id: 'repo/readme', title: 'Over grip' },
  'AGENTS.md': { id: 'repo/agents' },
};

/** Where a file of the repository without a page of its own is shown. */
export const REPO_FILE_URL = 'https://github.com/DigiGilde/grip-poc/blob/main/';

export const ROUTES = {
  start: '/',
  docs: '/documentatie/',
  adr: '/besluiten/',
  book: '/personaboek/',
  bookAbout: '/personaboek/over/',
  search: '/zoeken/',
};

const ADR_FILE = /^adr\/(\d{4}-[^/]+)\.md$/;
const PERSONA_FILE = /^personas\/([A-Z]+-[A-Z]+)\.md$/;

/** Path of a file or directory relative to docs/, posix style. */
export function docsRelative(absolute) {
  const rel = relative(DOCS_ROOT, absolute);
  if (rel.startsWith('..') || rel.includes(`..${sep}`)) return null;
  return rel.split(sep).join('/');
}

/** Path of a file relative to the repository root, posix style, or null outside it. */
export function repoRelative(absolute) {
  const rel = relative(REPO_ROOT, absolute);
  if (rel.startsWith('..') || rel.includes(`..${sep}`)) return null;
  return rel.split(sep).join('/');
}

/** The route of a file outside docs/ that has a page of its own, or null. */
export function repoPageRoute(absolute) {
  const page = REPO_PAGES[repoRelative(absolute) ?? ''];
  return page ? `${ROUTES.docs}${page.id}/` : null;
}

function isDirectory(absolute) {
  try {
    return statSync(absolute).isDirectory();
  } catch {
    return false;
  }
}

/**
 * The route of a docs/ path (relative, posix), or null when the site has no
 * page for it. Directories map to their README.
 */
export function routeFor(rel, absolute) {
  let path = rel.replace(/\/$/, '');
  if (path === 'personas' && absolute && isDirectory(absolute)) return ROUTES.book;
  // The rounds have no README; the chapter lists them.
  if (path === 'hierarchie' && absolute && isDirectory(absolute)) return `${ROUTES.docs}vormgeving/`;
  if (absolute && isDirectory(absolute)) {
    if (!existsSync(join(absolute, 'README.md'))) return null;
    path = path ? `${path}/README.md` : 'README.md';
  }
  if (path === 'README.md') return ROUTES.docs;
  if (path === 'adr/README.md') return ROUTES.adr;
  if (path === 'personas/README.md') return ROUTES.bookAbout;
  const adr = ADR_FILE.exec(path);
  if (adr) return `${ROUTES.adr}${adr[1]}/`;
  const persona = PERSONA_FILE.exec(path);
  if (persona) return `${ROUTES.book}${persona[1]}/`;
  if (/^[^/]+\.md$/.test(path) || /^(hierarchie|scenarios|instanties|superpowers\/specs|superpowers\/plans)\/[^/]+\.md$/.test(path)) {
    return `${ROUTES.docs}${path.replace(/\.md$/, '')}/`;
  }
  return null;
}

/** The text of the first level-one heading of a Markdown file. */
export function firstHeading(text) {
  const match = /^# (.+)$/m.exec(text);
  return match ? match[1].trim() : '';
}

const STATUS_LINE = /^Status:\s*(.+)$/m;
const STATUS_PARTS = /^([^(.]+?)\s*(?:\((\d{4}-\d{2}-\d{2})\))?\s*(?:\.\s*(.*))?$/;

const REVISIONS_HEADING = '## Welke besluiten later zijn bijgesteld';
const NOT_REVISED = new Set(['geen', 'open']);
const revisionsByReadme = new Map();

/**
 * Which decisions were revised later, from the table in docs/adr/README.md:
 * decision number to the numbers of the decisions that revised it. A row
 * whose second cell is "geen" or "open" does not count as revised; a row that
 * names no decision (revised in practice) maps to an empty list.
 */
export function adrRevisions(readmePath) {
  if (revisionsByReadme.has(readmePath)) return revisionsByReadme.get(readmePath);
  const text = readFileSync(readmePath, 'utf8');
  const start = text.indexOf(REVISIONS_HEADING);
  if (start === -1) throw new Error(`${readmePath}: de kop "${REVISIONS_HEADING.slice(3)}" ontbreekt`);
  const revisions = new Map();
  for (const line of text.slice(start + REVISIONS_HEADING.length).split('\n')) {
    if (line.startsWith('#')) break;
    const row = /^\|\s*(\d{4})\b[^|]*\|([^|]*)\|/.exec(line);
    if (!row) continue;
    const by = row[2].trim();
    if (!NOT_REVISED.has(by)) revisions.set(row[1], by.match(/\b\d{4}\b/g) ?? []);
  }
  revisionsByReadme.set(readmePath, revisions);
  return revisions;
}

/** What a decision record says about itself: number, title, status, date, and what revised it later. */
export function adrMeta(filePath) {
  const text = readFileSync(filePath, 'utf8');
  const name = posix.basename(filePath.split(sep).join('/'));
  const heading = /^(\d{4})\s+(.+)$/.exec(firstHeading(text));
  const statusLine = STATUS_LINE.exec(text);
  const parts = statusLine ? STATUS_PARTS.exec(statusLine[1].trim()) : null;
  const meta = {
    number: name.slice(0, 4),
    headingNumber: heading?.[1],
    title: heading?.[2],
    status: parts?.[1]?.trim(),
  };
  if (parts?.[2]) meta.date = parts[2];
  const revisedBy = adrRevisions(join(dirname(filePath), 'README.md')).get(meta.number);
  if (revisedBy) meta.revisedBy = revisedBy;
  return meta;
}
