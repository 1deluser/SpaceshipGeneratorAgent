"""Small mesh accumulation helper: vertices, faces, material slots, shading."""

import math


class MeshBuilder:
    """Collects geometry for a single Blender mesh with per-face material index."""

    def __init__(self):
        self.verts = []
        self.faces = []
        self.mats = []
        self.smooth = []

    def add(self, verts, faces, mat=0, smooth=True):
        off = len(self.verts)
        self.verts.extend((float(v[0]), float(v[1]), float(v[2])) for v in verts)
        for f in faces:
            if len(f) < 3:
                continue
            self.faces.append(tuple(off + int(i) for i in f))
            self.mats.append(int(mat))
            self.smooth.append(bool(smooth))
        return self

    def add_quad_grid(self, grid, mat=0, smooth=True, close_u=False, close_v=False, flip=False):
        """grid[i][j] -> vertex. Builds quads between rows (i) and columns (j)."""
        rows = len(grid)
        cols = len(grid[0])
        verts = [p for row in grid for p in row]
        faces = []
        i_max = rows if close_v else rows - 1
        j_max = cols if close_u else cols - 1
        for i in range(i_max):
            i2 = (i + 1) % rows
            for j in range(j_max):
                j2 = (j + 1) % cols
                a = i * cols + j
                b = i * cols + j2
                c = i2 * cols + j2
                d = i2 * cols + j
                faces.append((a, b, c, d) if not flip else (a, d, c, b))
        return self.add(verts, faces, mat=mat, smooth=smooth)

    def add_convex_fan(self, ring, mat=0, smooth=True, flip=False, cap_center=None):
        """Close a ring with a triangle fan around its centre."""
        n = len(ring)
        if cap_center is None:
            cap_center = (
                sum(p[0] for p in ring) / n,
                sum(p[1] for p in ring) / n,
                sum(p[2] for p in ring) / n,
            )
        verts = list(ring) + [cap_center]
        c = n
        faces = []
        for i in range(n):
            j = (i + 1) % n
            faces.append((c, i, j) if not flip else (c, j, i))
        return self.add(verts, faces, mat=mat, smooth=smooth)

    def mirror_from(self, vstart, fstart):
        """Duplicate the geometry added since (vstart, fstart), mirrored on X.

        Exact mirroring keeps the winding order correct (faces reversed), so
        normals stay outward on the copied side.
        """
        off = len(self.verts)
        if off <= vstart:
            return 0
        for i in range(vstart, off):
            x, y, z = self.verts[i]
            self.verts.append((-x, y, z))
        delta = off - vstart
        for k in range(fstart, len(self.faces)):
            f = self.faces[k]
            self.faces.append(tuple(i + delta for i in reversed(f)))
            self.mats.append(self.mats[k])
            self.smooth.append(self.smooth[k])
        return delta

    def bounding_box(self):
        if not self.verts:
            return (0, 0, 0), (0, 0, 0)
        xs = [v[0] for v in self.verts]
        ys = [v[1] for v in self.verts]
        zs = [v[2] for v in self.verts]
        return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))


# ---------------------------------------------------------------- transforms --
def rotate_x(p, ang):
    c, s = math.cos(ang), math.sin(ang)
    return (p[0], p[1] * c - p[2] * s, p[1] * s + p[2] * c)


def rotate_y(p, ang):
    c, s = math.cos(ang), math.sin(ang)
    return (p[0] * c + p[2] * s, p[1], -p[0] * s + p[2] * c)


def rotate_z(p, ang):
    c, s = math.cos(ang), math.sin(ang)
    return (p[0] * c - p[1] * s, p[0] * s + p[1] * c, p[2])


def translate(p, t):
    return (p[0] + t[0], p[1] + t[1], p[2] + t[2])


def scale(p, s):
    if isinstance(s, (int, float)):
        s = (s, s, s)
    return (p[0] * s[0], p[1] * s[1], p[2] * s[2])


def transform_verts(verts, fn):
    return [fn(v) for v in verts]


def normalize(v):
    l = math.sqrt(v[0] ** 2 + v[1] ** 2 + v[2] ** 2) or 1.0
    return (v[0] / l, v[1] / l, v[2] / l)


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def mul(a, k):
    return (a[0] * k, a[1] * k, a[2] * k)


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def quat_from_to(a, b):
    """Rotation that maps unit vector a onto unit vector b (as a 3x3 matrix)."""
    a = normalize(a)
    b = normalize(b)
    d = dot(a, b)
    if d > 0.999999:
        return ((1, 0, 0), (0, 1, 0), (0, 0, 1))
    if d < -0.999999:
        # 180 degrees: pick any perpendicular axis
        axis = normalize(cross(a, (1.0, 0.0, 0.0)))
        if abs(axis[0]) < 1e-5 and abs(axis[1]) < 1e-5 and abs(axis[2]) < 1e-5:
            axis = normalize(cross(a, (0.0, 1.0, 0.0)))
        x, y, z = axis
        return ((2 * x * x - 1, 2 * x * y, 2 * x * z),
                (2 * x * y, 2 * y * y - 1, 2 * y * z),
                (2 * x * z, 2 * y * z, 2 * z * z - 1))
    cx, cy, cz = cross(a, b)
    s = math.sqrt(max(0.0, 1.0 - d * d))
    # quaternion (cx, cy, cz, 1+d) normalized
    qx, qy, qz, qw = cx, cy, cz, 1.0 + d
    n = math.sqrt(qx * qx + qy * qy + qz * qz + qw * qw)
    qx, qy, qz, qw = qx / n, qy / n, qz / n, qw / n
    return (
        (1 - 2 * (qy * qy + qz * qz), 2 * (qx * qy - qz * qw), 2 * (qx * qz + qy * qw)),
        (2 * (qx * qy + qz * qw), 1 - 2 * (qx * qx + qz * qz), 2 * (qy * qz - qx * qw)),
        (2 * (qx * qz - qy * qw), 2 * (qy * qz + qx * qw), 1 - 2 * (qx * qx + qy * qy)),
    )


def apply_matrix(m, p):
    return (
        m[0][0] * p[0] + m[0][1] * p[1] + m[0][2] * p[2],
        m[1][0] * p[0] + m[1][1] * p[1] + m[1][2] * p[2],
        m[2][0] * p[0] + m[2][1] * p[1] + m[2][2] * p[2],
    )
