// Screenshot the built app with optional parameter overrides + camera views.
import chromium from '@sparticuz/chromium';
import puppeteer from 'puppeteer-core';
import fs from 'node:fs';

const out = process.argv[2] || 'shots/app.png';
const paramsJson = process.argv[3] || '';
const views = (process.argv[4] || 'iso').split(',');
const W = parseInt(process.argv[5] || '1440', 10);
const H = parseInt(process.argv[6] || '900', 10);
const hideUI = process.argv[7] !== 'ui';

const exe = await chromium.executablePath();
const browser = await puppeteer.launch({
  args: ['--no-sandbox', '--disable-setuid-sandbox', '--enable-unsafe-swiftshader', '--use-gl=angle', '--use-angle=swiftshader', ...chromium.args],
  executablePath: exe,
  headless: true,
  defaultViewport: { width: W, height: H, deviceScaleFactor: 1 },
});
const page = await browser.newPage();
const logs = [];
page.on('console', (m) => { if (m.type() === 'error') logs.push(`[err] ${m.text()}`); });
page.on('pageerror', (e) => logs.push(`[pageerror] ${e.message}`));
await page.goto(`file://${process.cwd()}/release/index.html`, { waitUntil: 'networkidle0', timeout: 60000 });
await new Promise((r) => setTimeout(r, 1200));

if (hideUI) await page.evaluate(() => document.body.classList.add('shot'));

const patches = paramsJson ? JSON.parse(paramsJson) : null;
if (patches) {
  await page.evaluate((p) => {
    Object.assign(window.__spaceship.params, p);
    window.__spaceship.rebuild();
    window.__spaceship.viewer.frame();
  }, patches);
  await new Promise((r) => setTimeout(r, 800));
}

for (const v of views) {
  await page.evaluate((view) => {
    const { viewer } = window.__spaceship;
    const r = viewer.getShip() ? 1 : 1;
    void r;
    const dist = 26;
    const pos = {
      iso: [11, 5.5, 13],
      iso2: [-10.5, 4.5, 12.5],
      side: [21, 1.2, 0.01],
      top: [0.01, 21, 0.01],
      front: [0.01, 2, 21],
      low: [10, -3, 13],
      close: [6, 3.4, 7.5],
    }[view] || [14, 8, 17];
    viewer.camera.position.set(pos[0], pos[1], pos[2]);
    viewer.controls.target.set(0, 0, 0);
    viewer.camera.fov = 38; viewer.camera.updateProjectionMatrix();
    viewer.camera.lookAt(0, 0, 0);
    viewer.controls.update();
    void dist;
  }, v);
  await new Promise((r) => setTimeout(r, 350));
  await page.screenshot({ path: out.replace(/\.png$/, views.length > 1 ? `_${v}.png` : '.png') });
}
console.log(logs.join('\n') || 'ok');
await browser.close();
