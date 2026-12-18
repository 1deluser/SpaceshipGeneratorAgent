"""Deterministic pseudo random numbers (same generator as the web prototype)."""

MASK = 0xFFFFFFFF


def _hash32(text):
    h = 2166136261
    for ch in text:
        h ^= ord(ch)
        h = (h * 16777619) & MASK
    return h


class Rng:
    def __init__(self, seed):
        if isinstance(seed, str):
            seed = _hash32(seed)
        self.seed = int(seed) & MASK
        self._a = self.seed or 1

    def next(self):
        self._a = (self._a + 0x6D2B79F5) & MASK
        t = self._a
        t = (t ^ (t >> 15)) * (t | 1) & MASK
        t ^= (t + ((t ^ (t >> 7)) * (t | 61) & MASK)) & MASK
        return ((t ^ (t >> 14)) & MASK) / 4294967296.0

    def float(self, a=0.0, b=1.0):
        return a + (b - a) * self.next()

    def int(self, a, b):
        return int(self.float(a, b + 0.999999))

    def bool(self, p=0.5):
        return self.next() < p

    def pick(self, seq):
        return seq[min(len(seq) - 1, int(self.next() * len(seq)))]

    def spread(self, amount):
        return (self.next() * 2.0 - 1.0) * amount

    def magnitude(self):
        return 0.35 + 0.65 * (self.next() ** 1.6)


def clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def lerp(a, b, t):
    return a + (b - a) * t


def smoothstep(t):
    t = clamp(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def ease_in(t, power=2.0):
    return clamp(t, 0.0, 1.0) ** power
