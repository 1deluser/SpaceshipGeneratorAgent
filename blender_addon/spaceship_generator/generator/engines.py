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
def _linear(mb, c, L, R, mat_body, mat_trim, rng, model=0):
    model = int(model) % 4
    seg = (24, 20, 28, 22)[model]
    L = L * (1.0, 1.16, 0.86, 1.06)[model]
    R = R * (1.0, 0.94, 1.06, 1.0)[model]
    body = [
        (0.62, 0.50), (0.86, 0.50), (0.98, 0.44), (0.98, 0.30),
        (0.90, 0.20), (0.94, 0.10), (1.00, 0.02), (0.98, -0.10),
        (0.92, -0.22), (0.86, -0.34), (0.82, -0.42), (0.88, -0.46),
        (0.74, -0.50),
    ]
    lathe(mb, body, L, R, c, segments=seg, mat=mat_body)
    # intake lip + bands (the model changes how many bands and where)
    if model == 2:
        ring_band(mb, translate(c, (0, 0.34 * L, 0)), R * 1.0, 0.07 * L, L, mat=mat_trim)
    else:
        ring_band(mb, translate(c, (0, 0.34 * L, 0)), R * 1.0, 0.05 * L, L, mat=mat_trim)
        ring_band(mb, translate(c, (0, -0.10 * L, 0)), R * 0.95, 0.05 * L, L, mat=mat_trim)
        if model == 1:
            ring_band(mb, translate(c, (0, 0.16 * L, 0)), R * 0.99, 0.03 * L, L, mat=mat_trim)
    if model == 3:
        # four external struts over the body
        for k in range(4):
            a = (k / 4.0) * TAU + math.pi * 0.25
            sx, sz = math.cos(a) * R * 0.72, math.sin(a) * R * 0.72
            lathe(mb, [(0.0, 0.36), (0.16, 0.30), (0.16, -0.34), (0.0, -0.40)],
                  L * 0.9, R * 0.30, (c[0] + sx, c[1], c[2] + sz), segments=6,
                  mat=mat_trim, smooth=False)
    # intake fan face
    disc(mb, (c[0], c[1] + 0.47 * L, c[2]), R * 0.84, mat=MAT_DARK, normal_y=-1.0)
    # exhaust
    disc(mb, (c[0], c[1] - 0.485 * L, c[2]), R * 0.62, mat=MAT_GLOW, normal_y=-1.0,
         bulge=-0.18)
    disc(mb, (c[0], c[1] - 0.44 * L, c[2]), R * 0.78, mat=MAT_DARK, normal_y=-1.0)
    # spine fin on top (dropped by model 2)
    if model != 2:
        fin_h = (0.92, 1.15, 0.92, 0.80)[model]
        lathe(mb, [(0.0, 0.30), (0.10, 0.18), (0.10, -0.14), (0.0, -0.26)], L * 0.7, R * 0.5,
              (c[0], c[1], c[2] + R * fin_h), segments=4, mat=mat_trim, smooth=False)
    return (c[0], c[1] - 0.5 * L, c[2])


def _ion(mb, c, L, R, mat_body, mat_trim, rng, model=0):
    model = int(model) % 4
    core = (0.42, 0.36, 0.50, 0.38)[model]
    seg = (20, 26, 16, 24)[model]
    # slim core
    lathe(mb, [(0.0, 0.52), (0.34, 0.50), (core, 0.36), (core, -0.20),
               (0.30, -0.40), (0.0, -0.50)], L, R, c, segments=seg, mat=mat_body)
    # accelerator rings: the model changes how many and how fat
    ys = ((0.26, -0.02), (0.32, 0.12, -0.10), (0.18,), (0.30, 0.02, -0.16))[model]
    minor = (0.16, 0.13, 0.20, 0.14)[model]
    for k, y in enumerate(ys):
        torus(mb, (c[0], c[1] + y * L, c[2]), R * (0.95 - 0.06 * k), R * minor,
              mat=mat_trim, seg_u=28, seg_v=8)
    if model == 1:                       # outer cage of four thin struts
        for k in range(4):
            a = (k / 4.0) * TAU
            lathe(mb, [(0.0, 0.46), (0.05, 0.40), (0.05, -0.44), (0.0, -0.48)],
                  L, R * 1.25, (c[0] + math.cos(a) * R * 1.1, c[1], c[2] + math.sin(a) * R * 1.1),
                  segments=5, mat=mat_trim, smooth=False)
    if model == 3:                       # four radial blades
        for k in range(4):
            a = (k / 4.0) * TAU + math.pi * 0.25
            lathe(mb, [(0.0, 0.10), (0.22, 0.06), (0.22, -0.06), (0.0, -0.10)],
                  L * 0.5, R * 1.0, (c[0] + math.cos(a) * R * 1.05, c[1], c[2] + math.sin(a) * R * 1.05),
                  segments=4, mat=_mat_dark_safe(mat_body), smooth=False)
    # emissive inner ring at the exhaust
    torus(mb, (c[0], c[1] - 0.30 * L, c[2]), R * 0.62, R * 0.11, mat=MAT_GLOW, seg_u=24, seg_v=6)
    disc(mb, (c[0], c[1] - 0.36 * L, c[2]), R * 0.46, mat=MAT_GLOW, normal_y=-1.0)
    # intake cone
    lathe(mb, [(0.0, 0.62), (0.30, 0.48), (0.32, 0.40)], L, R, c, segments=18, mat=MAT_DARK)
    return (c[0], c[1] - 0.5 * L, c[2])


def _cluster(mb, c, L, R, mat_body, mat_trim, rng, model=0):
    model = int(model) % 4
    pods = (3, 4, 3, 5)[model]
    pod_scale = (1.0, 0.88, 1.18, 0.80)[model]
    L = L * (1.0, 1.0, 0.92, 1.08)[model]
    lathe(mb, [(0.0, 0.52), (0.62, 0.50), (0.78, 0.40), (0.80, -0.06),
               (0.72, -0.26), (0.0, -0.32)], L, R, c, segments=(22, 26, 18, 24)[model],
          mat=mat_body)
    ring_band(mb, translate(c, (0, 0.42 * L, 0)), R * 0.8, 0.06 * L, L, mat=mat_trim)
    rears = []
    for i in range(pods):
        a = (i / pods) * TAU + math.pi * 0.5
        px = c[0] + math.cos(a) * R * 0.56
        pz = c[2] + math.sin(a) * R * 0.56
        pc = (px, c[1] - 0.24 * L, pz)
        lathe(mb, [(0.42, 0.30), (0.46, 0.24), (0.40, 0.02), (0.34, -0.16),
                   (0.40, -0.22), (0.32, -0.26)], L * 0.8, R * 0.62 * pod_scale, pc,
              segments=(14, 12, 16, 10)[model], mat=MAT_DARK)
        disc(mb, (px, pc[1] - 0.26 * L * 0.8, pz), R * 0.24 * pod_scale, mat=MAT_GLOW,
             normal_y=-1.0)
        rears.append((px, pc[1] - 0.26 * L * 0.8, pz))
    return (c[0], c[1] - 0.34 * L, c[2])


def _ring(mb, c, L, R, mat_body, mat_trim, rng, model=0):
    """Warp ring: a big torus on thin spokes around a slim core (researched)."""
    model = int(model) % 4
    seg = (18, 24, 14, 20)[model]
    core_r = (0.30, 0.24, 0.36, 0.28)[model]
    lathe(mb, [(0.0, 0.5), (core_r, 0.42), (core_r, -0.42), (0.0, -0.5)], L, R, c,
          segments=seg, mat=mat_body)
    major = R * (1.55, 1.9, 1.35, 1.7)[model]
    minor = R * (0.13, 0.10, 0.16, 0.11)[model]
    ring_c = (c[0], c[1] - 0.02 * L, c[2])
    torus(mb, ring_c, major, minor, mat=mat_trim, seg_u=30, seg_v=8)
    torus(mb, ring_c, major, minor * 0.45, mat=MAT_GLOW, seg_u=30, seg_v=6,
          flatten=0.6)
    spokes = (3, 4, 3, 6)[model]
    for k in range(spokes):
        a = (k / float(spokes)) * TAU
        dx, dz = math.cos(a), math.sin(a)
        p0 = (c[0] + dx * R * core_r * 0.9, c[1] - 0.02 * L, c[2] + dz * R * core_r * 0.9)
        p1 = (c[0] + dx * major, c[1] - 0.02 * L, c[2] + dz * major)
        # thin spoke as a stretched lathe
        mid = ((p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5, (p0[2] + p1[2]) * 0.5)
        lathe(mb, [(0.0, 0.5), (1.0, 0.35), (1.0, -0.35), (0.0, -0.5)],
              major, max(0.004, R * 0.05), mid, segments=6, mat=mat_trim)
    disc(mb, (c[0], c[1] - 0.5 * L, c[2]), R * core_r * 0.85, mat=MAT_GLOW,
         normal_y=-1.0, bulge=-0.2)
    return (c[0], c[1] - 0.5 * L, c[2])


FAMILIES = (_linear, _ion, _cluster, _ring)


def _mat_dark_safe(mat):
    """Blade material: never the same as the body, so the shape reads."""
    return MAT_DARK if int(mat) != MAT_DARK else MAT_ACCENT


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
    variant = int(model) % 8
    if int(kind) % len(FAMILIES) == 3:
        # the warp ring is a wide, flat assembly: keep it from dwarfing the hull
        R *= 0.72
    rear = fn(mb, center, L, R, body, trim, rng, variant % 4)
    if variant == 4:
        # twin nozzle tail
        for sgn in (-1.0, 1.0):
            off = (center[0] + sgn * R * 0.44, rear[1] + 0.012 * L, center[2])
            disc(mb, off, R * 0.34, mat=MAT_GLOW, normal_y=-1.0, bulge=-0.12)
            torus(mb, off, R * 0.40, R * 0.07, mat=MAT_DARK, seg_u=16, seg_v=6)
        torus(mb, (center[0], rear[1] + 0.05 * L, center[2]), R * 0.92, R * 0.06,
              mat=trim, seg_u=24, seg_v=6)
    elif variant == 5:
        # long neck with three thin collars
        for k in range(3):
            y = center[1] + (0.10 - 0.22 * k) * L
            torus(mb, (center[0], y, center[2]), R * (0.80 - 0.10 * k), R * 0.055,
                  mat=trim, seg_u=22, seg_v=6)
        lathe(mb, [(0.0, 0.5), (0.55, 0.42), (0.55, -0.30), (0.28, -0.5)],
              L * 1.35, R * 0.55, (center[0], center[1] + 0.18 * L, center[2]),
              segments=18, mat=body)
        disc(mb, (center[0], center[1] + 0.72 * L, center[2]), R * 0.30,
             mat=MAT_GLOW, normal_y=1.0)
    elif variant == 6:
        # triple-nozzle tail with dorsal fins
        for sgn in (-1.0, 0.0, 1.0):
            off = (center[0] + sgn * R * 0.52, rear[1] + 0.02 * L, center[2])
            disc(mb, off, R * 0.26, mat=MAT_GLOW, normal_y=-1.0, bulge=-0.1)
            torus(mb, off, R * 0.30, R * 0.05, mat=MAT_DARK, seg_u=14, seg_v=5)
        for sgn in (-1.0, 1.0):
            lathe(mb, [(0.0, 0.34), (0.10, 0.20), (0.10, -0.16), (0.0, -0.28)],
                  L * 0.62, R * 0.42, (center[0] + sgn * R * 0.95, center[1], center[2]),
                  segments=4, mat=trim, smooth=False)
    elif variant == 7:
        # armoured cowl: hex plate ring + heavy clamp band
        for k in range(6):
            a = (k / 6.0) * TAU
            c = (center[0] + math.cos(a) * R * 0.86, center[1] + 0.06 * L,
                 center[2] + math.sin(a) * R * 0.86)
            lathe(mb, [(0.0, 0.30), (0.55, 0.22), (0.55, -0.22), (0.0, -0.30)],
                  L * 0.22, R * 0.34, c, segments=6, mat=trim, smooth=False)
        torus(mb, (center[0], center[1] - 0.06 * L, center[2]), R * 1.02, R * 0.10,
              mat=MAT_DARK, seg_u=26, seg_v=6)
        torus(mb, (center[0], center[1] + 0.20 * L, center[2]), R * 0.98, R * 0.05,
              mat=trim, seg_u=26, seg_v=6)
    return rear
