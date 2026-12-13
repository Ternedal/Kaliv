// The colour claims of tools/test_palette.py, checked where they take effect.
//
// The Python test reads site.css as text. A rule can stand in the stylesheet
// and still not apply: it can sit under a condition, lose to another rule, or
// point at a name that something else has moved. So the claims that are about
// what a visitor gets are asked of Chrome, on the built pages:
//
//   - the page stands on the dark canvas;
//   - the primary action is the gold button;
//   - every element that can take focus shows a solid ring that stands out
//     from what is behind it;
//   - nothing on a screen is drawn in the ink that is kept for print;
//   - in print, all text is that ink and nothing has a background.
//
// Run by tools/check-site.mjs. On its own: node tools/check-palette.mjs
// (needs QA_TOOLS and CHROME_PATH, as check-site.mjs does, and a built _site).
import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { createRequire } from 'node:module';
import { resolve, extname } from 'node:path';
import { pathToFileURL } from 'node:url';

const PAGES = ['index.html', 'brief.html', 'hub.html', 'proofs.html', 'architecture.html', 'progress.html', 'download.html', '404.html', 'offline.html'];
// WCAG 2.2, 1.4.11: a focus indicator needs 3:1 against the colours next to it.
const RING_CONTRAST = 3;

// Runs in the page. Colours are [r, g, b] or [r, g, b, a] from the computed style.
const measure = () => {
  const rgb = value => (value.match(/[\d.]+/g) || []).map(Number);
  const opaque = colour => colour.length === 3 || colour[3] > 0;
  const luminance = colour => {
    const [r, g, b] = colour.map(v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  };
  const contrast = (a, b) => { const [x, y] = [luminance(a), luminance(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };
  // What is behind an element: the first background that is not transparent, going outwards.
  const ground = element => {
    for (let e = element; e; e = e.parentElement) {
      const colour = rgb(getComputedStyle(e).backgroundColor);
      if (opaque(colour)) return colour.slice(0, 3);
    }
    return [255, 255, 255];
  };
  const label = e => e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + (typeof e.className === 'string' && e.className ? '.' + e.className.trim().split(/\s+/).join('.') : '');
  const withText = [...document.querySelectorAll('body *')].filter(e =>
    e.getClientRects().length && [...e.childNodes].some(n => n.nodeType === Node.TEXT_NODE && n.textContent.trim()));
  const rings = [];
  for (const element of document.querySelectorAll('a[href], button, summary, [tabindex="0"]')) {
    if (!element.getClientRects().length) continue;
    element.focus({ focusVisible: true });
    if (document.activeElement !== element) continue;
    const style = getComputedStyle(element);
    const colour = rgb(style.outlineColor);
    rings.push({
      element: label(element),
      shown: element.matches(':focus-visible'),
      style: style.outlineStyle,
      width: parseFloat(style.outlineWidth),
      solid: colour.length === 3 || colour[3] === 1,
      // The ring is drawn outside the element, so it stands on the parent's ground.
      contrast: contrast(colour.slice(0, 3), ground(element.parentElement || element)),
    });
  }
  if (document.activeElement instanceof HTMLElement) document.activeElement.blur();
  return {
    body: rgb(getComputedStyle(document.body).backgroundColor),
    primary: [...document.querySelectorAll('.button.primary')].filter(e => e.getClientRects().length).map(e => {
      const style = getComputedStyle(e);
      return { element: label(e), background: rgb(style.backgroundColor), colour: rgb(style.color) };
    }),
    rings,
    text: withText.map(e => ({ element: label(e), colour: rgb(getComputedStyle(e).color).slice(0, 3) })),
    backgrounds: [...document.querySelectorAll('body, body *')].filter(e => e.getClientRects().length)
      .map(e => ({ element: label(e), colour: rgb(getComputedStyle(e).backgroundColor) }))
      .filter(entry => opaque(entry.colour)),
  };
};

const same = (a, b) => a.length >= 3 && a[0] === b[0] && a[1] === b[1] && a[2] === b[2];

export async function checkPalette({ browser, base, check }) {
  const sheet = await readFile(resolve('site.css'), 'utf8');
  const role = name => {
    const found = sheet.match(new RegExp(`--kaliv-${name}:\\s*#([0-9A-Fa-f]{6})(?![0-9A-Fa-f])`));
    if (!found) throw new Error(`Role not declared in site.css: ${name}`);
    return [0, 2, 4].map(i => parseInt(found[1].slice(i, i + 2), 16));
  };
  const roles = { canvas: role('dark-canvas'), fill: role('gold-fill'), on: role('gold-on'), ink: role('light-text') };
  const report = [];
  const context = await browser.newContext({ serviceWorkers: 'block', viewport: { width: 1280, height: 900 } });
  const page = await context.newPage();
  for (const name of PAGES) {
    await page.goto(`${base}/${name}`, { waitUntil: 'networkidle' });
    const screen = await page.evaluate(measure);
    await page.emulateMedia({ media: 'print' });
    const print = await page.evaluate(measure);
    await page.emulateMedia({ media: null });

    check(same(screen.body, roles.canvas), `Palette: ${name}: the page stands on ${screen.body}, not the dark canvas`);
    for (const button of screen.primary)
      check(same(button.background, roles.fill) && same(button.colour, roles.on), `Palette: ${name}: primary action ${JSON.stringify(button)}`);
    check(screen.rings.length > 0, `Palette: ${name}: nothing could take focus`);
    for (const ring of screen.rings)
      check(ring.shown && ring.style === 'solid' && ring.width >= 2 && ring.solid && ring.contrast >= RING_CONTRAST,
        `Palette: ${name}: focus ring ${JSON.stringify(ring)}`);
    for (const entry of screen.text)
      check(!same(entry.colour, roles.ink), `Palette: ${name}: ${entry.element} is drawn in the print ink on a screen`);
    check(print.text.length > 0, `Palette: ${name}: no text in print`);
    for (const entry of print.text)
      check(same(entry.colour, roles.ink), `Palette: ${name}: in print ${entry.element} is ${entry.colour}, not the ink`);
    for (const entry of print.backgrounds)
      check(false, `Palette: ${name}: in print ${entry.element} keeps a background ${entry.colour}`);

    report.push({
      page: name, body: screen.body, primary: screen.primary.length, focusable: screen.rings.length,
      lowestRingContrast: Math.min(...screen.rings.map(ring => ring.contrast)),
      screenText: screen.text.length, printText: print.text.length, printBackgrounds: print.backgrounds.length,
    });
  }
  await context.close();
  return report;
}

// On its own: serve _site, ask Chrome, print the report, fail on the first claim that does not hold.
if (import.meta.url === pathToFileURL(process.argv[1] || '').href) {
  const requireQA = createRequire(resolve(process.env.QA_TOOLS, 'package.json'));
  const { chromium } = requireQA('playwright');
  const root = resolve('_site');
  const types = { '.html': 'text/html', '.css': 'text/css', '.js': 'text/javascript', '.json': 'application/json', '.webmanifest': 'application/manifest+json', '.png': 'image/png', '.webp': 'image/webp' };
  const server = createServer(async (req, res) => {
    try {
      const pathname = decodeURIComponent(new URL(req.url, 'http://localhost').pathname);
      const file = resolve(root, '.' + (pathname.endsWith('/') ? pathname + 'index.html' : pathname));
      if (!file.startsWith(root + '/')) throw new Error('Outside public site');
      res.writeHead(200, { 'Content-Type': `${types[extname(file)] || 'text/plain'}; charset=utf-8`, 'Cache-Control': 'no-store' });
      res.end(await readFile(file));
    } catch {
      res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' });
      res.end('Not found');
    }
  });
  await new Promise(done => server.listen(0, '127.0.0.1', done));
  const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH });
  const errors = [];
  try {
    const report = await checkPalette({ browser, base: `http://127.0.0.1:${server.address().port}`, check: (ok, message) => { if (!ok) errors.push(message); } });
    console.log(JSON.stringify({ report, errors }, null, 2));
  } finally {
    await browser.close();
    await new Promise(done => server.close(done));
  }
  process.exitCode = errors.length ? 1 : 0;
}
