import '../nldd-components.js';

// On a phone Zoeken keeps only its icon, at the breakpoint where
// nldd-top-navigation-bar compacts its own menu bars.
const phone = matchMedia('(max-width: 640px)');
const searchBar = document.getElementById('zoeken-knop')?.closest('nldd-menu-bar');
const compactSearch = () => searchBar?.toggleAttribute('compact', phone.matches);
phone.addEventListener('change', compactSearch);
compactSearch();

interface Instance {
  naam: string;
  rol: string;
  omschrijving: string;
  url: string;
}

const text = (value: unknown) => (typeof value === 'string' ? value.trim() : '');

/** An instance from config.json, or null when it lacks a name or an http(s) address. */
function parseInstance(raw: unknown): Instance | null {
  if (!raw || typeof raw !== 'object') return null;
  const entry = raw as Record<string, unknown>;
  const naam = text(entry.naam);
  let url: URL;
  try {
    url = new URL(text(entry.url));
  } catch {
    return null;
  }
  if (!naam || (url.protocol !== 'http:' && url.protocol !== 'https:')) return null;
  return {
    naam,
    rol: text(entry.rol),
    omschrijving: text(entry.omschrijving),
    url: url.href,
  };
}

function element(tag: string, attributes: Record<string, string> = {}, ...children: Node[]): HTMLElement {
  const el = document.createElement(tag);
  for (const [name, value] of Object.entries(attributes)) el.setAttribute(name, value);
  el.append(...children);
  return el;
}

function instanceCard(instance: Instance): HTMLElement {
  const title = element('nldd-title', { size: 'display-5', 'heading-level': '3', text: instance.naam });
  if (instance.rol) title.setAttribute('supporting-text', instance.rol);
  const card = element(
    'nldd-card',
    { 'accessible-label': instance.naam },
    element('nldd-container', { slot: 'header', padding: '16', 'padding-bottom': '0' }, title),
  );
  if (instance.omschrijving) {
    const paragraph = element('p');
    paragraph.textContent = instance.omschrijving;
    card.append(element('nldd-container', { padding: '16' }, element('nldd-rich-text', {}, paragraph)));
  }
  card.append(
    element(
      'nldd-container',
      { slot: 'footer', padding: '16', 'padding-top': '0' },
      element('nldd-button', { appearance: 'secondary', href: instance.url, text: `Open ${instance.naam}` }),
    ),
  );
  return card;
}

// The instances are not in the pages: the container writes config.json at
// start from ONTWIKKELPORTAAL_INSTANCES, so one image serves every environment.
async function showInstances() {
  const template = document.getElementById('demo-sjabloon');
  if (!(template instanceof HTMLTemplateElement)) return;
  let configured: unknown;
  try {
    const response = await fetch('/config.json', { cache: 'no-cache' });
    if (!response.ok) return;
    configured = (await response.json())?.instances;
  } catch {
    return;
  }
  if (!Array.isArray(configured)) return;
  const instances = configured.map(parseInstance).filter((i): i is Instance => i !== null);
  if (!instances.length) return;
  const demo = document.importNode(template.content, true);
  const list = demo.getElementById('demo-instanties');
  if (!list) return;
  list.replaceChildren(...instances.map(instanceCard));
  template.replaceWith(demo);
}

function wireSidebarTriggers() {
  document.querySelectorAll('.sidebar-trigger nldd-button').forEach((button) => {
    button.addEventListener('click', () => {
      const section = button.closest('nldd-sidebar-section') as (HTMLElement & { show?: () => void }) | null;
      section?.show?.();
    });
  });
}

/** Says above a diagram that it scrolls sideways, for as long as it is wider than its box. */
function hintWideDiagrams() {
  const diagrams = document.querySelectorAll<HTMLElement>('.diagram');
  if (!diagrams.length) return;
  const hints = new Map<Element, HTMLElement>();
  diagrams.forEach((diagram, i) => {
    const paragraph = element('p', { id: `diagram-${i + 1}-breed` });
    paragraph.textContent = 'Dit diagram is breder dan het scherm. Schuif het opzij om de rest te zien.';
    const hint = element('nldd-text', { size: 'sm', color: 'secondary', hidden: '' }, paragraph);
    diagram.before(hint);
    hints.set(diagram, hint);
  });
  const observer = new ResizeObserver((entries) => {
    for (const { target } of entries) {
      const diagram = target as HTMLElement;
      const wide = diagram.scrollWidth > diagram.clientWidth;
      const hint = hints.get(diagram)!;
      hint.hidden = !wide;
      if (wide) diagram.setAttribute('aria-describedby', hint.querySelector('p')!.id);
      else diagram.removeAttribute('aria-describedby');
    }
  });
  diagrams.forEach((diagram) => {
    observer.observe(diagram);
    // The box keeps its size while a lazy image loads, so the observer alone would miss it.
    diagram.querySelector('img')?.addEventListener('load', () => {
      observer.unobserve(diagram);
      observer.observe(diagram);
    });
  });
}

wireSidebarTriggers();
hintWideDiagrams();
void showInstances();
