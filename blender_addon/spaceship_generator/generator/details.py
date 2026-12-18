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


# ------------------------------------------------------------------- symmetry --
def mirror_begin(mb):
    """Remember where a detail starts so it can be mirrored afterwards."""
    return (len(mb.verts), len(mb.faces))


def mirror_end(mb, mark_, p, hull, centred_tol=0.05):
    """Copy the detail to the other side of the ship (X mirror).

    Parts that straddle the centreline (canopy, dorsal strips) are skipped so we
    never double the geometry in place.
    """
    if not bool(getattr(p, 'mirror_details', True)):
        return
    v0, f0 = mark_
    xs = [abs(mb.verts[i][0]) for i in range(v0, len(mb.verts))]
    if not xs:
        return
    if min(xs) < hull.HW * centred_tol:
        return
    mb.mirror_from(v0, f0)


# --------------------------------------------------------------------- canopy --
def add_canopy(mb, hull, p, rng):
    shape = str(getattr(p, 'canopy_shape', 'BUBBLE')).upper()
    count = max(0, min(6, int(getattr(p, 'canopy_count', 1))))
    if count <= 0:
        return
    cs = float(getattr(p, 'canopy_scale', 1.0))
    stations = [0.215, 0.44, 0.60, 0.33, 0.70, 0.50][:count]
    for idx, station in enumerate(stations):
        t = station + rng.float(0.0, 0.03)
        pos, tan, nrm, bi = surface_frame(hull, t, math.pi * 0.5)
        W = hull.HW * (0.44 + rng.float(0.0, 0.08)) * cs
        H = hull.HH * (0.30 + rng.float(0.0, 0.06)) * cs
        Lc = hull.L * 0.115 * cs
        if shape == 'SLIT':
            W *= 0.92
            H *= 0.42
            Lc *= 1.35
        elif shape == 'BRIDGE':
            W *= 0.78
            H *= 0.82
            Lc *= 0.85
        rows, cols = 10, 14

        def patch(w_scale, h_scale, lift, mat, smooth=True, power=0.8):
            grid = []
            for i in range(rows + 1):
                u = i / rows
                bulge = math.sin(math.pi * u) ** 0.6
                w = W * w_scale * bulge
                if shape == 'BRIDGE':
                    h = H * h_scale * (math.sin(math.pi * u) ** 0.25) * 0.9
                else:
                    h = H * h_scale * (math.sin(math.pi * u) ** power)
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

        if shape == 'BRIDGE':
            # boxy bridge: armoured shell with a wide glass band
            add_box(mb, add(pos, mul(nrm, H * 0.35)), (tan, bi, nrm),
                    (Lc * 1.05, W * 1.9, H * 1.1), mat=MAT_MAIN, bevel=0.25)
            patch(0.92, 0.34, H * 0.62, MAT_GLASS)
            add_box(mb, add(pos, mul(nrm, H * 1.02)), (tan, bi, nrm),
                    (Lc * 0.5, W * 1.2, H * 0.16), mat=MAT_DARK)
        else:
            patch(1.18, 0.06, 0.004, MAT_DARK, smooth=True)   # gasket ring
            patch(1.0, 1.0, 0.008, MAT_GLASS)                 # canopy glass
        back = add(add(pos, mul(tan, -Lc * 0.52)), mul(nrm, 0.002))
        add_box(mb, add(back, mul(tan, -Lc * 0.08)), (tan, bi, nrm),
                (Lc * 0.16, W * 0.7, hull.HH * 0.05), mat=MAT_PAINT)


# -------------------------------------------------------------------- windows --
def add_vent(mb, hull, rng, t, theta, half_len, half_wid, rows=3, mat=MAT_DARK,
             depth=1.0):
    """A louvered ventilation grille pressed onto the hull."""
    pos, tan, nrm, bi = surface_frame(hull, t, theta)
    half_len = max(0.01, half_len) * rng.float(0.85, 1.25)
    half_wid = max(0.01, half_wid) * rng.float(0.85, 1.25)
    # recessed backing plate
    add_box(mb, add(pos, mul(nrm, -0.004)), (tan, bi, nrm),
            (half_len * 2.0, half_wid * 2.0, 0.012), mat=mat)
    rows = max(1, int(rows))
    for r in range(rows):
        u = (r + 0.5) / rows
        off = (u - 0.5) * 2.0 * half_wid * 0.86
        lift = 0.006 + 0.010 * float(depth)
        add_box(mb, add(add(pos, mul(bi, off)), mul(nrm, lift)), (tan, bi, nrm),
                (half_len * 1.82, half_wid * 2.0 / rows * 0.62, 0.014 * float(depth)),
                mat=MAT_PAINT)
    # side rails
    for sgn in (-1.0, 1.0):
        add_box(mb, add(add(pos, mul(bi, sgn * half_wid * 0.96)), mul(nrm, 0.006)),
                (tan, bi, nrm), (half_len * 2.05, half_wid * 0.10, 0.016), mat=mat)


def add_vents(mb, hull, p, rng):
    count = max(0, min(60, int(getattr(p, 'vent_count', 0))))
    if count <= 0:
        return
    vscale = max(0.05, float(getattr(p, 'vent_scale', 1.0)))
    unit = min(hull.HW, hull.HH)
    for i in range(count):
        t = rng.float(0.18, 0.86)
        side = 1.0 if rng.bool(0.6) else -1.0
        theta = side * rng.float(0.15, 1.15)
        if rng.bool(0.2):
            theta = math.pi * 0.5 + rng.spread(0.9)
        mark_ = mirror_begin(mb)
        add_vent(mb, hull, rng, t, theta,
                 unit * rng.float(0.08, 0.16) * vscale,
                 unit * rng.float(0.05, 0.10) * vscale,
                 rows=rng.int(2, 5), depth=rng.float(0.7, 1.6))
        mirror_end(mb, mark_, p, hull)


def _glass_unit(mb, hull, t, theta, w, h, style, rng):
    pos, tan, nrm, bi = surface_frame(hull, t, theta)
    if style in ('ROUND', 'PORTHOLE'):
        rim = 0.16 if style == 'ROUND' else 0.30
        torus_ring(mb, add(pos, mul(nrm, 0.004)), nrm, tan, bi, w * 1.12, w * rim,
                   mat=MAT_DARK, seg_u=14, seg_v=6)
        add_dome(mb, add(pos, mul(nrm, 0.002)), (tan, bi, nrm), w,
                 mat=MAT_GLASS, rings=2, segments=12, flat=0.30, cap=True)
    else:
        add_box(mb, add(pos, mul(nrm, 0.002)), (tan, bi, nrm),
                (h * 2.0 * 1.4, w * 2.0 * 1.4, 0.012), mat=MAT_DARK)
        add_box(mb, add(pos, mul(nrm, 0.009)), (tan, bi, nrm),
                (h * 2.0, w * 2.0, 0.010), mat=MAT_GLASS)


def add_windows(mb, hull, p, rng):
    count = max(0, min(400, int(getattr(p, 'window_count', 0))))
    if count <= 0:
        return
    style = str(getattr(p, 'window_style', 'STRIP')).upper()
    scale = max(0.05, float(getattr(p, 'window_scale', 1.0)))
    spread = max(0.05, float(getattr(p, 'window_spread', 1.0)))
    t0 = clamp(0.30 - 0.10 * spread, 0.05, 0.75)
    t1 = clamp(0.30 + 0.50 * spread, t0 + 0.05, 0.96)
    unit = min(hull.HW, hull.HH)
    rows = [0.30, 0.85] if count > 8 else [0.32]

    if style == 'STRIP':
        bands = max(1, min(len(rows), (count + 5) // 6))
        divs = max(2, min(count, 40))
        for bi_, theta in enumerate(rows[:bands]):
            mark_ = mirror_begin(mb)
            half = 0.026 * scale
            # dark trim behind the glass band
            grid = []
            for i in range(3):
                t = t0 + (t1 - t0) * i / 2
                row = [hull.point(t, theta + (j / 6 * 2 - 1) * half * 1.35, offset=0.007)
                       for j in range(7)]
                grid.append(row)
            mb.add_quad_grid(grid, mat=MAT_DARK, smooth=True)
            grid = []
            for i in range(9):
                t = t0 + (t1 - t0) * i / 8
                row = [hull.point(t, theta + (j / 6 * 2 - 1) * half, offset=0.011)
                       for j in range(7)]
                grid.append(row)
            mb.add_quad_grid(grid, mat=MAT_GLASS, smooth=True)
            # window mullions
            for k in range(1, divs):
                t = t0 + (t1 - t0) * k / divs
                pos, tan, nrm, bi = surface_frame(hull, t, theta)
                add_box(mb, add(pos, mul(nrm, 0.010)), (tan, bi, nrm),
                        (hull.L * 0.004, half * unit * 2.3, 0.006), mat=MAT_DARK)
            mirror_end(mb, mark_, p, hull)
        return

    # discrete windows in rows along both flanks
    per_row = max(1, count // max(1, len(rows)))
    w = unit * 0.035 * scale
    h = unit * 0.030 * scale
    for theta_base in rows:
        for i in range(per_row):
            f = (i + 0.5) / per_row
            t = t0 + (t1 - t0) * f + rng.spread(0.012)
            theta = theta_base + rng.spread(0.06)
            mark_ = mirror_begin(mb)
            _glass_unit(mb, hull, clamp(t, 0.04, 0.95), theta, w * rng.float(0.8, 1.2),
                        h * rng.float(0.8, 1.2), style, rng)
            mirror_end(mb, mark_, p, hull)


def add_light_strips(mb, hull, p, rng):
    """Thin emissive light lines along the flanks and spine."""
    count = max(0, min(24, int(getattr(p, 'lightstrip_count', 0))))
    if count <= 0:
        return
    for i in range(count):
        theta = 0.55 + 0.30 * (i % 4) * 0.5 + rng.spread(0.08)
        if i % 5 == 4:
            theta = math.pi * 0.5 + rng.spread(0.25)
        t0 = rng.float(0.12, 0.35)
        t1 = min(0.96, t0 + rng.float(0.25, 0.55))
        half = 0.006 + rng.float(0.0, 0.006)
        mark_ = mirror_begin(mb)
        grid = []
        for k in range(10):
            t = t0 + (t1 - t0) * k / 9
            env = math.sin(math.pi * (k / 9)) ** 0.45
            row = [hull.point(t, theta + (j / 2 * 2 - 1) * half * env, offset=0.009)
                   for j in range(3)]
            grid.append(row)
        mb.add_quad_grid(grid, mat=MAT_GLOW, smooth=True)
        mirror_end(mb, mark_, p, hull)


# ---------------------------------------------------------------------- pipes --
def _pipe_path(hull, t0, length, theta, radius, steps, wander, lift, rng):
    path = []
    for k in range(steps):
        u = k / (steps - 1)
        t = clamp(t0 + u * length, 0.02, 0.998)
        th = theta + math.sin(u * math.pi) * rng.spread(0.16) * wander
        base = hull.point(t, th)
        nrm = hull.normal(t, th)
        out = radius * (0.55 + lift * (0.35 + 0.65 * u))
        path.append(add(base, mul(nrm, out)))
    return path


def add_pipes(mb, hull, p, rng):
    amount = max(0, min(64, int(p.pipes_amount)))
    if amount <= 0:
        return
    style = str(getattr(p, 'pipe_style', 'MIXED')).upper()
    protrude = float(getattr(p, 'pipe_protrude', 1.0))
    wander = max(0.0, float(getattr(p, 'pipe_wander', 1.0)))
    radius = max(0.002, float(p.pipes_radius) * hull.HW * 0.02 + 0.004)
    L = hull.L
    for i in range(amount):
        kind = style
        if style == 'MIXED':
            kind = ('TUBES', 'EXHAUST', 'TUBES', 'GRILLES')[i % 4]
        side = 1.0 if rng.bool(0.62) else -1.0
        theta0 = side * rng.float(0.35, 1.25)
        if rng.bool(0.18):                      # occasional dorsal run
            theta0 = math.pi * 0.5 + rng.spread(0.5)
        t0 = 0.22 + rng.float(0.0, 0.34)
        length = max(0.05, float(p.pipes_length) * (0.35 + rng.float(0.0, 0.55)))
        mark_ = mirror_begin(mb)

        if kind == 'GRILLES':
            add_vent(mb, hull, rng, t0 + length * 0.2, theta0,
                     hull.HW * 0.10 * float(getattr(p, 'vent_scale', 1.0)) * (0.8 + 0.5 * protrude),
                     hull.HW * 0.05, rows=3, mat=MAT_DARK)
        elif kind == 'EXHAUST':
            # thick pipe hugging the hull, then sticking out behind the tail
            path = _pipe_path(hull, t0, min(length * 1.25, 1.0 - t0 + 0.02), theta0,
                              radius * 2.2, 9, wander, protrude, rng)
            last = path[-1]
            back = 0.06 + 0.10 * abs(protrude)
            tail_dir = sub(last, path[-2]) if len(path) > 1 else (0.0, -1.0, 0.0)
            tail_dir = normalize(tail_dir)
            path.append(add(last, mul(tail_dir, L * back)))
            mat = [MAT_DARK, MAT_MAIN, MAT_ACCENT][rng.int(0, 2)]
            add_tube(mb, path, radius * 2.2, mat=mat, segments=12, cap=True)
            # flared nozzle collar at the open end
            end = path[-1]
            nrm = normalize(sub(end, path[-3] if len(path) > 3 else path[0]))
            tan = normalize(cross(nrm, (0.0, 0.0, 1.0)))
            bi = cross(nrm, tan)
            torus_ring(mb, end, nrm, tan, bi, radius * 2.6, radius * 0.8, mat=MAT_GLOW)
            torus_ring(mb, end, nrm, tan, bi, radius * 3.4, radius * 0.5, mat=MAT_DARK)
        else:
            path = _pipe_path(hull, t0, length, theta0, radius, 11, wander, protrude, rng)
            mat = [MAT_DARK, MAT_ACCENT, MAT_MAIN][rng.int(0, 2)]
            add_tube(mb, path, radius, mat=mat, segments=8)
        mirror_end(mb, mark_, p, hull)


# ------------------------------------------------------------------- greebles --
def add_panels(mb, hull, p, rng):
    count = int(float(p.panels_amount) * 7 * (1.0 if not p.disable_details else 0))
    for i in range(count):
        t = rng.float(0.1, 0.9)
        theta = rng.float(0.0, TAU)
        scale = float(p.panels_scale) * rng.float(0.6, 1.4 * (0.5 + float(p.panels_random)))
        mark_ = mirror_begin(mb)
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
        mirror_end(mb, mark_, p, hull)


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
        mark_ = mirror_begin(mb)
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
        mirror_end(mb, mark_, p, hull)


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
        mark_ = mirror_begin(mb)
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
        mirror_end(mb, mark_, p, hull)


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
        theta = math.pi * 0.5 + rng.spread(1.4)
        pos, tan, nrm, bi = surface_frame(hull, t, theta)
        mark_ = mirror_begin(mb)
        h = hull.L * rng.float(0.05, 0.12)
        base = add(pos, mul(nrm, -0.002))
        tip = add(base, mul(nrm, h))
        add_tube(mb, [base, add(base, mul(nrm, h * 0.5)), tip], hull.HW * 0.014,
                 mat=MAT_DARK, segments=6)
        # small dish
        add_dome(mb, add(tip, mul(nrm, -0.004)), (tan, bi, nrm), hull.HW * 0.045,
                 mat=MAT_PAINT, rings=3, segments=10, flat=0.5)
        mirror_end(mb, mark_, p, hull)
