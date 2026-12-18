import * as THREE from 'three';
import { Rng, clamp, smoothstep, lerp } from '../core/rng.js';
import { loft, setColor, mergeParts } from '../core/geo.js';

/**
 * The hull is a lofted "super-ellipse" body. Sections change width/height
 * along the length; the cross-section exponent switches between a round
 * tube and a chamfered, flat-sided slab (the "round vs flat" seed slider).
 *
 * Everything is exposed through `sampler` so details (greebles, plates,
 * pipes, engine mounts) can be placed exactly on the skin.
 */
export function buildHull(P, q = {}) {
  const rng = new Rng((P.hullSeed | 0) * 7919 + 13);
  const L = P.bodyLength;
  const HW = P.bodyWidth / 2;
  const HH = P.bodyHeight / 2;

  const rings = q.hullRings ?? 30;
  const rad = q.hullRad ?? 24;

  // --- seed driven silhouette -------------------------------------------------
  const noseT = 0.2 + rng.float(0, 0.22);
  const tailT = 0.66 + rng.float(0, 0.2);
  const nosePow = 0.65 + P.noseSharpness * 1.7 + rng.spread(0.12);
  const tailPow = 0.8 + rng.float(0, 0.7);
  const wBulge = rng.spread(0.12);
  const hBulge = rng.spread(0.14);
  const topBias = 1 + rng.spread(0.12);
  const bottomBias = 1 + rng.spread(0.1);
  const shoulder = 0.04 + rng.float(0, 0.08);

  const widthAt = (t) => {
    if (t <= 0) return 0.012;
    let f = 1;
    if (t < noseT) f = Math.pow(smoothstep(t / noseT), nosePow);
    const mid = smoothstep((t - noseT) / Math.max(0.001, tailT - noseT));
    f *= 1 + wBulge * Math.sin(Math.PI * mid) * 0.5;
    // gentle continuous taper before the tail cone starts
    f *= 1 - 0.14 * smoothstep((t - noseT) / Math.max(0.001, 1 - noseT)) ** 1.6;
    // area-rule waist behind the cockpit
    f *= 1 - 0.055 * Math.exp(-Math.pow((t - 0.62) / 0.13, 2));
    if (t > tailT) {
      const u = smoothstep((t - tailT) / Math.max(0.001, 1 - tailT));
      f *= 1 - P.tailTaper * Math.pow(u, tailPow);
    }
    return Math.max(0.008, f);
  };
  const heightAt = (t) => {
    if (t <= 0) return 0.014;
    let f = 1;
    if (t < noseT * 1.1) f = Math.pow(smoothstep(t / (noseT * 1.1)), nosePow * 0.72 + 0.25);
    const mid = smoothstep((t - noseT) / Math.max(0.001, tailT - noseT));
    f *= 1 + hBulge * Math.sin(Math.PI * mid) * 0.5;
    f *= 1 - 0.12 * smoothstep((t - noseT) / Math.max(0.001, 1 - noseT)) ** 1.5;
    if (t > tailT) {
      const u = smoothstep((t - tailT) / Math.max(0.001, 1 - tailT));
      f *= 1 - P.tailTaper * 0.9 * Math.pow(u, tailPow);
    }
    return Math.max(0.01, f);
  };

  const exp = () => 2 + P.roundness * 6; // 2 = ellipse, 8 = boxy / flat sides
  const centerY = (t) =>
    P.spineCurve * HH * (0.85 * t * t - 0.12) + Math.sin(t * Math.PI) * HH * shoulder;

  const TAU = Math.PI * 2;
  function pointAt(t, theta, out = new THREE.Vector3(), offset = 0) {
    const w = HW * widthAt(t);
    const h = HH * heightAt(t);
    const ct = Math.cos(theta);
    const st = Math.sin(theta);
    // super-ellipse with a flatter belly
    const e = 2 / exp();
    const eBottom = 2 / (exp() + P.bellyFlat * 5.5);
    const ax = Math.pow(Math.abs(ct), e) * Math.sign(ct);
    const ay = Math.pow(Math.abs(st), st < 0 ? eBottom : e) * Math.sign(st);
    let x = w * ax;
    let y = h * ay * (st < 0 ? bottomBias : topBias);
    y += centerY(t);
    const z = L / 2 - t * L;
    if (offset !== 0) {
      // approximate outward normal in the section plane
      const nl = Math.hypot(x, y - centerY(t)) || 1;
      const nx = x / nl;
      const ny = (y - centerY(t)) / nl;
      x += nx * offset;
      y += ny * offset;
    }
    return out.set(x, y, z);
  }

  function normalAt(t, theta, out = new THREE.Vector3()) {
    const eps = 0.004;
    const p0 = pointAt(clamp(t - eps, 0, 1), theta, new THREE.Vector3());
    const p1 = pointAt(clamp(t + eps, 0, 1), theta, new THREE.Vector3());
    const q0 = pointAt(t, theta - 0.02, new THREE.Vector3());
    const q1 = pointAt(t, theta + 0.02, new THREE.Vector3());
    const dt = p1.sub(p0);
    const dq = q1.sub(q0);
    out.crossVectors(dq, dt).normalize();
    return out;
  }

  // --- loft ------------------------------------------------------------------
  const ringList = [];
  const ringT = [];
  for (let i = 0; i < rings; i++) {
    const t = 0.002 + (i / (rings - 1)) * 0.996;
    ringT.push(t);
    const ring = [];
    for (let j = 0; j < rad; j++) {
      const theta = (j / rad) * TAU;
      ring.push(pointAt(t, theta));
    }
    ringList.push(ring);
  }

  const geo = loft(ringList, { closed: true, capStart: true, capEnd: true, uRepeat: 2, vRepeat: 4 });
  geo.computeVertexNormals();

  const bodyPartsForRidge = [];

  // --- base vertex colors (main / paint scheme / gradient) --------------------
  const pos = geo.getAttribute('position');
  const colors = new Float32Array(pos.count * 3);
  const main = new THREE.Color(P.mainColor);
  const paint = new THREE.Color(P.paintColor);
  const accent = new THREE.Color(P.accentColor);
  const gcol = new THREE.Color(P.gradientColor);
  const tmp = new THREE.Color();
  const tailPaint = 0.94;

  const maxY = HH * 1.25;
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i);
    const y = pos.getY(i);
    const z = pos.getZ(i);
    const t = clamp((z + L / 2) / L, 0, 1);
    const theta = Math.atan2(y - centerY(t), x);
    tmp.copy(main);

    // nose cone paint
    if (t < noseT * 0.9) tmp.lerp(paint, smoothstep((noseT * 0.9 - t) / (noseT * 0.9)));
    // tail cowl
    if (t > tailPaint) tmp.lerp(paint, smoothstep((t - tailPaint) / (1 - tailPaint)) * 0.85);
    void accent;
    // top-down gradient
    if (P.gradient > 0) {
      const gy = clamp((maxY - y) / (maxY * 1.8), 0, 1);
      tmp.lerp(gcol, gy * P.gradient * 0.55);
    }
    colors[i * 3] = tmp.r;
    colors[i * 3 + 1] = tmp.g;
    colors[i * 3 + 2] = tmp.b;
  }
  geo.setAttribute('color', new THREE.BufferAttribute(colors, 3));
  void lerp;

  // --- secondary hull volumes ("shape amount" in the reference tool) --------
  const pods = [];
  if (P.shapeAmount > 0) {
    const prng = new Rng((P.hullSeed | 0) * 3571 + 91);
    const count = P.shapeAmount;
    for (let i = 0; i < count; i++) {
      const t = 0.36 + (i / Math.max(1, count)) * 0.42 + prng.spread(0.05);
      const theta = prng.pick([0.45, Math.PI - 0.45, Math.PI / 2 + 0.75, Math.PI / 2 - 0.75, -0.5, Math.PI + 0.5])
        + prng.spread(0.15);
      const mag = prng.magnitude();
      const r = Math.max(0.03, P.shapeScale * HW * 0.3 * (1 + prng.spread(P.randomScale) * 0.5) * (0.7 + mag * 0.35));
      const len = L * (0.14 + mag * 0.18 + prng.spread(0.03));
      const base = pointAt(clamp(t, 0.05, 0.95), theta, new THREE.Vector3());
      const nrm = normalAt(clamp(t, 0.05, 0.95), theta, new THREE.Vector3());
      const push = P.shapeOffset * (HW * 0.1);
      // mostly embedded so the volume reads as part of the hull, not a drop tank
      const center = base.addScaledVector(nrm, -r * 0.52 + push);
      // elongated capsule along the hull axis
      const podGeo = buildPod(r, len, prng);
      // flatten into a blister, then align its radial axis with the skin normal
      podGeo.scale(1.15, 0.62, 1);
      const q = new THREE.Quaternion().setFromUnitVectors(
        new THREE.Vector3(0, 1, 0),
        nrm.clone().normalize(),
      );
      podGeo.applyQuaternion(q);
      podGeo.translate(center.x, center.y, center.z);
      const c = prng.bool(0.72) ? main : prng.bool(0.6) ? new THREE.Color('#9aa6b4') : paint;
      pods.push({ geo: setColor(podGeo, c), color: null });
    }
  }

  const merged = mergeParts([{ geo, color: null }, ...bodyPartsForRidge, ...pods], { uvScale: 0.55 });
  merged.computeBoundingSphere();

  return {
    geo: merged,
    L,
    HW,
    HH,
    widthAt,
    heightAt,
    centerY,
    pointAt,
    normalAt,
  };
}

/** Capsule-ish pod used for secondary body volumes. */
function buildPod(r, len, rng) {
  const rings = 9;
  const rad = 14;
  const list = [];
  for (let i = 0; i < rings; i++) {
    const s = i / (rings - 1);
    const f = Math.sqrt(Math.max(0.001, 1 - Math.pow(Math.abs(2 * s - 1), 5)));
    const radius = r * (0.35 + 0.65 * f);
    const ring = [];
    const z = (s - 0.5) * len;
    const xoff = Math.sin(s * Math.PI) * r * 0.1 * rng.spread(1);
    for (let j = 0; j < rad; j++) {
      const a = (j / rad) * Math.PI * 2;
      ring.push(new THREE.Vector3(Math.cos(a) * radius + xoff, Math.sin(a) * radius * 0.9, z));
    }
    list.push(ring);
  }
  return loft(list, { capStart: true, capEnd: true, uRepeat: 1, vRepeat: 1 });
}

/**
 * Crisp livery: thin shells sampled directly on the hull skin. Vertex-colour
 * painting blurs across ring segments, this keeps painted edges sharp.
 */
export function buildPaintLayer(hull, P) {
  const parts = [];
  const paint = new THREE.Color(P.paintColor);
  const accent = new THREE.Color(P.accentColor);
  const TAU = Math.PI * 2;

  const patch = (t0, t1, rangeFn, color, { cols = 6, rows = 16, off = 0.012 } = {}) => {
    const positions = [];
    const uvs = [];
    const indices = [];
    for (let i = 0; i <= rows; i++) {
      const t = t0 + ((t1 - t0) * i) / rows;
      const [a0, a1] = rangeFn(t);
      for (let j = 0; j <= cols; j++) {
        const a = a0 + ((a1 - a0) * j) / cols;
        const p = hull.pointAt(t, a, new THREE.Vector3(), off);
        positions.push(p.x, p.y, p.z);
        uvs.push(j / cols, i / rows);
      }
    }
    for (let i = 0; i < rows; i++) {
      for (let j = 0; j < cols; j++) {
        const a = i * (cols + 1) + j;
        const b = a + 1;
        const c = a + cols + 2;
        const d = a + cols + 1;
        indices.push(a, b, d, b, c, d);
      }
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
    g.setIndex(indices);
    g.computeVertexNormals();
    setColor(g, color);
    parts.push({ geo: g, color: null });
  };

  const TOP = Math.PI / 2;
  // dorsal spine patch, tapering out towards the tail
  patch(0.26, 0.93, (t) => {
    const w = 0.34 * (1 - smoothstep((t - 0.42) / 0.5)) + 0.018;
    return [TOP - w, TOP + w];
  }, paint, { cols: 6, rows: 20 });

  // twin pinstripes along the flanks
  for (const side of [0, Math.PI]) {
    patch(0.2, 0.9, (t) => {
      const c = side + (side === 0 ? 0.06 : -0.06);
      const w = 0.028 + 0.012 * Math.sin(t * Math.PI);
      return [c - w, c + w];
    }, accent, { cols: 2, rows: 18, off: 0.014 });
  }

  void TAU;
  return parts;
}
