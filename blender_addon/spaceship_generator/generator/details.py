"""Surface details: canopy, pipes, greebles, bumps and divots, antennas."""

import math

from .hull import MAT_MAIN, MAT_PAINT, MAT_ACCENT, MAT_DARK, MAT_GLASS, MAT_GLOW
from .mesh import normalize, cross, sub, add, mul, dot
from .rng import Rng, clamp, lerp

TAU = math.pi * 2.0


# -------------------------------------------------------------------- helpers --
def surface_frame(hull, t, theta):
    t = clamp(t, 0.0, 1.0)
    pos = hull.point(t, theta)
    tan = normalize(sub(hull.point(clamp(t + 0.01, 0, 1), theta),
                        hull.point(clamp(t - 0.01, 0, 1), theta)))
    nrm = hull.normal(t, theta)
    bi = cross(tan, nrm)
    return pos, tan, nrm, bi


def add_box(mb, center, axes, size, mat=MAT_DARK, smooth=False, bevel=0.0):
    ax, ay, az = axes
    sx, sy, sz = (size[0] * 0.5, size[1] * 0.5, size[2] * 0.5)
    corners = []
    for iz in (-1, 1):
        for iy in (-1, 1):
            for ix in (-1, 1):
                p = add(center, add(mul(ax, ix * sx), add(mul(ay, iy * sy), mul(az, iz * sz))))
                corners.append(p)
    # index = iz*4 + iy*2 + ix-ish
    c = corners
    faces = [
        (0, 1, 3, 2),  # -z
        (4, 6, 7, 5),  # +z
        (0, 4, 5, 1),  # -y
        (2, 3, 7, 6),  # +y
        (0, 2, 6, 4),  # -x
        (1, 5, 7, 3),  # +x
    ]
    mb.add(c, faces, mat=mat, smooth=smooth)


def add_tube(mb, path, radius, mat=MAT_DARK, segments=10, cap=True, smooth=True):
    rings = []
    n = len(path)
    if n < 2:
        return
    prev_bi = None
    for i, pt in enumerate(path):
        if i == 0:
            tangent = normalize(sub(path[1], path[0]))
        elif i == n - 1:
            tangent = normalize(sub(path[-1], path[-2]))
        else:
            tangent = normalize(sub(path[i + 1], path[i - 1]))
        if prev_bi is None:
            ref = (0.0, 0.0, 1.0) if abs(tangent[2]) < 0.9 else (1.0, 0.0, 0.0)
            bi = normalize(cross(tangent, ref))
        else:
            bi = normalize(sub(prev_bi, mul(tangent, dot(prev_bi, tangent))))
        prev_bi = bi
        up = cross(tangent, bi)
        ring = []
        for j in range(segments):
            a = (j / segments) * TAU
            ring.append(add(pt, add(mul(bi, math.cos(a) * radius), mul(up, math.sin(a) * radius))))
        rings.append(ring)
    verts = [v for ring in rings for v in ring]
    faces = []
    for i in range(len(rings) - 1):
        for j in range(segments):
            j2 = (j + 1) % segments
            faces.append((i * segments + j, i * segments + j2,
                          (i + 1) * segments + j2, (i + 1) * segments + j))
    mb.add(verts, faces, mat=mat, smooth=smooth)
    if cap:
        mb.add_convex_fan(rings[0], mat=mat, smooth=smooth, flip=True)
        mb.add_convex_fan(rings[-1], mat=mat, smooth=smooth, flip=False)


def add_dome(mb, center, axes, radius, mat=MAT_MAIN, rings=5, segments=12, flat=0.55,
             smooth=True, cap=True):
    ax, ay, az = axes
    grid = []
    for i in range(rings + 1):
        u = i / rings
        ang = (math.pi * 0.5) * u
        rr = math.cos(ang) * radius
        hh = math.sin(ang) * radius * flat
        row = []
        for j in range(segments):
            a = (j / segments) * TAU
            row.append(add(center, add(mul(ax, math.cos(a) * rr), add(mul(ay, math.sin(a) * rr), mul(az, hh)))))
        grid.append(row)
    verts = [v for row in grid for v in row]
    faces = []
    for i in range(rings):
        for j in range(segments):
            j2 = (j + 1) % segments
            faces.append((i * segments + j, i * segments + j2,
                          (i + 1) * segments + j2, (i + 1) * segments + j))
    mb.add(verts, faces, mat=mat, smooth=smooth)
    if cap:
        mb.add_convex_fan(grid[-1], mat=mat, smooth=smooth, flip=False)


# --------------------------------------------------------------------- canopy --
def add_canopy(mb, hull, p, rng):
    t = 0.215 + rng.float(0.0, 0.05)
    pos, tan, nrm, bi = surface_frame(hull, t, math.pi * 0.5)
    cs = float(getattr(p, 'canopy_scale', 1.0))
    W = hull.HW * (0.44 + rng.float(0.0, 0.08)) * cs
    H = hull.HH * (0.30 + rng.float(0.0, 0.06)) * cs
    Lc = hull.L * 0.115 * cs
    rows, cols = 10, 14

    def patch(w_scale, h_scale, lift, mat, smooth=True):
        grid = []
        for i in range(rows + 1):
            u = i / rows
            bulge = math.sin(math.pi * u) ** 0.6
            w = W * w_scale * bulge
            h = H * h_scale * (math.sin(math.pi * u) ** 0.8)
            centre = add(pos, mul(tan, (0.5 - u) * Lc))
            row = []
            for j in range(cols + 1):
                a = math.pi * (j / cols)
                row.append(add(centre, add(mul(bi, math.cos(a) * w),
                                           mul(nrm, math.sin(a) * h - 0.002 + lift))))
            grid.append(row)
        verts = [v for row in grid for v in row]
        faces = []
        for i in range(rows):
            for j in range(cols):
                a = i * (cols + 1) + j
                faces.append((a, a + 1, a + cols + 2, a + cols + 1))
        mb.add(verts, faces, mat=mat, smooth=smooth)

    patch(1.18, 0.06, 0.004, MAT_DARK, smooth=True)   # gasket ring around the glass
    patch(1.0, 1.0, 0.008, MAT_GLASS)                 # canopy glass dome
    # small hinge fairing behind the canopy
    back = add(add(pos, mul(tan, -Lc * 0.52)), mul(nrm, 0.002))
    add_box(mb, add(back, mul(tan, -Lc * 0.08)), (tan, bi, nrm),
            (Lc * 0.16, W * 0.7, hull.HH * 0.05), mat=MAT_PAINT)


# ---------------------------------------------------------------------- pipes --
def add_pipes(mb, hull, p, rng):
    amount = int(p.pipes_amount)
    if amount <= 0:
        return
    radius = float(p.pipes_radius) * hull.HW * 0.02 + 0.004
    for i in range(amount):
        for sign in ((1, -1) if rng.bool(0.45) else (1,)):
            t0 = 0.3 + rng.float(0.0, 0.3)
            length = float(p.pipes_length) * (0.35 + rng.float(0.0, 0.55))
            theta = (0.55 + rng.float(0.0, 0.9)) * (1 if sign > 0 else -1)
            if rng.bool(0.4):
                theta = math.pi * 0.5 + rng.spread(0.7)
            steps = 10
            path = []
            for k in range(steps):
                u = k / (steps - 1)
                t = clamp(t0 + u * length, 0.05, 0.95)
                th = theta + math.sin(u * math.pi) * rng.spread(0.12)
                base = hull.point(t, th)
                nrm = hull.normal(t, th)
                path.append(add(base, mul(nrm, radius * 0.55)))
            mat = [MAT_DARK, MAT_ACCENT, MAT_MAIN][rng.int(0, 2)]
            add_tube(mb, path, radius, mat=mat, segments=8)


# ------------------------------------------------------------------- greebles --
def add_panels(mb, hull, p, rng):
    count = int(float(p.panels_amount) * 7 * (1.0 if not p.disable_details else 0))
    for i in range(count):
        t = rng.float(0.1, 0.9)
        theta = rng.float(0.0, TAU)
        scale = float(p.panels_scale) * rng.float(0.6, 1.4 * (0.5 + float(p.panels_random)))
        dt = min(0.12, 0.03 + 0.05 * scale)
        dth = min(0.9, 0.14 + 0.28 * scale)
        rows, cols = 3, 3
        grid = []
        for r in range(rows + 1):
            row = []
            tt = clamp(t + (r / rows - 0.5) * dt, 0.02, 0.98)
            for c in range(cols + 1):
                th = theta + (c / cols - 0.5) * dth
                row.append(hull.point(tt, th, offset=0.005))
            grid.append(row)
        mat = MAT_PAINT if rng.bool(0.55) else (MAT_DARK if rng.bool(0.6) else MAT_ACCENT)
        mb.add_quad_grid(grid, mat=mat, smooth=True)


def add_greebles(mb, hull, p, rng):
    count = int(p.greeble_amount * 18)
    if count <= 0:
        return
    scale = float(p.greeble_scale)
    for i in range(count):
        t = rng.float(0.1, 0.86)
        theta = rng.float(0.0, TAU)
        # avoid the belly centre so ships read cleanly from below too
        pos, tan, nrm, bi = surface_frame(hull, t, theta)
        unit = min(hull.HW, hull.HH) * 0.045 * scale
        sx = unit * rng.float(0.5, 1.9)
        sy = unit * rng.float(0.8, 3.2)
        sz = unit * rng.float(0.25, 0.9)
        centre = add(pos, mul(nrm, sz * 0.32))
        kind = rng.float(0.0, 1.0)
        mat = MAT_DARK if rng.bool(0.55) else (MAT_PAINT if rng.bool(0.5) else MAT_ACCENT)
        if kind < 0.55:
            add_box(mb, centre, (tan, bi, nrm), (sx, sy, sz), mat=mat)
        elif kind < 0.8:
            add_tube(mb, [add(pos, mul(tan, sy * 0.6)), add(pos, mul(tan, -sy * 0.6))],
                     sx * 0.36, mat=mat, segments=6)
        else:
            add_dome(mb, add(pos, mul(nrm, -sz * 0.1)), (tan, bi, nrm), sx * 0.8,
                     mat=mat, rings=3, segments=8, flat=0.5)


# ------------------------------------------------------------ bumps & divots --
def add_bumps(mb, hull, p, rng, count, bump=True):
    rand = float(getattr(p, 'bool_random', 0.5))
    for i in range(count):
        # randomness pushes the blisters away from an even grid and varies sizes
        t = rng.float(0.08, 0.9)
        theta = rng.float(0.0, TAU)
        if rand > 0.001:
            t = min(0.95, max(0.05, t + rng.spread(0.18 * rand)))
        pos, tan, nrm, bi = surface_frame(hull, t, theta)
        unit = min(hull.HW, hull.HH) * 0.05 * float(p.bool_scale) * (0.75 + 0.55 * rand)
        if bump:
            r = unit * rng.float(0.5, 1.0 + 0.9 * rand)
            add_dome(mb, add(pos, mul(nrm, -r * 0.15)), (tan, bi, nrm), r,
                     mat=MAT_MAIN if rng.bool(0.6) else MAT_PAINT, rings=3, segments=10, flat=0.85)
        else:
            r = unit * rng.float(0.45, 0.9 + 0.8 * rand)
            # crater: dark disc + raised rim
            ring = []
            seg = 12
            for j in range(seg):
                a = (j / seg) * TAU
                ring.append(add(pos, add(mul(tan, math.cos(a) * r), mul(bi, math.sin(a) * r))))
            mb.add_convex_fan(ring, mat=MAT_DARK, smooth=False, flip=False,
                              cap_center=add(pos, mul(nrm, -r * 0.25)))
            torus_ring(mb, pos, nrm, tan, bi, r * 1.02, r * 0.26, mat=MAT_PAINT)


def torus_ring(mb, center, nrm, ax, ay, major, minor, mat=MAT_PAINT, seg_u=14, seg_v=6):
    grid = []
    for i in range(seg_u):
        u = (i / seg_u) * TAU
        cu, su = math.cos(u), math.sin(u)
        ring = []
        for j in range(seg_v):
            v = (j / seg_v) * TAU
            rr = major + minor * math.cos(v)
            ring.append(add(center, add(mul(ax, rr * cu), add(mul(ay, rr * su), mul(nrm, minor * math.sin(v))))))
        grid.append(ring)
    mb.add_quad_grid(grid, mat=mat, smooth=True, close_u=True, close_v=True)


# ------------------------------------------------------------------- antennas --
def add_antennas(mb, hull, p, rng, count):
    for i in range(count):
        t = rng.float(0.3, 0.72)
        theta = math.pi * 0.5 + rng.spread(0.5)
        pos, tan, nrm, bi = surface_frame(hull, t, theta)
        h = hull.L * rng.float(0.05, 0.12)
        base = add(pos, mul(nrm, -0.002))
        tip = add(base, mul(nrm, h))
        add_tube(mb, [base, add(base, mul(nrm, h * 0.5)), tip], hull.HW * 0.014,
                 mat=MAT_DARK, segments=6)
        # small dish
        add_dome(mb, add(tip, mul(nrm, -0.004)), (tan, bi, nrm), hull.HW * 0.045,
                 mat=MAT_PAINT, rings=3, segments=10, flat=0.5)
