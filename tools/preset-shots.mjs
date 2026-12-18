import chromium from '@sparticuz/chromium';
import puppeteer from 'puppeteer-core';

const exe = await chromium.executablePath();
const browser = await puppeteer.launch({
  args: ['--no-sandbox', '--disable-setuid-sandbox', '--enable-unsafe-swiftshader', '--use-gl=angle', '--use-angle=swiftshader', ...chromium.args],
  executablePath: exe,
  headless: true,
  defaultViewport: { width: 900, height: 620 },
});
const page = await browser.newPage();
await page.goto(`file://${process.cwd()}/release/index.html`, { waitUntil: 'networkidle0' });
await new Promise((r) => setTimeout(r, 1200));
await page.evaluate(() => document.body.classList.add('shot'));
const presets = (process.argv[2] || 'aero,dart,hauler,scout,ring,lancer').split(',');
for (const id of presets) {
  await page.evaluate((p) => {
    window.__spaceship.handleAction('preset', p);
  }, id);
  await new Promise((r) => setTimeout(r, 900));
  await page.screenshot({ path: `shots/preset_${id}.png` });
  console.log('shot', id);
}
await browser.close();
