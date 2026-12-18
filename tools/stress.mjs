// Generate many random ships and check for NaNs / runaway geometry.
import { buildShip } from '../src/gen/ship.js';
import { defaultParams, randomizeParams, applyPreset, PRESETS } from '../src/params.js';
import * as THREE from 'three';

let bad = 0;
let maxTris = 0;
let minTris = 1e9;
const cases = [];
for (let i = 0; i < 40; i++) {
  const p = defaultParams();
  randomizeParams(p, { seed: i * 137 + 5 });
  cases.push([`seed-${i}`, p]);
}
for (const pr of PRESETS) {
  const p = defaultParams();
  applyPreset(p, pr.id);
  cases.push([pr.id, p]);
}

for (const [label, p] of cases) {
  for (const quality of ['low', 'mid', 'high']) {
    const ship = buildShip(p, { quality });
    const box = new THREE.Box3().setFromObject(ship.group);
    const size = box.getSize(new THREE.Vector3());
    const fin = Number.isFinite(size.x) && Number.isFinite(size.y) && Number.isFinite(size.z);
    const sane = size.length() < 200 && size.length() > 1;
    const tris = ship.stats.triangles;
    maxTris = Math.max(maxTris, tris);
    minTris = Math.min(minTris, tris);
    if (!fin || !sane) {
      bad++;
      console.log('BAD', label, quality, size.toArray(), tris);
    }
    ship.group.traverse((o) => {
      if (o.isMesh) {
        const pos = o.geometry.getAttribute('position');
        for (let v = 0; v < pos.count; v++) {
          if (!Number.isFinite(pos.getX(v)) || !Number.isFinite(pos.getY(v)) || !Number.isFinite(pos.getZ(v))) {
            bad++;
            console.log('NaN', label, quality, o.name);
            return;
          }
        }
      }
    });
  }
}
console.log(`cases: ${cases.length}, bad: ${bad}, tris ${minTris}..${maxTris}`);
process.exit(bad ? 1 : 0);
