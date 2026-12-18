import * as THREE from 'three';
import { Rng } from '../core/rng.js';

const SS = 1024;

function canvas2d(w, h) {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  let ctx = null;
  try {
    ctx = c.getContext('2d');
  } catch {
    ctx = null;
  }
  return { c, ctx };
}

function fallbackTexture() {
  const data = new Uint8Array([240, 242, 245, 255]);
  const tex = new THREE.DataTexture(data, 1, 1);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.needsUpdate = true;
  return tex;
}

/**
 * Procedural hull plating: a recursive panel split with seams, rivets and a
 * few greeble-ish marks. Kept near-white so it multiplies the per-vertex
 * paint scheme instead of overriding it.
 */
export function makePanelTexture(P, size = SS) {
  const rng = new Rng((P.panelSeed | 0) * 2246822519 + 3);
  const { c, ctx } = canvas2d(size, size);
  if (!ctx) return fallbackTexture();
  ctx.fillStyle = '#eef0f3';
  ctx.fillRect(0, 0, size, size);

  const density = 0.15 + P.panelAmount * 0.85;
  const minSize = size * (0.2 - density * 0.15); // smaller panels when dense
  const rand = P.panelRandom;

  const rects = [];
  const split = (x, y, w, h, depth) => {
    const canSplitX = w > minSize * 1.6;
    const canSplitY = h > minSize * 1.6;
    if (depth > 8 || (!canSplitX && !canSplitY) || (depth > 1 && rng.bool(0.16 + rand * 0.14))) {
      rects.push({ x, y, w, h });
      return;
    }
    const horiz = canSplitY && (!canSplitX || rng.bool(0.5));
    const jitter = 0.32 + rand * 0.36;
    if (horiz) {
      const cut = y + h * (0.5 + rng.spread(jitter * 0.5));
      split(x, y, w, cut - y, depth + 1);
      split(x, cut, w, y + h - cut, depth + 1);
    } else {
      const cut = x + w * (0.5 + rng.spread(jitter * 0.5));
      split(x, y, cut - x, h, depth + 1);
      split(cut, y, x + w - cut, h, depth + 1);
    }
  };
  split(0, 0, size, size, 0);

  // panel fills
  for (const r of rects) {
    const shade = 232 + Math.round(rng.spread(16));
    ctx.fillStyle = `rgb(${shade},${shade + 1},${shade + 3})`;
    ctx.fillRect(r.x, r.y, r.w, r.h);
    if (rng.bool(0.06 + P.panelRandom * 0.1)) {
      ctx.fillStyle = `rgba(60,70,84,${0.06 + rng.float(0, 0.1)})`;
      ctx.fillRect(r.x + 2, r.y + 2, r.w - 4, r.h - 4);
    }
  }

  // seams
  ctx.lineWidth = Math.max(1.5, size / 512);
  for (const r of rects) {
    ctx.strokeStyle = 'rgba(30,38,50,0.72)';
    ctx.strokeRect(r.x + 0.5, r.y + 0.5, r.w - 1, r.h - 1);
    ctx.strokeStyle = 'rgba(255,255,255,0.5)';
    ctx.strokeRect(r.x + 3.5, r.y + 3.5, r.w - 7, r.h - 7);
  }

  // rivets along seams
  ctx.fillStyle = 'rgba(70,80,94,0.35)';
  for (const r of rects) {
    if (r.w < 40 || r.h < 40) continue;
    const step = 18 + rng.float(0, 18);
    for (let x = r.x + 8; x < r.x + r.w - 6; x += step) {
      ctx.beginPath();
      ctx.arc(x, r.y + 8, 1.6, 0, Math.PI * 2);
      ctx.fill();
      ctx.beginPath();
      ctx.arc(x, r.y + r.h - 8, 1.6, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  // a few vents / access hatches / stencils
  for (let i = 0; i < 14 + Math.round(P.panelRandom * 18); i++) {
    const x = rng.float(0, size);
    const y = rng.float(0, size);
    if (rng.bool(0.5)) {
      const w = rng.float(20, 70);
      const h = rng.float(8, 22);
      ctx.fillStyle = 'rgba(45,54,66,0.25)';
      ctx.fillRect(x, y, w, h);
      ctx.strokeStyle = 'rgba(30,38,48,0.45)';
      ctx.strokeRect(x + 1, y + 1, w - 2, h - 2);
      for (let k = 3; k < h - 2; k += 4) {
        ctx.beginPath();
        ctx.moveTo(x + 3, y + k);
        ctx.lineTo(x + w - 3, y + k);
        ctx.strokeStyle = 'rgba(20,26,34,0.18)';
        ctx.stroke();
      }
    } else {
      ctx.strokeStyle = 'rgba(52,62,76,0.35)';
      ctx.lineWidth = 2;
      ctx.strokeRect(x, y, rng.float(18, 60), rng.float(14, 40));
      ctx.lineWidth = Math.max(1.5, size / 512);
    }
  }

  // faint grime gradient so large flat areas are not perfectly clean
  const grad = ctx.createLinearGradient(0, 0, 0, size);
  grad.addColorStop(0, 'rgba(255,255,255,0)');
  grad.addColorStop(1, 'rgba(120,130,145,0.10)');
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, size, size);

  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 8;
  tex.needsUpdate = true;
  return tex;
}

/** Ship name decal (white text, tinted by the material colour). */
export function makeNameTexture(name = 'UNNAMED', registry = '') {
  const { c, ctx } = canvas2d(1024, 256);
  if (!ctx) return fallbackTexture();
  ctx.clearRect(0, 0, 1024, 256);
  ctx.fillStyle = '#ffffff';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  const label = (name || 'UNNAMED').toUpperCase();
  let fontSize = 132;
  ctx.font = `700 ${fontSize}px "Inter", "Helvetica Neue", Arial, sans-serif`;
  while (ctx.measureText(label).width > 900 && fontSize > 40) {
    fontSize -= 4;
    ctx.font = `700 ${fontSize}px "Inter", "Helvetica Neue", Arial, sans-serif`;
  }
  // letter spacing where supported
  if ('letterSpacing' in ctx) ctx.letterSpacing = '10px';
  ctx.fillText(label, 512, 108);
  if ('letterSpacing' in ctx) ctx.letterSpacing = '6px';
  ctx.font = '500 40px "Inter", "Helvetica Neue", Arial, sans-serif';
  ctx.globalAlpha = 0.75;
  ctx.fillText(registry, 512, 196);

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 8;
  tex.needsUpdate = true;
  return tex;
}

export function disposeTexture(t) {
  if (t && t.dispose) t.dispose();
}
