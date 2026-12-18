"""Hull add-on structures: outriggers, cargo, trusses, weapons, radiators, RCS.

Every part is built once on one side and mirrored with :func:`details.mirror_end`,
so the ship stays symmetric unless the user turns mirroring off.
"""

import math

from .details import (add_box, add_dome, add_tube, add_vent, mirror_begin,
                      mirror_end, surface_frame, torus_ring)
from .engines import lathe
from .hull import MAT_ACCENT, MAT_DARK, MAT_GLASS, MAT_GLOW, MAT_MAIN, MAT_PAINT
from .mesh import add, cross, mul, normalize, sub
from .rng import clamp

TAU = math.pi * 2.0

POD_PROFILE = [(0.02, 0.50), (0.42, 0.44), (0.78, 0.30), (1.00, 0.06),
               (1.00, -0.22), (0.82, -0.40), (0.40, -0.48), (0.02, -0.50)]


def _count(p, name, hi=64):
    try:
        return max(0, min(hi, int(getattr(p, name, 0))))
    except Exception:
        return 0


# ---------------------------------------------------------------- outriggers --
def add_outriggers(mb, hull, p, rng):
    """Engine pods / cargo gondolas on pylons, one pair per unit."""
    count = _count(p, 'outrigger_count', 8)
    if count <= 0:
        return
    scale = max(0.05, float(getattr(p, 'outrigger_scale', 1.0)))
    spread = max(0.05, float(getattr(p, 'outrigger_spread', 1.0)))
    unit = min(hull.HW, hull.HH)
    for i in range(count):
        t = clamp(0.34 + 0.16 * i + rng.spread(0.02), 0.12, 0.82)
        theta = rng.float(-0.25, 0.25)
        pos, tan, nrm, bi = surface_frame(hull, t, theta)
        mark_ = mirror_begin(mb)
        pod_r = unit * (0.32 + 0.10 * rng.next()) * scale
        pod_len = hull.L * (0.26 + 0.10 * rng.next()) * scale
        out = hull.HW * (0.95 + 0.35 * i) * spread
        centre = add(pos, add(mul(nrm, out), mul(tan, -pod_len * 0.12)))
        # pylon
        add_tube(mb, [add(pos, mul(nrm, -0.01)),
                      add(pos, mul(nrm, out * 0.55)),
                      centre], pod_r * 0.26, mat=MAT_DARK, segments=8,
                 cap=True)
        # pod shell
        lathe(mb, POD_PROFILE, pod_len, pod_r, centre, segments=18,
              mat=MAT_MAIN if rng.bool(0.6) else MAT_PAINT)
        # banding
        for k in range(rng.int(1, 3)):
            y = (k / 3.0 - 0.25) * pod_len
            torus_ring(mb, (centre[0], centre[1] + y, centre[2]), (0.0, 1.0, 0.0),
                       (1.0, 0.0, 0.0), (0.0, 0.0, 1.0),
                       pod_r * 1.03, pod_r * 0.10, mat=MAT_DARK, seg_u=16, seg_v=5)
        # nose cone
        add_dome(mb, (centre[0], centre[1] + pod_len * 0.5, centre[2]),
                 ((1.0, 0.0, 0.0), (0.0, 0.0, 1.0), (0.0, 1.0, 0.0)),
                 pod_r * 0.98, mat=MAT_PAINT, rings=3, segments=16, flat=0.55)
        # rear nozzle
        add_dome(mb, (centre[0], centre[1] - pod_len * 0.5, centre[2]),
                 ((1.0, 0.0, 0.0), (0.0, 0.0, 1.0), (0.0, -1.0, 0.0)),
                 pod_r * 0.62, mat=MAT_GLOW, rings=2, segments=14, flat=0.35)
        mirror_end(mb, mark_, p, hull)


# -------------------------------------------------------------------- cargo --
def add_cargo(mb, hull, p, rng):
    """Container blocks clamped to the spine and flanks (freighter look)."""
    count = _count(p, 'cargo_count', 24)
    if count <= 0:
        return
    scale = max(0.05, float(getattr(p, 'cargo_scale', 1.0)))
    for i in range(count):
        t = clamp(0.30 + 0.12 * i + rng.spread(0.02), 0.08, 0.92)
        on_top = rng.bool(0.55)
        theta = math.pi * 0.5 + rng.spread(0.35) if on_top else rng.float(0.15, 0.8)
        pos, tan, nrm, bi = surface_frame(hull, t, theta)
        mark_ = mirror_begin(mb)
        cl = hull.L * rng.float(0.10, 0.17) * scale
        cw = hull.HW * rng.float(0.45, 0.80) * scale
        ch = hull.HH * rng.float(0.22, 0.34) * scale
        centre = add(pos, mul(nrm, ch * 0.45))
        mat = [MAT_ACCENT, MAT_PAINT, MAT_DARK][rng.int(0, 2)]
        add_box(mb, centre, (tan, bi, nrm), (cl, cw, ch), mat=mat)
        # corrugation ribs
        ribs = rng.int(2, 4)
        for k in range(ribs):
            f = (k + 0.5) / ribs - 0.5
            add_box(mb, add(centre, add(mul(tan, f * cl), mul(nrm, ch * 0.52))),
                    (tan, bi, nrm), (cl * 0.10, cw * 0.98, ch * 0.10),
                    mat=MAT_DARK)
        # end caps
        for sgn in (-1.0, 1.0):
            add_box(mb, add(centre, mul(tan, sgn * cl * 0.52)), (tan, bi, nrm),
                    (cl * 0.06, cw * 0.92, ch * 0.92), mat=MAT_DARK)
        mirror_end(mb, mark_, p, hull)


# -------------------------------------------------------------------- truss --
def add_truss(mb, hull, p, rng):
    """Exposed structural cage around the rear hull."""
    amount = max(0.0, float(getattr(p, 'truss_amount', 0.0)))
    if amount <= 0.01:
        return
    beam = max(0.003, hull.HW * 0.013)
    t0 = clamp(0.70 - 0.22 * min(amount, 2.0), 0.3, 0.8)
    stations = 4
    sides = [0.0, math.pi, math.pi * 0.5, -math.pi * 0.5]
    rail_pts = []
    for theta in sides:
        pts = []
        for k in range(stations + 1):
            t = t0 + (0.995 - t0) * k / stations
            pos, tan, nrm, bi = surface_frame(hull, clamp(t, 0.02, 0.997), theta)
            pts.append(add(pos, mul(nrm, hull.HW * 0.10 * amount)))
        rail_pts.append(pts)
        for k in range(stations):
            add_tube(mb, [pts[k], pts[k + 1]], beam, mat=MAT_DARK, segments=6)
    # ring braces
    for k in range(stations + 1):
        ring = [rail_pts[s][k] for s in range(len(sides))]
        for a in range(len(ring)):
            b = (a + 1) % len(ring)
            add_tube(mb, [ring[a], ring[b]], beam * 0.7, mat=MAT_DARK, segments=5)


# ------------------------------------------------------------------ weapons --
def _barrel(mb, start, fwd, length, radius, mat=MAT_DARK, muzzle=True):
    end = add(start, mul(fwd, length))
    add_tube(mb, [start, add(start, mul(fwd, length * 0.5)), end], radius,
             mat=mat, segments=8)
    if muzzle:
        torus_ring(mb, end, fwd, (0.0, 0.0, 1.0), (1.0, 0.0, 0.0),
                   radius * 1.25, radius * 0.42, mat=MAT_GLOW, seg_u=10, seg_v=5)
    return end


def build_weapon(mb, hull, t, theta, kind, scale, tilt_deg, rng):
    """One weapon emplacement, oriented outward from the hull."""
    pos, tan, nrm, bi = surface_frame(hull, t, theta)
    fwd = mul(tan, -1.0)                       # towards the nose
    up = nrm
    right = normalize(cross(fwd, up))
    tilt = math.radians(float(tilt_deg) + rng.spread(2.0))
    ct, st = math.cos(tilt), math.sin(tilt)
    fwd = normalize(add(mul(fwd, ct), mul(up, st)))
    up = normalize(cross(right, fwd))
    u = max(0.01, hull.L * 0.022 * scale)
    base = add(pos, mul(nrm, -u * 0.12))
    kind = kind.upper()

    if kind == 'TURRET' or kind == 'PD':
        small = kind == 'PD'
        r = u * (0.9 if small else 1.5)
        add_dome(mb, base, (tan, bi, nrm), r, mat=MAT_DARK, rings=3, segments=14,
                 flat=0.55)
        head = add(base, mul(nrm, r * 0.5))
        add_box(mb, head, (fwd, right, up), (u * (1.2 if small else 1.9),
                                             u * (1.0 if small else 1.6),
                                             u * (0.8 if small else 1.2)),
                mat=MAT_PAINT)
        for sgn in (-1.0, 1.0):
            off = mul(right, sgn * u * (0.22 if small else 0.34))
            _barrel(mb, add(head, off), fwd, u * (2.2 if small else 3.4),
                    u * 0.10, mat=MAT_DARK)
    elif kind == 'MISSILE':
        pod = add(base, mul(nrm, u * 0.5))
        add_box(mb, pod, (fwd, right, up), (u * 3.2, u * 2.0, u * 1.5), mat=MAT_MAIN)
        for iy in (-1.0, 1.0):
            for iz in (-1.0, 1.0):
                c = add(pod, add(mul(right, iy * u * 0.42), mul(up, iz * u * 0.32)))
                mouth = add(c, mul(fwd, u * 1.62))
                torus_ring(mb, mouth, fwd, right, up, u * 0.26, u * 0.09,
                           mat=MAT_DARK, seg_u=10, seg_v=5)
                add_dome(mb, mouth, (right, up, mul(fwd, -1.0)), u * 0.22,
                         mat=MAT_GLOW, rings=2, segments=10, flat=0.2)
    elif kind == 'RAILGUN':
        add_box(mb, add(base, mul(nrm, u * 0.3)), (fwd, right, up),
                (u * 2.4, u * 1.1, u * 0.8), mat=MAT_DARK)
        for sgn in (-1.0, 1.0):
            rail = add(base, add(mul(right, sgn * u * 0.34), mul(nrm, u * 0.5)))
            add_tube(mb, [rail, add(rail, mul(fwd, u * 4.6))], u * 0.09,
                     mat=MAT_ACCENT, segments=6)
            for k in range(3):
                c = add(rail, mul(fwd, u * (1.2 + k * 1.3)))
                add_box(mb, c, (fwd, right, up), (u * 0.16, u * 0.5, u * 0.5),
                        mat=MAT_DARK)
    else:  # CANNON
        add_box(mb, add(base, mul(nrm, u * 0.25)), (fwd, right, up),
                (u * 2.0, u * 1.4, u * 0.9), mat=MAT_PAINT)
        for sgn in (-1.0, 1.0):
            off = add(add(base, mul(nrm, u * 0.35)), mul(right, sgn * u * 0.30))
            _barrel(mb, off, fwd, u * 3.6, u * 0.13, mat=MAT_DARK)
    return pos


def add_weapons(mb, hull, p, rng):
    count = _count(p, 'weapon_count', 16)
    if count <= 0:
        return
    kind = str(getattr(p, 'weapon_type', 'CANNON'))
    place = str(getattr(p, 'weapon_placement', 'SIDES')).upper()
    scale = max(0.05, float(getattr(p, 'weapon_scale', 1.0)))
    tilt = float(getattr(p, 'weapon_angle', 0.0))
    dy = float(getattr(p, 'weapon_offset_y', 0.0)) / max(0.05, hull.L)
    for i in range(count):
        f = (i + 0.5) / count
        if place == 'TOP':
            t, theta = clamp(0.24 + 0.5 * f + dy, 0.06, 0.94), math.pi * 0.5 + rng.spread(0.35)
        elif place == 'BOTTOM':
            t, theta = clamp(0.24 + 0.5 * f + dy, 0.06, 0.94), -math.pi * 0.5 + rng.spread(0.35)
        elif place == 'NOSE':
            t, theta = clamp(0.10 + 0.16 * f + dy, 0.04, 0.5), rng.float(-0.9, 0.9)
        elif place == 'SIDES':
            t, theta = clamp(0.34 + 0.42 * f + dy, 0.06, 0.94), 0.15 + rng.spread(0.12)
        else:  # ANYWHERE
            t, theta = rng.float(0.14, 0.9) + dy, rng.float(-2.2, 2.2)
        mark_ = mirror_begin(mb)
        build_weapon(mb, hull, t, theta, kind, scale, tilt, rng)
        mirror_end(mb, mark_, p, hull)


# ---------------------------------------------------------------- radiators --
def add_radiators(mb, hull, p, rng):
    count = _count(p, 'radiator_count', 12)
    if count <= 0:
        return
    scale = max(0.05, float(getattr(p, 'radiator_scale', 1.0)))
    for i in range(count):
        t = clamp(0.36 + 0.20 * i + rng.spread(0.03), 0.12, 0.86)
        pos, tan, nrm, bi = surface_frame(hull, t, rng.spread(0.3))
        mark_ = mirror_begin(mb)
        length = hull.L * rng.float(0.16, 0.30) * scale
        width = hull.L * rng.float(0.06, 0.12) * scale
        thick = max(0.004, hull.L * 0.005 * scale)
        out = hull.HW * rng.float(0.35, 0.75) * scale
        # pylon
        add_tube(mb, [add(pos, mul(nrm, -0.01)), add(pos, mul(nrm, out))],
                 max(0.006, hull.HW * 0.03), mat=MAT_DARK, segments=6)
        centre = add(pos, add(mul(nrm, out + width * 0.5), mul(tan, -length * 0.15)))
        add_box(mb, centre, (tan, nrm, bi), (length, width, thick), mat=MAT_DARK)
        # panel ribs so the radiator reads as fins
        for k in range(4):
            f = (k + 0.5) / 4 - 0.5
            add_box(mb, add(centre, mul(tan, f * length * 0.92)), (tan, nrm, bi),
                    (length * 0.035, width * 1.02, thick * 0.8), mat=MAT_PAINT)
        mirror_end(mb, mark_, p, hull)


# ------------------------------------------------------------------ RCS jets --
def add_rcs(mb, hull, p, rng):
    count = _count(p, 'rcs_count', 24)
    if count <= 0:
        return
    for i in range(count):
        t = clamp(0.16 + 0.62 * ((i * 0.37) % 1.0) + rng.spread(0.04), 0.06, 0.94)
        theta = [0.35, -0.35, math.pi - 0.35, math.pi + 0.35][i % 4]
        pos, tan, nrm, bi = surface_frame(hull, t, theta)
        mark_ = mirror_begin(mb)
        r = max(0.006, hull.HW * 0.05)
        add_box(mb, add(pos, mul(nrm, -r * 0.2)), (tan, bi, nrm),
                (r * 2.6, r * 2.2, r * 0.9), mat=MAT_DARK)
        for a, b in ((1.0, 0.0), (-1.0, 0.0), (0.0, 1.0)):
            d = normalize(add(mul(tan, a), mul(bi, b)))
            start = add(pos, mul(nrm, r * 0.2))
            end = add(start, add(mul(d, r * 1.1), mul(nrm, r * 0.6)))
            add_tube(mb, [start, end], r * 0.30, mat=MAT_PAINT, segments=6)
            add_dome(mb, end, (d, bi, nrm), r * 0.34, mat=MAT_GLOW, rings=2,
                     segments=8, flat=0.3)
        mirror_end(mb, mark_, p, hull)


# ------------------------------------------------------ side hull windows ----
def add_pod_windows(mb, hull, p, rng):
    """A row of small windows on the outrigger pods, so they read as crewed."""
    count = _count(p, 'outrigger_count', 8)
    if count <= 0:
        return
    scale = max(0.05, float(getattr(p, 'outrigger_scale', 1.0)))
    unit = min(hull.HW, hull.HH)
    wcount = max(0, int(getattr(p, 'window_count', 0)))
    if wcount <= 0:
        return
    for i in range(count):
        t = clamp(0.34 + 0.16 * i, 0.12, 0.82)
        pos, tan, nrm, bi = surface_frame(hull, t, 0.0)
        pod_r = unit * 0.32 * scale
        pod_len = hull.L * 0.26 * scale
        out = hull.HW * (0.95 + 0.35 * i) * float(getattr(p, 'outrigger_spread', 1.0))
        centre = add(pos, add(mul(nrm, out), mul(tan, -pod_len * 0.12)))
        mark_ = mirror_begin(mb)
        n = max(1, min(6, wcount // 4))
        for k in range(n):
            f = (k + 0.5) / n - 0.5
            c = (centre[0] - pod_r * 0.92, centre[1] + f * pod_len * 0.7, centre[2])
            add_box(mb, c, ((0.0, 1.0, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)),
                    (pod_len * 0.05, 0.012, pod_r * 0.22), mat=MAT_GLASS)
        mirror_end(mb, mark_, p, hull)
