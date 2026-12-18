import chromium from '@sparticuz/chromium';
import puppeteer from 'puppeteer-core';
const exe = await chromium.executablePath();
const browser = await puppeteer.launch({
  args: ['--no-sandbox', '--disable-setuid-sandbox', '--enable-unsafe-swiftshader', '--use-gl=angle', '--use-angle=swiftshader', ...chromium.args],
  executablePath: exe, headless: true,
  defaultViewport: { width: 400, height: 820, deviceScaleFactor: 2, isMobile: true, hasTouch: true },
});
const page = await browser.newPage();
await page.goto(`file://${process.cwd()}/release/index.html`, { waitUntil: 'networkidle0' });
await new Promise((r) => setTimeout(r, 1600));
await page.screenshot({ path: 'shots/mobile_panel.png' });
await page.click('#sidebar-toggle');
await new Promise((r) => setTimeout(r, 600));
await page.screenshot({ path: 'shots/mobile_stage.png' });
await browser.close();
