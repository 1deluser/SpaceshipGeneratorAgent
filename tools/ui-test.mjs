// jsdom smoke test for the control panel wiring (no WebGL involved).
import fs from 'node:fs';
import { JSDOM } from 'jsdom';

const dom = new JSDOM(fs.readFileSync(new URL('../index.html', import.meta.url), 'utf8'), {
  url: 'http://localhost/',
  pretendToBeVisual: true,
});
globalThis.window = dom.window;
globalThis.document = dom.window.document;
globalThis.HTMLElement = dom.window.HTMLElement;
globalThis.Element = dom.window.Element;
globalThis.Node = dom.window.Node;
globalThis.localStorage = dom.window.localStorage;
Object.defineProperty(globalThis, "navigator", { value: dom.window.navigator, configurable: true });

const { defaultParams, SECTIONS } = await import('../src/params.js');
const { buildUI } = await import('../src/ui.js');

const params = defaultParams();
const changes = [];
const actions = [];
const ui = buildUI({
  params,
  onChange: (id, v) => { params[id] = v; changes.push([id, v]); },
  onAction: (a, p) => actions.push([a, p]),
});

let fail = 0;
const check = (cond, msg) => {
  if (!cond) { console.error('FAIL:', msg); fail++; }
};

const controls = document.querySelectorAll('[data-control]');
const expected = SECTIONS.flatMap((s) => s.controls).length;
check(controls.length === expected, `control count ${controls.length} != ${expected}`);
check(document.querySelectorAll('.sect').length === SECTIONS.length, 'sections rendered');

// slider
const slider = document.querySelector('[data-control="bodyLength"]');
slider.value = '12.5';
slider.dispatchEvent(new dom.window.Event('input'));
check(params.bodyLength === 12.5, 'slider writes value');

// select
const sel = document.querySelector('[data-control="engineType"]');
sel.value = '2';
sel.dispatchEvent(new dom.window.Event('change'));
check(params.engineType === 2, 'select writes value');

// toggle
const toggle = document.querySelector('[data-control="bigWings"]');
toggle.checked = true;
toggle.dispatchEvent(new dom.window.Event('change'));
check(params.bigWings === true, 'toggle writes value');

// color
const color = document.querySelector('[data-control="mainColor"]');
color.value = '#123456';
color.dispatchEvent(new dom.window.Event('input'));
check(params.mainColor === '#123456', 'color writes value');

// seed
const seed = document.querySelector('[data-control="wingSeed"]');
seed.value = '777';
seed.dispatchEvent(new dom.window.Event('change'));
check(params.wingSeed === 777, 'seed writes value');

// text
const name = document.querySelector('[data-control="shipName"]');
name.value = 'Test Runner';
name.dispatchEvent(new dom.window.Event('input'));
check(params.shipName === 'Test Runner', 'name writes value');

// top bar
const seedTop = document.getElementById('seed');
seedTop.value = '1234';
seedTop.dispatchEvent(new dom.window.Event('change'));
check(params.hullSeed === 1234, 'top seed writes value');

const nameTop = document.getElementById('ship-name');
nameTop.value = 'Nova';
nameTop.dispatchEvent(new dom.window.Event('input'));
check(params.shipName === 'Nova', 'top name writes value');

document.getElementById('seed-dice').click();
check(params.hullSeed >= 0 && params.hullSeed <= 99999, 'seed dice');

document.getElementById('btn-random').click();
check(actions.some((a) => a[0] === 'randomize'), 'randomize action');

document.querySelectorAll('#export-menu button')[1].click();
check(actions.some((a) => a[0] === 'export' && a[1] === 'obj'), 'export action');

document.getElementById('tg-grid').click();
check(actions.some((a) => a[0] === 'view' && a[1] === 'grid'), 'view action');

// refresh should not throw
ui.refresh();
ui.syncAll();
ui.syncView({ autoRotate: true, grid: false, wireframe: false, fx: true, quality: 'mid' });
check(document.getElementById('tg-rotate').classList.contains('on'), 'view sync');

const preset = document.getElementById('preset');
check(preset.options.length > 1, 'presets listed');

if (fail === 0) console.log('UI smoke test OK —', controls.length, 'controls');
process.exit(fail ? 1 : 0);
