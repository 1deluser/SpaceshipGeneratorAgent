import * as THREE from 'three';
import { Rng } from '../core/rng.js';
import { setColor, orientOutward } from '../core/geo.js';

/** Lathe a profile around Z (profile entries are [radius, y] with y in 0..1). */
function latheZ(profile, len, segments = 20, rScale = 1) {
  const pts = profile.map(([r, y]) => new THREE.Vector2(Math.max(0.0006, r * rScale), y * len));
  const g = new THREE.LatheGeometry(pts, segments);
  g.rotateX(Math.PI / 2);
  g.translate(0, 0, -len / 2);
  return g;
}

function darken(hex, k = 0.55) {
  const c = new THREE.Color(hex);
  c.multiplyScalar(k);
  return c;
}

/**
 * Engine nacelle. Returns separate part lists so the caller can merge
 * everything into two draw calls (metal body + emissive glow).
 */
export function buildEngine({ type = 0, model = 1, scale = 1, P, seed = 1 }) {
  const rng = new Rng((seed | 0) * 6151 + 29);
  const parts = [];
  const glowParts = [];
  const flames = [];
  const mainColor = new THREE.Color(P.mainColor);
  const bodyColor = mainColor.clone().lerp(new THREE.Color(P.paintColor), 0.55);
  const trimColor = new THREE.Color(P.paintColor);
  const accent = new THREE.Color(P.accentColor);

  const R = 0.4 * scale;
  const LEN = 2.2 * scale;
  const modelLen = [0.85, 1, 1.18, 1.05][model % 4];
  const modelRad = [0.95, 1, 0.9, 1.12][model % 4];
  const len = LEN * modelLen;
  const rad = R * modelRad;

  const add = (geo, color = null) => parts.push({ geo, color });
  const addGlow = (geo) => glowParts.push({ geo, color: new THREE.Color(P.engineGlow) });

  if (type === 0) {
    // ---- linear thruster -------------------------------------------------
    const bodyProfile = [
      [0.08, 0.0], [0.42, 0.01], [0.78, 0.05], [0.95, 0.13],
      [1.0, 0.26], [1.0, 0.68], [0.94, 0.8], [0.82, 0.92], [0.76, 1.0],
    ];
    const body = latheZ(bodyProfile, len, 22, rad);
    add(body, bodyColor);

    // intake ring at the front
    const intake = new THREE.TorusGeometry(rad * 0.62, rad * 0.13, 6, 22);
    intake.translate(0, 0, len * 0.5 - len * 0.02);
    add(intake, trimColor);
    const intakeCore = new THREE.CircleGeometry(rad * 0.55, 20);
    intakeCore.translate(0, 0, len * 0.5 - len * 0.03);
    add(intakeCore, darken(P.paintColor, 0.4));

    // nozzle bell
    const nozzle = latheZ([[0.7, 0], [0.95, 0.25], [1.02, 0.6], [0.92, 1.0]], len * 0.22, 22, rad);
    nozzle.translate(0, 0, -len * 0.5 - len * 0.06);
    add(nozzle, darken(P.paintColor, 0.75));

    const disc = new THREE.CircleGeometry(rad * 0.86, 22);
    disc.rotateY(Math.PI);
    disc.translate(0, 0, -len * 0.5 - len * 0.12);
    addGlow(disc);
    flames.push({ z: -len * 0.5 - len * 0.12, radius: rad * 0.8 });

    // body strakes / fins
    const finCount = model === 0 ? 0 : model === 1 ? 2 : model === 2 ? 4 : 3;
    for (let i = 0; i < finCount; i++) {
      const a = (i / finCount) * Math.PI * 2 + (rng.bool() ? 0.2 : 0);
      const fin = new THREE.BoxGeometry(rad * 0.1, rad * 0.46, len * 0.5);
      fin.translate(rad * 1.02, 0, 0);
      fin.rotateZ(a);
      fin.translate(0, 0, len * 0.06);
      add(fin, i % 2 === 0 ? bodyColor : trimColor);
    }
    if (model === 3) {
      const band = new THREE.CylinderGeometry(rad * 1.01, rad * 1.01, len * 0.045, 22, 1, true);
      band.rotateX(Math.PI / 2);
      band.translate(0, 0, len * 0.18);
      add(band, accent);
    }
  } else if (type === 1) {
    // ---- ion ring --------------------------------------------------------
    const core = latheZ([
      [0.1, 0], [0.55, 0.02], [0.72, 0.1], [0.78, 0.35],
      [0.78, 0.68], [0.66, 0.88], [0.5, 1.0],
    ], len * 0.9, 20, rad);
    add(core, bodyColor);

    const ringCount = model === 2 ? 2 : 1;
    for (let i = 0; i < ringCount; i++) {
      const ringR = rad * (1.25 - i * 0.18);
      const tube = rad * (0.17 - i * 0.03);
      const ring = new THREE.TorusGeometry(ringR, tube, 7, 26);
      add(ring, trimColor);
      const inner = new THREE.TorusGeometry(ringR - tube * 0.9, tube * 0.42, 5, 26);
      addGlow(inner);
      const z = len * (0.12 - i * 0.34);
      for (const g of [ring, inner]) g.translate(0, 0, z);
    }
    // rear spike + glow
    const spike = new THREE.ConeGeometry(rad * 0.3, len * 0.4, 14);
    spike.rotateX(-Math.PI / 2);
    spike.translate(0, 0, -len * 0.5 - len * 0.1);
    add(spike, trimColor);
    const disc = new THREE.CircleGeometry(rad * 0.5, 20);
    disc.rotateY(Math.PI);
    disc.translate(0, 0, -len * 0.5 - len * 0.28);
    addGlow(disc);
    flames.push({ z: -len * 0.5 - len * 0.28, radius: rad * 0.45 });

    const band = new THREE.TorusGeometry(rad * 0.8, rad * 0.05, 5, 22);
    band.translate(0, 0, len * 0.32);
    add(band, accent);
  } else {
    // ---- vector cluster --------------------------------------------------
    const body = latheZ([
      [0.1, 0], [0.5, 0.015], [0.85, 0.06], [1.0, 0.18],
      [1.0, 0.55], [0.92, 0.72], [0.86, 0.78],
    ], len * 0.78, 20, rad);
    body.translate(0, 0, len * 0.11);
    add(body, bodyColor);

    const nozzleCount = 3 + (model === 3 ? 1 : 0);
    const nozzleR = rad * (model === 0 ? 0.36 : 0.3);
    for (let i = 0; i < nozzleCount; i++) {
      const a = (i / nozzleCount) * Math.PI * 2 + 0.3;
      const dist = rad * 0.52;
      const bell = latheZ([[0.55, 0], [0.9, 0.3], [1.0, 0.75], [0.92, 1.0]], len * 0.3, 16, nozzleR);
      bell.translate(Math.cos(a) * dist, Math.sin(a) * dist, -len * 0.24);
      add(bell, darken(P.paintColor, 0.8));
      const disc = new THREE.CircleGeometry(nozzleR * 0.82, 14);
      disc.rotateY(Math.PI);
      disc.translate(Math.cos(a) * dist, Math.sin(a) * dist, -len * 0.24 - len * 0.15);
      addGlow(disc);
      flames.push({ x: Math.cos(a) * dist, y: Math.sin(a) * dist, z: -len * 0.24 - len * 0.15, radius: nozzleR * 0.75 });
    }
    if (model >= 1) {
      const collar = new THREE.TorusGeometry(rad * 0.9, rad * 0.08, 6, 22);
      collar.translate(0, 0, len * 0.22);
      add(collar, trimColor);
    }
    const spine = new THREE.BoxGeometry(rad * 0.16, rad * 0.5, len * 0.5);
    spine.translate(0, rad * 0.95, len * 0.02);
    add(spine, trimColor);
  }

  // merge per colour role later in the ship builder; here return raw geos
  return { parts, glowParts, flames, length: len, radius: rad };
}

export function tintGlow(geo, color, intensity = 1) {
  const c = new THREE.Color(color).multiplyScalar(intensity);
  return setColor(orientOutward(geo), c);
}
