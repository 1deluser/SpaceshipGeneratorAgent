"""Engine nacelles: three families x four models, built as lathed bodies."""

import math

from .hull import MAT_MAIN, MAT_PAINT, MAT_ACCENT, MAT_DARK, MAT_GLASS, MAT_GLOW
from .mesh import add, mul, translate
from .rng import Rng, lerp

TAU = math.pi * 2.0


# ------------------------------------------------------------------ primitives --
def lathe(mb, profile, length, radius, center, segments=22, mat=MAT_MAIN,
          smooth=True, cap_front=True, cap_back=True, flip=False):
    """profile: [(r_frac, y_frac)] with y in -0.5..0.5 (front = +0.5)."""
    rings = []
    for r_f, y_f in profile:
        ring = []
        for j in range(segments):
            a = (j / segments) * TAU
            r = radius * r_f
            ring.append((
                center[0] + math.cos(a) * r,
                center[1] + y_f * length,
                center[2] + math.sin(a) * r,
            ))
        rings.append(ring)
    verts = [v for ring in rings for v in ring]
    faces = []
    for i in range(len(rings) - 1):
        for j in range(segments):
            j2 = (j + 1) % segments
            a = i * segments + j
            b = i * segments + j2
            c = (i + 1) * segments + j2
            d = (i + 1) * segments + j
            faces.append((a, b, c, d) if not flip else (a, d, c, b))
    mb.add(verts, faces, mat=mat, smooth=smooth)

    if cap_front and profile[0][0] > 1e-4:
        mb.add_convex_fan(rings[0], mat=mat, smooth=smooth,
                          cap_center=(center[0], center[1] + profile[0][1] * length, center[2]))
    if cap_back and profile[-1][0] > 1e-4:
        mb.add_convex_fan(rings[-1], mat=mat, smooth=smooth,
                          cap_center=(center[0], center[1] + profile[-1][1] * length, center[2]))
    return rings


def torus(mb, center, major, minor, mat=MAT_DARK, seg_u=26, seg_v=8, tilt=0.0, flatten=1.0):
    grid = []
    for i in range(seg_u):
        u = (i / seg_u) * TAU
        cu, su = math.cos(u), math.sin(u)
        ring = []
        for j in range(seg_v):
            v = (j / seg_v) * TAU
            cv, sv = math.cos(v), math.sin(v)
            rr = major + minor * cv
            y = minor * sv * flatten
            # tilt around Z for style
            x = rr * cu
            z = rr * su
            ct, st = math.cos(tilt), math.sin(tilt)
            ring.append((center[0] + x * ct - z * st,
                         center[1] + y,
                         center[2] + x * st + z * ct))
        grid.append(ring)
    mb.add_quad_grid(grid, mat=mat, smooth=True, close_u=True, close_v=True)


def disc(mb, center, radius, mat=MAT_GLOW, segments=24, normal_y=-1.0, bulge=0.0):
    ring = []
    for j in range(segments):
        a = (j / segments) * TAU
        ring.append((center[0] + math.cos(a) * radius, center[1], center[2] + math.sin(a) * radius))
    mb.add_convex_fan(ring, mat=mat, smooth=False, flip=(normal_y < 0),
                      cap_center=(center[0], center[1] + bulge * radius, center[2]))


def ring_band(mb, center, radius, width, length, mat=MAT_PAINT, segments=22):
    prof = [(radius * 1.04, 0.5 * width / length),
            (radius * 1.04, -0.5 * width / length)]
    lathe(mb, prof, 1.0, 1.0, center, segments=segments, mat=mat, smooth=False,
          cap_front=True, cap_back=True)


# --------------------------------------------------------------------- engines --
def _linear(mb, c, L, R, mat_body, mat_trim, rng):
    body = [
        (0.62, 0.50), (0.86, 0.50), (0.98, 0.44), (0.98, 0.30),
        (0.90, 0.20), (0.94, 0.10), (1.00, 0.02), (0.98, -0.10),
        (0.92, -0.22), (0.86, -0.34), (0.82, -0.42), (0.88, -0.46),
        (0.74, -0.50),
    ]
    lathe(mb, body, L, R, c, segments=24, mat=mat_body)
    # intake lip + band
    ring_band(mb, translate(c, (0, 0.34 * L, 0)), R * 1.0, 0.05 * L, L, mat=mat_trim)
    ring_band(mb, translate(c, (0, -0.10 * L, 0)), R * 0.95, 0.05 * L, L, mat=mat_trim)
    # intake fan face
    disc(mb, (c[0], c[1] + 0.47 * L, c[2]), R * 0.84, mat=MAT_DARK, normal_y=-1.0)
    # exhaust
    disc(mb, (c[0], c[1] - 0.485 * L, c[2]), R * 0.62, mat=MAT_GLOW, normal_y=-1.0,
         bulge=-0.18)
    disc(mb, (c[0], c[1] - 0.44 * L, c[2]), R * 0.78, mat=MAT_DARK, normal_y=-1.0)
    # spine fin on top
    lathe(mb, [(0.0, 0.30), (0.10, 0.18), (0.10, -0.14), (0.0, -0.26)], L * 0.7, R * 0.5,
          (c[0], c[1], c[2] + R * 0.92), segments=4, mat=mat_trim, smooth=False)
    return (c[0], c[1] - 0.5 * L, c[2])


def _ion(mb, c, L, R, mat_body, mat_trim, rng):
    # slim core
    lathe(mb, [(0.0, 0.52), (0.34, 0.50), (0.42, 0.36), (0.42, -0.20),
               (0.30, -0.40), (0.0, -0.50)], L, R, c, segments=20, mat=mat_body)
    # two accelerator rings
    for k, y in enumerate((0.26, -0.02)):
        torus(mb, (c[0], c[1] + y * L, c[2]), R * (0.95 - 0.06 * k), R * 0.16,
              mat=mat_trim, seg_u=28, seg_v=8)
    # emissive inner ring at the exhaust
    torus(mb, (c[0], c[1] - 0.30 * L, c[2]), R * 0.62, R * 0.11, mat=MAT_GLOW, seg_u=24, seg_v=6)
    disc(mb, (c[0], c[1] - 0.36 * L, c[2]), R * 0.46, mat=MAT_GLOW, normal_y=-1.0)
    # intake cone
    lathe(mb, [(0.0, 0.62), (0.30, 0.48), (0.32, 0.40)], L, R, c, segments=18, mat=MAT_DARK)
    return (c[0], c[1] - 0.5 * L, c[2])


def _cluster(mb, c, L, R, mat_body, mat_trim, rng):
    pods = 3
    lathe(mb, [(0.0, 0.52), (0.62, 0.50), (0.78, 0.40), (0.80, -0.06),
               (0.72, -0.26), (0.0, -0.32)], L, R, c, segments=22, mat=mat_body)
    ring_band(mb, translate(c, (0, 0.42 * L, 0)), R * 0.8, 0.06 * L, L, mat=mat_trim)
    rears = []
    for i in range(pods):
        a = (i / pods) * TAU + math.pi * 0.5
        px = c[0] + math.cos(a) * R * 0.56
        pz = c[2] + math.sin(a) * R * 0.56
        pc = (px, c[1] - 0.24 * L, pz)
        lathe(mb, [(0.42, 0.30), (0.46, 0.24), (0.40, 0.02), (0.34, -0.16),
                   (0.40, -0.22), (0.32, -0.26)], L * 0.8, R * 0.62, pc,
              segments=14, mat=MAT_DARK)
        disc(mb, (px, pc[1] - 0.26 * L * 0.8, pz), R * 0.24, mat=MAT_GLOW, normal_y=-1.0)
        rears.append((px, pc[1] - 0.26 * L * 0.8, pz))
    return (c[0], c[1] - 0.34 * L, c[2])


FAMILIES = (_linear, _ion, _cluster)


def build_engine(mb, kind, model, center, length, radius, rng, body_mat=MAT_MAIN):
    """Appends one engine to mb, returns the exhaust point (for the flame)."""
    fn = FAMILIES[int(kind) % len(FAMILIES)]
    mats = [(MAT_MAIN, MAT_PAINT), (MAT_PAINT, MAT_DARK), (MAT_DARK, MAT_MAIN), (MAT_MAIN, MAT_ACCENT)]
    body, trim = mats[int(model) % len(mats)]
    if body_mat is not None:
        body = body_mat
    L = length * (1.0 + rng.spread(0.06))
    R = radius * (1.0 + rng.spread(0.08))
    if int(kind) % 3 == 2:
        R *= 0.92
    return fn(mb, center, L, R, body, trim, rng)
