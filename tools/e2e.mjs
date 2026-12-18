// End-to-end checks in headless Chromium: errors, exports, randomize, UI.
import chromium from '@sparticuz/chromium';
import puppeteer from 'puppeteer-core';

const exe = await chromium.executablePath();
const browser = await puppeteer.launch({
  args: ['--no-sandbox', '--disable-setuid-sandbox', '--enable-unsafe-swiftshader', '--use-gl=angle', '--use-angle=swiftshader', ...chromium.args],
  executablePath: exe,
  headless: true,
  defaultViewport: { width: 1440, height: 900 },
});
const page = await browser.newPage();
const errors = [];
page.on('pageerror', (e) => errors.push(`pageerror: ${e.message}`));
page.on('console', (m) => { if (m.type() === 'error') errors.push(`console: ${m.text()}`); });
await page.goto(`file://${process.cwd()}/release/index.html`, { waitUntil: 'networkidle0', timeout: 60000 });
await new Promise((r) => setTimeout(r, 1500));

const info = await page.evaluate(() => ({
  tris: document.getElementById('hud-tris').textContent,
  name: document.getElementById('ship-title').textContent,
  ship: !!window.__spaceship.getShip(),
  controls: document.querySelectorAll('[data-control]').length,
}));
console.log('boot:', JSON.stringify(info));

// exports
const sizes = await page.evaluate(async () => ({
  glb: await window.__spaceship.serialize('glb'),
  obj: await window.__spaceship.serialize('obj'),
  stl: await window.__spaceship.serialize('stl'),
  png: await window.__spaceship.serialize('png'),
}));
console.log('exports:', JSON.stringify(sizes));

// randomize a few times
let randOk = true;
for (let i = 0; i < 4; i++) {
  await page.click('#btn-random');
  await new Promise((r) => setTimeout(r, 700));
  const s = await page.evaluate(() => ({
    tris: window.__spaceship.getShip()?.stats.triangles || 0,
    seed: window.__spaceship.params.hullSeed,
  }));
  if (!s.tris) randOk = false;
  console.log('random', i, JSON.stringify(s));
}

// slider storm: drag hull sliders through their full range
await page.evaluate(async () => {
  const set = (id, v) => {
    const el = document.querySelector(`[data-control="${id}"]`);
    el.value = v;
    el.dispatchEvent(new Event('input', { bubbles: true }));
  };
  const P = window.__spaceship.params;
  for (const [id, vals] of Object.entries({
    bodyLength: [3, 18, 12], bodyWidth: [0.6, 8, 2], bodyHeight: [0.4, 6, 1.1],
    roundness: [0, 1, 0.8], noseSharpness: [0, 1, 0.9], tailTaper: [0, 0.95, 0.4],
    spineCurve: [-1, 1, 0.1], bellyFlat: [0, 1, 0.6], wingSweep: [0, 75, 35],
    wingSpan: [0.4, 2.5, 1.2], wingThickness: [0.03, 0.25, 0.14], wingAmount: [1, 8, 4],
    engineCount: [1, 4, 2], engineScale: [0.3, 2.5, 1], secAmount: [0, 8, 3],
    pipeAmount: [0, 10, 5], greebleAmount: [0, 40, 12], boolAmount: [0, 40, 8],
    swAmount: [2, 6, 4], canopyScale: [0.3, 2, 1], metalness: [0, 1, 0.5], roughness: [0, 1, 0.35],
  })) {
    for (const v of vals) set(id, v);
    await new Promise((r) => setTimeout(r, 60));
  }
  // toggles
  for (const id of ['bigWings', 'fins', 'secondary', 'canopy', 'showName', 'detailEnabled', 'booleanEnabled']) {
    const el = document.querySelector(`[data-control="${id}"]`);
    el.checked = !el.checked;
    el.dispatchEvent(new Event('change', { bubbles: true }));
    await new Promise((r) => setTimeout(r, 80));
    el.checked = !el.checked;
    el.dispatchEvent(new Event('change', { bubbles: true }));
    await new Promise((r) => setTimeout(r, 80));
  }
});
await new Promise((r) => setTimeout(r, 800));

const after = await page.evaluate(() => ({
  tris: window.__spaceship.getShip()?.stats.triangles,
  nan: (() => {
    let bad = 0;
    window.__spaceship.getShip().group.traverse((o) => {
      if (!o.isMesh) return;
      const p = o.geometry.getAttribute('position');
      for (let i = 0; i < p.count; i++) {
        if (!Number.isFinite(p.getX(i)) || !Number.isFinite(p.getY(i)) || !Number.isFinite(p.getZ(i))) bad++;
      }
    });
    return bad;
  })(),
}));
console.log('after storm:', JSON.stringify(after));

// presets through the dropdown
for (const preset of ['dart', 'hauler', 'scout', 'ring', 'lancer']) {
  await page.select('#preset', preset);
  await new Promise((r) => setTimeout(r, 700));
  const s = await page.evaluate(() => ({
    name: window.__spaceship.params.shipName,
    tris: window.__spaceship.getShip()?.stats.triangles,
  }));
  console.log('preset', preset, JSON.stringify(s));
}

// share link + reload from hash
const shared = await page.evaluate(() => {
  window.__spaceship.handleAction('share');
  return location.hash;
});
console.log('share hash length:', shared.length);

console.log('randomOk:', randOk, 'errors:', errors.length ? errors.slice(0, 8) : 'none');
await browser.close();
process.exit(errors.length || after.nan ? 1 : 0);
