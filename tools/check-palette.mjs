// The colour claims of tools/test_palette.py, checked where they take effect.
//
// The Python test reads site.css as text. A rule can stand in the stylesheet
// and still not apply: it can sit under a condition, lose to another rule, or
// point at a name that something else has moved. So the claims that are about
// what a visitor gets are asked of Chrome, on the built pages:
//
//   - the page stands on the dark canvas;
//   - the primary action is the gold button;
//   - every element that can take focus gets a ring that is drawn;
//   - nothing on a screen is drawn in the ink that is kept for print;
//   - in print, all text is that ink and nothing has a background.
//
// The ring is the one claim a computed style cannot answer. `outline` can be
// solid, three pixels wide and gold, and still not be drawn: clipped by
// clip-path or by an ancestor, covered, or faded out. So the same piece of the
// page is captured without focus and with it, and the pixels are compared, in
// the band where the ring has to stand and nowhere else.
//
// Run by tools/check-site.mjs. On its own: node tools/check-palette.mjs
// (needs QA_TOOLS and CHROME_PATH, as check-site.mjs does, and a built _site).
import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { createRequire } from 'node:module';
import { resolve, extname } from 'node:path';
import { pathToFileURL } from 'node:url';

const PAGES = ['index.html', 'brief.html', 'hub.html', 'proofs.html', 'architecture.html', 'progress.html', 'download.html', 'privacy.html', '404.html', 'offline.html'];
const FOCUSABLE = 'a[href], button, summary, [tabindex="0"]';
// Captured around an element. The widest ring is 3 px, drawn 5 px out.
const RING_MARGIN = 12;
// WCAG 2.2, 1.4.11: a focus indicator needs 3:1. Here: each pixel of the ring
// against the same pixel without focus, which is whatever is really behind it.
const RING_CONTRAST = 3;
// How much of the ring's own band has to be drawn that way. Rounded corners
// and the soft edge of a line take some; a ring that is clipped, covered or
// drawn on one side only falls far below. Counted and measured on the same
// pixels, so the share is never above 1.
const RING_SHARE = 0.6;

// Runs in the page. Colours are [r, g, b] or [r, g, b, a] from the computed style.
const measure = () => {
  const rgb = value => (value.match(/[\d.]+/g) || []).map(Number);
  const label = e => e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + (typeof e.className === 'string' && e.className ? '.' + e.className.trim().split(/\s+/).join('.') : '');
  const shown = [...document.querySelectorAll('body, body *')].filter(e => e.getClientRects().length);
  return {
    body: rgb(getComputedStyle(document.body).backgroundColor),
    primary: shown.filter(e => e.matches('.button.primary')).map(e => {
      const style = getComputedStyle(e);
      return { element: label(e), background: rgb(style.backgroundColor), colour: rgb(style.color) };
    }),
    text: shown.filter(e => e !== document.body && [...e.childNodes].some(n => n.nodeType === Node.TEXT_NODE && n.textContent.trim()))
      .map(e => ({ element: label(e), colour: rgb(getComputedStyle(e).color).slice(0, 3) })),
    // Anything but fully transparent counts as a background.
    backgrounds: shown.map(e => ({ element: label(e), colour: rgb(getComputedStyle(e).backgroundColor) }))
      .filter(entry => entry.colour.length === 3 || entry.colour[3] > 0),
  };
};

// Runs in the page, on one element: where it is when it has focus, and what its outline says.
const focusState = element => {
  if (!element.getClientRects().length) return null;
  element.scrollIntoView({ block: 'center', inline: 'center', behavior: 'instant' });
  element.focus({ focusVisible: true, preventScroll: true });
  if (document.activeElement !== element) return null;
  const style = getComputedStyle(element);
  const box = element.getBoundingClientRect();
  const state = {
    element: element.tagName.toLowerCase() + (element.id ? '#' + element.id : '') + (typeof element.className === 'string' && element.className ? '.' + element.className.trim().split(/\s+/).join('.') : ''),
    shown: element.matches(':focus-visible'),
    style: style.outlineStyle,
    width: parseFloat(style.outlineWidth),
    offset: parseFloat(style.outlineOffset),
    box: { x: box.x, y: box.y, width: box.width, height: box.height },
  };
  element.blur();
  return state;
};

// Runs in an empty page. Three captures of the same piece: without focus, with
// focus, without focus again. The ring's place is the band between `inner` and
// `outer`, worked out from the element's box, outline-offset and outline-width.
// Only pixels in that band are counted, as `drawn` out of `area`, so a change
// anywhere else cannot stand in for a ring. Pixels that changed elsewhere, and
// pixels that changed by themselves, are counted apart.
const comparePixels = async ({ without, focused, again, box, inner, outer, contrast }) => {
  const read = async data => {
    const bitmap = await createImageBitmap(await (await fetch('data:image/png;base64,' + data)).blob());
    const context = new OffscreenCanvas(bitmap.width, bitmap.height).getContext('2d');
    context.drawImage(bitmap, 0, 0);
    return context.getImageData(0, 0, bitmap.width, bitmap.height);
  };
  const [a, b, c] = [await read(without), await read(focused), await read(again)];
  const channel = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; };
  const luminance = (d, i) => 0.2126 * channel(d[i]) + 0.7152 * channel(d[i + 1]) + 0.0722 * channel(d[i + 2]);
  // A pixel belongs where its centre is.
  const within = (r, x, y) => x + 0.5 >= r.x && x + 0.5 < r.x + r.width && y + 0.5 >= r.y && y + 0.5 < r.y + r.height;
  let area = 0, drawn = 0, elsewhere = 0, unsettled = 0;
  for (let y = 0; y < a.height; y++) for (let x = 0; x < a.width; x++) {
    const i = 4 * (y * a.width + x);
    const [light, dark] = [luminance(a.data, i), luminance(b.data, i)].sort((p, q) => q - p);
    const seen = (light + 0.05) / (dark + 0.05) >= contrast;
    const settled = a.data[i] === c.data[i] && a.data[i + 1] === c.data[i + 1] && a.data[i + 2] === c.data[i + 2];
    if (within(outer, x, y) && !within(inner, x, y)) {
      area++;
      if (seen) drawn++;
      if (!settled) unsettled++;
    } else if (!within(box, x, y)) {
      if (seen) elsewhere++;
      if (!settled) unsettled++;
    }
  }
  return { area, drawn, elsewhere, unsettled };
};

async function measureRings(page, lab) {
  const rings = [];
  const view = page.viewportSize();
  // Nothing may arrive or move while two captures are compared.
  await page.evaluate(async () => {
    for (const image of document.images) image.loading = 'eager';
    await Promise.all([...document.images].map(image => image.decode().catch(() => {})));
  });
  await page.mouse.move(0, 0);
  for (const handle of await page.$$(FOCUSABLE)) {
    const state = await handle.evaluate(focusState);
    if (!state) continue;
    const clip = {
      x: Math.floor(state.box.x) - RING_MARGIN, y: Math.floor(state.box.y) - RING_MARGIN,
      width: Math.ceil(state.box.width) + 2 * RING_MARGIN + 1, height: Math.ceil(state.box.height) + 2 * RING_MARGIN + 1,
    };
    // The ring has to fit in the capture, and the capture in the window.
    const reach = state.offset + state.width;
    const whole = reach <= RING_MARGIN && clip.x >= 0 && clip.y >= 0 && clip.x + clip.width <= view.width && clip.y + clip.height <= view.height;
    let pixels = { area: 0, drawn: 0, elsewhere: 0, unsettled: 0 };
    if (whole) {
      const without = (await page.screenshot({ clip })).toString('base64');
      await handle.evaluate(element => element.focus({ focusVisible: true, preventScroll: true }));
      const focused = (await page.screenshot({ clip })).toString('base64');
      await handle.evaluate(element => element.blur());
      const again = (await page.screenshot({ clip })).toString('base64');
      // Chrome draws a box on whole pixels: each edge goes to the nearest one. The
      // ring's place is worked out from the box as it is drawn, not as it is laid out.
      const left = Math.round(state.box.x), top = Math.round(state.box.y);
      const box = {
        x: left - clip.x, y: top - clip.y,
        width: Math.round(state.box.x + state.box.width) - left, height: Math.round(state.box.y + state.box.height) - top,
      };
      const grown = by => ({ x: box.x - by, y: box.y - by, width: box.width + 2 * by, height: box.height + 2 * by });
      pixels = await lab.evaluate(comparePixels, {
        without, focused, again, contrast: RING_CONTRAST, box, inner: grown(state.offset), outer: grown(reach),
      });
    }
    rings.push({
      element: state.element, shown: state.shown, style: state.style, width: state.width, offset: state.offset, whole,
      share: pixels.area > 0 ? pixels.drawn / pixels.area : 0, elsewhere: pixels.elsewhere, unsettled: pixels.unsettled,
    });
  }
  return rings;
}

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
  const context = await browser.newContext({ serviceWorkers: 'block', viewport: { width: 1280, height: 900 }, deviceScaleFactor: 1 });
  const page = await context.newPage();
  const lab = await context.newPage();
  for (const name of PAGES) {
    await page.bringToFront();
    await page.goto(`${base}/${name}`, { waitUntil: 'networkidle' });
    const screen = await page.evaluate(measure);
    const rings = await measureRings(page, lab);
    await page.emulateMedia({ media: 'print' });
    const print = await page.evaluate(measure);
    await page.emulateMedia({ media: null });

    check(same(screen.body, roles.canvas), `Palette: ${name}: the page stands on ${screen.body}, not the dark canvas`);
    for (const button of screen.primary)
      check(same(button.background, roles.fill) && same(button.colour, roles.on), `Palette: ${name}: primary action ${JSON.stringify(button)}`);
    check(rings.length > 0, `Palette: ${name}: nothing could take focus`);
    for (const ring of rings) {
      check(ring.whole, `Palette: ${name}: ${ring.element} could not be captured whole, so its focus ring was not seen`);
      check(ring.unsettled === 0, `Palette: ${name}: the page changed by itself around ${ring.element} (${ring.unsettled} pixels)`);
      check(ring.shown && ring.style === 'solid' && ring.width >= 2 && ring.share >= RING_SHARE, `Palette: ${name}: focus ring ${JSON.stringify(ring)}`);
    }
    for (const entry of screen.text)
      check(!same(entry.colour, roles.ink), `Palette: ${name}: ${entry.element} is drawn in the print ink on a screen`);
    check(print.text.length > 0, `Palette: ${name}: no text in print`);
    for (const entry of print.text)
      check(same(entry.colour, roles.ink), `Palette: ${name}: in print ${entry.element} is ${entry.colour}, not the ink`);
    for (const entry of print.backgrounds)
      check(false, `Palette: ${name}: in print ${entry.element} keeps a background ${entry.colour}`);

    report.push({
      page: name, body: screen.body, primary: screen.primary.length, focusable: rings.length,
      lowestRingShare: Math.min(...rings.map(ring => ring.share)),
      lowestRing: rings.reduce((low, ring) => (ring.share < low.share ? ring : low)).element,
      screenText: screen.text.length, printText: print.text.length, printBackgrounds: print.backgrounds.length,
    });
  }
  await context.close();
  return report;
}

// On its own: serve _site, ask Chrome, print the report, fail if a claim does not hold.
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
