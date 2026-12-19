"""Hull: a lofted super-ellipse body with paint shells and blister volumes."""

import math

from .mesh import (
    MeshBuilder, normalize, cross, sub, add, mul, quat_from_to, apply_matrix,
)
from .rng import Rng, clamp, smoothstep

MAT_MAIN, MAT_PAINT, MAT_ACCENT, MAT_DARK, MAT_GLASS, MAT_GLOW, MAT_CABLE = range(7)

TAU = math.pi * 2.0


class Hull:
    """Analytic hull surface + mesh generation.

    Blender axes: +X right, +Y forward (nose), +Z up.
    t = 0 at the nose, 1 at the tail.
    """

    def __init__(self, p, quality='mid'):
        self.p = p
        self.L = float(p.length)
        self.HW = float(p.width) * 0.5
        self.HH = float(p.height) * 0.5
        self.rings = 44 if quality == 'mid' else (60 if quality == 'high' else 26)
        self.radial = 40 if quality == 'mid' else (52 if quality == 'high' else 22)

        # never let a wild slider value produce a degenerate mesh
        self.L = max(0.4, self.L)
        self.HW = max(0.05, abs(self.HW))
        self.HH = max(0.05, abs(self.HH))

        rng = Rng(int(p.seed) * 7919 + 13)
        self.nose_t = 0.17 + rng.float(0, 0.13)
        self.tail_t = 0.66 + rng.float(0, 0.2)
        self.nose_pow = 0.78 + float(p.nose_sharpness) * 0.5 + rng.spread(0.1)
        self.tail_pow = 0.8 + rng.float(0, 0.7)
        self.w_bulge = rng.spread(0.12)
        self.h_bulge = rng.spread(0.14)
        self.top_bias = 1.0 + rng.spread(0.12)
        self.bottom_bias = 1.0 + rng.spread(0.1)
        self.shoulder = 0.04 + rng.float(0, 0.08)

        # ---------------------------------------------------- shape archetype --
        self.box_extra = 0.0
        self.profile_pow = 1.0
        self.swell = float(getattr(p, 'hull_swell', 0.0))
        self.waist = float(getattr(p, 'hull_waist', 0.0))
        self._apply_archetype(str(getattr(p, 'hull_shape', 'DART')).upper())

        # ------------------------------------------------- hull segmentation --
        self.seg_count = max(0, int(getattr(p, 'hull_segments', 0)))
        self.seg_seam = clamp(float(getattr(p, 'segment_seam', 0.35)), 0.0, 1.0)
        self.seg_scales = []
        if self.seg_count > 0:
            jitter = float(getattr(p, 'segment_jitter', 0.55))
            for i in range(self.seg_count):
                self.seg_scales.append(1.0 + rng.spread(0.16 * jitter))

    def _apply_archetype(self, shape):
        """Bias the nose/tail/bloat parameters so each archetype reads clearly."""
        if shape == 'NEEDLE':
            self.nose_t = 0.30 + self.nose_t * 0.30
            self.nose_pow = max(1.15, self.nose_pow + 0.25)
            self.w_bulge *= 0.5
            self.h_bulge *= 0.5
            self.box_extra = -0.45
        elif shape == 'DART':
            self.nose_t = 0.13 + self.nose_t * 0.25
            self.tail_t = max(self.tail_t, 0.72)
            self.w_bulge += 0.06
            self.box_extra = 0.35
        elif shape == 'BRICK':
            self.nose_t = 0.045
            self.tail_t = 0.94
            self.nose_pow = 0.45
            self.box_extra = 2.1
            self.w_bulge *= 0.25
            self.h_bulge *= 0.25
        elif shape == 'POD':
            self.nose_t = 0.24
            self.tail_t = 0.60
            self.nose_pow = 1.5
            self.w_bulge += 0.30
            self.h_bulge += 0.26
            self.box_extra = 0.6
        elif shape == 'BULB':
            self.w_bulge += 0.42
            self.h_bulge += 0.36
            self.nose_pow = 1.25
        elif shape == 'SLUG':
            self.nose_t = 0.14
            self.tail_t = 0.86
            self.nose_pow = 1.9
            self.w_bulge *= 0.2
            self.h_bulge *= 0.2
            self.box_extra = 1.1
        elif shape == 'HAMMERHEAD':
            self.nose_t = 0.09
            self.tail_t = 0.58
            self.nose_pow = 0.55
            self.w_bulge += 0.55
            self.h_bulge *= 0.55
            self.box_extra = 0.9
        elif shape == 'SPINDLE':
            self.nose_t = 0.18
            self.tail_t = 0.72
            self.nose_pow = 1.15
            self.w_bulge += 0.30
            self.h_bulge += 0.22
            self.waist = max(self.waist, 0.35)
            self.box_extra = 0.25
        elif shape == 'CIGAR':
            self.nose_t = 0.20
            self.tail_t = 0.74
            self.nose_pow = 1.6
            self.w_bulge *= 0.35
            self.h_bulge *= 0.35

    def seg_mod(self, t):
        """Width/height multiplier for the modular hull look (1.0 = smooth)."""
        if self.seg_count <= 0 or not self.seg_scales:
            return 1.0
        n = self.seg_count
        u = clamp(t, 0.0, 0.999999) * n
        k = min(int(u), n - 1)
        frac = u - k
        a = self.seg_scales[k]
        b = self.seg_scales[min(k + 1, n - 1)]
        value = a + (b - a) * smoothstep(frac)
        if self.seg_seam > 0.0 and k < n - 1:
            d = min(frac, 1.0 - frac)
            value *= 1.0 - 0.42 * self.seg_seam * math.exp(-((d / 0.055) ** 2))
        return value

    # ------------------------------------------------------------------ shape --
    def width_at(self, t):
        p = self.p
        if t <= 0:
            return 0.0
        f = 1.0
        nt = self.nose_t
        if t < nt:
            f = smoothstep(t / nt) ** self.nose_pow
        body = smoothstep(clamp((t - nt) / max(1e-4, self.tail_t - nt), 0.0, 1.0))
        f *= 1.0 + self.w_bulge * math.sin(math.pi * body) * 0.45
        f *= 1.0 - 0.03 * body ** 1.4
        f *= 1.0 - 0.04 * math.exp(-(((t - 0.55) / 0.14) ** 2))
        if t > self.tail_t:
            u = smoothstep((t - self.tail_t) / max(1e-4, 1.0 - self.tail_t))
            f *= 1.0 - float(p.tail_taper) * (u ** self.tail_pow)
        f *= self._volume(t)
        return max(0.004, f)

    def height_at(self, t):
        p = self.p
        if t <= 0:
            return 0.0
        nt = self.nose_t * 1.08
        f = 1.0
        if t < nt:
            f = smoothstep(t / nt) ** (self.nose_pow * 0.92)
        body = smoothstep(clamp((t - self.nose_t) / max(1e-4, self.tail_t - self.nose_t), 0.0, 1.0))
        f *= 1.0 + self.h_bulge * math.sin(math.pi * body) * 0.45
        f *= 1.0 - 0.06 * body ** 1.3
        if t > self.tail_t:
            u = smoothstep((t - self.tail_t) / max(1e-4, 1.0 - self.tail_t))
            f *= 1.0 - float(p.tail_taper) * 0.85 * (u ** self.tail_pow)
        f *= self._volume(t)
        return max(0.006, f)

    def _volume(self, t):
        """Swell, waist and per-module scaling, shared by width and height."""
        m = self.seg_mod(t)
        body = math.sin(math.pi * clamp(t, 0.0, 1.0))
        if self.swell:
            m *= 1.0 + self.swell * 0.45 * body
        if self.waist:
            m *= 1.0 - self.waist * 0.55 * math.exp(-(((t - 0.5) / 0.12) ** 2))
        return max(0.05, m)

    def exp(self):
        e = 2.0 + 5.0 * (float(self.p.roundness) ** 1.25) + self.box_extra
        return max(1.9, min(14.0, e))

    def center_z(self, t):
        p = self.p
        return float(p.spine_curve) * self.HH * (0.85 * t * t - 0.12) + math.sin(t * math.pi) * self.HH * self.shoulder

    def point(self, t, theta, offset=0.0):
        p = self.p
        w = self.HW * self.width_at(t)
        h = self.HH * self.height_at(t)
        ct, st = math.cos(theta), math.sin(theta)
        e = 2.0 / self.exp()
        ax = (abs(ct) ** e) * (1.0 if ct >= 0 else -1.0)
        ay = (abs(st) ** e) * (1.0 if st >= 0 else -1.0)
        # smooth belly squash (no hard chine)
        flat = clamp(-st, 0.0, 1.0)
        ay *= 1.0 - 0.38 * float(p.belly_flat) * smoothstep(flat)
        x = w * ax
        z = h * ay + self.center_z(t)
        if offset:
            cz = z - self.center_z(t)
            n = math.hypot(x, cz) or 1.0
            x += (x / n) * offset
            z += (cz / n) * offset
        y = self.L * 0.5 - t * self.L
        return (x, y, z)

    def normal(self, t, theta):
        eps = 0.004
        p0 = self.point(clamp(t - eps, 0, 1), theta)
        p1 = self.point(clamp(t + eps, 0, 1), theta)
        q0 = self.point(t, theta - 0.02)
        q1 = self.point(t, theta + 0.02)
        n = cross(sub(q1, q0), sub(p1, p0))
        return normalize(n)

    # ------------------------------------------------------------------- mesh --
    def ring(self, t, n=None, offset=0.0):
        """Ring of n points, evenly spaced by arc length for clean shading."""
        n = n or self.radial
        fine = max(n * 6, 96)
        raw = [self.point(t, (k / fine) * TAU, offset) for k in range(fine)]
        cum = [0.0]
        for k in range(1, fine + 1):
            a = raw[k - 1]
            b = raw[k % fine]
            cum.append(cum[-1] + math.dist(a, b))
        total = cum[-1] or 1.0
        out = []
        j = 0
        for i in range(n):
            target = total * i / n
            while j < fine - 1 and cum[j + 1] < target:
                j += 1
            seg = cum[j + 1] - cum[j] or 1.0
            f = (target - cum[j]) / seg
            a = raw[j]
            b = raw[(j + 1) % fine]
            out.append((a[0] + (b[0] - a[0]) * f,
                        a[1] + (b[1] - a[1]) * f,
                        a[2] + (b[2] - a[2]) * f))
        return out

    def facets_n(self):
        """Cross-section segment count actually used by the mesh."""
        return self.facets() or max(8, self.radial)

    def sagitta(self, t=None):
        """How far the polygon chords sit *inside* the analytic surface.

        Every add-on part has to be raised by at least this much or it sinks
        into the hull (the facets are chords between the sampled points).
        """
        seg = self.facets_n()
        if t is None:
            r = max(self.HW, self.HH)
        else:
            r = max(self.HW * self.width_at(t), self.HH * self.height_at(t))
        return r * (1.0 - math.cos(math.pi / max(6, seg)))

    def surface_point(self, t, theta, lift=0.0, seat=0.0):
        """Point on the *rendered* surface (sagitta compensated), then lifted."""
        return self.point(clamp(t, 0.0, 1.0), theta,
                          offset=self.sagitta(t) + float(lift) - float(seat))

    def facets(self):
        """Number of cross-section facets (0 = smooth circle)."""
        try:
            n = int(getattr(self.p, 'hull_facets', 0))
        except Exception:
            n = 0
        return n if n >= 5 else 0

    def build(self, mb, include_paint=True):
        nf = self.facets()
        rings = []
        for i in range(self.rings):
            t = 0.004 + (i / (self.rings - 1)) * 0.992
            if nf:
                # equal-angle points keep every panel planar; no arc-length warp
                rings.append([self.point(t, (k / nf) * TAU) for k in range(nf)])
            else:
                rings.append(self.ring(t))

        verts = [v for ring in rings for v in ring]
        faces = []
        R = nf if nf else self.radial
        smooth_hull = not nf
        for i in range(self.rings - 1):
            for j in range(R):
                j2 = (j + 1) % R
                a = i * R + j
                b = i * R + j2
                c = (i + 1) * R + j2
                d = (i + 1) * R + j
                faces.append((a, b, c, d))
        mb.add(verts, faces, mat=MAT_MAIN, smooth=smooth_hull)

        # nose and tail caps
        mb.add_convex_fan(rings[0], mat=MAT_MAIN, smooth=smooth_hull, flip=True)
        mb.add_convex_fan(rings[-1], mat=MAT_MAIN, smooth=smooth_hull, flip=False)

        if include_paint:
            self._paint(mb)
        self._trim_bands(mb)
        self._panel_lines(mb)
        self._blisters(mb)

    def _trim_bands(self, mb):
        """Raised structural frames around the hull.

        A smooth loft never reads as built hardware on its own: real hull art
        breaks it with a handful of thick, chamfered structural bands.  Each
        band is a small loft of its own - flat top, bevelled shoulders - so the
        edge catches a highlight instead of ending in a hard step.
        """
        strength = float(getattr(self.p, 'trim_bands', 1.0))
        if strength <= 0.01:
            return
        ts = []
        if self.seg_count > 1:
            for k in range(1, self.seg_count):
                ts.append(k / float(self.seg_count))
        for base in (0.315, 0.63, 0.87):
            if all(abs(base - s) > 0.055 for s in ts):
                ts.append(base)
        self.bands = list(ts)          # details avoid these strips
        nf = self.facets()
        R = nf if nf else self.radial
        lift = (self.HW * 0.0075 + self.HH * 0.004) * strength
        for t in ts:
            if t <= 0.06 or t >= 0.94:
                continue
            w = 0.0065 + 0.0045 * strength
            R = nf if nf else self.radial
            # three separate strips (rise, crown, fall) so the creases stay
            # crisp: shared vertices would smooth the chamfer into a bulge
            strips = (((t - 2.0 * w, 0.0), (t - 1.15 * w, 0.55), (t - 0.85 * w, 1.0)),
                      ((t - 0.85 * w, 1.0), (t + 0.85 * w, 1.0)),
                      ((t + 0.85 * w, 1.0), (t + 1.15 * w, 0.55), (t + 2.0 * w, 0.0)))
            for strip in strips:
                rows = []
                for (tt, f) in strip:
                    row = []
                    for j in range(R):
                        th = (j / R) * TAU
                        row.append(self.point(tt, th,
                                              offset=self.sagitta(tt) + lift * f
                                              + 0.0012))
                    rows.append(row)
                mb.add_quad_grid(rows, mat=MAT_MAIN, smooth=not nf, close_v=True)

    def _panel_lines(self, mb):
        """Engraved plate seams: the single strongest "hard surface" cue.

        Two families of thin dark bands sit a hair above the hull: longitudinal
        seams running nose to tail and circumferential seams splitting the hull
        into plate rings.  Density comes from ``panel_lines``.
        """
        density = float(getattr(self.p, 'panel_lines', 1.0))
        if density <= 0.01:
            return
        lift = 0.0016

        # longitudinal seams
        n_long = max(2, min(26, int(10 * density)))
        t0, t1 = 0.055, 0.955
        steps = 26
        for k in range(n_long):
            theta = (k + 0.5) * (TAU / n_long)
            w = 0.010 + 0.006 * density
            grid = []
            for i in range(steps + 1):
                t = t0 + (t1 - t0) * i / steps
                env = 1.0
                if t < 0.12:
                    env = smoothstep(t / 0.12)
                elif t > 0.88:
                    env = smoothstep((0.955 - t) / 0.075)
                ww = w * max(0.0, env)
                row = [self.point(t, theta + (j / 2 * 2 - 1) * ww,
                                  offset=lift + self.sagitta(t) + 0.0008)
                       for j in range(3)]
                grid.append(row)
            mb.add_quad_grid(grid, mat=MAT_DARK, smooth=True)

        # circumferential seams
        n_ring = max(2, min(34, int(12 * density)))
        ring_w = 0.0042
        for k in range(n_ring):
            t = clamp(0.14 + (0.78 * (k + 0.6) / n_ring), 0.05, 0.95)
            seg = 16
            grid = []
            for i in range(3):
                tt = t + (i - 1) * ring_w
                row = []
                for j in range(seg + 1):
                    th = (j / seg) * TAU
                    row.append(self.point(tt, th, offset=lift + self.sagitta(tt)))
                grid.append(row)
            mb.add_quad_grid(grid, mat=MAT_DARK, smooth=True)

    def _patch(self, mb, t0, t1, range_fn, mat, cols=6, rows=20, off=0.012):
        grid = []
        for i in range(rows + 1):
            t = t0 + (t1 - t0) * i / rows
            a0, a1 = range_fn(t)
            row = []
            for j in range(cols + 1):
                a = a0 + (a1 - a0) * j / cols
                p = self.point(t, a)
                row.append(add(p, mul(self.normal(t, a), off + self.sagitta(t))))
            grid.append(row)
        verts = [v for row in grid for v in row]
        faces = []
        for i in range(rows):
            for j in range(cols):
                a = i * (cols + 1) + j
                b = a + 1
                c = a + cols + 2
                d = a + cols + 1
                faces.append((a, b, c, d))
        mb.add(verts, faces, mat=mat, smooth=True)

    def _paint(self, mb):
        top = math.pi * 0.5
        # dorsal livery patch, tapering towards the tail
        def dorsal(t):
            env = smoothstep(clamp((t - 0.28) / 0.12, 0, 1)) * smoothstep(clamp((0.98 - t) / 0.1, 0, 1))
            w = (0.15 * (1.0 - 0.4 * smoothstep((t - 0.5) / 0.4)) + 0.015) * env
            return (top - w, top + w)

        self._patch(mb, 0.28, 0.90, dorsal, MAT_PAINT, cols=6, rows=22, off=0.008)

        # pinstripes along both flanks
        for side in (0.0, math.pi):
            def stripe(t, side=side):
                c = side + (0.05 if side == 0 else -0.05)
                env = smoothstep(clamp((t - 0.24) / 0.12, 0, 1)) * smoothstep(clamp((0.92 - t) / 0.1, 0, 1))
                w = (0.020 + 0.008 * math.sin(t * math.pi)) * env
                return (c - w, c + w)

            self._patch(mb, 0.24, 0.92, stripe, MAT_ACCENT, cols=2, rows=20, off=0.007)

    def _blisters(self, mb):
        """Secondary hull volumes ("shape amount"), mirrored for balance."""
        p = self.p
        count = int(p.shape_amount)
        if count <= 0:
            return
        prng = Rng(int(p.seed) * 3571 + 91)
        for i in range(count):
            t = clamp(0.34 + i * 0.14 + prng.spread(0.04), 0.1, 0.86)
            theta0 = prng.pick([0.5, 1.05, 2.2, 0.9]) + prng.spread(0.12)
            mag = prng.magnitude()
            r = max(0.012, float(p.shape_scale) * self.HW * 0.17 * (1 + prng.spread(float(p.shape_random) * 0.45)) * (0.75 + mag * 0.3))
            length = self.L * (0.13 + mag * 0.14)
            push = float(p.shape_offset) * self.HW * 0.06
            mat = MAT_MAIN if prng.bool(0.72) else (MAT_PAINT if prng.bool(0.55) else MAT_DARK)
            for sgn in (1.0, -1.0):
                # mirror across X (theta -> pi - theta), not top/bottom
                theta = theta0 if sgn > 0 else math.pi - theta0
                base = self.point(t, theta)
                nrm = self.normal(t, theta)
                tangent = normalize(sub(self.point(clamp(t + 0.01, 0, 1), theta),
                                       self.point(clamp(t - 0.01, 0, 1), theta)))
                center = add(base, mul(nrm, r * 0.02 + push))
                self._capsule(mb, center, tangent, nrm, r, length, mat)

    def _capsule(self, mb, center, tangent, normal, radius, length, mat):
        rings = 9
        rad = 14
        n = normalize(normal)
        tan = normalize(sub(tangent, mul(n, sum(a * b for a, b in zip(tangent, n)))))
        bi = cross(tan, n)
        # local frame: capsule axis along the hull tangent, flattened along the normal
        grid = []
        for i in range(rings):
            s = i / (rings - 1)
            f = math.sqrt(max(0.001, 1.0 - abs(2 * s - 1) ** 4))
            rr = radius * (0.10 + 0.90 * f)
            ring = []
            for j in range(rad):
                a = (j / rad) * TAU
                lx, ly, lz = math.cos(a) * rr * 1.15, (s - 0.5) * length, math.sin(a) * rr * 0.45
                ring.append(add(center, add(mul(bi, lx), add(mul(tan, ly), mul(n, lz)))))
            grid.append(ring)
        verts = [v for ring in grid for v in ring]
        faces = []
        for i in range(rings - 1):
            for j in range(rad):
                j2 = (j + 1) % rad
                a = i * rad + j
                b = i * rad + j2
                c = (i + 1) * rad + j2
                d = (i + 1) * rad + j
                faces.append((a, b, c, d))
        mb.add(verts, faces, mat=mat, smooth=True)
        # rounded ends
        mb.add_convex_fan(grid[0], mat=mat, smooth=True, flip=True,
                          cap_center=add(center, mul(tan, -length * 0.5)))
        mb.add_convex_fan(grid[-1], mat=mat, smooth=True, flip=False,
                          cap_center=add(center, mul(tan, length * 0.5)))


def build_hull(mb, p, quality='mid'):
    hull = Hull(p, quality)
    hull.build(mb)
    return hull
