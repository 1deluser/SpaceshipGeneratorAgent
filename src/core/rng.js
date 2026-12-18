// Deterministic pseudo-random number generation.
// Every visual feature is derived from an integer seed, so the same seed
// always rebuilds exactly the same spaceship (also across sessions/exports).

export function hash32(str) {
  let h = 2166136261 >>> 0;
  for (let i = 0; i < str.length; i++) {
    h ^= str.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
}

export function mulberry32(a) {
  a = a >>> 0;
  return function () {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export class Rng {
  constructor(seed) {
    const s = typeof seed === 'string' ? hash32(seed) : seed >>> 0;
    this.seed = s;
    this._next = mulberry32(s || 1);
  }
  float(a = 0, b = 1) {
    return a + (b - a) * this._next();
  }
  int(a, b) {
    // inclusive a, inclusive b
    return Math.floor(this.float(a, b + 1 - 1e-9));
  }
  bool(p = 0.5) {
    return this._next() < p;
  }
  pick(arr) {
    return arr[Math.floor(this._next() * arr.length) % arr.length];
  }
  sign() {
    return this._next() < 0.5 ? -1 : 1;
  }
  // signed value in [-a, a]
  spread(a) {
    return (this._next() * 2 - 1) * a;
  }
  // value biased towards 1.0 (many small, few large)
  magnitude() {
    return 0.35 + 0.65 * Math.pow(this._next(), 1.6);
  }
}

export const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
export const lerp = (a, b, t) => a + (b - a) * t;
export const smoothstep = (t) => {
  t = clamp(t, 0, 1);
  return t * t * (3 - 2 * t);
};
export const invLerp = (a, b, v) => clamp((v - a) / (b - a || 1e-6), 0, 1);

// Small deterministic value-noise so texture/panel patterns are stable per seed.
export function noise1(x, seed = 1) {
  const i = Math.floor(x);
  const f = x - i;
  const r = mulberry32((i * 374761393 + seed * 668265263) >>> 0)();
  const r2 = mulberry32(((i + 1) * 374761393 + seed * 668265263) >>> 0)();
  const u = f * f * (3 - 2 * f);
  return r + (r2 - r) * u;
}
