// Headless preview renderer: rasterises the generated ship with a tiny
// software z-buffer renderer and writes a PNG. Used to sanity-check shapes
// without a browser.  Usage:
//   node tools/preview.mjs [--preset aero] [--seed 4021] [--views 3] [--out preview.png]
import * as THREE from 'three';
import zlib from 'node:zlib';
import fs from 'node:fs';
import { buildShip } from '../src/gen/ship.js';
import { defaultParams, PRESETS } from '../src/params.js';

const argv = process.argv.slice(2);
const arg = (k, d) => {
  const i = argv.indexOf(`--${k}`);
  return i >= 0 ? argv[i + 1] : d;
};
const presetId = arg('preset', '');
const seed = parseInt(arg('seed', '4021'), 10);
const views = parseInt(arg('views', '4'), 10);
const outFile = arg('out', 'preview.png');
const W = parseInt(arg('w', '480'), 10);
const H = parseInt(arg('h', '360'), 10);

function makeParams() {
  const p = defaultParams();
  if (presetId) {
    const pr = PRESETS.find((x) => x.id === presetId);
    if (pr) Object.assign(p, pr.params);
  }
  if (arg('seed', null)) p.hullSeed = seed;
  if (argv.includes('--wings')) p.bigWings = true;
  return p;
}

const params = makeParams();
const ship = buildShip(params, { quality: 'mid', debug: argv.includes('--debug') });
ship.group.updateMatrixWorld(true);

// collect triangles in world space
const tris = [];
ship.group.traverse((o) => {
  if (!o.isMesh || o.name === 'nameDecal' || o.name === 'flame') return;
  const g = o.geometry;
  const pos = g.getAttribute('position');
  const nor = g.getAttribute('normal');
  const colAttr = g.getAttribute('color');
  const matColor = o.material && o.material.color ? o.material.color : new THREE.Color(1, 1, 1);
  const idx = g.index ? g.index.array : null;
  const count = idx ? idx.length : pos.count;
  const mat = new THREE.Matrix3().getNormalMatrix(o.matrixWorld);
  for (let i = 0; i < count; i += 3) {
    const ia = idx ? idx[i] : i;
    const ib = idx ? idx[i + 1] : i + 1;
    const ic = idx ? idx[i + 2] : i + 2;
    const p = [0, 1, 2].map((k) => {
      const v = new THREE.Vector3().fromBufferAttribute(pos, [ia, ib, ic][k]);
      return v.applyMatrix4(o.matrixWorld);
    });
    const nn = new THREE.Vector3();
    for (const k of [ia, ib, ic]) {
      if (nor) nn.add(new THREE.Vector3().fromBufferAttribute(nor, k).applyMatrix3(mat));
    }
    nn.normalize();
    let c = new THREE.Color(matColor.r, matColor.g, matColor.b);
    if (colAttr) {
      const cc = new THREE.Color(
        colAttr.getX(ia), colAttr.getY(ia), colAttr.getZ(ia),
      );
      c = cc; // preview: use vertex colour
    }
    tris.push({ p, n: nn, c });
  }
});
console.log('triangles:', tris.length);
if (ship.debugParts) {
  const wide = ship.debugParts.filter((p) => Math.max(Math.abs(p.min[0]), Math.abs(p.max[0]), Math.abs(p.min[2]), Math.abs(p.max[2])) > ship.stats.length);
  console.log('outliers:', JSON.stringify(wide.slice(0, 12)));
}

const box = new THREE.Box3().setFromObject(ship.group);
const center = box.getCenter(new THREE.Vector3());
const sphere = box.getBoundingSphere(new THREE.Sphere());

const fixed = arg('cams', '');
const fixedDirs = fixed ? fixed.split(',').map((k) => ({
  side: new THREE.Vector3(1, 0.02, 0),
  top: new THREE.Vector3(0.001, 1, 0.001),
  front: new THREE.Vector3(0, 0.02, 1),
  iso: new THREE.Vector3(0.8, 0.5, 0.75),
  iso2: new THREE.Vector3(-0.75, 0.35, 0.85),
}[k] || new THREE.Vector3(0.8, 0.4, 0.8))) : null;

// image buffer
const nViews = fixed ? fixed.split(',').length : views;
const cols = Math.ceil(Math.sqrt(nViews));
const rows = Math.ceil(nViews / cols);
const IW = W * cols;
const IH = H * rows;
const color = new Float32Array(IW * IH * 3);
const depth = new Float32Array(IW * IH).fill(Infinity);
// background gradient
for (let y = 0; y < IH; y++) {
  for (let x = 0; x < IW; x++) {
    const t = y / IH;
    const i = (y * IW + x) * 3;
    color[i] = 0.035 + t * 0.06;
    color[i + 1] = 0.055 + t * 0.09;
    color[i + 2] = 0.08 + t * 0.12;
  }
}

const light1 = new THREE.Vector3(0.55, 0.8, 0.35).normalize();
const light2 = new THREE.Vector3(-0.6, 0.15, -0.5).normalize();

function shade(n, c, viewDir) {
  const diff = Math.max(0, n.dot(light1)) * 1.15 + Math.max(0, n.dot(light2)) * 0.35;
  const ambient = 0.22;
  const h = light1.clone().add(viewDir).normalize();
  const spec = Math.pow(Math.max(0, n.dot(h)), 42) * 0.9;
  const rim = Math.pow(1 - Math.max(0, n.dot(viewDir)), 3) * 0.18;
  const out = new THREE.Color();
  out.r = c.r * (ambient + diff) + spec + rim;
  out.g = c.g * (ambient + diff) + spec + rim;
  out.b = c.b * (ambient + diff) + spec + rim;
  return out;
}

const distance = sphere.radius * 3.1;
for (let v = 0; v < (fixedDirs ? fixedDirs.length : views); v++) {
  const az = (v / views) * Math.PI * 2 + 0.55;
  const el = 0.32 + (v % 2) * 0.1;
  const cam = new THREE.PerspectiveCamera(32, W / H, 0.1, 2000);
  const dir = fixedDirs ? fixedDirs[v].clone().normalize()
    : new THREE.Vector3(Math.cos(az) * Math.cos(el), Math.sin(el), Math.sin(az) * Math.cos(el));
  cam.position.copy(center).addScaledVector(dir, distance);
  cam.lookAt(center);
  cam.updateMatrixWorld();
  cam.updateProjectionMatrix();
  const viewDir = dir.clone().negate().normalize();
  const vp = new THREE.Matrix4().multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse);
  const ox = (v % cols) * W;
  const oy = Math.floor(v / cols) * H;

  for (const t of tris) {
    const sp = t.p.map((p) => {
      const q = p.clone().applyMatrix4(vp);
      return new THREE.Vector3(q.x, q.y, q.z);
    });
    if (sp.some((p) => p.z < -1 || p.z > 1)) continue;
    const sx = sp.map((p) => ((p.x * 0.5 + 0.5) * W + ox));
    const sy = sp.map((p) => ((-p.y * 0.5 + 0.5) * H + oy));
    const sz = sp.map((p) => p.z);
    const minX = Math.max(ox, Math.floor(Math.min(...sx)));
    const maxX = Math.min(ox + W - 1, Math.ceil(Math.max(...sx)));
    const minY = Math.max(oy, Math.floor(Math.min(...sy)));
    const maxY = Math.min(oy + H - 1, Math.ceil(Math.max(...sy)));
    if (minX > maxX || minY > maxY) continue;
    const area = (sx[1] - sx[0]) * (sy[2] - sy[0]) - (sx[2] - sx[0]) * (sy[1] - sy[0]);
    if (Math.abs(area) < 1e-8) continue;
    const col = shade(t.n, t.c, viewDir);
    for (let y = minY; y <= maxY; y++) {
      for (let x = minX; x <= maxX; x++) {
        const px = x + 0.5;
        const py = y + 0.5;
        const w0 = ((sx[1] - px) * (sy[2] - py) - (sx[2] - px) * (sy[1] - py)) / area;
        const w1 = ((sx[2] - px) * (sy[0] - py) - (sx[0] - px) * (sy[2] - py)) / area;
        const w2 = 1 - w0 - w1;
        if (w0 < 0 || w1 < 0 || w2 < 0) continue;
        const z = w0 * sz[0] + w1 * sz[1] + w2 * sz[2];
        const idx = y * IW + x;
        if (z >= depth[idx]) continue;
        depth[idx] = z;
        const i3 = idx * 3;
        color[i3] = col.r;
        color[i3 + 1] = col.g;
        color[i3 + 2] = col.b;
      }
    }
  }
}

// tone map + write png
const bytes = Buffer.alloc((IW * 3 + 1) * IH);
for (let y = 0; y < IH; y++) {
  bytes[y * (IW * 3 + 1)] = 0;
  for (let x = 0; x < IW; x++) {
    for (let c = 0; c < 3; c++) {
      const lin = color[(y * IW + x) * 3 + c];
      const tm = 1 - Math.exp(-lin * 1.25);
      const srgb = Math.pow(Math.max(0, Math.min(1, tm)), 1 / 2.2);
      bytes[y * (IW * 3 + 1) + 1 + x * 3 + c] = Math.round(srgb * 255);
    }
  }
}

const table = (() => {
  const t = new Uint32Array(256);
  for (let n = 0; n < 256; n++) {
    let c = n;
    for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
    t[n] = c >>> 0;
  }
  return t;
})();
const crc32 = (buf) => {
  let c = 0xffffffff;
  for (const b of buf) c = table[(c ^ b) & 0xff] ^ (c >>> 8);
  return (c ^ 0xffffffff) >>> 0;
};
const chunk = (type, data) => {
  const len = Buffer.alloc(4);
  len.writeUInt32BE(data.length);
  const t = Buffer.from(type, 'ascii');
  const crc = Buffer.alloc(4);
  crc.writeUInt32BE(crc32(Buffer.concat([t, data])));
  return Buffer.concat([len, t, data, crc]);
};
const ihdr = Buffer.alloc(13);
ihdr.writeUInt32BE(IW, 0);
ihdr.writeUInt32BE(IH, 4);
ihdr[8] = 8;
ihdr[9] = 2;
const png = Buffer.concat([
  Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]),
  chunk('IHDR', ihdr),
  chunk('IDAT', zlib.deflateSync(bytes)),
  chunk('IEND', Buffer.alloc(0)),
]);
fs.writeFileSync(outFile, png);
console.log('wrote', outFile, `${IW}x${IH}`, 'tris', ship.stats.triangles, 'size', ship.stats.size);
