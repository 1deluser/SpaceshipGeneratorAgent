import { GLTFExporter } from 'three/addons/exporters/GLTFExporter.js';
import { OBJExporter } from 'three/addons/exporters/OBJExporter.js';
import { STLExporter } from 'three/addons/exporters/STLExporter.js';

const slug = (s) =>
  (s || 'spaceship')
    .toLowerCase()
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/(^-|-$)/g, '') || 'spaceship';

export function triggerDownload(blob, filename) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 4000);
}

/** The visual FX (flames, name decals) should not end up in the 3D exports. */
function exportable(root) {
  const clone = root.clone(true);
  const drop = [];
  clone.traverse((o) => {
    if (o.name === 'flame' || o.name === 'nameDecal') drop.push(o);
  });
  for (const o of drop) o.parent && o.parent.remove(o);
  return clone;
}

export function serializeGLB(root) {
  const scene = exportable(root);
  return new Promise((resolve, reject) => {
    new GLTFExporter().parse(
      scene,
      (result) => resolve(new Blob([result], { type: 'model/gltf-binary' })),
      reject,
      { binary: true, onlyVisible: true },
    );
  });
}

export function serializeOBJ(root) {
  return new Blob([new OBJExporter().parse(exportable(root))], { type: 'text/plain' });
}

export function serializeSTL(root) {
  return new Blob([new STLExporter().parse(exportable(root), { binary: false })], { type: 'model/stl' });
}

export async function exportGLB(root, name) {
  const blob = await serializeGLB(root);
  triggerDownload(blob, `${slug(name)}.glb`);
}

export function exportOBJ(root, name) {
  triggerDownload(serializeOBJ(root), `${slug(name)}.obj`);
}

export function exportSTL(root, name) {
  triggerDownload(serializeSTL(root), `${slug(name)}.stl`);
}

export function exportPNG(dataUrl, name) {
  const a = document.createElement('a');
  a.href = dataUrl;
  a.download = `${slug(name)}.png`;
  document.body.appendChild(a);
  a.click();
  a.remove();
}

export function exportJSON(params, stats, name) {
  const payload = {
    generator: 'Spaceship Generator',
    version: 1,
    name: params.shipName,
    seed: params.hullSeed,
    stats,
    params,
  };
  triggerDownload(
    new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' }),
    `${slug(name)}.json`,
  );
}
