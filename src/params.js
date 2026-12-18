// Central parameter schema. Everything the generator can change lives here,
// grouped the same way as the modifier stack in the reference tool:
// Hull -> Engines -> Wings -> Details, plus cockpit / paint / name.
//
// Labels are Hungarian, the `en` hint shows the English term.

const R = (id, label, en, min, max, step, def, hint) => ({
  id, label, en, type: 'range', min, max, step, def, hint,
});
const I = (id, label, en, min, max, def, hint) => ({
  id, label, en, type: 'range', min, max, step: 1, def, integer: true, hint,
});
const S = (id, label, en, options, def, hint) => ({
  id, label, en, type: 'select', options, def, hint,
});
const T = (id, label, en, def, hint) => ({ id, label, en, type: 'toggle', def, hint });
const C = (id, label, en, def, hint) => ({ id, label, en, type: 'color', def, hint });
const D = (id, label, en, def, hint) => ({ id, label, en, type: 'seed', min: 0, max: 99999, def, hint });
const X = (id, label, en, def, hint) => ({ id, label, en, type: 'text', def, hint });

export const ENGINE_TYPES = [
  { value: 0, label: 'Lineáris hajtómű', en: 'Linear thruster' },
  { value: 1, label: 'Ion gyűrű', en: 'Ion ring' },
  { value: 2, label: 'Vektor fúvóka-fürdő', en: 'Vector cluster' },
];
export const ENGINE_MODELS = [
  { value: 0, label: 'Mk I', en: 'Mk I' },
  { value: 1, label: 'Mk II', en: 'Mk II' },
  { value: 2, label: 'Mk III', en: 'Mk III' },
  { value: 3, label: 'Mk IV', en: 'Mk IV' },
];

export const SECTIONS = [
  {
    id: 'hull',
    title: 'Fő forma',
    en: 'Main shape',
    icon: '◇',
    desc: 'A hajótest hossza, arányai, orr- és farprofilja, valamint a kiegészítő testtérfogatok.',
    controls: [
      D('hullSeed', 'Forma seed', 'Seed', 4021, 'Új seed = teljesen más sziluett.'),
      R('bodyLength', 'Hossz', 'Length', 3, 18, 0.1, 11.5),
      R('bodyWidth', 'Szélesség', 'Width', 0.6, 8, 0.1, 1.9),
      R('bodyHeight', 'Magasság', 'Height', 0.4, 6, 0.1, 1.0),
      R('roundness', 'Kerekség', 'Roundness', 0, 1, 0.01, 0.85, '0 = lapos, 1 = hengeres törzs.'),
      R('noseSharpness', 'Orr hegyessége', 'Nose sharpness', 0, 1, 0.01, 0.9),
      R('tailTaper', 'Far kúposság', 'Tail taper', 0, 0.95, 0.01, 0.45),
      R('spineCurve', 'Gerinc ívelése', 'Spine curve', -1, 1, 0.01, 0.15),
      R('bellyFlat', 'Has lapítása', 'Belly flatness', 0, 1, 0.01, 0.7),
      I('shapeAmount', 'Formaelemek', 'Shape amount', 0, 10, 2, 'Kiegészítő testtérfogatok (podok) száma.'),
      R('shapeScale', 'Formaelem méret', 'Shape scale', 0.1, 1.2, 0.01, 0.32),
      R('randomScale', 'Véletlen méret', 'Random scale', 0, 1, 0.01, 0.35),
      R('shapeOffset', 'Eltolás', 'Offset', -1, 1, 0.01, 0.25, 'A podok eltávolítása a középtől.'),
    ],
  },
  {
    id: 'engine',
    title: 'Hajtóművek',
    en: 'Engines',
    icon: '⏻',
    desc: 'Elsődleges és másodlagos hajtóművek típusa, modellje, mérete és pozíciója.',
    controls: [
      S('engineType', 'Hajtómű típus', 'Engine type', ENGINE_TYPES, 0),
      S('engineModel', 'Hajtómű modell', 'Engine model', ENGINE_MODELS, 1),
      I('engineCount', 'Darabszám', 'Count', 1, 4, 2),
      R('engineScale', 'Méret', 'Scale', 0.3, 2.5, 0.01, 1.05),
      R('engineSpread', 'Szórás', 'Spread', 0, 1, 0.01, 0.45),
      R('engineOffsetY', 'Eltolás Y', 'Offset Y', -1, 1, 0.01, 0),
      R('engineOffsetZ', 'Eltolás Z', 'Offset Z', -1, 1, 0.01, 0),
      C('engineGlow', 'Hajtómű fény', 'Glow color', '#6fe3ff'),
      R('glowIntensity', 'Fényerő', 'Glow intensity', 0, 3, 0.01, 1.5),
      T('secondary', 'Másodlagos hajtóművek', 'Secondary engines', true),
      S('secType', 'Másodlagos típus', 'Secondary type', ENGINE_TYPES, 2),
      S('secModel', 'Másodlagos modell', 'Secondary model', ENGINE_MODELS, 0),
      I('secAmount', 'Másodlagos db', 'Secondary count', 0, 8, 2),
      R('secScale', 'Másodlagos méret', 'Secondary scale', 0.2, 1.5, 0.01, 0.55),
      R('secSpread', 'Másodlagos szórás', 'Secondary spread', 0, 1, 0.01, 0.6),
      R('secOffsetY', 'Másodlagos Y', 'Secondary offset Y', -1, 1, 0.01, 0.25),
    ],
  },
  {
    id: 'wings',
    title: 'Szárnyak',
    en: 'Wings',
    icon: '⋀',
    desc: 'Nagy és kis szárnyak, vezérsíkok: darabszám, nyilazás, V-szög, vastagság.',
    controls: [
      T('bigWings', 'Nagy szárnyak', 'Big wings', true),
      D('wingSeed', 'Szárny seed', 'Wing seed', 771),
      I('wingAmount', 'Szárnyszám', 'Amount', 1, 8, 2),
      R('wingScale', 'Méret', 'Scale', 0.3, 2, 0.01, 1.05),
      R('wingAngle', 'Beállási szög', 'Rest angle', -60, 60, 0.5, 0),
      T('wingXFormation', 'X-formáció', 'X shape', true, 'Kikapcsolva a szárnyak szöge egymáshoz igazodik.'),
      R('wingSweep', 'Nyilazás', 'Sweep', 0, 75, 0.5, 33),
      R('wingDihedral', 'V-szög', 'Dihedral', -20, 30, 0.5, 3),
      R('wingThickness', 'Vastagság', 'Thickness', 0.03, 0.25, 0.005, 0.14),
      R('wingChord', 'Húr', 'Chord', 0.15, 1.2, 0.01, 0.4),
      R('wingSpan', 'Fesztáv', 'Span', 0.4, 2.5, 0.01, 1.25),
      T('smallWings', 'Kis szárnyak', 'Small wings', true),
      D('swSeed', 'Kis szárny seed', 'Small wing seed', 213),
      I('swAmount', 'Kis szárny db', 'Amount', 2, 6, 2),
      R('swScale', 'Kis szárny méret', 'Scale', 0.2, 1.2, 0.01, 0.5),
      R('swAngle', 'Kis szárny szög', 'Angle', -40, 40, 0.5, -6),
      R('swPos', 'Kis szárny pozíció', 'Position', -1, 1, 0.01, 0.35),
      T('fins', 'Vezérsíkok', 'Fins', false),
      I('finCount', 'Vezérsík db', 'Count', 1, 4, 2),
      R('finScale', 'Vezérsík méret', 'Scale', 0.3, 1.5, 0.01, 0.8),
      R('finAngle', 'Vezérsík szög', 'Angle', -30, 30, 0.5, 0),
    ],
  },
  {
    id: 'details',
    title: 'Részletek',
    en: 'Details',
    icon: '⚙',
    desc: 'Panelek, süllyesztések, csövek, greeble-ök és antennák. A nagy kapcsolókkal gyorsítható a szerkesztés.',
    controls: [
      T('detailEnabled', 'Részletek be', 'All detail', true, 'Kikapcsolva azonnal, részletek nélkül épül újra a hajó.'),
      T('booleanEnabled', 'Süllyesztések be', 'All booleans', true),
      D('boolSeed', 'Süllyesztés seed', 'Seed', 9182),
      I('boolAmount', 'Süllyesztés db', 'Amount', 0, 40, 6),
      R('boolScale', 'Süllyesztés méret', 'Scale', 0.05, 1, 0.01, 0.3),
      R('boolRandom', 'Süllyesztés random', 'Randomness', 0, 1, 0.01, 0.5),
      D('panelSeed', 'Panel seed', 'Seed', 3311),
      R('panelAmount', 'Panel sűrűség', 'Panel amount', 0, 1, 0.01, 0.55),
      R('panelScale', 'Panel méret', 'Panel scale', 0.3, 3, 0.01, 1),
      R('panelRandom', 'Panel random', 'Panel randomness', 0, 1, 0.01, 0.5),
      D('pipeSeed', 'Cső seed', 'Seed', 505),
      I('pipeAmount', 'Csövek', 'Pipes', 0, 10, 4),
      R('pipeLength', 'Cső hossz', 'Pipe length', 0.1, 1, 0.01, 0.45),
      R('pipeRadius', 'Cső vastagság', 'Pipe radius', 0.05, 1, 0.01, 0.35),
      D('greebleSeed', 'Greeble seed', 'Seed', 6604),
      I('greebleAmount', 'Greeble db', 'Greebles', 0, 40, 10),
      R('greebleScale', 'Greeble méret', 'Greeble scale', 0.02, 0.6, 0.005, 0.14),
      I('antennaCount', 'Antennák', 'Antennas', 0, 3, 1),
    ],
  },
  {
    id: 'cockpit',
    title: 'Pilótafülke',
    en: 'Cockpit',
    icon: '◉',
    desc: 'Buborék pilótafülke mérete, pozíciója és üveg színe.',
    controls: [
      T('canopy', 'Pilótafülke', 'Canopy', true),
      R('canopyScale', 'Méret', 'Scale', 0.3, 2, 0.01, 0.85),
      R('canopyPos', 'Pozíció', 'Position', 0, 1, 0.01, 0.4),
      C('canopyTint', 'Üveg szín', 'Glass tint', '#6ec8ff'),
    ],
  },
  {
    id: 'paint',
    title: 'Festés és anyag',
    en: 'Paint & material',
    icon: '◐',
    desc: 'Fő szín, festés, kiegészítő szín, fémesség, érdesség, gradiens és bump.',
    controls: [
      C('mainColor', 'Fő szín', 'Main color', '#ccd6e0'),
      C('paintColor', 'Festés', 'Paint color', '#22303d'),
      C('accentColor', 'Kiegészítő szín', 'Accent', '#ff7a2e'),
      R('metalness', 'Fémesség', 'Metalness', 0, 1, 0.01, 0.72),
      R('roughness', 'Érdesség', 'Roughness', 0, 1, 0.01, 0.3),
      R('gradient', 'Gradiens', 'Gradient', 0, 1, 0.01, 0.35),
      C('gradientColor', 'Gradiens szín', 'Gradient color', '#1b2536'),
      R('bump', 'Bump erő', 'Bump', 0, 1, 0.01, 0.45),
    ],
  },
  {
    id: 'name',
    title: 'Hajónév',
    en: 'Ship name',
    icon: '✒',
    desc: 'A hajó neve, ami a törzsre is felkerül.',
    controls: [
      X('shipName', 'Név', 'Name', ''),
      T('showName', 'Név a törzsön', 'Name decal', true),
      C('nameColor', 'Név szín', 'Name color', '#f2f6fb'),
      R('nameScale', 'Név méret', 'Name size', 0.4, 2, 0.01, 1),
    ],
  },
];

export const ALL_CONTROLS = SECTIONS.flatMap((s) => s.controls.map((c) => ({ ...c, section: s.id })));
export const CONTROL_MAP = Object.fromEntries(ALL_CONTROLS.map((c) => [c.id, c]));

export function defaultParams() {
  const p = {};
  for (const c of ALL_CONTROLS) p[c.id] = c.def;
  return p;
}

export const PRESETS = [
  {
    id: 'aero',
    name: 'Aero Interceptor',
    desc: 'Letisztult, nyilazott elfogó – a kiindulópont.',
    params: {},
  },
  {
    id: 'dart',
    name: 'Delta Dart',
    desc: 'Háromszög-szárnyú, rövid, agresszív sziluett.',
    params: {
      hullSeed: 2211, bodyLength: 9.2, bodyWidth: 2.2, bodyHeight: 1.1, roundness: 0.45,
      noseSharpness: 0.95, tailTaper: 0.2, spineCurve: 0.05, bellyFlat: 0.7,
      shapeAmount: 0, bigWings: true, wingAmount: 2, wingScale: 1.15, wingSweep: 58,
      wingDihedral: -2, wingChord: 0.85, wingSpan: 1.6, wingThickness: 0.13,
      smallWings: false, fins: true, finCount: 2, finScale: 1.1, finAngle: 12,
      engineCount: 1, engineScale: 1.15, engineType: 0, engineModel: 2,
      secondary: false, canopyPos: 0.3, canopyScale: 1.05, mainColor: '#dfe6ee',
      paintColor: '#2b3a4a', accentColor: '#ff7a2e', roughness: 0.28,
    },
  },
  {
    id: 'hauler',
    name: 'Heavy Hauler',
    desc: 'Széles, lapos teherhajó négy hajtóművel.',
    params: {
      hullSeed: 7712, bodyLength: 13, bodyWidth: 4.2, bodyHeight: 1.6, roundness: 0.3,
      noseSharpness: 0.4, tailTaper: 0.4, spineCurve: 0.3, bellyFlat: 0.8,
      shapeAmount: 5, shapeScale: 0.5, randomScale: 0.5, shapeOffset: 0.55,
      engineCount: 4, engineScale: 1.3, engineSpread: 0.75, engineType: 0,
      engineModel: 3, secondary: true, secAmount: 4, secScale: 0.4, secSpread: 0.85,
      bigWings: true, wingAmount: 2, wingScale: 0.7, wingSweep: 16, wingChord: 0.35,
      wingSpan: 0.9, wingDihedral: 2, smallWings: false, canopyPos: 0.12,
      canopyScale: 0.75, mainColor: '#b9c1c8', paintColor: '#3c4652', accentColor: '#e5c04b',
      roughness: 0.42, metalness: 0.6, greebleAmount: 16, pipeAmount: 5,
    },
  },
  {
    id: 'scout',
    name: 'Deep Space Scout',
    desc: 'Karcsú, hosszú orrú felderítő ion-gyűrűkkel.',
    params: {
      hullSeed: 5120, bodyLength: 14, bodyWidth: 1.7, bodyHeight: 1.5, roundness: 0.85,
      noseSharpness: 0.8, tailTaper: 0.55, spineCurve: 0.1, bellyFlat: 0.2,
      shapeAmount: 3, shapeScale: 0.3, randomScale: 0.25, shapeOffset: 0.4,
      engineType: 1, engineModel: 1, engineCount: 2, engineScale: 0.85, engineSpread: 0.35,
      secondary: true, secType: 2, secAmount: 2, secScale: 0.4, secSpread: 0.45,
      bigWings: true, wingAmount: 2, wingScale: 0.85, wingSweep: 42, wingChord: 0.42,
      wingSpan: 1.35, wingDihedral: 8, wingThickness: 0.12, smallWings: true,
      swAmount: 2, swScale: 0.35, swPos: 0.55, fins: true, finCount: 1, finScale: 0.9,
      canopyPos: 0.22, mainColor: '#e8eef3', paintColor: '#1d2a35', accentColor: '#53d1c8',
      roughness: 0.22, metalness: 0.8, pipeAmount: 4, greebleAmount: 6,
    },
  },
  {
    id: 'ring',
    name: 'Ring Runner',
    desc: 'Négy ion-gyűrűs hajtómű, széles X-szárnyakkal.',
    params: {
      hullSeed: 8801, bodyLength: 8.4, bodyWidth: 2.6, bodyHeight: 1.8, roundness: 0.55,
      noseSharpness: 0.65, tailTaper: 0.3, shapeAmount: 4, shapeScale: 0.35,
      engineType: 1, engineModel: 3, engineCount: 4, engineScale: 0.75, engineSpread: 0.85,
      bigWings: true, wingAmount: 4, wingScale: 0.9, wingSweep: 40, wingDihedral: 12,
      wingAngle: 15, wingXFormation: true, wingChord: 0.4, wingSpan: 1.2,
      smallWings: true, swAmount: 2, swScale: 0.4, swPos: 0.1, fins: false,
      canopyPos: 0.32, mainColor: '#cfd6de', paintColor: '#20262e', accentColor: '#8b5cf6',
      metalness: 0.85, roughness: 0.24, glowIntensity: 1.8,
    },
  },
  {
    id: 'lancer',
    name: 'Long Range Lancer',
    desc: 'Hosszú, lándzsaszerű törzs, rövid szárnyakkal.',
    params: {
      hullSeed: 1094, bodyLength: 16, bodyWidth: 2, bodyHeight: 1.2, roundness: 0.7,
      noseSharpness: 0.9, tailTaper: 0.6, spineCurve: 0.25,
      shapeAmount: 6, shapeScale: 0.28, shapeOffset: 0.6, randomScale: 0.4,
      engineType: 2, engineModel: 0, engineCount: 3, engineSpread: 0.5, engineScale: 0.8,
      secondary: true, secType: 0, secAmount: 4, secScale: 0.3, secSpread: 0.7,
      bigWings: true, wingAmount: 2, wingScale: 0.6, wingSweep: 48, wingChord: 0.3,
      wingSpan: 0.8, wingDihedral: -4, smallWings: true, swAmount: 4, swScale: 0.3,
      swPos: 0.3, fins: true, finCount: 2, finScale: 0.7, finAngle: -10,
      canopyPos: 0.18, mainColor: '#d8dde2', paintColor: '#31363c', accentColor: '#ff4d4d',
      roughness: 0.35, metalness: 0.65, greebleAmount: 14, pipeAmount: 6,
    },
  },
];

/* ---------------------------------------------------------------------------
 * Randomisation helpers
 * ------------------------------------------------------------------------- */
import { Rng } from './core/rng.js';

const TOGGLE_CHANCE = {
  bigWings: 0.6,
  smallWings: 0.55,
  fins: 0.35,
  secondary: 0.75,
  canopy: 0.85,
  wingXFormation: 0.7,
};

/** Randomise values of one section (or everything) from a single seed. */
export function randomizeParams(p, opts = {}) {
  const seed = opts.seed ?? Math.floor(Math.random() * 99999);
  const rng = new Rng(seed * 9187 + 31);
  const sections = opts.section ? SECTIONS.filter((s) => s.id === opts.section) : SECTIONS;
  if (!opts.section) p.hullSeed = seed;

  for (const section of sections) {
    for (const c of section.controls) {
      if (c.type === 'range') {
        const span = c.max - c.min;
        // keep away from the extremes so results stay readable
        let v = c.min + span * (0.14 + rng.float(0, 0.72));
        if (c.integer) v = Math.round(v);
        else v = Math.round(v / c.step) * c.step;
        p[c.id] = Number(v.toFixed(4));
      } else if (c.type === 'seed') {
        p[c.id] = rng.int(0, 9999);
      } else if (c.type === 'select') {
        p[c.id] = rng.pick(c.options).value;
      } else if (c.type === 'toggle') {
        const chance = TOGGLE_CHANCE[c.id] ?? 0.5;
        p[c.id] = rng.bool(chance);
      }
    }
  }
  // always keep the main toggles sane after a random roll
  p.detailEnabled = true;
  p.booleanEnabled = true;
  return p;
}

export function resetSection(p, sectionId) {
  const section = SECTIONS.find((s) => s.id === sectionId);
  if (!section) return p;
  for (const c of section.controls) p[c.id] = c.def;
  return p;
}

export function applyPreset(p, presetId) {
  const preset = PRESETS.find((x) => x.id === presetId);
  if (!preset) return p;
  Object.assign(p, defaultParams(), preset.params);
  p.shipName = preset.name;
  return p;
}
