import * as THREE from 'three';
import { Rng, clamp } from '../core/rng.js';
import { setColor, tubeAlong } from '../core/geo.js';

const UP = new THREE.Vector3(0, 1, 0);

function orientation(normal) {
  const q = new THREE.Quaternion();
  q.setFromUnitVectors(UP, normal.clone().normalize());
  return q;
}

/**
 * Surface detail pass: insets ("boolean" divots), pipes, greebles, antennae
 * and the cockpit canopy. All placement samples the hull skin so nothing
 * floats away from the body.
 */
export function buildDetails(hull, P, q = {}) {
  const parts = [];
  const prng = new Rng((P.greebleSeed | 0) * 92821 + 7);
  const main = new THREE.Color(P.mainColor);
  const paint = new THREE.Color(P.paintColor);
  const accent = new THREE.Color(P.accentColor);
  const dark = new THREE.Color('#59636f');
  const HW = hull.HW;

  const samplePoint = (t, theta, offset) => hull.pointAt(clamp(t, 0.02, 0.98), theta, new THREE.Vector3(), offset);
  const sampleNormal = (t, theta) => hull.normalAt(clamp(t, 0.02, 0.98), theta, new THREE.Vector3());

  if (P.detailEnabled && P.booleanEnabled && P.boolAmount > 0) {
    const rng = new Rng((P.boolSeed | 0) * 3571 + 3);
    for (let i = 0; i < P.boolAmount; i++) {
      const t = rng.float(0.12, 0.94);
      const theta = rng.pick([0.15, -0.15, Math.PI - 0.15, Math.PI + 0.15, Math.PI / 2, -Math.PI / 2]) + rng.spread(0.5);
      const p = samplePoint(t, theta, 0.004);
      const n = sampleNormal(t, theta);
      const size = (0.06 + P.boolScale * 0.55) * HW * (0.4 + rng.magnitude() * 0.7) * (1 + rng.spread(P.boolRandom) * 0.5);
      const depth = 0.008 + P.boolScale * 0.018 * HW;
      const plate = new THREE.BoxGeometry(size, depth, size * rng.float(0.5, 1.8));
      plate.applyQuaternion(orientation(n));
      plate.translate(p.x, p.y, p.z);
      // recessed look: dark inset, sometimes ringed with a lighter frame
      parts.push({ geo: setColor(plate, rng.bool(0.65) ? new THREE.Color('#8c98a6') : new THREE.Color('#5d6875')), color: null });

      if (rng.bool(0.45)) {
        const slats = rng.int(2, 3);
        for (let k = 0; k < slats; k++) {
          const slat = new THREE.BoxGeometry(size * 0.86, depth * 0.5, size * 0.07);
          slat.applyQuaternion(orientation(n));
          slat.translate(p.x, p.y, p.z);
          const off = new THREE.Vector3(0, 0, (k - (slats - 1) / 2) * size * 0.16);
          off.applyQuaternion(orientation(n));
          slat.translate(off.x, off.y, off.z);
          parts.push({ geo: setColor(slat, new THREE.Color('#3b444f')), color: null });
        }
      }
    }
  }

  if (P.detailEnabled && P.pipeAmount > 0) {
    const rng = new Rng((P.pipeSeed | 0) * 104729 + 11);
    for (let i = 0; i < P.pipeAmount; i++) {
      const theta = rng.pick([0.5, -0.5, Math.PI - 0.5, Math.PI + 0.5, 1.0, Math.PI - 1.0]) + rng.spread(0.12);
      const t0 = rng.float(0.14, 0.62);
      const t1 = clamp(t0 + P.pipeLength * 0.45 * rng.float(0.6, 1.2), t0 + 0.03, 0.9);
      const radius = (0.004 + P.pipeRadius * 0.012) * Math.max(0.6, HW) * rng.float(0.7, 1.3);
      const pts = [];
      const steps = 6;
      for (let s = 0; s <= steps; s++) {
        const t = t0 + ((t1 - t0) * s) / steps;
        const th = theta + Math.sin((s / steps) * Math.PI * 0.8) * rng.spread(0.02);
        pts.push(samplePoint(t, th, radius + (i % 2 === 0 ? 0.008 : 0.012)));
      }
      const tube = tubeAlong(pts, radius, 5, Math.max(8, Math.round((t1 - t0) * 40)));
      parts.push({ geo: setColor(tube, rng.bool(0.5) ? dark : paint.clone().lerp(dark, 0.4)), color: null });
    }
  }

  if (P.detailEnabled && P.greebleAmount > 0) {
    const rng = new Rng((P.greebleSeed | 0) * 7919 + 41);
    for (let i = 0; i < P.greebleAmount; i++) {
      const t = rng.float(0.1, 0.95);
      const theta = rng.float(0.2, Math.PI - 0.2) + (rng.bool(0.25) ? Math.PI : 0);
      const p = samplePoint(t, theta, 0.003);
      const n = sampleNormal(t, theta);
      const s = P.greebleScale * HW * rng.float(0.25, 0.8);
      const geo = rng.bool(0.6)
        ? new THREE.BoxGeometry(s * rng.float(0.6, 1.6), s * rng.float(0.4, 1.2), s * rng.float(0.6, 2))
        : new THREE.CylinderGeometry(s * 0.35, s * 0.35, s * rng.float(0.8, 2), 7);
      geo.applyQuaternion(orientation(n));
      geo.translate(p.x, p.y, p.z);
      const c = rng.bool(0.5) ? new THREE.Color('#94a0ae') : rng.bool(0.5) ? paint : main;
      parts.push({ geo: setColor(geo, c), color: null });
    }
  }

  if (P.detailEnabled && P.antennaCount > 0) {
    const rng = new Rng(7771);
    for (let i = 0; i < P.antennaCount; i++) {
      const t = rng.float(0.1, 0.24);
      const theta = Math.PI / 2 + rng.spread(0.5);
      const p = samplePoint(t, theta, 0.01);
      const len = P.bodyLength * rng.float(0.045, 0.085);
      const rad = Math.max(0.01, HW * 0.022);
      const rod = new THREE.CylinderGeometry(rad * 0.5, rad, len, 6);
      rod.translate(0, len / 2, 0);
      rod.rotateX(-rng.float(0.15, 0.35)); // lean forward
      rod.rotateZ(rng.spread(0.12));
      rod.translate(p.x, p.y, p.z);
      parts.push({ geo: setColor(rod, new THREE.Color('#8d97a3')), color: null });
      const ball = new THREE.SphereGeometry(rad * 1.8, 8, 6);
      const tipY = Math.cos(rng.float(0.15, 0.35)) * len;
      ball.translate(p.x, p.y + tipY * 0.96, p.z + tipY * 0.3);
      parts.push({ geo: setColor(ball, accent), color: null });
    }
  }

  // ---- cockpit canopy -------------------------------------------------------
  let canopy = null;
  if (P.canopy) {
    const t = clamp(0.12 + P.canopyPos * 0.45, 0.08, 0.72);
    const base = samplePoint(t, Math.PI / 2, 0);
    const wAt = hull.HW * hull.widthAt(t) * 0.46 * P.canopyScale;
    const lAt = hull.L * 0.052 * (0.7 + P.canopyScale * 0.4);
    const hAt = hull.HH * hull.heightAt(t) * (0.5 + P.canopyScale * 0.42);

    const dome = new THREE.SphereGeometry(1, 22, 14, 0, Math.PI * 2, 0, Math.PI * 0.52);
    dome.scale(wAt, hAt, lAt);
    dome.translate(base.x, base.y - hAt * 0.42, base.z + lAt * 0.15);
    canopy = dome;

    const frame = new THREE.TorusGeometry(1, 0.05, 6, 30);
    frame.rotateX(Math.PI / 2);
    frame.scale(wAt * 1.04, 1, lAt * 1.04);
    frame.translate(base.x, base.y - hAt * 0.42, base.z + lAt * 0.15);
    parts.push({ geo: setColor(frame, paint), color: null });

    // canopy spine / centre bar
    const bar = new THREE.BoxGeometry(wAt * 0.07, hAt * 0.45, lAt * 1.05);
    bar.translate(base.x, base.y - hAt * 0.1, base.z + lAt * 0.15);
    parts.push({ geo: setColor(bar, paint), color: null });
  }

  return { parts, canopy, paint, main };
}
