"""Surface details: canopy, pipes, greebles, bumps and divots, antennas."""

import math

from .hull import (MAT_MAIN, MAT_PAINT, MAT_ACCENT, MAT_DARK, MAT_GLASS, MAT_GLOW,
                    MAT_CABLE)
from .mesh import normalize, cross, sub, add, mul, dot
from .rng import Rng, clamp, lerp

TAU = math.pi * 2.0


# -------------------------------------------------------------------- helpers --
def surface_frame(hull, t, theta, lift=0.0, seat=0.0):
    """Frame on the *rendered* hull surface (sagitta compensated).

    ``lift`` raises the frame above the skin, ``seat`` sinks it into the hull
    (used for recessed details such as vent cavities).  Everything mounted on
    the hull goes through here, so nothing floats and nothing is swallowed.
    """
    t = clamp(t, 0.0, 1.0)
    if hasattr(hull, 'surface_point'):
        pos = hull.surface_point(t, theta, lift=lift, seat=seat)
    else:
        pos = hull.point(t, theta, offset=float(lift) - float(seat))
    tan = normalize(sub(hull.point(clamp(t + 0.01, 0, 1), theta),
                        hull.point(clamp(t - 0.01, 0, 1), theta)))
    nrm = hull.normal(t, theta)
    bi = cross(tan, nrm)
    return pos, tan, nrm, bi


def off_centre(theta, margin):
    """Keep an angle out of the dorsal/ventral centreline band.

    Parts are placed on one side only and then mirrored, so they may not
    straddle x = 0 (that would double the geometry and look wrong).
    """
    pole = math.pi * 0.5
    wrapped = ((theta + pole) % math.pi) - pole      # in [-pi/2, pi/2)
    if abs(wrapped) >= margin:
        return theta
    step = margin - abs(wrapped)
    return theta - step if math.cos(theta) >= 0.0 else theta + step


def mount_pad(mb, hull, t, theta, radius, mat=MAT_DARK, height=0.35):
    """A shallow mounting boss so mounted parts visibly sit on the skin."""
    pos, tan, nrm, bi = surface_frame(hull, t, theta)
    # flared skirt + boss: a machined socket that grows out of the skin
    add_dome(mb, add(pos, mul(nrm, -radius * 0.14)), (tan, bi, nrm), radius * 1.32,
             mat=mat, rings=2, segments=16, flat=0.13, cap=False)
    add_dome(mb, add(pos, mul(nrm, -radius * 0.07)), (tan, bi, nrm), radius,
             mat=mat, rings=3, segments=16, flat=height, cap=True)


def add_raised_patch(mb, hull, t, theta, dt, dth, lift, mat_top=MAT_PAINT,
                     mat_side=MAT_DARK, rows=3, cols=3, inset=0.14):
    """A plate with real thickness: raised face + four side walls.

    Used for hull panels, hatch covers and armour plates so they read as bolted
    on metal instead of decals floating over the skin.
    """
    def grid(scale, up):
        g = []
        for r in range(rows + 1):
            fr = (r / rows - 0.5) * dt * scale
            row = []
            for c in range(cols + 1):
                fc = (c / cols - 0.5) * dth * scale
                row.append(hull.surface_point(clamp(t + fr, 0.01, 0.99),
                                              theta + fc, lift=up))
            g.append(row)
        return g

    base = grid(1.0, 0.0)
    top = grid(1.0 - inset, lift)
    verts = [v for row in base for v in row] + [v for row in top for v in row]
    off = (rows + 1) * (cols + 1)
    faces = []

    def idx(r, c):
        return r * (cols + 1) + c

    for r in range(rows):
        for c in range(cols):
            a, b = idx(r, c), idx(r, c + 1)
            d, e = idx(r + 1, c), idx(r + 1, c + 1)
            faces.append((off + a, off + b, off + e, off + d))
    # side walls
    for c in range(cols):
        faces.append((idx(0, c), idx(0, c + 1), off + idx(0, c + 1), off + idx(0, c)))
        faces.append((idx(rows, c + 1), idx(rows, c), off + idx(rows, c), off + idx(rows, c + 1)))
    for r in range(rows):
        faces.append((idx(r + 1, 0), idx(r, 0), off + idx(r, 0), off + idx(r + 1, 0)))
        faces.append((idx(r, cols), idx(r + 1, cols), off + idx(r + 1, cols), off + idx(r, cols)))
    mb.add(verts, faces, mat=mat_top, smooth=False)
    # dark skirt that sticks out past the plate, so the plate gets a shadow line
    # around its base instead of fading into the hull
    rim = grid(1.10, 0.0008)
    mb.add_quad_grid(rim, mat=mat_side, smooth=True)


def add_inset_panel(mb, hull, t, theta, dt, dth, lift, mat_top=MAT_PAINT,
                    mat_frame=MAT_DARK, frame=0.18, bolts=True):
    """A framed inset panel: raised border, recessed face, corner fasteners.

    This is the single most common panel motif on real hull art - a plate cut
    into the skin with a machined lip around it - and it reads far better than
    a floating slab because the border catches light and the face sits low.
    """
    lift = max(1e-4, lift)
    ft = dt * frame
    fth = dth * frame
    # outer border (raised), then the recessed face inside it
    add_raised_patch(mb, hull, t, theta, dt, dth, lift, mat_top=mat_frame,
                     mat_side=MAT_DARK, rows=2, cols=2, inset=0.06)
    inner_t = dt - 2.0 * ft
    inner_th = dth - 2.0 * fth
    if inner_t > 0.004 and inner_th > 0.02:
        add_raised_patch(mb, hull, t, theta, inner_t, inner_th, lift * 0.28,
                         mat_top=mat_top, mat_side=MAT_DARK, rows=2, cols=2,
                         inset=0.05)
    if bolts:
        pos, tan, nrm, bi = surface_frame(hull, t, theta, lift=lift * 1.02)
        ht = dt * 0.5 - ft * 0.55
        hth = dth * 0.5 - fth * 0.55
        r = min(dt * hull.L, dth * max(hull.HW, hull.HH)) * 0.045
        for st in (-1.0, 1.0):
            for sh in (-1.0, 1.0):
                c = add(pos, add(mul(tan, st * ht), mul(bi, sh * hth)))
                add_dome(mb, c, (tan, bi, nrm), r, mat=MAT_DARK, rings=2,
                         segments=8, flat=0.55)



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
             smooth=True, cap=True, stretch=(1.0, 1.0)):
    ax, ay, az = axes
    # stretch makes the dome elliptical in its own plane: an elongated blister
    # that follows the hull flow instead of a glued-on hemisphere
    rr_ax, rr_ay = float(stretch[0]), float(stretch[1])
    grid = []
    for i in range(rings + 1):
        u = i / rings
        ang = (math.pi * 0.5) * u
        rr = math.cos(ang) * radius
        hh = math.sin(ang) * radius * flat
        row = []
        for j in range(segments):
            a = (j / segments) * TAU
            row.append(add(center, add(mul(ax, math.cos(a) * rr * rr_ax),
                                       add(mul(ay, math.sin(a) * rr * rr_ay), mul(az, hh)))))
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


def mirror_end(mb, mark_, p, hull=None, centred=False):
    """Copy the detail to the other side of the ship (exact X mirror).

    Centred parts (canopy, dorsal containers, single spine turrets) are built
    symmetric by construction and must not be duplicated.
    """
    if centred or not bool(getattr(p, 'mirror_details', True)):
        return
    v0, f0 = mark_
    if len(mb.verts) <= v0:
        return
    mb.mirror_from(v0, f0)

# ------------------------------------------------------------- surface grid --
class SurfaceGrid:
    """Coarse (t, theta) occupancy map so details never overlap each other."""

    def __init__(self, nt=110, nth=72):
        self.nt = nt
        self.nth = nth
        self.cells = set()

    def _t_index(self, t):
        return int(clamp(t, 0.0, 0.999999) * self.nt)

    def _th_index(self, th):
        return int(((th % TAU) / TAU) * self.nth) % self.nth

    def _cells(self, t, theta, dt, dth):
        ti0 = self._t_index(t - dt)
        ti1 = self._t_index(t + dt)
        steps = max(1, int(math.ceil(dth / TAU * self.nth)))
        base = self._th_index(theta)
        out = []
        for ti in range(ti0, ti1 + 1):
            for k in range(-steps, steps + 1):
                out.append((ti, (base + k) % self.nth))
        return out

    def is_free(self, t, theta, dt, dth):
        return all(c not in self.cells for c in self._cells(t, theta, dt, dth))

    def claim(self, t, theta, dt, dth):
        """Reserve a footprint; False when it would collide with something else."""
        cells = self._cells(t, theta, dt, dth)
        for c in cells:
            if c in self.cells:
                return False
        self.cells.update(cells)
        return True


def grid(hull, p=None):
    """The shared occupancy grid for this hull (canopy zones pre-reserved)."""
    g = getattr(hull, '_surface_grid', None)
    if g is None:
        g = SurfaceGrid()
        hull._surface_grid = g
        if p is not None:
            for tz, thz, dtz, dthz in canopy_zones(p, hull):
                for side in (thz, math.pi - thz):
                    g.claim(tz, side, dtz, dthz)
            # structural trim bands run all the way around: keep plates off them
            for tb in getattr(hull, 'bands', ()):
                g.claim(float(tb), 0.0, 0.030, math.pi)
    return g


# ------------------------------------------------------------ clearance zones --
CANOPY_STATIONS = (0.20, 0.34, 0.46, 0.58, 0.68, 0.78)


def canopy_stations(p):
    """Viable canopy stations, spaced so two canopies never overlap."""
    count = max(0, min(6, int(getattr(p, 'canopy_count', 1))))
    cs = max(0.2, float(getattr(p, 'canopy_scale', 1.0)))
    gap = 0.115 * cs * 1.15 + 0.02
    out = []
    for st in CANOPY_STATIONS:
        if len(out) >= count:
            break
        if all(abs(st - prev) >= gap for prev in out):
            out.append(st)
    return out


def canopy_zones(p, hull):
    """(t, theta, half_t, half_theta) boxes kept clear of surface details."""
    cached = getattr(hull, '_clear_zones', None)
    if cached is not None:
        return cached
    cs = max(0.2, float(getattr(p, 'canopy_scale', 1.0)))
    zones = []
    for st in canopy_stations(p):
        zones.append((st, math.pi * 0.5, 0.108 * cs + 0.035, 0.95))
    hull._clear_zones = zones
    return zones


def blocked(p, hull, t, theta, pad_t=0.02, pad_th=0.15):
    """True when (t, theta) falls inside a reserved zone (canopy deck)."""
    for tz, thz, dtz, dthz in canopy_zones(p, hull):
        if abs(t - tz) < dtz + pad_t:
            d = abs(((theta - thz + math.pi) % TAU) - math.pi)
            if d < dthz + pad_th:
                return True
    return False


# --------------------------------------------------------------------- canopy --
def add_canopy(mb, hull, p, rng):
    shape = str(getattr(p, 'canopy_shape', 'BUBBLE')).upper()
    cs = max(0.2, float(getattr(p, 'canopy_scale', 1.0)))
    for idx, station in enumerate(canopy_stations(p)):
        t = station + rng.float(0.0, 0.02)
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
        rows, cols = 12, 16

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
                                               mul(nrm, math.sin(a) * h + lift))))
                grid.append(row)
            verts = [v for row in grid for v in row]
            faces = []
            for i in range(rows):
                for j in range(cols):
                    a = i * (cols + 1) + j
                    faces.append((a, a + 1, a + cols + 2, a + cols + 1))
            mb.add(verts, faces, mat=mat, smooth=smooth)

        if shape == 'BRIDGE':
            add_box(mb, add(pos, mul(nrm, H * 0.30)), (tan, bi, nrm),
                    (Lc * 1.10, W * 1.95, H * 0.95), mat=MAT_MAIN)
            # window band across the bridge face
            patch(0.94, 0.30, H * 0.56, MAT_GLASS)
            add_box(mb, add(pos, mul(nrm, H * 0.90)), (tan, bi, nrm),
                    (Lc * 0.55, W * 1.25, H * 0.14), mat=MAT_DARK)
            for sgn in (-1.0, 1.0):
                add_box(mb, add(add(pos, mul(tan, sgn * Lc * 0.48)), mul(nrm, H * 0.34)),
                        (tan, bi, nrm), (Lc * 0.10, W * 1.7, H * 0.8), mat=MAT_DARK)
        else:
            # gasket frame + glass.  No struts across the glazing and no plate
            # parked in front of it: the canopy must read as one clean bubble.
            patch(1.16, 0.05, 0.004, MAT_DARK, smooth=True)
            patch(1.0, 1.0, 0.008, MAT_GLASS)

# -------------------------------------------------------------------- windows --
def add_vent(mb, hull, rng, t, theta, half_len, half_wid, rows=3, mat=MAT_DARK,
             depth=1.0):
    """A recessed louvered vent: cavity, tilted slats, raised bezel."""
    pos, tan, nrm, bi = surface_frame(hull, t, theta)
    half_len = max(0.01, half_len) * rng.float(0.9, 1.3)
    half_wid = max(0.01, half_wid) * rng.float(0.9, 1.3)
    depth = max(0.2, float(depth))
    cav = min(half_wid, half_len) * 0.22 * depth

    # recessed cavity floor
    add_box(mb, add(pos, mul(nrm, -cav - 0.004)), (tan, bi, nrm),
            (half_len * 2.1, half_wid * 2.1, 0.012), mat=MAT_DARK)
    # cavity side walls
    for sgn in (-1.0, 1.0):
        add_box(mb, add(add(pos, mul(bi, sgn * half_wid * 1.02)), mul(nrm, -cav * 0.5)),
                (tan, bi, nrm), (half_len * 2.15, half_wid * 0.12, cav * 1.4),
                mat=MAT_DARK)
        add_box(mb, add(add(pos, mul(tan, sgn * half_len * 1.02)), mul(nrm, -cav * 0.5)),
                (tan, bi, nrm), (half_len * 0.10, half_wid * 2.15, cav * 1.4),
                mat=MAT_DARK)

    # tilted louvre slats
    rows = max(1, int(rows))
    tilt = math.radians(rng.float(22.0, 38.0))
    ct, st = math.cos(tilt), math.sin(tilt)
    slant = add(mul(nrm, st), mul(tan, ct))          # slat plane direction
    up = normalize(cross(slant, bi))
    for r in range(rows):
        u = (r + 0.5) / rows
        off = (u - 0.5) * 2.0 * half_wid * 0.92
        c = add(add(pos, mul(bi, off)), mul(nrm, -cav * 0.35))
        add_box(mb, c, (slant, bi, up),
                (half_len * 1.9, half_wid * 2.0 / rows * 0.55, half_wid * 0.16),
                mat=MAT_PAINT)

    # raised bezel around the opening
    for sgn in (-1.0, 1.0):
        add_box(mb, add(add(pos, mul(bi, sgn * half_wid * 1.1)), mul(nrm, cav * 0.35)),
                (tan, bi, nrm), (half_len * 2.3, half_wid * 0.18, cav * 0.9),
                mat=mat)
        add_box(mb, add(add(pos, mul(tan, sgn * half_len * 1.1)), mul(nrm, cav * 0.35)),
                (tan, bi, nrm), (half_len * 0.16, half_wid * 2.3, cav * 0.9),
                mat=mat)

def add_vents(mb, hull, p, rng):
    count = max(0, min(60, int(getattr(p, 'vent_count', 0))))
    if count <= 0:
        return
    vscale = max(0.05, float(getattr(p, 'vent_scale', 1.0)))
    lift = max(0.0, float(getattr(p, 'vent_lift', 1.0)))
    unit = min(hull.HW, hull.HH)
    tries = 0
    for i in range(count):
        while True:
            t = rng.float(0.16, 0.88)
            theta = off_centre(rng.float(-1.35, 1.35), 0.30)
            tries += 1
            if not blocked(p, hull, t, theta, pad_t=0.03, pad_th=0.25) or tries > count * 6:
                break
        if not grid(hull, p).claim(t, theta, 0.03, 0.22):
            continue
        mark_ = mirror_begin(mb)
        add_vent(mb, hull, rng, t, theta,
                 unit * rng.float(0.045, 0.095) * vscale,
                 unit * rng.float(0.028, 0.055) * vscale,
                 rows=rng.int(2, 5), depth=0.6 + 0.9 * lift)
        mirror_end(mb, mark_, p, hull)

def _glass_unit(mb, hull, t, theta, w, h, style, rng):
    pos, tan, nrm, bi = surface_frame(hull, t, theta)
    if style in ('ROUND', 'PORTHOLE'):
        rim = 0.16 if style == 'ROUND' else 0.30
        mount_pad(mb, hull, t, theta, w * 1.30, mat=MAT_DARK, height=0.14)
        torus_ring(mb, add(pos, mul(nrm, 0.002)), nrm, tan, bi, w * 1.10, w * rim,
                   mat=MAT_DARK, seg_u=16, seg_v=6)
        add_dome(mb, add(pos, mul(nrm, 0.001)), (tan, bi, nrm), w,
                 mat=MAT_GLASS, rings=2, segments=14, flat=0.26, cap=True)
        if style == 'PORTHOLE':
            for k in range(4):
                a = (k / 4.0) * TAU + 0.4
                c = add(pos, add(mul(tan, math.cos(a) * w * 1.28), mul(bi, math.sin(a) * w * 1.28)))
                add_box(mb, add(c, mul(nrm, w * 0.06)), (tan, bi, nrm),
                        (w * 0.16, w * 0.16, w * 0.18), mat=MAT_ACCENT)
    else:
        # rectangular window in a raised frame
        add_box(mb, add(pos, mul(nrm, h * 0.18)), (tan, bi, nrm),
                (h * 2.2, w * 2.2, h * 0.36), mat=MAT_DARK)
        add_box(mb, add(pos, mul(nrm, h * 0.30)), (tan, bi, nrm),
                (h * 1.75, w * 1.75, h * 0.22), mat=MAT_GLASS)

def add_windows(mb, hull, p, rng):
    count = max(0, min(400, int(getattr(p, 'window_count', 0))))
    if count <= 0:
        return
    style = str(getattr(p, 'window_style', 'STRIP')).upper()
    scale = max(0.05, float(getattr(p, 'window_scale', 1.0)))
    spread = max(0.05, float(getattr(p, 'window_spread', 1.0)))
    lift = max(0.0, float(getattr(p, 'window_lift', 1.0)))
    t0 = clamp(0.32 - 0.12 * spread, 0.05, 0.75)
    t1 = clamp(0.32 + 0.52 * spread, t0 + 0.05, 0.96)
    unit = min(hull.HW, hull.HH)
    rows = [0.32, 0.86, -0.55] if count > 10 else [0.32]

    def sp(t, th, up):
        return hull.surface_point(clamp(t, 0.02, 0.98), th, lift=up)

    if style == 'STRIP':
        bands = max(1, min(len(rows), (count + 5) // 6))
        divs = max(2, min(count, 40))
        for theta in rows[:bands]:
            if not grid(hull, p).claim((t0 + t1) * 0.5, theta, (t1 - t0) * 0.5, 0.12):
                continue
            mark_ = mirror_begin(mb)
            half = 0.018 * scale
            trim = [[sp(t0 + (t1 - t0) * i / 2, theta + (j / 6 * 2 - 1) * half * 1.4, 0.0)
                     for j in range(7)] for i in range(3)]
            mb.add_quad_grid(trim, mat=MAT_DARK, smooth=True)
            face = [[sp(t0 + (t1 - t0) * i / 8, theta + (j / 6 * 2 - 1) * half,
                        0.0012 + 0.0018 * lift) for j in range(7)] for i in range(9)]
            mb.add_quad_grid(face, mat=MAT_GLASS, smooth=True)
            for k in range(1, divs):
                tk = t0 + (t1 - t0) * k / divs
                pos, tan, nrm, bi = surface_frame(hull, tk, theta, lift=0.0016)
                add_box(mb, pos, (tan, bi, nrm),
                        (hull.L * 0.004, half * unit * 2.2, 0.004), mat=MAT_DARK)
            mirror_end(mb, mark_, p, hull)
        return

    if style == 'GRID':
        # matrix of windows behind a single frame plate
        cols = 3
        rows_n = max(1, count // cols)
        rows_n = min(rows_n, 8)
        for theta in rows[:1]:
            if not grid(hull, p).claim((t0 + t1) * 0.5, theta, (t1 - t0) * 0.5, 0.12):
                continue
            mark_ = mirror_begin(mb)
            dt = (t1 - t0)
            dth = 0.16 * scale
            add_raised_patch(mb, hull, (t0 + t1) * 0.5, theta, dt, dth,
                             unit * (0.004 + 0.004 * lift), mat_top=MAT_DARK,
                             rows=2, cols=2, inset=0.06)
            for r in range(rows_n):
                for c in range(cols):
                    tt = t0 + dt * (r + 0.5) / rows_n
                    th = theta + dth * ((c + 0.5) / cols - 0.5) * 0.84
                    pos, tan, nrm, bi = surface_frame(hull, tt, th, lift=0.0035)
                    add_box(mb, pos, (tan, bi, nrm),
                            (dt * hull.L / rows_n * 0.62, dth * unit * 0.55, 0.004),
                            mat=MAT_GLASS)
            mirror_end(mb, mark_, p, hull)
        return

    # discrete windows in rows along both flanks
    per_row = max(1, count // max(1, len(rows)))
    w = unit * 0.026 * scale
    h = unit * 0.019 * scale
    for theta_base in rows:
        for i in range(per_row):
            f = (i + 0.5) / per_row
            t = clamp(t0 + (t1 - t0) * f + rng.spread(0.012), 0.04, 0.95)
            theta = off_centre(theta_base + rng.spread(0.05), 0.20)
            if blocked(p, hull, t, theta, pad_t=0.01, pad_th=0.10):
                continue
            this_style = style
            if style == 'MIXED':
                this_style = ('ROUND', 'SQUARE', 'PORTHOLE', 'GRID')[rng.int(0, 3)]
            if not grid(hull, p).claim(t, theta, 0.012, 0.10):
                continue
            mark_ = mirror_begin(mb)
            _glass_unit(mb, hull, t, theta, w * rng.float(0.8, 1.2),
                        h * rng.float(0.8, 1.2), this_style, rng)
            mirror_end(mb, mark_, p, hull)

def add_light_strips(mb, hull, p, rng):
    """Thin emissive light lines along the flanks, seated in a dark channel."""
    count = max(0, min(24, int(getattr(p, 'lightstrip_count', 0))))
    if count <= 0:
        return
    for i in range(count):
        theta = off_centre(rng.float(0.25, 1.15), 0.35)
        t0 = rng.float(0.12, 0.35)
        t1 = min(0.96, t0 + rng.float(0.25, 0.55))
        half = 0.007 + rng.float(0.0, 0.005)
        if not grid(hull, p).claim((t0 + t1) * 0.5, theta, (t1 - t0) * 0.5, 0.06):
            continue
        mark_ = mirror_begin(mb)
        channel = []
        for k in range(12):
            t = t0 + (t1 - t0) * k / 11
            env = math.sin(math.pi * (k / 11)) ** 0.45
            row = [hull.surface_point(t, theta + (j / 2 * 2 - 1) * half * env * 1.9,
                                      lift=0.0006) for j in range(3)]
            channel.append(row)
        mb.add_quad_grid(channel, mat=MAT_DARK, smooth=True)
        glow = []
        for k in range(12):
            t = t0 + (t1 - t0) * k / 11
            env = math.sin(math.pi * (k / 11)) ** 0.45
            row = [hull.surface_point(t, theta + (j / 2 * 2 - 1) * half * env,
                                      lift=0.0014) for j in range(3)]
            glow.append(row)
        mb.add_quad_grid(glow, mat=MAT_GLOW, smooth=True)
        mirror_end(mb, mark_, p, hull)

# ---------------------------------------------------------------------- pipes --
def _pipe_route(hull, t0, theta0, length, standoff, bends, rng, transverse=False):
    """Routed pipe: riser out of a fitting, straight runs, square elbows, drop.

    Industrial pipework does not wiggle - it leaves a fitting, runs dead
    straight, turns in 90 degree elbows and lands in another fitting.  Every
    point is held at a constant height above the curved hull, so the run follows
    the skin and touches it at both ends.  Returns (points, params) where params
    is the (t, theta, height) triple for each point (used for brackets).
    """
    standoff = max(standoff, hull.HW * 0.010)
    pts, params = [], []

    def emit(t, th, h):
        tt = clamp(t, 0.03, 0.97)
        th = clamp(th, -1.30, 1.30)
        pts.append(hull.surface_point(tt, th, lift=h))
        params.append((tt, th, h))

    # 1. riser: climbs out of the fitting on the skin
    for k in range(3):
        emit(t0, theta0, standoff * ((k / 2.0) ** 1.4))
    t, th = t0, theta0
    nturns = max(0, min(3, int(bends)))
    seg = max(0.02, length / (nturns + 1))
    # equal arc length in both parameters: dt=1 is the whole hull length, so a
    # sideways step needs d_theta = dt * L / HW to keep the elbows square
    # a sideways step is only ever a short jog at an elbow, so it stays a
    # detail on the flank instead of wrapping the whole hull
    dth_per_t = 0.85
    side = 1.0 if rng.bool(0.5) else -1.0
    if transverse:
        headings = [(0.0, side), (1.0, 0.0), (0.0, -side), (-1.0, 0.0)]
    else:
        headings = [(1.0, 0.0), (0.0, side), (-1.0, 0.0), (0.0, -side)]
    for i in range(nturns + 1):
        ht, hth = headings[i % len(headings)]
        t_end = clamp(t + ht * seg, 0.05, 0.94)
        th_end = th + hth * seg * dth_per_t
        if abs(th_end) > 1.28:                       # never cross the centreline
            th_end = math.copysign(1.28, th_end)
        for k in (1, 2, 3):
            f = k / 3.0
            emit(t + (t_end - t) * f, th + (th_end - th) * f, standoff)
        t, th = t_end, th_end
    # 3. drop back onto the skin
    for k in range(1, 4):
        f = k / 3.0
        emit(t, th, standoff * max(0.0, 1.0 - f) ** 1.4)
    return pts, params


def _pipe_saddle(mb, hull, t, th, pt, r):
    """A machined collar shoe: the pipe is clamped, not propped up on a post."""
    base = hull.surface_point(t, th, lift=0.0)
    _, tan, nrm, bi = surface_frame(hull, t, th)
    gap = max(r * 0.4, dot(sub(pt, base), nrm))
    # pedestal: wide, short block standing on the skin (not a thin rod)
    add_box(mb, add(base, mul(nrm, gap * 0.5)), (tan, bi, nrm),
            (r * 2.6, r * 2.2, gap * 1.02), mat=MAT_DARK)
    # two clamp halves hugging the pipe
    d = normalize(sub(pt, base))
    for k in (-1.0, 1.0):
        c = add(pt, mul(nrm, -gap * 0.55))
        add_box(mb, add(c, mul(tan, k * r * 0.0)), (tan, bi, nrm),
                (r * 3.0, r * 0.42, gap * 0.9), mat=MAT_DARK)


def add_pipes(mb, hull, p, rng):
    amount = max(0, min(64, int(p.pipes_amount)))
    if amount <= 0:
        return
    style = str(getattr(p, 'pipe_style', 'MIXED')).upper()
    protrude = float(getattr(p, 'pipe_protrude', 1.0))
    bends = int(getattr(p, 'pipe_bends', 1))
    radius = max(0.002, float(p.pipes_radius) * hull.HW * 0.02 + 0.004)
    for i in range(amount):
        kind = style
        if style == 'MIXED':
            kind = ('TUBES', 'EXHAUST', 'HOSES', 'GRILLES')[i % 4]
        tries = 0
        while True:
            # flanks and upper flanks only: a pipe running along the dorsal
            # centreline reads as a hand rail, which is what it must not be
            theta0 = off_centre(rng.float(0.32, 1.16) * (1.0 if rng.bool(0.5) else -1.0), 0.30)
            t0 = 0.16 + rng.float(0.0, 0.42)
            tries += 1
            if not blocked(p, hull, t0, theta0, pad_t=0.02, pad_th=0.2) or tries > 24:
                break
        length = max(0.05, float(p.pipes_length) * (0.24 + rng.float(0.0, 0.26)))
        mark_ = mirror_begin(mb)

        if kind == 'GRILLES':
            add_vent(mb, hull, rng, clamp(t0 + length * 0.2, 0.16, 0.88), theta0,
                     hull.HW * 0.055 * float(getattr(p, 'vent_scale', 1.0)) * (0.8 + 0.5 * protrude),
                     hull.HW * 0.030, rows=3, mat=MAT_DARK)
            mirror_end(mb, mark_, p, hull)
            continue

        thin = kind == 'HOSES'
        r = radius * (0.85 if thin else 1.0)
        # tight to the skin: a pipe lying on the hull, not floating above it
        standoff = radius * (1.15 + 0.9 * abs(protrude)) * (0.85 if thin else 1.0)
        # hoses hang in short transverse loops, rigid pipes run lengthwise
        transverse = thin
        if transverse:
            length *= 0.55
        pts, params = _pipe_route(hull, t0, theta0, length, standoff,
                                  min(bends, 1) if thin else bends, rng,
                                  transverse=transverse)
        # a long run must not plough through the canopy or a trim band
        if any(blocked(p, hull, tp, thp, pad_t=0.0, pad_th=0.08)
               for tp, thp, _h in params[3:-3]):
            continue
        mat = MAT_DARK if thin else [MAT_DARK, MAT_ACCENT, MAT_DARK][rng.int(0, 2)]
        add_tube(mb, pts, r, mat=mat, segments=10, cap=True)
        # companion lines: pipework runs in bundles on a real hull, so hang
        # thinner lines off the main one and bind them at both ends
        companions = rng.int(0, 2)
        dth = (r * 2.3) / max(hull.HW, 0.1)
        for ci in range(companions):
            cth = (1.0 if ci % 2 == 0 else -1.0) * dth * ((ci // 2) + 1)
            cpts = []
            for tp, thp, hp in params:
                cpts.append(hull.surface_point(tp, clamp(thp + cth, -1.28, 1.28),
                                               lift=hp * 0.85))
            add_tube(mb, cpts, r * 0.55, mat=MAT_DARK, segments=8, cap=True)
            # small junction collars along the companion line
            for k in (len(cpts) // 3, 2 * len(cpts) // 3):
                torus_ring(mb, cpts[k], normalize(sub(cpts[k + 1], cpts[k - 1])),
                           (0.0, 0.0, 1.0), (1.0, 0.0, 0.0), r * 1.15, r * 0.28,
                           mat=MAT_PAINT, seg_u=8, seg_v=4)
            if companions > 0:
                pass
        # manifolds: a machined block that gathers the bundle at each end
        if companions:
            for idx, other in ((0, 1), (-1, -2)):
                d = normalize(sub(pts[idx], pts[other]))
                t_e, th_e, _ = params[idx if idx >= 0 else len(params) - 1]
                bpos, btan, bnrm, bbi = surface_frame(hull, t_e, th_e)
                span = abs(dth) * (companions + 1) * 1.15
                add_box(mb, add(bpos, mul(bnrm, r * 1.9)), (btan, bbi, bnrm),
                        (r * 3.6, span * hull.HW * 1.1, r * 3.4), mat=MAT_DARK)
        # end fittings: flange plate + collar where the pipe meets the skin
        for idx, other in ((0, 1), (-1, -2)):
            d = normalize(sub(pts[idx], pts[other]))
            t_f, th_f, _ = params[idx if idx >= 0 else len(params) - 1]
            base = hull.surface_point(t_f, th_f, lift=0.0)
            _, tan_f, nrm_f, bi_f = surface_frame(hull, t_f, th_f)
            add_box(mb, add(base, mul(nrm_f, r * 0.12)), (tan_f, bi_f, nrm_f),
                    (r * 4.6, r * 4.6, r * 0.30), mat=MAT_DARK)
            torus_ring(mb, pts[idx], d, (0.0, 0.0, 1.0), (1.0, 0.0, 0.0),
                       r * 1.95, r * 0.62, mat=MAT_DARK, seg_u=12, seg_v=5)
        if kind == 'EXHAUST':
            mid = pts[len(pts) // 2]
            d = normalize(sub(pts[len(pts) // 2 + 1], pts[len(pts) // 2 - 1]))
            torus_ring(mb, mid, d, (0.0, 0.0, 1.0), (1.0, 0.0, 0.0),
                       r * 1.5, r * 0.5, mat=MAT_GLOW, seg_u=12, seg_v=4)
        # saddles: two or three collars, so the run is clamped instead of caged
        n_pts = len(pts)
        cand = [3, n_pts // 2, n_pts - 4]
        for k in cand:
            if 1 < k < n_pts - 1:
                t_p, th_p, h_p = params[k]
                if h_p < standoff * 0.5:
                    continue
                _pipe_saddle(mb, hull, t_p, th_p, pts[k], r)
        mirror_end(mb, mark_, p, hull)


# -------------------------------------------------------------------- cables --
def add_cables(mb, hull, p, rng):
    """Cables clipped along the skin: they touch the hull along their whole run."""
    count = max(0, min(40, int(getattr(p, 'cable_count', 0))))
    if count <= 0:
        return
    thick = max(0.2, float(getattr(p, 'cable_thickness', 1.0)))
    r = max(0.004, hull.HW * 0.011 * thick)
    for i in range(count):
        placed = False
        for attempt in range(14):
            theta = off_centre(rng.float(-1.25, 1.25), 0.20)
            t0 = rng.float(0.12, 0.74)
            length = rng.float(0.18, 0.42)
            t0 = min(t0, 0.94 - length)
            # thin claims: cables are only a few centimetres wide, so they can
            # share a hull with panels and greebles
            if grid(hull, p).claim(t0 + length * 0.5, theta, length * 0.5, 0.028):
                placed = True
                break
        if not placed:
            continue
        drift = rng.spread(0.05)
        mark_ = mirror_begin(mb)
        # dense sampling: a cable must hug the curved skin, so each sample is
        # only a few centimetres from the next (sparse samples would let the
        # straight tube dip under the hull between them)
        steps = 26
        pts = []
        for k in range(steps):
            u = k / (steps - 1.0)
            t = clamp(t0 + length * u, 0.03, 0.97)
            th = theta + math.sin(u * math.pi) * drift
            # sits on the skin: the tube radius is its stand-off
            pts.append(hull.surface_point(t, th, lift=r * 1.15))
        add_tube(mb, pts, r, mat=MAT_CABLE, segments=7, cap=True)
        for k in range(2, steps - 2, 4):
            d = normalize(sub(pts[k + 1], pts[k - 1]))
            torus_ring(mb, pts[k], d, (0.0, 0.0, 1.0), (1.0, 0.0, 0.0),
                       r * 1.55, r * 0.34, mat=MAT_DARK, seg_u=8, seg_v=4)
        mirror_end(mb, mark_, p, hull)


# ------------------------------------------------------------------- greebles --
def add_panels(mb, hull, p, rng):
    """Hull plating laid out as a tiled grid - deliberate, not scattered.

    Real hull art follows the structure: a few rows of plates running nose to
    tail, each row split into panels with consistent gaps.  A random scatter of
    plates is exactly what makes procedural ships look machine-made.
    """
    if bool(p.disable_details):
        return
    count = max(0, min(400, int(float(p.panels_amount) * 7)))
    if count <= 0:
        return
    unit = min(hull.HW, hull.HH)
    lift_scale = max(0.0, float(getattr(p, 'panel_lift', 1.0)))
    style = str(getattr(p, 'panel_style', 'MIXED')).upper()
    rows = max(3, min(9, int(3 + count * 0.22)))
    cols = max(2, min(6, int(2 + count * 0.18)))
    t0, t1 = 0.13, 0.87
    span = (t1 - t0) / rows
    th_span = 2.6 / cols
    made = 0
    for r in range(rows):
        t_mid = t0 + (r + 0.5) * span
        dt = span * rng.float(0.58, 0.84)
        for c in range(cols):
            if made >= count:
                break
            theta = -1.3 + (c + 0.5) * th_span + rng.spread(0.05)
            dth = th_span * rng.float(0.48, 0.78)
            kind = style
            if style == 'MIXED':
                kind = 'FRAME' if rng.bool(0.62) else 'RAISED'
            lift = unit * (0.005 + 0.015 * max(0.05, lift_scale)) * rng.float(0.7, 1.3)
            mat = MAT_PAINT if rng.bool(0.55) else (MAT_DARK if rng.bool(0.55) else MAT_ACCENT)
            if not grid(hull, p).claim(t_mid, theta, dt * 0.55, dth * 0.55):
                continue
            mark_ = mirror_begin(mb)
            if kind == 'FRAME':
                add_inset_panel(mb, hull, t_mid, theta, dt, dth, lift, mat_top=mat,
                                mat_frame=MAT_PAINT if rng.bool(0.5) else MAT_DARK,
                                frame=rng.float(0.14, 0.26), bolts=rng.bool(0.55))
            else:
                add_raised_patch(mb, hull, t_mid, theta, dt, dth, lift, mat_top=mat,
                                 rows=2, cols=2, inset=0.16)
            # a service hatch on some plates keeps the grid from reading as tiles
            if rng.bool(0.28):
                ht = clamp(t_mid + rng.spread(dt * 0.22), 0.03, 0.97)
                hth = theta + rng.spread(dth * 0.22)
                pos, tan, nrm, bi = surface_frame(hull, ht, hth, lift=lift)
                rr = min(dt * 0.30 * hull.L, dth * 0.30 * max(hull.HW, hull.HH))
                torus_ring(mb, pos, nrm, tan, bi, rr, rr * 0.20, mat=MAT_DARK,
                           seg_u=12, seg_v=5)
                add_dome(mb, add(pos, mul(nrm, rr * 0.02)), (tan, bi, nrm), rr * 0.78,
                         mat=MAT_PAINT, rings=2, segments=12, flat=0.30)
            mirror_end(mb, mark_, p, hull)
            made += 1


def add_greebles(mb, hull, p, rng):
    count = max(0, min(2000, int(p.greeble_amount * 18)))
    if count <= 0:
        return
    scale = float(p.greeble_scale)
    lift_scale = max(0.0, float(getattr(p, 'greeble_lift', 1.0)))
    unit0 = min(hull.HW, hull.HH)
    # cluster the machinery where a real ship keeps it: engine bay, hangar,
    # the mid service spine and the sensor deck.  Sparse everywhere else is
    # what gives the hull its clean/dense rhythm.
    cluster = max(0.0, min(1.0, float(getattr(p, 'greeble_cluster', 0.7))))
    ncl = 3 if count > 40 else 2
    centres = []
    for k, base in enumerate((0.87, 0.63, 0.43, 0.19)[:ncl]):
        centres.append((clamp(base + rng.spread(0.05), 0.10, 0.93),
                        off_centre(rng.spread(0.95), 0.28)))
    for i in range(count):
        clustered = bool(centres) and rng.float(0.0, 1.0) < cluster
        if clustered:
            ct, cth = centres[rng.int(0, len(centres) - 1)]
            t = clamp(ct + rng.spread(0.055), 0.08, 0.93)
            theta = off_centre(cth + rng.spread(0.42), 0.2)
        else:
            t = rng.float(0.10, 0.86)
            theta = off_centre(rng.float(-1.30, 1.30), 0.14)
        pos, tan, nrm, bi = surface_frame(hull, t, theta)
        unit = unit0 * 0.045 * scale * (0.82 if clustered else 1.0)
        foot_t = (unit * 2.0) / max(hull.L, 0.1)
        foot_th = (unit * 2.0) / max(hull.HW, 0.1)
        if blocked(p, hull, t, theta, 0.01, 0.08):
            continue
        if not grid(hull, p).claim(t, theta, foot_t, foot_th):
            continue
        mark_ = mirror_begin(mb)
        sx = unit * rng.float(0.5, 1.9)
        sy = unit * rng.float(0.8, 3.2)
        sz = unit * rng.float(0.30, 1.05) * max(0.15, lift_scale)
        kind = rng.float(0.0, 1.0)
        mat = MAT_DARK if rng.bool(0.55) else (MAT_PAINT if rng.bool(0.5) else MAT_ACCENT)
        if kind < 0.35:
            # boxy unit on a mounting flange
            mount_pad(mb, hull, t, theta, max(sx, sy) * 0.55, mat=MAT_DARK, height=0.2)
            add_box(mb, add(pos, mul(nrm, sz * 0.42)), (tan, bi, nrm), (sx, sy, sz), mat=mat)
            add_box(mb, add(add(pos, mul(nrm, sz * 0.5)), mul(nrm, sz * 0.22)),
                    (tan, bi, nrm), (sx * 0.62, sy * 0.72, sz * 0.44), mat=MAT_DARK)
        elif kind < 0.6:
            # ribbed conduit
            add_tube(mb, [add(pos, mul(tan, sy * 0.75)), add(pos, mul(tan, -sy * 0.75))],
                     sx * 0.34, mat=mat, segments=8)
            for k in range(3):
                f = (k + 0.5) / 3 - 0.5
                torus_ring(mb, add(pos, mul(tan, f * sy * 1.4)), tan, bi, nrm,
                           sx * 0.42, sx * 0.10, mat=MAT_DARK, seg_u=10, seg_v=4)
        elif kind < 0.82:
            # sensor dome on a collar
            mount_pad(mb, hull, t, theta, sx * 0.75, height=0.18)
            add_dome(mb, add(pos, mul(nrm, sz * 0.1)), (tan, bi, nrm), sx * 0.85,
                     mat=mat, rings=3, segments=12, flat=0.52)
            torus_ring(mb, add(pos, mul(nrm, sz * 0.30)), nrm, tan, bi,
                       sx * 0.42, sx * 0.12, mat=MAT_DARK, seg_u=12, seg_v=5)
        else:
            # radiator fin stack, small scale
            n = rng.int(2, 4)
            for k in range(n):
                f = (k + 0.5) / n - 0.5
                c = add(add(pos, mul(bi, f * sy * 0.8)), mul(nrm, sz * 0.5))
                add_box(mb, c, (tan, bi, nrm), (sx * 1.4, sy * 0.12, sz), mat=MAT_DARK)
        # companion detail: machinery arrives in sets, so hang one or two small
        # satellites off the main unit instead of leaving it alone
        for _k in range(rng.int(0, 2)):
            sgn = 1.0 if rng.bool(0.5) else -1.0
            t_c = clamp(t + sgn * (foot_t + (unit * 1.6) / max(hull.L, 0.1)), 0.05, 0.95)
            th_c = theta + rng.spread(foot_th * 1.2)
            if blocked(p, hull, t_c, th_c, 0.008, 0.06):
                continue
            if not grid(hull, p).claim(t_c, th_c, foot_t * 0.9, foot_th * 0.9):
                continue
            cpos, ctan, cnrm, cbi = surface_frame(hull, t_c, th_c)
            cs = unit * rng.float(0.35, 0.8)
            csz = cs * rng.float(0.5, 1.2)
            if rng.bool(0.45):
                # small tank on a collar
                torus_ring(mb, add(cpos, mul(cnrm, cs * 0.02)), cnrm, ctan, cbi,
                           cs * 0.75, cs * 0.12, mat=MAT_DARK, seg_u=12, seg_v=4)
                add_dome(mb, add(cpos, mul(cnrm, -cs * 0.1)), (ctan, cbi, cnrm),
                         cs * 0.72, mat=MAT_PAINT, rings=3, segments=12, flat=0.85,
                         stretch=(1.0, 1.35))
                torus_ring(mb, add(cpos, mul(cnrm, cs * 0.30)), cnrm, ctan, cbi,
                           cs * 0.73, cs * 0.13, mat=MAT_DARK, seg_u=12, seg_v=4)
            elif rng.bool(0.5):
                # small junction box with a cable stub
                add_box(mb, add(cpos, mul(cnrm, csz * 0.5)), (ctan, cbi, cnrm),
                        (cs * 1.5, cs * 1.1, csz), mat=MAT_DARK)
                add_tube(mb, [add(cpos, mul(cnrm, csz * 0.9)),
                              add(cpos, add(mul(cnrm, csz * 0.9),
                                            add(mul(ctan, cs * 0.9), mul(cnrm, cs * 0.25))))],
                         cs * 0.16, mat=MAT_DARK, segments=6)
            else:
                # stacked riser block
                add_box(mb, add(cpos, mul(cnrm, csz * 0.45)), (ctan, cbi, cnrm),
                        (cs * 1.8, cs * 0.9, csz * 0.9), mat=MAT_ACCENT)
                add_box(mb, add(cpos, mul(cnrm, csz * 1.1)), (ctan, cbi, cnrm),
                        (cs * 1.1, cs * 0.7, csz * 0.5), mat=MAT_DARK)
        mirror_end(mb, mark_, p, hull)

# ------------------------------------------------------------ bumps & divots --
def add_bumps(mb, hull, p, rng, count, bump=True):
    rand = float(getattr(p, 'bool_random', 0.5))
    lift_scale = max(0.0, float(getattr(p, 'bool_lift', 1.0)))
    unit0 = min(hull.HW, hull.HH)
    # blisters belong to structure: cluster them along the service spine and the
    # engine bay instead of sprinkling marbles over the whole hull
    ncl = 3
    centres = []
    for k, base in enumerate((0.86, 0.62, 0.34)):
        centres.append((clamp(base + rng.spread(0.05), 0.10, 0.92),
                        off_centre(rng.spread(1.0), 0.34)))
    claimed = 0
    for i in range(count):
        clustered = rng.float(0.0, 1.0) < 0.65
        if clustered:
            ct, cth = centres[rng.int(0, len(centres) - 1)]
            t = clamp(ct + rng.spread(0.07), 0.08, 0.92)
            theta = off_centre(cth + rng.spread(0.30), 0.24)
        else:
            t = rng.float(0.08, 0.90)
            theta = off_centre(rng.float(-1.25, 1.25), 0.16)
        if rand > 0.001:
            t = min(0.95, max(0.05, t + rng.spread(0.10 * rand)))
        unit = unit0 * 0.05 * float(p.bool_scale) * (0.8 + 0.5 * rand)
        if bump:
            r = unit * rng.float(0.55, 1.05 + 0.7 * rand) * max(0.2, lift_scale)
        else:
            r = unit * rng.float(0.45, 0.9 + 0.8 * rand)
        # keep blisters clear of each other: overlapping domes read as noise
        foot_t = (r * 2.1) / max(hull.L, 0.1)
        foot_th = (r * 2.1) / max(hull.HW, 0.1)
        if blocked(p, hull, t, theta, 0.004, 0.05):
            continue
        if not grid(hull, p).claim(t + foot_t * 0.5, theta, foot_t, foot_th):
            continue
        claimed += 1
        pos, tan, nrm, bi = surface_frame(hull, t, theta)
        mark_ = mirror_begin(mb)
        kind = rng.float(0.0, 1.0)
        # every blister sits in a shallow machined collar, so it grows out of the
        # plating instead of being glued on
        if bump:
            stretch = rng.float(1.15, 1.75)
            mat = MAT_MAIN if rng.bool(0.6) else MAT_PAINT
            if kind < 0.42:
                # smooth faired blister: collar, elongated dome, cap plate
                torus_ring(mb, add(pos, mul(nrm, r * 0.02)), nrm, tan, bi,
                           r * 1.02, r * 0.14, mat=MAT_DARK, seg_u=16, seg_v=5)
                add_dome(mb, add(pos, mul(nrm, -r * 0.16)), (tan, bi, nrm), r,
                         mat=mat, rings=4, segments=16, flat=0.62,
                         stretch=(stretch, 1.0))
                add_box(mb, add(pos, mul(nrm, r * 0.36)), (tan, bi, nrm),
                        (r * 0.9, r * 0.42, r * 0.09), mat=MAT_DARK)
            elif kind < 0.70:
                # armoured blister: a tapered block with a faired cap
                add_box(mb, add(pos, mul(nrm, r * 0.18)), (tan, bi, nrm),
                        (r * 1.9 * stretch, r * 1.35, r * 0.36), mat=MAT_DARK)
                add_box(mb, add(pos, mul(nrm, r * 0.34)), (tan, bi, nrm),
                        (r * 1.55 * stretch, r * 1.05, r * 0.16), mat=mat)
                add_dome(mb, add(pos, mul(nrm, r * 0.30)), (tan, bi, nrm), r * 0.55,
                         mat=mat, rings=3, segments=14, flat=0.55,
                         stretch=(stretch, 1.0))
            elif kind < 0.88:
                # round hatch with bolts in a recessed ring
                torus_ring(mb, add(pos, mul(nrm, r * 0.04)), nrm, tan, bi, r,
                           r * 0.20, mat=MAT_DARK, seg_u=18, seg_v=6)
                add_dome(mb, add(pos, mul(nrm, -r * 0.04)), (tan, bi, nrm), r * 0.84,
                         mat=mat, rings=3, segments=16, flat=0.26)
                add_box(mb, add(pos, mul(nrm, r * 0.16)), (tan, bi, nrm),
                        (r * 1.15, r * 0.13, r * 0.10), mat=MAT_ACCENT)
                for k in range(8):
                    a = (k / 8.0) * TAU
                    c = add(pos, add(mul(tan, math.cos(a) * r * 0.94),
                                     mul(bi, math.sin(a) * r * 0.94)))
                    add_dome(mb, add(c, mul(nrm, r * 0.06)), (tan, bi, nrm), r * 0.09,
                             mat=MAT_ACCENT, rings=1, segments=6, flat=0.8)
            else:
                # low fairing with a scan strip along its spine
                torus_ring(mb, add(pos, mul(nrm, r * 0.01)), nrm, tan, bi,
                           r * 1.1, r * 0.10, mat=MAT_DARK, seg_u=16, seg_v=4)
                add_dome(mb, add(pos, mul(nrm, -r * 0.22)), (tan, bi, nrm), r * 1.1,
                         mat=mat, rings=3, segments=16, flat=0.46,
                         stretch=(stretch * 1.2, 1.0))
                add_box(mb, add(pos, mul(nrm, r * 0.14)), (tan, bi, nrm),
                        (r * 2.0 * stretch, r * 0.18, r * 0.06), mat=MAT_GLOW)
        else:
            # crater: recessed dark disc, layered rim, inner grate
            ring = []
            seg = 16
            for j in range(seg):
                a = (j / seg) * TAU
                ring.append(add(pos, add(mul(tan, math.cos(a) * r),
                                         mul(bi, math.sin(a) * r))))
            mb.add_convex_fan(ring, mat=MAT_DARK, smooth=False, flip=False,
                              cap_center=add(pos, mul(nrm, -r * 0.30)))
            torus_ring(mb, pos, nrm, tan, bi, r * 1.04, r * 0.24, mat=MAT_PAINT)
            torus_ring(mb, add(pos, mul(nrm, -r * 0.10)), nrm, tan, bi, r * 0.80,
                       r * 0.10, mat=MAT_DARK)
            for k in (-1, 0, 1):
                add_box(mb, add(add(pos, mul(nrm, -r * 0.18)), mul(bi, k * r * 0.34)),
                        (tan, bi, nrm), (r * 1.35, r * 0.13, r * 0.16), mat=MAT_PAINT)
        mirror_end(mb, mark_, p, hull)

def torus_ring(mb, center, nrm, ax, ay, major, minor, mat=MAT_PAINT, seg_u=14, seg_v=6):
    rings = []
    for i in range(seg_u):
        u = (i / seg_u) * TAU
        cu, su = math.cos(u), math.sin(u)
        ring = []
        for j in range(seg_v):
            v = (j / seg_v) * TAU
            rr = major + minor * math.cos(v)
            ring.append(add(center, add(mul(ax, rr * cu), add(mul(ay, rr * su), mul(nrm, minor * math.sin(v))))))
        rings.append(ring)
    mb.add_quad_grid(rings, mat=mat, smooth=True, close_u=True, close_v=True)


# ------------------------------------------------------------------- antennas --
def add_antennas(mb, hull, p, rng, count):
    """Sensor masts: a stepped base, a braced mast and a real instrument head.

    A bare vertical rod with a marble on top reads as a fence post, so every
    mast gets a machined pedestal, tripod bracing and a sensor head (either a
    scanned arm with a whip or a dish on a yoke).
    """
    unit = min(hull.HW, hull.HH)
    for i in range(count):
        t = rng.float(0.30, 0.72)
        theta = off_centre(math.pi * 0.5 + rng.spread(1.2), 0.30)
        if blocked(p, hull, t, theta, pad_t=0.03, pad_th=0.3):
            t = clamp(t + 0.18, 0.1, 0.9)
        pos, tan, nrm, bi = surface_frame(hull, t, theta)
        if not grid(hull, p).claim(t, theta, 0.035, 0.22):
            continue
        mark_ = mirror_begin(mb)
        h = hull.L * rng.float(0.055, 0.105)
        base = add(pos, mul(nrm, 0.002))
        mount_pad(mb, hull, t, theta, unit * 0.13, mat=MAT_DARK, height=0.22)

        # stepped pedestal: wide collar, then a narrower trunk box
        add_box(mb, add(base, mul(nrm, h * 0.030)), (tan, bi, nrm),
                (unit * 0.20, unit * 0.20, h * 0.060), mat=MAT_PAINT)
        add_box(mb, add(base, mul(nrm, h * 0.085)), (tan, bi, nrm),
                (unit * 0.13, unit * 0.13, h * 0.075), mat=MAT_DARK)

        # tripod bracing from the collar up the lower mast
        top_brace = add(base, mul(nrm, h * 0.52))
        for a in range(3):
            ang = (a / 3.0) * TAU + 0.45
            foot = add(add(base, mul(nrm, h * 0.02)),
                       add(mul(tan, math.cos(ang) * unit * 0.155),
                           mul(bi, math.sin(ang) * unit * 0.155)))
            add_tube(mb, [foot, top_brace], unit * 0.0085, mat=MAT_DARK,
                     segments=5, cap=True)

        # tapered mast: thick lower section, thin upper section
        add_tube(mb, [add(base, mul(nrm, h * 0.10)), top_brace],
                 unit * 0.020, mat=MAT_DARK, segments=8)
        add_tube(mb, [top_brace, add(base, mul(nrm, h * 0.92))],
                 unit * 0.011, mat=MAT_PAINT, segments=8)
        # ring collars where the sections join
        for f in (0.52, 0.72):
            torus_ring(mb, add(base, mul(nrm, h * f)), nrm, tan, bi,
                       unit * 0.020, unit * 0.006, mat=MAT_DARK,
                       seg_u=10, seg_v=4)

        head = add(base, mul(nrm, h * 0.92))
        if rng.bool(0.55):
            # sensor arm with a scanning head, plus a thin whip
            arm = add(head, add(mul(tan, unit * 0.20), mul(nrm, -h * 0.05)))
            add_tube(mb, [head, add(head, mul(tan, unit * 0.07)), arm],
                     unit * 0.010, mat=MAT_DARK, segments=6)
            add_dome(mb, arm, (tan, bi, nrm), unit * 0.040, mat=MAT_PAINT,
                     rings=3, segments=12, flat=0.62)
            torus_ring(mb, add(arm, mul(nrm, -unit * 0.012)), nrm, tan, bi,
                       unit * 0.030, unit * 0.008, mat=MAT_DARK, seg_u=10, seg_v=4)
            add_tube(mb, [head, add(head, mul(nrm, h * 0.30))],
                     unit * 0.0045, mat=MAT_DARK, segments=4, cap=True)
        else:
            # dish on a yoke
            yoke = add(base, mul(nrm, h * 0.80))
            add_tube(mb, [add(base, mul(nrm, h * 0.55)), yoke],
                     unit * 0.014, mat=MAT_DARK, segments=6)
            for sgn in (-1.0, 1.0):
                add_box(mb, add(yoke, mul(bi, sgn * unit * 0.05)),
                        (tan, bi, nrm), (unit * 0.020, unit * 0.016, unit * 0.10),
                        mat=MAT_DARK)
            dish_c = add(yoke, add(mul(nrm, unit * 0.065), mul(tan, unit * 0.01)))
            add_dome(mb, add(dish_c, mul(nrm, -unit * 0.030)), (tan, bi, nrm),
                     unit * 0.115, mat=MAT_PAINT, rings=4, segments=16, flat=0.40)
            torus_ring(mb, dish_c, nrm, tan, bi, unit * 0.113, unit * 0.010,
                       mat=MAT_DARK, seg_u=16, seg_v=4)
            # feed horn on a tripod over the dish
            horn = add(dish_c, mul(nrm, unit * 0.085))
            for a in range(3):
                ang = (a / 3.0) * TAU
                rim = add(dish_c, add(mul(tan, math.cos(ang) * unit * 0.10),
                                      mul(bi, math.sin(ang) * unit * 0.10)))
                add_tube(mb, [rim, horn], unit * 0.005, mat=MAT_DARK, segments=4)
            add_dome(mb, horn, (tan, bi, nrm), unit * 0.022, mat=MAT_ACCENT,
                     rings=2, segments=10, flat=0.9)
        mirror_end(mb, mark_, p, hull)
