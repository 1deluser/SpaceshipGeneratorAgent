import * as THREE from 'three';
import { makePanelTexture, makeNameTexture } from './textures.js';

/** Shared materials. Ship geometry is rebuilt often, so materials live on. */
export function createMaterials(P, registry = '') {
  const panel = makePanelTexture(P);

  const body = new THREE.MeshStandardMaterial({
    vertexColors: true,
    map: panel,
    bumpMap: panel,
    bumpScale: P.bump * 0.035,
    metalness: P.metalness,
    roughness: P.roughness,
    envMapIntensity: 1.15,
  });

  const glow = new THREE.MeshBasicMaterial({
    color: new THREE.Color(P.engineGlow).multiplyScalar(0.8 + P.glowIntensity),
    toneMapped: false,
    side: THREE.DoubleSide,
  });

  const glass = new THREE.MeshPhysicalMaterial({
    color: new THREE.Color(P.canopyTint),
    metalness: 0.0,
    roughness: 0.05,
    transparent: true,
    opacity: 0.62,
    clearcoat: 1,
    clearcoatRoughness: 0.05,
    envMapIntensity: 1.8,
    emissive: new THREE.Color(P.canopyTint).multiplyScalar(0.06),
    side: THREE.DoubleSide,
  });

  const flame = new THREE.MeshBasicMaterial({
    color: new THREE.Color(P.engineGlow),
    transparent: true,
    opacity: 0.45,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    side: THREE.DoubleSide,
    toneMapped: false,
  });

  const nameTex = makeNameTexture(P.shipName || 'UNNAMED', registry);
  const decal = new THREE.MeshBasicMaterial({
    map: nameTex,
    color: new THREE.Color(P.nameColor),
    transparent: true,
    depthWrite: false,
    polygonOffset: true,
    polygonOffsetFactor: -2,
    toneMapped: false,
  });

  return { body, glow, glass, flame, decal, panel, nameTex, registry };
}

export function updateMaterials(mats, P, opts = {}) {
  mats.body.metalness = P.metalness;
  mats.body.roughness = P.roughness;
  mats.body.bumpScale = P.bump * 0.035;
  mats.glow.color.set(P.engineGlow).multiplyScalar(0.8 + P.glowIntensity);
  mats.flame.color.set(P.engineGlow).multiplyScalar(0.9);
  mats.glass.color.set(P.canopyTint);
  mats.glass.emissive.set(P.canopyTint).multiplyScalar(0.06);
  mats.decal.color.set(P.nameColor);

  if (opts.refreshPanels) {
    const old = mats.panel;
    mats.panel = makePanelTexture(P);
    mats.body.map = mats.panel;
    mats.body.bumpMap = mats.panel;
    mats.body.needsUpdate = true;
    if (old) old.dispose();
  }

  if (opts.refreshName) {
    const old = mats.nameTex;
    mats.nameTex = makeNameTexture(P.shipName || 'UNNAMED', mats.registry || '');
    mats.decal.map = mats.nameTex;
    mats.decal.needsUpdate = true;
    if (old) old.dispose();
  }
}

export function disposeMaterials(mats) {
  for (const key of ['body', 'glow', 'glass', 'flame', 'decal']) {
    if (mats[key]) mats[key].dispose();
  }
  if (mats.panel) mats.panel.dispose();
  if (mats.nameTex) mats.nameTex.dispose();
}
