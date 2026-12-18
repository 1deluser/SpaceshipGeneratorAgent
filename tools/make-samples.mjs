// Export sample models straight from the app (runs the real export pipeline).
import chromium from '@sparticuz/chromium';
import puppeteer from 'puppeteer-core';
import fs from 'node:fs';

const exe = await chromium.executablePath();
const browser = await puppeteer.launch({
  args: ['--no-sandbox', '--disable-setuid-sandbox', '--enable-unsafe-swiftshader', '--use-gl=angle', '--use-angle=swiftshader', ...chromium.args],
  executablePath: exe, headless: true,
  defaultViewport: { width: 1400, height: 900, deviceScaleFactor: 1 },
});
const page = await browser.newPage();
await page.goto(`file://${process.cwd()}/release/index.html`, { waitUntil: 'networkidle0' });
await new Promise((r) => setTimeout(r, 1600));
await page.evaluate(() => document.body.classList.add('shot'));

const jobs = [
  { preset: 'aero', file: 'aero-interceptor', all: true },
  { preset: 'dart', file: 'delta-dart', all: false },
  { preset: 'scout', file: 'deep-space-scout', all: false },
  { preset: 'hauler', file: 'heavy-hauler', all: false },
];

fs.mkdirSync('samples', { recursive: true });
for (const job of jobs) {
  await page.evaluate((p) => window.__spaceship.handleAction('preset', p), job.preset);
  await new Promise((r) => setTimeout(r, 900));
  const data = await page.evaluate(async (all) => {
    const s = window.__spaceship;
    const b64 = async (blob) => {
      const buf = await blob.arrayBuffer();
      let bin = '';
      const bytes = new Uint8Array(buf);
      const chunk = 0x8000;
      for (let i = 0; i < bytes.length; i += chunk) {
        bin += String.fromCharCode.apply(null, bytes.subarray(i, i + chunk));
      }
      return btoa(bin);
    };
    const out = {};
    out.png = s.viewer.screenshot().split(',')[1];
    const { serializeGLB, serializeOBJ, serializeSTL } = window.__exportApi;
    out.glb = await b64(await serializeGLB(s.getShip().group));
    if (all) {
      out.obj = await b64(serializeOBJ(s.getShip().group));
      out.stl = await b64(serializeSTL(s.getShip().group));
    }
    out.meta = { name: s.params.shipName, stats: s.getShip().stats, seed: s.params.hullSeed, params: s.params };
    return out;
  }, job.all);

  fs.writeFileSync(`samples/${job.file}.glb`, Buffer.from(data.glb, 'base64'));
  fs.writeFileSync(`samples/${job.file}.png`, Buffer.from(data.png, 'base64'));
  if (data.obj) fs.writeFileSync(`samples/${job.file}.obj`, Buffer.from(data.obj, 'base64'));
  if (data.stl) fs.writeFileSync(`samples/${job.file}.stl`, Buffer.from(data.stl, 'base64'));
  fs.writeFileSync(`samples/${job.file}.json`, JSON.stringify({ name: data.meta.name, seed: data.meta.seed, stats: data.meta.stats, params: data.meta.params }, null, 2));
  console.log('sample', job.file, Object.keys(data).filter((k) => k !== 'meta').join(','));
}
await browser.close();
