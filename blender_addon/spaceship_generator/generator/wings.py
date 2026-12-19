"""Aerodynamic wings: NACA-ish sections lofted outboard."""

import math

from .hull import MAT_MAIN, MAT_PAINT, MAT_ACCENT, MAT_DARK
from .mesh import rotate_y, translate, add, mul
from .rng import Rng, lerp, smoothstep


def clamp01(x):
    return 0.0 if x < 0 else (1.0 if x > 1 else x)


def _ring_profile(profile_n):
    xs = []
    for i in range(profile_n + 1):
        xs.append((i / profile_n) ** 0.86)
    return xs


def wing_rings(span, chord, sweep=33.0, dihedral=4.0, thickness=0.14,
               chord_ratio=0.42, seed=1, sections=8, profile_n=7,
               winglet=0.0, camber=0.02, root_glove=0.55):
    """Returns (rings, ring_u) in wing-local space: span +X, chord +Y, up +Z."""
    rng = Rng(int(seed) * 104729 + 17)
    sweep = sweep + rng.spread(6.0)
    dihedral = dihedral + rng.spread(3.0)
    chord_ratio = chord_ratio * (1.0 + rng.spread(0.18))
    tip_rake = rng.spread(0.12)
    xs = _ring_profile(profile_n)

    dih = math.radians(dihedral)
    cos_d, sin_d = math.cos(dih), math.sin(dih)
    sweep_slope = math.tan(math.radians(max(-80.0, min(80.0, sweep))))

    rings = []
    ring_u = []
    for s in range(sections + 1):
        u = s / sections
        chord_u = chord * lerp(1.0, chord_ratio, u ** 0.85)
        # root glove: a fairing-thick section at the hull junction, so the wing
        # grows out of the hull instead of being a sheet pushed into it
        glove = 1.0 + root_glove * max(0.0, 1.0 - u / 0.30) ** 1.6
        chord_u *= 1.0 + 0.10 * (glove - 1.0)
        thick = thickness * 1.55 * lerp(1.0, 0.42, u ** 1.4) * chord_u * glove
        chord_u *= lerp(1.0, 0.70, smoothstep(clamp01((u - 0.80) / 0.20)))
        le_y = chord_u * 0.5 - sweep_slope * span * u + tip_rake * span * u * u
        span_pos = span * u
        base_x = cos_d * span_pos
        base_z = sin_d * span_pos + winglet * span * (u ** 3.4)
        twist = (rng.spread(0.5) * u + 0.01) * 0.35
        camber_c = camber * chord_u

        ring = []
        # upper surface: leading edge -> trailing edge
        for i in range(profile_n + 1):
            x = xs[i]
            t = 5.0 * thick * (0.2969 * math.sqrt(x) - 0.126 * x - 0.3516 * x * x + 0.2843 * x ** 3 - 0.1015 * x ** 4)
            cam = camber_c * math.sin(math.pi * (x ** 0.9))
            up = cam + t + math.sin(twist) * (-x * chord_u)
            ring.append((
                base_x - sin_d * up,
                le_y - x * chord_u,
                base_z + cos_d * up,
            ))
        # lower surface: trailing edge -> leading edge
        for i in range(profile_n - 1, 0, -1):
            x = xs[i]
            t = 5.0 * thick * (0.2969 * math.sqrt(x) - 0.126 * x - 0.3516 * x * x + 0.2843 * x ** 3 - 0.1015 * x ** 4)
            cam = camber_c * math.sin(math.pi * (x ** 0.9))
            up = cam - t * 0.86 + math.sin(twist) * (-x * chord_u)
            ring.append((
                base_x - sin_d * up,
                le_y - x * chord_u,
                base_z + cos_d * up,
            ))
        rings.append(ring)
        ring_u.append(u)
    return rings, ring_u


# Wing planforms researched from real sci-fi hard-surface art: the sweep,
# taper and tip treatment are what make a wing read as "delta" or "scythe".
SHAPE_PROFILES = {
    'DELTA': dict(sweep=52.0, chord_ratio=0.24, thickness=0.09, camber=0.010, winglet=0.0),
    'SWEPT': dict(sweep=34.0, chord_ratio=0.40, thickness=0.11, camber=0.020, winglet=0.0),
    'STRAIGHT': dict(sweep=2.0, chord_ratio=0.88, thickness=0.12, camber=0.015, winglet=0.0),
    'ELLIPTICAL': dict(sweep=16.0, chord_ratio=0.58, thickness=0.13, camber=0.030, winglet=0.05),
    'FORWARD': dict(sweep=-32.0, chord_ratio=0.38, thickness=0.10, camber=0.020, winglet=0.0),
    'SCYTHE': dict(sweep=64.0, chord_ratio=0.15, thickness=0.08, camber=0.010, winglet=0.13),
    'BAT': dict(sweep=44.0, chord_ratio=0.30, thickness=0.075, camber=0.008, winglet=0.02),
    'LAMBDA': dict(sweep=58.0, chord_ratio=0.22, thickness=0.10, camber=0.012, winglet=0.0),
}


def shape_profile(shape, base=None):
    """Planform parameters for a wing shape name (unknown names fall back)."""
    prof = dict(SHAPE_PROFILES.get(str(shape).upper(), SHAPE_PROFILES['SWEPT']))
    if base:
        for k, v in base.items():
            prof.setdefault(k, v)
    return prof


def add_wing(mb, span, chord, root_inset=0.0, attach_y=0.0, attach_z=0.0,
             roll=0.0, paint_from=0.66, **kwargs):
    rings, ring_u = wing_rings(span, chord, **kwargs)
    n = len(rings[0])
    off = len(mb.verts)

    # transform every ring: root offset -> roll around Y (ship axis) -> place
    placed = []
    for ring in rings:
        out = []
        for p in ring:
            p = translate(p, (root_inset, 0.0, 0.0))
            p = rotate_y(p, roll)
            out.append(translate(p, (0.0, attach_y, attach_z)))
        placed.append(out)

    verts = [v for ring in placed for v in ring]
    mb.verts.extend(verts)

    for i in range(len(placed) - 1):
        u_mid = 0.5 * (ring_u[i] + ring_u[i + 1])
        mat = MAT_PAINT if u_mid > paint_from else MAT_MAIN
        for j in range(n):
            j2 = (j + 1) % n
            a = off + i * n + j
            b = off + i * n + j2
            c = off + (i + 1) * n + j2
            d = off + (i + 1) * n + j
            mb.faces.append((a, b, c, d))
            mb.mats.append(mat)
            mb.smooth.append(True)

    # caps
    mb.add_convex_fan(placed[0], mat=MAT_MAIN, smooth=True, flip=True)
    mb.add_convex_fan(placed[-1], mat=MAT_PAINT, smooth=True, flip=False)


def wing_angles(count, base_deg, x_shape):
    base = math.radians(base_deg)
    if count <= 0:
        return []
    if x_shape:
        return [base + i * 2.0 * math.pi / count for i in range(count)]
    step = math.radians(16.0) if count > 1 else 0.0
    return [base + (i - (count - 1) * 0.5) * step for i in range(count)]


def add_wing_set(mb, *, count, base_angle, x_shape, span, chord, root_inset,
                 attach_y, attach_z, paint_from=0.66, **kwargs):
    for ang in wing_angles(count, base_angle, x_shape):
        add_wing(mb, span, chord, root_inset=root_inset, attach_y=attach_y,
                 attach_z=attach_z, roll=ang, paint_from=paint_from, **kwargs)


def transform_hint(verts, fn):
    return [fn(v) for v in verts]


__all__ = ['wing_rings', 'add_wing', 'add_wing_set', 'wing_angles', 'transform_hint',
           'MAT_MAIN', 'MAT_PAINT', 'MAT_ACCENT', 'MAT_DARK', 'add', 'mul']
