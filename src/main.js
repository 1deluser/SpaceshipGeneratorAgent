import { buildUI } from './ui.js';
import { createViewer } from './viewer.js';
import { buildShip } from './gen/ship.js';
import { createMaterials, updateMaterials } from './gen/materials.js';
import { exportGLB, exportOBJ, exportSTL, exportPNG, exportJSON, serializeGLB, serializeOBJ, serializeSTL } from './export.js';
import { generateName } from './gen/names.js';
import {
  defaultParams, CONTROL_MAP, PRESETS, SECTIONS,
  randomizeParams, resetSection, applyPreset,
} from './params.js';

const STORE_KEY = 'spaceship-generator.v1';
const PANEL_KEYS = ['panelSeed', 'panelAmount', 'panelScale', 'panelRandom'];

/* ------------------------------------------------------------------ state -- */
const params = defaultParams();
const settings = { autoRotate: true, grid: false, wireframe: false, fx: true, quality: 'mid' };
let nameAuto = true;
let registry = '';

function readHash() {
  if (!location.hash || location.hash.length < 2) return null;
  try {
    const raw = decodeURIComponent(escape(atob(location.hash.slice(1))));
    const data = JSON.parse(raw);
    return data && data.params ? data : null;
  } catch {
    return null;
  }
}

function load() {
  const fromHash = readHash();
  if (fromHash) {
    Object.assign(params, fromHash.params);
    if (fromHash.settings) Object.assign(settings, fromHash.settings);
    nameAuto = false;
    return;
  }
  try {
    const raw = localStorage.getItem(STORE_KEY);
    if (!raw) return;
    const data = JSON.parse(raw);
    if (data.params) Object.assign(params, data.params);
    if (data.settings) Object.assign(settings, data.settings);
    if (data.registry) registry = data.registry;
    nameAuto = !!data.nameAuto;
  } catch { /* ignore corrupt storage */ }
}
load();

if (!params.shipName) {
  const g = generateName(params.hullSeed || 4021);
  params.shipName = g.name;
  registry = g.registry;
}

function save() {
  try {
    localStorage.setItem(STORE_KEY, JSON.stringify({ params, settings, registry, nameAuto }));
  } catch { /* quota */ }
}

/* ----------------------------------------------------------------- viewer -- */
const canvas = document.getElementById('view');
let viewer;
try {
  viewer = createViewer(canvas, { grid: settings.grid, fx: settings.fx });
} catch (err) {
  console.error(err);
  const box = document.createElement('div');
  box.className = 'webgl-error';
  box.innerHTML = '<b>A böngésző nem tudott WebGL-t indítani.</b><br>Próbáld Chrome / Edge / Firefox legújabb verzióját, vagy kapcsold be a hardveres gyorsítást.';
  canvas.parentElement.appendChild(box);
  throw err;
}
const mats = createMaterials(params, registry);
let current = null;
let framed = false;
let panelSig = JSON.stringify(PANEL_KEYS.map((k) => params[k]));
let nameSig = params.shipName;

const hudTris = document.getElementById('hud-tris');
const hudSize = document.getElementById('hud-size');
const hudSeed = document.getElementById('hud-seed');
const titleEl = document.getElementById('ship-title');

const toastEl = document.getElementById('toast');
let toastTimer = null;
function toast(msg) {
  toastEl.textContent = msg;
  toastEl.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toastEl.classList.remove('show'), 2200);
}

/* ------------------------------------------------------------ build/update -- */
let pending = null;
function scheduleRebuild(immediate = false) {
  if (pending) clearTimeout(pending);
  if (immediate) {
    pending = null;
    rebuild();
    return;
  }
  pending = setTimeout(() => {
    pending = null;
    rebuild();
  }, 40);
}

function refreshMaterials() {
  const panelChanged = JSON.stringify(PANEL_KEYS.map((k) => params[k])) !== panelSig;
  const nameChanged = params.shipName !== nameSig;
  mats.registry = registry;
  updateMaterials(mats, params, { refreshPanels: panelChanged, refreshName: nameChanged });
  panelSig = JSON.stringify(PANEL_KEYS.map((k) => params[k]));
  if (nameChanged) nameSig = params.shipName;
}

function rebuild() {
  refreshMaterials();

  const ship = buildShip(params, {
    quality: settings.quality,
    bodyMaterial: mats.body,
    glowMaterial: mats.glow,
    glassMaterial: mats.glass,
    flameMaterial: mats.flame,
    decalMaterial: mats.decal,
  });
  viewer.setShip(ship);
  current = ship;
  if (settings.wireframe) viewer.setWireframe(true);
  if (!framed) {
    framed = true;
    viewer.frame();
  }

  hudTris.textContent = `${ship.stats.triangles.toLocaleString('hu-HU')} háromszög`;
  hudSize.textContent = `${ship.stats.size[2].toFixed(1)} × ${ship.stats.size[0].toFixed(1)} × ${ship.stats.size[1].toFixed(1)} m`;
  hudSeed.textContent = `seed ${Math.round(params.hullSeed)}`;
  titleEl.textContent = params.shipName || 'Névtelen hajó';
  save();
}

/* --------------------------------------------------------------- ui wiring -- */
const MATERIAL_ONLY = new Set(['metalness', 'roughness', 'bump', 'engineGlow', 'glowIntensity', 'canopyTint', 'nameColor']);

const ui = buildUI({
  params,
  onChange(id, value) {
    params[id] = value;
    if (id === 'shipName') {
      nameAuto = false;
      titleEl.textContent = value || 'Névtelen hajó';
      if (current) {
        for (const d of current.decalMeshes) d.visible = !!params.showName;
      }
    }
    if (id === 'showName') {
      if (current) for (const d of current.decalMeshes) d.visible = !!params.showName;
    }
    if (MATERIAL_ONLY.has(id) || id === 'shipName') {
      refreshMaterials();
      docTitle();
      save();
      return;
    }
    docTitle();
    scheduleRebuild();
  },
  onAction(action, payload) {
    handleAction(action, payload);
  },
});

function docTitle() {
  document.title = `${params.shipName || 'Spaceship'} — Spaceship Generator`;
}

function handleAction(action, payload) {
  switch (action) {
    case 'randomize': {
      randomizeParams(params);
      if (nameAuto) {
        const g = generateName(params.hullSeed);
        registry = g.registry;
        params.shipName = g.name;
      }
      ui.syncAll();
      scheduleRebuild(true);
      toast('Új hajó generálva — seed ' + Math.round(params.hullSeed));
      break;
    }
    case 'random-section': {
      randomizeParams(params, { section: payload });
      if (payload === 'hull' && nameAuto) {
        const g = generateName(params.hullSeed);
        registry = g.registry;
        params.shipName = g.name;
      }
      ui.syncAll();
      scheduleRebuild(true);
      break;
    }
    case 'reset-section': {
      resetSection(params, payload);
      if (payload === 'name') {
        const g = generateName(params.hullSeed);
        registry = g.registry;
        params.shipName = g.name;
      }
      ui.syncAll();
      scheduleRebuild(true);
      break;
    }
    case 'reset-control': {
      const c = CONTROL_MAP[payload];
      if (c) {
        params[payload] = c.def;
        ui.refresh();
        scheduleRebuild();
      }
      break;
    }
    case 'preset': {
      applyPreset(params, payload);
      const found = PRESETS.find((p) => p.id === payload);
      const g = generateName(params.hullSeed);
      registry = g.registry;
      params.shipName = found ? found.name : params.shipName;
      nameAuto = true;
      ui.syncAll();
      document.getElementById('preset').value = payload;
      scheduleRebuild(true);
      toast(`${params.shipName} betöltve`);
      break;
    }
    case 'rename': {
      const g = generateName(Math.floor(Math.random() * 99999));
      registry = g.registry;
      params.shipName = g.name;
      nameAuto = true;
      ui.syncAll();
      refreshMaterials();
      scheduleRebuild();
      break;
    }
    case 'view': {
      settings[payload] = !settings[payload];
      applyView();
      ui.syncView(settings);
      save();
      break;
    }
    case 'quality': {
      settings.quality = payload;
      ui.syncView(settings);
      scheduleRebuild(true);
      save();
      break;
    }
    case 'frame': {
      viewer.frame(false);
      viewer.markDirty();
      break;
    }
    case 'share': {
      const payloadStr = btoa(unescape(encodeURIComponent(JSON.stringify({ params, settings }))));
      const url = `${location.origin}${location.pathname}#${payloadStr}`;
      history.replaceState(null, '', `#${payloadStr}`);
      navigator.clipboard?.writeText(url).then(
        () => toast('Link vágólapra másolva'),
        () => toast('A link a címsorban van'),
      );
      break;
    }
    case 'export': {
      doExport(payload);
      break;
    }
    default:
      break;
  }
}

function applyView() {
  viewer.setAutoRotate(settings.autoRotate);
  viewer.setGrid(settings.grid);
  viewer.setWireframe(settings.wireframe);
  viewer.markDirty();
}

async function doExport(fmt) {
  if (!current) return;
  const name = params.shipName || 'spaceship';
  try {
    if (fmt === 'glb') {
      toast('GLB exportálás…');
      await exportGLB(current.group, name);
      toast('GLB letöltve');
    } else if (fmt === 'obj') {
      exportOBJ(current.group, name);
      toast('OBJ letöltve');
    } else if (fmt === 'stl') {
      exportSTL(current.group, name);
      toast('STL letöltve');
    } else if (fmt === 'png') {
      exportPNG(viewer.screenshot(), name);
      toast('PNG letöltve');
    } else if (fmt === 'json') {
      exportJSON(params, current.stats, name);
      toast('JSON letöltve');
    }
  } catch (err) {
    console.error(err);
    toast('Hiba az exportálás közben');
  }
}

/* --------------------------------------------------------- responsive bits -- */
const presetEl = document.getElementById('preset');
const presetSlot = document.getElementById('preset-slot');
const presetHome = { parent: presetEl.parentNode, next: presetEl.nextSibling };
const mq = window.matchMedia('(max-width: 900px)');
function placePreset() {
  if (mq.matches) presetSlot.appendChild(presetEl);
  else presetHome.parent.insertBefore(presetEl, presetHome.next);
}
placePreset();
mq.addEventListener?.('change', placePreset);

/* --------------------------------------------------------------- shortcuts -- */
window.addEventListener('keydown', (e) => {
  const tag = document.activeElement?.tagName;
  if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return;
  if (e.key === 'r' || e.key === 'R') handleAction('randomize');
  if (e.key === 'f' || e.key === 'F') viewer.frame(false);
});

/* -------------------------------------------------------------------- boot -- */
ui.syncView(settings);
ui.syncAll();
applyView();
docTitle();
scheduleRebuild(true);

window.addEventListener('beforeunload', save);

// expose for debugging / automation
window.__exportApi = { serializeGLB, serializeOBJ, serializeSTL };
window.__spaceship = {
  params, settings, viewer, rebuild, handleAction,
  getShip: () => current,
  serialize: async (fmt) => {
    if (!current) return 0;
    if (fmt === 'glb') return (await serializeGLB(current.group)).size;
    if (fmt === 'obj') return serializeOBJ(current.group).size;
    if (fmt === 'stl') return serializeSTL(current.group).size;
    return viewer.screenshot().length;
  },
};
