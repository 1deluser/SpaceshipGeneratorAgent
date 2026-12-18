import * as THREE from 'three';
import { Rng, clamp, lerp } from '../core/rng.js';
import { loft, orientOutward } from '../core/geo.js';

/**
 * Aerodynamic wing: a NACA-ish section lofted outboard, with sweep,
 * dihedral, thickness taper, washout twist and a rounded tip.
 * Local space: span along +X, chord along Z (leading edge towards +Z).
 */
export function buildWing(opts) {
  const {
    span = 3,
    chord = 2,
    sweep = 30, // degrees
    dihedral = 4, // degrees
    thickness = 0.12,
    chordRatio = 0.35,
    seed = 1,
    sections = 7,
    profileN = 7,
    winglet = 0,
    camber = 0.02,
  } = opts;

  const rng = new Rng((seed | 0) * 104729 + 17);
  const sweepJ = sweep + rng.spread(6);
  const dihJ = dihedral + rng.spread(3);
  const crJ = chordRatio * (1 + rng.spread(0.18));
  const tipRake = rng.spread(0.12);

  const xs = [];
  for (let i = 0; i <= profileN; i++) xs.push(Math.pow(i / profileN, 0.86));

  const rings = [];
  const dihRad = (dihJ * Math.PI) / 180;
  const cosD = Math.cos(dihRad);
  const sinD = Math.sin(dihRad);
  for (let s = 0; s <= sections; s++) {
    const u = s / sections;
    // chord / thickness distribution along the span
    const chordAt = chord * lerp(1, crJ, Math.pow(u, 0.85));
    const thickAt = thickness * 1.55 * lerp(1, 0.42, Math.pow(u, 1.4)) * chordAt;
    const leZ = -Math.tan((sweepJ * Math.PI) / 180) * span * u + tipRake * span * u * u;
    const spanPos = span * u;
    const ax = cosD * spanPos;
    const ay = sinD * spanPos + winglet * span * Math.pow(u, 3.4);
    const twist = (rng.spread(0.5) * u + 0.01) * 0.35;
    const tipShrink = u > 0.955 ? 0.62 : 1;
    const chordU = chordAt * tipShrink;

    const ring = [];
    const camberAt = camber * chordU;
    const zLE = leZ + chordU * 0.5;
    const push = (x, yLocal, z) => {
      // local thickness direction is perpendicular to the span in the vertical plane
      ring.push(new THREE.Vector3(ax - sinD * yLocal, ay + cosD * yLocal, z));
      void x;
    };
    // upper surface LE -> TE
    for (let i = 0; i <= profileN; i++) {
      const x = xs[i];
      const t = 5 * thickAt * (0.2969 * Math.sqrt(x) - 0.126 * x - 0.3516 * x * x + 0.2843 * x ** 3 - 0.1015 * x ** 4);
      const cam = camberAt * Math.sin(Math.PI * Math.pow(x, 0.9));
      push(0, cam + t + Math.sin(twist) * (-x * chordU), zLE - x * chordU);
    }
    // lower surface TE -> LE
    for (let i = profileN - 1; i >= 1; i--) {
      const x = xs[i];
      const t = 5 * thickAt * (0.2969 * Math.sqrt(x) - 0.126 * x - 0.3516 * x * x + 0.2843 * x ** 3 - 0.1015 * x ** 4);
      const cam = camberAt * Math.sin(Math.PI * Math.pow(x, 0.9));
      push(0, cam - t * 0.86 + Math.sin(twist) * (-x * chordU), zLE - x * chordU);
    }
    rings.push(ring);
  }

  const geo = loft(rings, { closed: true, capStart: true, capEnd: true, uRepeat: 1, vRepeat: 1 });
  orientOutward(geo);
  geo.computeBoundingSphere();
  return geo;
}

/** Small pylon/mount that blends a wing or nacelle into the hull. */
export function buildPylon(r, len, seed = 1) {
  const rng = new Rng(seed * 31 + 7);
  const rings = 6;
  const rad = 10;
  const list = [];
  for (let i = 0; i < rings; i++) {
    const s = i / (rings - 1);
    const f = Math.sin(Math.PI * (0.12 + s * 0.86));
    const ring = [];
    for (let j = 0; j < rad; j++) {
      const a = (j / rad) * Math.PI * 2;
      ring.push(new THREE.Vector3(
        Math.cos(a) * r * (0.6 + f * 0.6) * (1 + rng.spread(0.02)),
        Math.sin(a) * r * (0.7 + f * 0.4),
        (s - 0.5) * len,
      ));
    }
    list.push(ring);
  }
  return orientOutward(loft(list, { closed: true, capStart: true, capEnd: true }));
}

/** Vertical stabiliser / fin, rooted at origin, pointing +Y, swept back. */
export function buildFin(opts) {
  const geo = buildWing({ ...opts, dihedral: 90, camber: 0 });
  // rotate so the span axis (+X) becomes +Y
  geo.rotateZ(Math.PI / 2);
  return geo;
}

export const wingAnglesFor = (count, baseAngle, xFormation) => {
  const angles = [];
  const base = (baseAngle * Math.PI) / 180;
  if (xFormation) {
    for (let i = 0; i < count; i++) angles.push(base + (i * Math.PI * 2) / count);
  } else {
    const step = (count > 1 ? 16 : 0) * (Math.PI / 180);
    for (let i = 0; i < count; i++) angles.push(base + (i - (count - 1) / 2) * step);
  }
  return angles;
};

export { clamp };
