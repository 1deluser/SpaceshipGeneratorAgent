import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

/** Build a lofted surface out of a list of closed vertex rings. */
export function loft(rings, opts = {}) {
  const { closed = true, capStart = false, capEnd = false } = opts;
  const segments = rings[0].length;
  const positions = [];
  const uvs = [];
  const indices = [];
  const uRepeat = opts.uRepeat ?? 1;
  const vRepeat = opts.vRepeat ?? 1;

  for (let i = 0; i < rings.length; i++) {
    const v = (i / (rings.length - 1)) * vRepeat;
    for (let j = 0; j < segments; j++) {
      const p = rings[i][j];
      positions.push(p.x, p.y, p.z);
      uvs.push((j / segments) * uRepeat, v);
    }
  }
  const rowLen = segments;
  for (let i = 0; i < rings.length - 1; i++) {
    for (let j = 0; j < segments; j++) {
      const jn = closed ? (j + 1) % segments : Math.min(j + 1, segments - 1);
      if (!closed && j === segments - 1) continue;
      const a = i * rowLen + j;
      const b = i * rowLen + jn;
      const c = (i + 1) * rowLen + jn;
      const d = (i + 1) * rowLen + j;
      indices.push(a, b, d, b, c, d);
    }
  }

  const addCap = (ringIndex, flip) => {
    const ring = rings[ringIndex];
    const base = positions.length / 3;
    let cx = 0, cy = 0, cz = 0;
    for (const p of ring) { cx += p.x; cy += p.y; cz += p.z; }
    cx /= ring.length; cy /= ring.length; cz /= ring.length;
    positions.push(cx, cy, cz);
    uvs.push(0.5, ringIndex === 0 ? 0 : 1);
    for (let j = 0; j < ring.length; j++) {
      positions.push(ring[j].x, ring[j].y, ring[j].z);
      uvs.push(j / ring.length, ringIndex === 0 ? 0 : 1);
    }
    const rowStart = rings[ringIndex === 0 ? 0 : rings.length - 1];
    const offset = ringIndex === 0 ? 0 : (rings.length - 1) * rowLen;
    for (let j = 0; j < ring.length; j++) {
      const jn = (j + 1) % ring.length;
      if (flip) indices.push(base, offset + jn, offset + j);
      else indices.push(base, offset + j, offset + jn);
    }
    void rowStart;
  };
  if (capStart) addCap(0, true);
  if (capEnd) addCap(rings.length - 1, false);

  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
  geo.setIndex(indices);
  geo.computeVertexNormals();
  return geo;
}

export function setColor(geo, color) {
  const c = color instanceof THREE.Color ? color : new THREE.Color(color);
  const n = geo.attributes.position.count;
  const arr = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) {
    arr[i * 3] = c.r;
    arr[i * 3 + 1] = c.g;
    arr[i * 3 + 2] = c.b;
  }
  geo.setAttribute('color', new THREE.BufferAttribute(arr, 3));
  return geo;
}

/** Multiply an existing color attribute by a scalar / color. */
export function tintColors(geo, color, amount = 1) {
  const c = color instanceof THREE.Color ? color : new THREE.Color(color);
  const attr = geo.getAttribute('color');
  if (!attr) return setColor(geo, c);
  for (let i = 0; i < attr.count; i++) {
    attr.setX(i, attr.getX(i) * (1 - amount) + attr.getX(i) * c.r * amount * 2);
    attr.setY(i, attr.getY(i) * (1 - amount) + attr.getY(i) * c.g * amount * 2);
    attr.setZ(i, attr.getZ(i) * (1 - amount) + attr.getZ(i) * c.b * amount * 2);
  }
  attr.needsUpdate = true;
  return geo;
}

/** Planar/box-projected UVs, good enough for tileable panel textures. */
export function boxUV(geo, scale = 1) {
  const pos = geo.getAttribute('position');
  const nor = geo.getAttribute('normal');
  const uv = new Float32Array(pos.count * 2);
  for (let i = 0; i < pos.count; i++) {
    const nx = Math.abs(nor.getX(i));
    const ny = Math.abs(nor.getY(i));
    const nz = Math.abs(nor.getZ(i));
    let u, v;
    if (nx >= ny && nx >= nz) {
      u = pos.getZ(i); v = pos.getY(i);
    } else if (ny >= nx && ny >= nz) {
      u = pos.getX(i); v = pos.getZ(i);
    } else {
      u = pos.getX(i); v = pos.getY(i);
    }
    uv[i * 2] = u * scale + 0.5;
    uv[i * 2 + 1] = v * scale + 0.5;
  }
  geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  return geo;
}

export function ensureAttrs(geo, { uvScale = 1 } = {}) {
  if (!geo.getAttribute('uv')) {
    if (!geo.getAttribute('normal')) geo.computeVertexNormals();
    boxUV(geo, uvScale);
  }
  if (!geo.getAttribute('normal')) geo.computeVertexNormals();
  if (!geo.getAttribute('color')) setColor(geo, '#ffffff');
  return geo;
}

/**
 * Merge a list of { geo, color } chunks into a single geometry with vertex
 * colors (which keeps the draw-call count low).
 */
export function mergeParts(parts, opts = {}) {
  const uvScale = opts.uvScale ?? 1;
  const list = [];
  for (const p of parts) {
    if (!p || !p.geo) continue;
    let g = p.geo;
    if (g.getAttribute('index')) g = g.toNonIndexed();
    // remove attributes we do not need so merge stays compatible
    for (const name of Object.keys(g.attributes)) {
      if (!['position', 'normal', 'uv', 'color'].includes(name)) g.deleteAttribute(name);
    }
    ensureAttrs(g, { uvScale });
    if (p.color) setColor(g, p.color);
    list.push(g);
  }
  if (!list.length) return null;
  const merged = mergeGeometries(list, false);
  merged.computeBoundingSphere();
  return merged;
}

/** Mirror a geometry across X while keeping triangle winding correct. */
export function mirrorX(geo) {
  const g = geo.clone();
  const pos = g.getAttribute('position');
  for (let i = 0; i < pos.count; i++) pos.setX(i, -pos.getX(i));
  pos.needsUpdate = true;
  if (g.index) {
    const idx = g.index.array;
    for (let i = 0; i < idx.length; i += 3) {
      const t = idx[i + 1];
      idx[i + 1] = idx[i + 2];
      idx[i + 2] = t;
    }
    g.index.needsUpdate = true;
  }
  g.computeVertexNormals();
  return g;
}

export function mergeAll(geos) {
  const list = geos.filter(Boolean).map((g) => {
    let gg = g;
    if (gg.getAttribute('index')) gg = gg.toNonIndexed();
    for (const name of Object.keys(gg.attributes)) {
      if (!['position', 'normal'].includes(name)) gg.deleteAttribute(name);
    }
    return gg;
  });
  if (!list.length) return null;
  return mergeGeometries(list, false);
}

export function tubeAlong(points, radius, radial = 6, tubular = 20) {
  const curve = new THREE.CatmullRomCurve3(points);
  return new THREE.TubeGeometry(curve, tubular, radius, radial, false);
}

export const v3 = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);

/** Flip triangle winding + normals so that faces point away from the centroid. */
export function orientOutward(geo) {
  const pos = geo.getAttribute('position');
  let cx = 0, cy = 0, cz = 0;
  for (let i = 0; i < pos.count; i++) { cx += pos.getX(i); cy += pos.getY(i); cz += pos.getZ(i); }
  cx /= pos.count; cy /= pos.count; cz /= pos.count;
  geo.computeVertexNormals();
  const nor = geo.getAttribute('normal');
  let score = 0;
  for (let i = 0; i < pos.count; i++) {
    score += nor.getX(i) * (pos.getX(i) - cx) + nor.getY(i) * (pos.getY(i) - cy) + nor.getZ(i) * (pos.getZ(i) - cz);
  }
  if (score < 0) {
    const idx = geo.index.array;
    for (let i = 0; i < idx.length; i += 3) {
      const t = idx[i + 1]; idx[i + 1] = idx[i + 2]; idx[i + 2] = t;
    }
    geo.index.needsUpdate = true;
    geo.computeVertexNormals();
  }
  return geo;
}
