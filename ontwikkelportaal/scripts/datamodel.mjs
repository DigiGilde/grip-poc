// Lays out the diagrams of docs/datamodel.md. Reads the JSON that
// `python -m grip.dev.datamodel` prints ({"<name>": "<dot>"}) on stdin and
// writes docs/datamodel/<name>.svg; with --check it writes nothing and exits
// non-zero when a file is stale, missing or left over, or when
// docs/datamodel.md does not show every diagram.
import { existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { Graphviz } from '@hpcc-js/wasm-graphviz';

const DOCS = fileURLToPath(new URL('../../docs', import.meta.url));
const OUT = join(DOCS, 'datamodel');
const PAGE = join(DOCS, 'datamodel.md');
const check = process.argv.includes('--check');

// Dark counterparts of the light colours in grip.dev.datamodel. An <img> does
// not see the page's CSS, so the SVG follows the colour scheme itself.
const DARK = {
  '#1d2530': '#e3e7ec',
  '#5c6674': '#a7b0bc',
  '#8a94a3': '#5f6875',
  '#4a5361': '#aab3bf',
  '#ffffff': '#1f242b',
  '#dce7f2': '#22384f',
  '#f1f3f5': '#2a3038',
};

const STYLE = [
  '<style>',
  'text { font-family: ui-monospace, "SF Mono", Menlo, Consolas, "DejaVu Sans Mono", "Liberation Mono", monospace; }',
  'text[font-family^="Helvetica"] { font-family: Helvetica, Arial, "Liberation Sans", sans-serif; }',
  '@media (prefers-color-scheme: dark) {',
  ...Object.entries(DARK).map(([light, dark]) => `  [fill="${light}"] { fill: ${dark}; } [stroke="${light}"] { stroke: ${dark}; }`),
  '}',
  '</style>',
].join('\n');

function svgOf(graphviz, dot) {
  const svg = graphviz.dot(dot);
  const open = /<svg\b[^>]*>/.exec(svg);
  if (!open) throw new Error('Graphviz gaf geen SVG');
  const at = open.index + open[0].length;
  return `${svg.slice(0, at)}\n${STYLE}${svg.slice(at)}`;
}

const input = readFileSync(0, 'utf8');
let diagrams;
try {
  diagrams = JSON.parse(input);
} catch {
  console.error('datamodel: geen geldige JSON op stdin; liep python -m grip.dev.datamodel goed?');
  process.exit(1);
}

const graphviz = await Graphviz.load();
if (!check) mkdirSync(OUT, { recursive: true });
const problems = [];
const expected = new Set();
for (const [name, dot] of Object.entries(diagrams)) {
  const file = `${name}.svg`;
  expected.add(file);
  const path = join(OUT, file);
  const svg = svgOf(graphviz, dot);
  if (check) {
    if (!existsSync(path)) problems.push(`docs/datamodel/${file} ontbreekt`);
    else if (readFileSync(path, 'utf8') !== svg) problems.push(`docs/datamodel/${file} is verouderd`);
  } else {
    writeFileSync(path, svg);
  }
}
for (const file of existsSync(OUT) ? readdirSync(OUT) : []) {
  if (!expected.has(file)) problems.push(`docs/datamodel/${file} hoort bij geen diagram; verwijder het`);
}
const page = existsSync(PAGE) ? readFileSync(PAGE, 'utf8') : '';
for (const file of expected) {
  if (!page.includes(`](datamodel/${file})`)) problems.push(`docs/datamodel.md toont datamodel/${file} niet`);
}

if (problems.length) {
  console.error(problems.join('\n'));
  if (check) console.error('\nDraai just datamodel en neem de wijzigingen op.');
  process.exit(1);
}
console.log(`datamodel: ${expected.size} diagrammen ${check ? 'kloppen met de modellen' : 'geschreven'}`);
