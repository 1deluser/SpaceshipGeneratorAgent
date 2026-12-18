import * as THREE from 'three';
import { Rng, clamp, smoothstep } from '../core/rng.js';
import { mergeParts, setColor } from '../core/geo.js';
import { buildHull, buildPaintLayer } from './hull.js';
import { buildWing, wingAnglesFor } from './wings.js';
import { buildEngine } from './engines.js';
import { buildDetails } from './details.js';

const DEG = Math.PI / 180;

function wingColors(geo, P, span, tipStart = 0.66) {
  const pos = geo.getAttribute('position');
  const n = pos.count;
  const arr = new Float32Array(n * 3);
  const main = new THREE.Color(P.mainColor);
  const paint = new THREE.Color(P.paintColor);
  const accent = new THREE.Color(P.accentColor);
  const gcol = new THREE.Color(P.gradientColor);
  const c = new THREE.Color();
  for (let i = 0; i < n; i++) {
    const x = pos.getX(i);
    const y = pos.getY(i);
    c.copy(main);
    const u = clamp(x / Math.max(0.001, span), 0, 1);
    if (u > tipStart) c.lerp(paint, smoothstep((u - tipStart) / (1 - tipStart)) * 0.9);
    // leading edge accent flash
    const zEdge = pos.getZ(i);
    if (zEdge > 0.32 * span && u > 0.15) c.lerp(accent, 0.35);
    if (P.gradient > 0 && y < 0) c.lerp(gcol, P.gradient * 0.35);
    arr[i * 3] = c.r;
    arr[i * 3 + 1] = c.g;
    arr[i * 3 + 2] = c.b;
  }
  geo.setAttribute('color', new THREE.BufferAttribute(arr, 3));
  return geo;
}

export function buildShip(P, opts = {}) {
  const quality = opts.quality || 'mid';
  const q = {
    hullRings: quality === 'high' ? 44 : quality === 'low' ? 20 : 32,
    hullRad: quality === 'high' ? 40 : quality === 'low' ? 16 : 32,
    wingSections: quality === 'high' ? 10 : quality === 'low' ? 5 : 7,
    radialSegments: quality === 'high' ? 28 : quality === 'low' ? 14 : 20,
  };

  const group = new THREE.Group();
  group.name = P.shipName || 'Spaceship';

  const hull = buildHull(P, q);
  const L = hull.L;
  const HW = hull.HW;
  const HH = hull.HH;
  const bodyParts = [{ geo: hull.geo, color: null }];
  for (const part of buildPaintLayer(hull, P)) bodyParts.push(part);
  const glowParts = [];
  const flames = [];
  const decalAnchors = [];

  const paint = new THREE.Color(P.paintColor);

  // ---------------------------------------------------------------- wings ----
  const addWingSet = (cfg) => {
    const span = cfg.span;
    const rootInset = cfg.rootInset;
    const baseGeo = buildWing({
      span,
      chord: cfg.chord,
      sweep: cfg.sweep,
      dihedral: cfg.dihedral,
      thickness: cfg.thickness,
      chordRatio: cfg.chordRatio,
      seed: cfg.seed,
      sections: q.wingSections,
      winglet: cfg.winglet,
    });
    wingColors(baseGeo, P, span);
    const angles = cfg.angles;
    for (const angle of angles) {
      const g = baseGeo.clone();
      // push the root out to the skin first, then rotate around the hull axis
      g.translate(rootInset, 0, 0);
      g.rotateZ(angle);
      g.translate(0, cfg.y, cfg.z);
      bodyParts.push({ geo: g, color: null });
    }
  };

  if (P.bigWings) {
    const attachT = 0.5;
    const span = P.wingSpan * L * 0.22;
    const chord = P.wingChord * L * 0.28;
    addWingSet({
      span,
      chord,
      sweep: P.wingSweep,
      dihedral: P.wingDihedral,
      thickness: P.wingThickness,
      chordRatio: 0.48,
      seed: P.wingSeed,
      winglet: Math.max(0, P.wingDihedral) * 0.004 * span,
      angles: wingAnglesFor(P.wingAmount, P.wingAngle, P.wingXFormation),
      y: hull.centerY(attachT),
      z: L / 2 - attachT * L,
      rootInset: HW * hull.widthAt(attachT) * 0.72,
    });
  }

  if (P.smallWings) {
    const attachT = clamp(0.2 + P.swPos * 0.4, 0.08, 0.8);
    const span = P.swScale * L * 0.15;
    const chord = Math.max(P.wingChord * 0.6, 0.24) * L * 0.2;
    addWingSet({
      span,
      chord,
      sweep: Math.min(70, P.wingSweep * 0.8 + 8),
      dihedral: P.wingDihedral * 0.6,
      thickness: P.wingThickness * 0.8,
      chordRatio: 0.5,
      seed: P.swSeed,
      winglet: 0,
      angles: wingAnglesFor(P.swAmount, P.swAngle, true),
      y: hull.centerY(attachT),
      z: L / 2 - attachT * L,
      rootInset: HW * hull.widthAt(attachT) * 0.72,
    });
  }

  if (P.fins) {
    const span = P.finScale * L * 0.15;
    const chord = Math.max(0.24, P.wingChord * 0.7) * L * 0.22;
    const finT = 0.82;
    const baseGeo = buildWing({
      span,
      chord,
      sweep: Math.max(P.wingSweep, 28),
      dihedral: 90 + P.finAngle,
      thickness: P.wingThickness * 0.9,
      chordRatio: 0.48,
      seed: (P.wingSeed | 0) + 13,
      sections: q.wingSections,
    });
    wingColors(baseGeo, P, span, 0.6);
    for (let i = 0; i < P.finCount; i++) {
      const off = (i - (P.finCount - 1) / 2) * 16 * DEG;
      const g = baseGeo.clone();
      g.rotateZ(off);
      g.translate(0, hull.centerY(finT) + HH * 0.25, L / 2 - L * finT);
      bodyParts.push({ geo: g, color: null });
    }
  }

  // -------------------------------------------------------------- engines ----
  const engineBaseZ = -L / 2;
  const engineY = hull.centerY(0.97) + P.engineOffsetY * HH * 0.8;
  const engineRadius = 0.4 * (P.engineScale * (L / 10));
  const spreadX = (engineRadius * 2.35 + HW * 0.12) * (0.55 + P.engineSpread * 1.05);
  const buildEngineSet = ({ count, type, model, scale, seedBase, y, spread, zBase, angleMode }) => {
    for (let i = 0; i < count; i++) {
      const engine = buildEngine({ type, model, scale, P, seed: seedBase + i * 17 });
      const x = count === 1 && !angleMode ? 0 : (i - (count - 1) / 2) * spread;
      const yOff = angleMode && count > 1 ? Math.sin((i / count) * Math.PI * 2) * spread * 0.55 : 0;
      const z = zBase + engine.length * 0.16 + P.engineOffsetZ * L * 0.04;
      const px = angleMode && count > 1 ? Math.cos((i / count) * Math.PI * 2) * spread * 0.55 : x;
      for (const part of engine.parts) {
        const g = part.geo.clone();
        g.translate(px, y + yOff, z);
        bodyParts.push({ geo: g, color: part.color });
      }
      for (const part of engine.glowParts) {
        const g = part.geo.clone();
        g.translate(px, y + yOff, z);
        glowParts.push({ geo: g, color: null });
      }
      for (const f of engine.flames) {
        flames.push({
          x: (f.x || 0) + px,
          y: (f.y || 0) + y + yOff,
          z: f.z + z,
          radius: f.radius,
        });
      }
      // pylon connecting nacelle to hull
      if (!angleMode && count > 1 && Math.abs(px) > HW * 0.5) {
        const inner = Math.sign(px) * HW * 0.55;
        const len = Math.abs(px - inner);
        const pylon = new THREE.BoxGeometry(len, 0.09 * scale, 0.55 * scale);
        pylon.translate((px + inner) / 2, y + yOff - HH * 0.02, z + L * 0.02);
        bodyParts.push({ geo: pylon, color: paint });
      }
    }
  };

  buildEngineSet({
    count: P.engineCount,
    type: P.engineType,
    model: P.engineModel,
    scale: P.engineScale * (L / 10),
    seedBase: 4001,
    y: engineY,
    spread: spreadX,
    zBase: engineBaseZ,
    angleMode: false,
  });

  if (P.secondary && P.secAmount > 0) {
    const secScale = P.secScale * (L / 10);
    const secR = HW * 0.9 + P.secSpread * HW * 0.8;
    for (let i = 0; i < P.secAmount; i++) {
      const theta = (i / P.secAmount) * Math.PI * 2 + 0.55;
      const t = 0.8;
      const sp = hull.pointAt(t, theta, new THREE.Vector3(), 0);
      const nrm = hull.normalAt(t, theta, new THREE.Vector3());
      const engine = buildEngine({
        type: P.secType,
        model: P.secModel,
        scale: secScale,
        P,
        seed: 9001 + i * 13,
      });
      const size = 0.4 * secScale * 1.05;
      const dist = size * 0.7;
      const px = sp.x + nrm.x * dist;
      const py = sp.y + nrm.y * dist + P.secOffsetY * HH * 0.5;
      const z = engineBaseZ + engine.length * 0.35;
      for (const part of engine.parts) {
        const g = part.geo.clone();
        g.translate(px, py, z);
        bodyParts.push({ geo: g, color: part.color });
      }
      for (const part of engine.glowParts) {
        const g = part.geo.clone();
        g.translate(px, py, z);
        glowParts.push({ geo: g, color: null });
      }
      for (const f of engine.flames) {
        flames.push({ x: (f.x || 0) + px, y: (f.y || 0) + py, z: f.z + z, radius: f.radius });
      }
      // short strut back to the skin
      const strut = new THREE.BoxGeometry(dist * 0.9, secScale * L * 0.05, secScale * L * 0.075);
      strut.translate((sp.x + px) / 2, (sp.y + py) / 2, z + engine.length * 0.15);
      bodyParts.push({ geo: strut, color: paint });
    }
  }

  // -------------------------------------------------------------- details ----
  const details = buildDetails(hull, P, q);
  for (const part of details.parts) bodyParts.push(part);
  for (const anchor of [
    { t: 0.44, theta: 0.05 },
    { t: 0.44, theta: Math.PI - 0.05 },
  ]) {
    const p = hull.pointAt(anchor.t, anchor.theta, new THREE.Vector3(), 0.02);
    const n = hull.normalAt(anchor.t, anchor.theta, new THREE.Vector3());
    decalAnchors.push({ position: p, normal: n });
  }

  // debug: per-part extents (used by tools/preview.mjs)
  let debugParts = null;
  if (opts.debug) {
    debugParts = bodyParts.map((p, i) => {
      p.geo.computeBoundingBox();
      const b = p.geo.boundingBox;
      return { i, min: b.min.toArray().map((v) => +v.toFixed(2)), max: b.max.toArray().map((v) => +v.toFixed(2)) };
    });
  }

  // ---------------------------------------------------------------- merge ----
  const bodyGeo = mergeParts(bodyParts, { uvScale: 0.5 });
  const body = new THREE.Mesh(bodyGeo, opts.bodyMaterial || new THREE.MeshStandardMaterial({
    vertexColors: true,
    metalness: P.metalness,
    roughness: P.roughness,
  }));
  body.castShadow = true;
  body.receiveShadow = true;
  body.name = 'hull';
  group.add(body);

  let glowGeo = null;
  if (glowParts.length) {
    glowGeo = mergeParts(glowParts.map((g) => ({ geo: setColor(g.geo, '#ffffff') })), { uvScale: 1 });
  }
  let glowMesh = null;
  if (glowGeo) {
    glowMesh = new THREE.Mesh(glowGeo, opts.glowMaterial || new THREE.MeshBasicMaterial({ color: P.engineGlow }));
    glowMesh.name = 'glow';
    group.add(glowMesh);
  }

  let canopyMesh = null;
  if (details.canopy) {
    canopyMesh = new THREE.Mesh(details.canopy, opts.glassMaterial || new THREE.MeshPhysicalMaterial({
      color: P.canopyTint, metalness: 0.1, roughness: 0.05, transparent: true, opacity: 0.55, clearcoat: 1,
    }));
    canopyMesh.name = 'canopy';
    canopyMesh.castShadow = false;
    group.add(canopyMesh);
  }

  // engine flames (animated separately)
  const flameMeshes = [];
  if (opts.flames !== false) {
    const flameMat = opts.flameMaterial || new THREE.MeshBasicMaterial({
      color: P.engineGlow, transparent: true, opacity: 0.5, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide,
    });
    for (const f of flames) {
      const len = f.radius * 5.5;
      const g = new THREE.ConeGeometry(f.radius * 0.92, len, 12, 1, true);
      g.rotateX(-Math.PI / 2);
      g.translate(0, 0, -len / 2);
      const m = new THREE.Mesh(g, flameMat);
      m.position.set(f.x, f.y, f.z);
      m.renderOrder = 3;
      m.name = 'flame';
      group.add(m);
      flameMeshes.push(m);
    }
  }

  // name decal planes (materials applied by the app)
  const decalMeshes = [];
  const decalSize = new THREE.Vector2(HH * 2.2 * P.nameScale, HH * 0.55 * P.nameScale);
  for (const a of decalAnchors) {
    const g = new THREE.PlaneGeometry(decalSize.x, decalSize.y);
    const m = new THREE.Mesh(g, opts.decalMaterial || new THREE.MeshBasicMaterial({ transparent: true }));
    m.position.copy(a.position);
    const qy = new THREE.Quaternion();
    const look = a.position.clone().add(a.normal);
    m.lookAt(look);
    void qy;
    m.renderOrder = 2;
    m.name = 'nameDecal';
    m.visible = !!P.showName;
    group.add(m);
    decalMeshes.push(m);
  }

  group.traverse((o) => {
    if (o.isMesh && o.name !== 'flame' && o.name !== 'nameDecal' && o.name !== 'canopy') {
      o.castShadow = true;
      o.receiveShadow = true;
    }
  });

  // measure
  const box = new THREE.Box3().setFromObject(group);
  const size = box.getSize(new THREE.Vector3());
  let tris = 0;
  group.traverse((o) => {
    if (o.isMesh && o.geometry) {
      const g = o.geometry;
      tris += (g.index ? g.index.count : g.attributes.position.count) / 3;
    }
  });

  return {
    group,
    hull,
    body,
    glowMesh,
    canopyMesh,
    flameMeshes,
    decalMeshes,
    decalSize,
    flames,
    stats: { triangles: Math.round(tris), size: size.toArray().map((v) => +v.toFixed(2)), length: L },
    debugParts,
  };
}
