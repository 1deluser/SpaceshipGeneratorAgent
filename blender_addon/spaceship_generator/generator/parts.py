"""Hull add-on structures: outriggers, cargo, trusses, weapons, radiators, RCS.

Every part is built once on one side and mirrored with :func:`details.mirror_end`,
so the ship stays symmetric unless the user turns mirroring off.
"""

import math

from .details import (add_box, add_dome, add_raised_patch, add_tube, add_vent,
                      blocked, grid, mirror_begin, mirror_end, mount_pad,
                      off_centre, surface_frame, torus_ring)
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
    """Engine pods / cargo gondolas on real pylons, one pair per unit."""
    count = _count(p, 'outrigger_count', 8)
    if count <= 0:
        return
    scale = max(0.05, float(getattr(p, 'outrigger_scale', 1.0)))
    spread = max(0.05, float(getattr(p, 'outrigger_spread', 1.0)))
    unit = min(hull.HW, hull.HH)
    for i in range(count):
        t = clamp(0.34 + 0.16 * i + rng.spread(0.02), 0.12, 0.82)
        theta = off_centre(rng.float(-0.25, 0.25), 0.32)
        pos, tan, nrm, bi = surface_frame(hull, t, theta)
        grid(hull, p).claim(t, theta, 0.10, 0.5)
        mark_ = mirror_begin(mb)
        pod_r = unit * (0.32 + 0.10 * rng.next()) * scale
        pod_len = hull.L * (0.26 + 0.10 * rng.next()) * scale
        out = hull.HW * (0.95 + 0.35 * i) * spread
        centre = add(pos, add(mul(nrm, out), mul(tan, -pod_len * 0.12)))
        # root fairing on the hull, then a tapered pylon
        mount_pad(mb, hull, t, theta, pod_r * 0.55, mat=MAT_DARK, height=0.3)
        mid = add(pos, mul(nrm, out * 0.52))
        add_box(mb, mid, (nrm, tan, bi), (out * 0.55, pod_r * 0.55, pod_r * 1.15),
                mat=MAT_DARK)
        add_box(mb, add(mid, mul(nrm, out * 0.18)), (nrm, tan, bi),
                (out * 0.28, pod_r * 0.78, pod_r * 1.5), mat=MAT_PAINT)
        # pod shell
        lathe(mb, POD_PROFILE, pod_len, pod_r, centre, segments=20,
              mat=MAT_MAIN if rng.bool(0.6) else MAT_PAINT)
        for k in range(rng.int(1, 3)):
            y = (k / 3.0 - 0.25) * pod_len
            torus_ring(mb, (centre[0], centre[1] + y, centre[2]), (0.0, 1.0, 0.0),
                       (1.0, 0.0, 0.0), (0.0, 0.0, 1.0),
                       pod_r * 1.03, pod_r * 0.10, mat=MAT_DARK, seg_u=18, seg_v=5)
        # nose cone + rear nozzle with collar
        add_dome(mb, (centre[0], centre[1] + pod_len * 0.5, centre[2]),
                 ((1.0, 0.0, 0.0), (0.0, 0.0, 1.0), (0.0, 1.0, 0.0)),
                 pod_r * 0.98, mat=MAT_PAINT, rings=3, segments=18, flat=0.55)
        torus_ring(mb, (centre[0], centre[1] - pod_len * 0.48, centre[2]),
                   (0.0, -1.0, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0),
                   pod_r * 0.72, pod_r * 0.12, mat=MAT_DARK, seg_u=18, seg_v=5)
        add_dome(mb, (centre[0], centre[1] - pod_len * 0.50, centre[2]),
                 ((1.0, 0.0, 0.0), (0.0, 0.0, 1.0), (0.0, -1.0, 0.0)),
                 pod_r * 0.62, mat=MAT_GLOW, rings=2, segments=16, flat=0.35)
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
        on_top = rng.bool(0.5)
        theta = math.pi * 0.5 if on_top else off_centre(rng.float(0.2, 0.8), 0.42)
        if not on_top and blocked(p, hull, t, theta, pad_t=0.02, pad_th=0.25):
            continue
        pos, tan, nrm, bi = surface_frame(hull, t, theta)
        if not on_top and not grid(hull, p).claim(t, theta, 0.07, 0.4):
            continue
        mark_ = mirror_begin(mb)
        cl = hull.L * rng.float(0.10, 0.17) * scale
        cw = hull.HW * rng.float(0.45, 0.80) * scale
        ch = hull.HH * rng.float(0.22, 0.34) * scale
        centre = add(pos, mul(nrm, ch * 0.45))
        mat = [MAT_ACCENT, MAT_PAINT, MAT_DARK][rng.int(0, 2)]
        # cradle rails first, then the container on top of them
        for sgn in (-1.0, 1.0):
            add_box(mb, add(pos, add(mul(nrm, ch * 0.10), mul(bi, sgn * cw * 0.48))),
                    (tan, bi, nrm), (cl * 1.05, cw * 0.10, ch * 0.24), mat=MAT_DARK)
        add_box(mb, centre, (tan, bi, nrm), (cl, cw, ch), mat=mat)
        ribs = rng.int(2, 4)
        for k in range(ribs):
            f = (k + 0.5) / ribs - 0.5
            add_box(mb, add(centre, add(mul(tan, f * cl), mul(nrm, ch * 0.52))),
                    (tan, bi, nrm), (cl * 0.10, cw * 0.98, ch * 0.10),
                    mat=MAT_DARK)
        for sgn in (-1.0, 1.0):
            add_box(mb, add(centre, mul(tan, sgn * cl * 0.52)), (tan, bi, nrm),
                    (cl * 0.06, cw * 0.92, ch * 0.92), mat=MAT_DARK)
        mirror_end(mb, mark_, p, hull, centred=on_top)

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
    """One weapon emplacement, seated on a mount pad, oriented off the hull."""
    pos, tan, nrm, bi = surface_frame(hull, t, theta)
    fwd = mul(tan, -1.0)                       # towards the nose
    up = nrm
    right = normalize(cross(fwd, up))
    tilt = math.radians(float(tilt_deg) + rng.spread(2.0))
    ct, st = math.cos(tilt), math.sin(tilt)
    fwd = normalize(add(mul(fwd, ct), mul(up, st)))
    up = normalize(cross(right, fwd))
    u = max(0.01, hull.L * 0.0175 * scale)
    kind = kind.upper()
    mount_pad(mb, hull, t, theta, u * (0.62 if kind in ('TURRET', 'PD') else 0.55),
              mat=MAT_DARK, height=0.22)
    base = add(pos, mul(nrm, 0.0))

    if kind in ('TURRET', 'PD'):
        small = kind == 'PD'
        r = u * (0.95 if small else 1.5)
        # rotating drum, with an armour ring where it meets the deck
        add_dome(mb, base, (tan, bi, nrm), r, mat=MAT_DARK, rings=3, segments=18,
                 flat=0.55)
        torus_ring(mb, add(base, mul(nrm, r * 0.09)), nrm, tan, bi, r * 1.02,
                   r * 0.12, mat=MAT_ACCENT, seg_u=18, seg_v=5)
        head = add(base, mul(nrm, r * 0.50))
        bw = u * (1.5 if small else 2.0)
        bh = u * (1.0 if small else 1.35)
        # turret body: a wide base block with a smaller cap on top
        add_box(mb, head, (fwd, right, up), (bw * 0.95, bh, u * (0.9 if small else 1.15)),
                mat=MAT_PAINT)
        add_box(mb, add(head, mul(up, u * 0.12)), (fwd, right, up),
                (bw * 0.70, bh * 0.76, u * (0.48 if small else 0.60)), mat=MAT_MAIN)
        # armoured mantlet on the face, barrels run through it
        front = add(head, mul(fwd, bw * 0.52))
        add_box(mb, front, (fwd, right, up), (u * 0.30, bh * 0.92,
                                              u * (0.78 if small else 1.02)),
                mat=MAT_DARK)
        for sgn in (-1.0, 1.0):
            off = mul(right, sgn * bh * 0.27)
            root = add(front, off)
            length = u * (2.2 if small else 3.0)
            _barrel(mb, root, fwd, length, u * (0.115 if small else 0.14),
                    mat=MAT_DARK)
            torus_ring(mb, add(root, mul(fwd, u * 0.34)), fwd, right, up,
                       u * (0.19 if small else 0.23), u * 0.07, mat=MAT_ACCENT,
                       seg_u=12, seg_v=4)
            tip = add(root, mul(fwd, length))
            torus_ring(mb, add(tip, mul(fwd, -u * 0.20)), fwd, right, up,
                       u * (0.20 if small else 0.25), u * 0.08, mat=MAT_DARK,
                       seg_u=12, seg_v=4)
        # optics block with a lens, and a flexible feed from the drum
        optic = add(head, add(mul(right, bh * 0.54), mul(up, u * 0.16)))
        add_box(mb, optic, (fwd, right, up), (u * 0.72, u * 0.24, u * 0.42),
                mat=MAT_DARK)
        add_dome(mb, add(optic, mul(right, u * 0.13)), (fwd, up, right),
                 u * 0.115, mat=MAT_GLOW, rings=2, segments=8, flat=0.6)
        add_tube(mb, [add(head, add(mul(fwd, -bw * 0.45), mul(right, bh * 0.40))),
                      add(base, add(mul(nrm, r * 0.30), mul(right, bh * 0.52)))],
                 u * 0.095, mat=MAT_DARK, segments=6)
    elif kind == 'MISSILE':
        pod = add(base, mul(nrm, u * 0.45))
        add_box(mb, pod, (fwd, right, up), (u * 3.2, u * 2.0, u * 1.5), mat=MAT_MAIN)
        add_box(mb, add(pod, mul(up, u * 0.8)), (fwd, right, up),
                (u * 2.6, u * 1.7, u * 0.25), mat=MAT_DARK)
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
            rail = add(base, add(mul(right, sgn * u * 0.34), mul(nrm, u * 0.55)))
            add_tube(mb, [rail, add(rail, mul(fwd, u * 4.6))], u * 0.09,
                     mat=MAT_ACCENT, segments=6)
            for k in range(3):
                c = add(rail, mul(fwd, u * (1.2 + k * 1.3)))
                add_box(mb, c, (fwd, right, up), (u * 0.16, u * 0.5, u * 0.5),
                        mat=MAT_DARK)
                torus_ring(mb, c, fwd, right, up, u * 0.34, u * 0.10,
                           mat=MAT_GLOW, seg_u=10, seg_v=4)
    elif kind == 'BEAM':
        # long emitter with cooling rings and a glowing lens
        add_box(mb, add(base, mul(nrm, u * 0.4)), (fwd, right, up),
                (u * 3.4, u * 1.2, u * 0.9), mat=MAT_MAIN)
        tip = add(base, add(mul(fwd, u * 3.6), mul(nrm, u * 0.4)))
        add_tube(mb, [add(base, mul(nrm, u * 0.4)), tip], u * 0.22,
                 mat=MAT_DARK, segments=10)
        for k in range(4):
            c = add(base, add(mul(fwd, u * (0.8 + k * 0.75)), mul(nrm, u * 0.4)))
            torus_ring(mb, c, fwd, right, up, u * 0.34, u * 0.10,
                       mat=MAT_ACCENT, seg_u=12, seg_v=4)
        add_dome(mb, tip, (right, up, fwd), u * 0.24, mat=MAT_GLOW,
                 rings=2, segments=12, flat=0.35)
    elif kind == 'MINIGUN':
        # six-barrel rotary cannon
        hub = add(base, mul(nrm, u * 0.5))
        add_box(mb, add(base, mul(nrm, u * 0.25)), (fwd, right, up),
                (u * 1.4, u * 1.6, u * 0.6), mat=MAT_DARK)
        for k in range(6):
            a = (k / 6.0) * TAU
            off = add(mul(right, math.cos(a) * u * 0.34), mul(up, math.sin(a) * u * 0.34))
            start = add(hub, off)
            add_tube(mb, [start, add(start, mul(fwd, u * 3.0))], u * 0.075,
                     mat=MAT_DARK, segments=6)
        torus_ring(mb, add(hub, mul(fwd, u * 1.4)), fwd, right, up, u * 0.46,
                   u * 0.10, mat=MAT_ACCENT, seg_u=16, seg_v=4)
        torus_ring(mb, add(hub, mul(fwd, u * 3.05)), fwd, right, up, u * 0.46,
                   u * 0.10, mat=MAT_DARK, seg_u=16, seg_v=4)
    elif kind == 'PLASMA':
        # energy projector: ring cage around a glowing orb
        add_box(mb, add(base, mul(nrm, u * 0.3)), (fwd, right, up),
                (u * 2.0, u * 1.5, u * 0.7), mat=MAT_DARK)
        orb = add(base, add(mul(fwd, u * 1.4), mul(nrm, u * 0.8)))
        add_dome(mb, orb, (right, up, fwd), u * 0.42, mat=MAT_GLOW,
                 rings=2, segments=14, flat=0.9)
        for sgn in (-1.0, 1.0):
            c = add(orb, mul(right, sgn * u * 0.5))
            add_tube(mb, [add(base, mul(nrm, u * 0.4)), c], u * 0.08,
                     mat=MAT_ACCENT, segments=6)
    else:  # CANNON
        add_box(mb, add(base, mul(nrm, u * 0.30)), (fwd, right, up),
                (u * 1.7, u * 1.15, u * 0.75), mat=MAT_PAINT)
        add_box(mb, add(base, add(mul(nrm, u * 0.30), mul(fwd, u * 0.85))),
                (fwd, right, up), (u * 0.45, u * 1.45, u * 1.05), mat=MAT_DARK)
        add_box(mb, add(base, add(mul(nrm, u * 0.72), mul(fwd, -u * 0.25))),
                (fwd, right, up), (u * 1.15, u * 0.85, u * 0.30), mat=MAT_DARK)
        for k in range(3):
            add_box(mb, add(base, add(mul(fwd, -u * (0.5 + k * 0.28)),
                                      mul(nrm, u * 0.52))),
                    (fwd, right, up), (u * 0.10, u * 1.05, u * 0.22), mat=MAT_ACCENT)
        for sgn in (-1.0, 1.0):
            off = add(add(base, mul(nrm, u * 0.45)), mul(right, sgn * u * 0.26))
            _barrel(mb, off, fwd, u * 4.6, u * 0.105, mat=MAT_DARK)
    return pos


def add_engine_pylon(mb, hull, engine_center, engine_radius, z_ref=0.0,
                     thickness=None):
    """A tapered strut from the hull to a nacelle that sits off the body."""
    x, y, z = engine_center
    sign = 1.0 if x >= 0.0 else -1.0
    t_root = clamp(0.86 + (z - z_ref) * 0.02, 0.55, 0.96)
    root_pos, root_tan, root_nrm, root_bi = surface_frame(hull, t_root,
                                                          sign * 0.55 if sign > 0 else -0.55)
    root = add(root_pos, mul(root_nrm, 0.004))
    tip = (x - sign * engine_radius * 0.55, y + engine_radius * 0.35, z)
    span = math.sqrt(sum((a - b) ** 2 for a, b in zip(tip, root)))
    if span < engine_radius * 0.2:
        return
    thick = thickness or max(0.012, engine_radius * 0.22)
    fwd = normalize((0.0, 1.0, 0.0))
    across = normalize(sub(tip, root))
    side = normalize(cross(across, fwd))
    mid = tuple((a + b) * 0.5 for a, b in zip(root, tip))
    add_box(mb, mid, (across, side, fwd), (span, thick, engine_radius * 1.25),
            mat=MAT_DARK)
    # fairing where the pylon meets the hull
    add_dome(mb, root, (side, fwd, across), thick * 1.8, mat=MAT_PAINT,
             rings=2, segments=12, flat=0.35)
    torus_ring(mb, add(tip, mul(nrm_from(across), thick * 0.2)), across, side, fwd,
               engine_radius * 0.62, thick * 0.30, mat=MAT_DARK, seg_u=14, seg_v=5)


def nrm_from(v):
    return normalize(v)


def add_engine_collar(mb, hull, centre, radius, length, mat=MAT_DARK):
    """Slim collar ring at the nacelle mouth (no giant washer look)."""
    x, y, z = centre
    ring_c = (x, y + length * 0.47, z)
    torus_ring(mb, ring_c, (0.0, 1.0, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0),
               radius * 1.02, radius * 0.055, mat=mat, seg_u=20, seg_v=5)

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
        centred = False
        if place == 'TOP':
            t = clamp(0.26 + 0.46 * f + dy, 0.06, 0.92)
            centred = count <= 2
            theta = math.pi * 0.5 if centred else off_centre(math.pi * 0.5 + rng.spread(0.30), 0.34)
        elif place == 'BOTTOM':
            t = clamp(0.26 + 0.46 * f + dy, 0.06, 0.92)
            centred = count <= 2
            theta = -math.pi * 0.5 if centred else off_centre(-math.pi * 0.5 + rng.spread(0.30), 0.34)
        elif place == 'NOSE':
            t = clamp(0.10 + 0.16 * f + dy, 0.04, 0.5)
            theta = off_centre(rng.float(-0.9, 0.9), 0.22)
        elif place == 'SIDES':
            t = clamp(0.32 + 0.42 * f + dy, 0.06, 0.94)
            theta = off_centre(0.18 + rng.spread(0.10), 0.24)
        else:  # ANYWHERE
            t = clamp(rng.float(0.14, 0.9) + dy, 0.05, 0.95)
            theta = off_centre(rng.float(-2.2, 2.2), 0.24)
        if not centred and blocked(p, hull, t, theta, pad_t=0.02, pad_th=0.22):
            t = clamp(t + 0.2, 0.08, 0.9)
        u = hull.L * 0.022 * scale
        foot_t = (u * 3.0) / max(hull.L, 0.1)
        foot_th = (u * 2.2) / max(hull.HW, 0.1)
        if not grid(hull, p).claim(t, theta, foot_t, foot_th):
            continue
        mark_ = mirror_begin(mb)
        build_weapon(mb, hull, t, theta, kind, scale, tilt, rng)
        mirror_end(mb, mark_, p, hull, centred=centred)

# ---------------------------------------------------------------- radiators --
def add_radiators(mb, hull, p, rng):
    """Heat radiators and solar arrays: never a single bare plate."""
    count = _count(p, 'radiator_count', 12)
    if count <= 0:
        return
    scale = max(0.05, float(getattr(p, 'radiator_scale', 1.0)))
    style = str(getattr(p, 'radiator_style', 'FIN')).upper()
    for i in range(count):
        kind = style
        if style == 'MIXED':
            kind = ('FIN', 'SOLAR', 'WING')[i % 3]
        t = clamp(0.34 + 0.22 * i + rng.spread(0.03), 0.12, 0.86)
        theta = off_centre(rng.spread(0.45) + 0.05, 0.30)
        pos, tan, nrm, bi = surface_frame(hull, t, theta)
        if not grid(hull, p).claim(t, theta, 0.05, 0.35):
            continue
        mark_ = mirror_begin(mb)
        length = hull.L * rng.float(0.13, 0.24) * scale
        width = hull.L * rng.float(0.055, 0.11) * scale
        out = hull.HW * rng.float(0.30, 0.65) * scale
        spar = max(0.006, hull.HW * 0.03)

        # root fairing + pylon: the array visibly grows out of the hull
        mount_pad(mb, hull, t, theta, spar * 3.2, mat=MAT_DARK, height=0.25)
        add_tube(mb, [add(pos, mul(nrm, -0.004)), add(pos, mul(nrm, out * 0.55)),
                      add(pos, mul(nrm, out))], spar, mat=MAT_DARK, segments=8)
        root = add(pos, mul(nrm, out))
        add_box(mb, root, (tan, nrm, bi), (length * 0.14, width * 0.36, spar * 2.4),
                mat=MAT_PAINT)
        # hinge drum
        torus_ring(mb, add(root, mul(tan, -length * 0.44)), bi, tan, nrm,
                   spar * 2.0, spar * 0.8, mat=MAT_DARK, seg_u=12, seg_v=5)

        if kind == 'SOLAR':
            # framed array with a cell grid and a central spar
            centre = add(root, add(mul(tan, -length * 0.55), mul(nrm, width * 0.5)))
            thick = max(0.004, hull.L * 0.004)
            add_box(mb, centre, (tan, nrm, bi), (length, width, thick), mat=MAT_DARK)
            cells = 4
            for k in range(cells):
                f = (k + 0.5) / cells - 0.5
                add_box(mb, add(centre, add(mul(tan, f * length * 0.94), mul(bi, thick * 0.7))),
                        (tan, nrm, bi),
                        (length / cells * 0.86, width * 0.88, thick * 0.9),
                        mat=MAT_GLOW if rng.bool(0.5) else MAT_ACCENT)
            # frame edges
            for sgn in (-1.0, 1.0):
                add_box(mb, add(centre, mul(nrm, sgn * width * 0.5)), (tan, nrm, bi),
                        (length * 1.02, width * 0.05, thick * 1.3), mat=MAT_PAINT)
        elif kind == 'WING':
            # one broad panel with ribs and a tapered tip
            centre = add(root, add(mul(tan, -length * 0.5), mul(nrm, width * 0.55)))
            add_box(mb, centre, (tan, nrm, bi),
                    (length, width, max(0.005, hull.L * 0.005)), mat=MAT_PAINT)
            for k in range(5):
                f = (k + 0.5) / 5 - 0.5
                add_box(mb, add(centre, mul(tan, f * length * 0.96)), (tan, nrm, bi),
                        (length * 0.03, width * 1.02, hull.L * 0.006), mat=MAT_DARK)
            add_box(mb, add(centre, mul(nrm, width * 0.55)), (tan, nrm, bi),
                    (length * 0.98, width * 0.08, hull.L * 0.007), mat=MAT_DARK)
        else:  # FIN: stacked thin fins
            fins = rng.int(3, 5)
            for k in range(fins):
                f = (k + 0.5) / fins
                c = add(root, add(mul(tan, -length * 0.5),
                                  mul(bi, (f - 0.5) * width * 1.7)))
                add_box(mb, c, (tan, bi, nrm),
                        (length, width * 0.10, spar * 1.4), mat=MAT_DARK)
                add_box(mb, add(c, mul(nrm, spar * 0.5)), (tan, bi, nrm),
                        (length * 0.94, width * 0.06, spar * 0.5), mat=MAT_PAINT)
            add_box(mb, add(root, add(mul(tan, -length * 0.5), mul(nrm, spar * 0.4))),
                    (tan, bi, nrm), (length * 0.98, width * 1.8, spar * 0.7), mat=MAT_DARK)
        mirror_end(mb, mark_, p, hull)

# ------------------------------------------------------------------ RCS jets --
def add_rcs(mb, hull, p, rng):
    count = _count(p, 'rcs_count', 24)
    if count <= 0:
        return
    for i in range(count):
        t = clamp(0.16 + 0.62 * ((i * 0.37) % 1.0) + rng.spread(0.04), 0.06, 0.94)
        theta = off_centre([0.35, -0.35, 2.60, -2.60][i % 4] + rng.spread(0.1), 0.22)
        if blocked(p, hull, t, theta, pad_t=0.02, pad_th=0.2):
            continue
        pos, tan, nrm, bi = surface_frame(hull, t, theta)
        if not grid(hull, p).claim(t, theta, 0.016, 0.14):
            continue
        mark_ = mirror_begin(mb)
        r = max(0.006, hull.HW * 0.05)
        mount_pad(mb, hull, t, theta, r * 1.05, mat=MAT_DARK, height=0.22)
        add_box(mb, add(pos, mul(nrm, r * 0.30)), (tan, bi, nrm),
                (r * 1.5, r * 1.2, r * 0.55), mat=MAT_DARK)
        for a, b in ((1.0, 0.0), (-1.0, 0.0), (0.0, 1.0), (0.0, -1.0)):
            d = normalize(add(mul(tan, a), mul(bi, b)))
            start = add(pos, add(mul(nrm, r * 0.40), mul(d, r * 0.30)))
            end = add(start, add(mul(d, r * 1.5), mul(nrm, r * 0.45)))
            add_tube(mb, [start, end], r * 0.19, mat=MAT_PAINT, segments=6)
            add_dome(mb, end, (d, bi, nrm), r * 0.26, mat=MAT_GLOW, rings=2,
                     segments=8, flat=0.45)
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
            c = (centre[0] - pod_r * 0.93, centre[1] + f * pod_len * 0.7, centre[2])
            add_box(mb, c, ((0.0, 1.0, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)),
                    (pod_len * 0.05, 0.012, pod_r * 0.22), mat=MAT_DARK)
            add_box(mb, (c[0] - 0.004, c[1], c[2]),
                    ((0.0, 1.0, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)),
                    (pod_len * 0.04, 0.014, pod_r * 0.16), mat=MAT_GLASS)
        mirror_end(mb, mark_, p, hull)

