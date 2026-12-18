"""Assembly: turns the properties into real Blender objects."""

import math

import bmesh
import bpy

from ..props import model_index, type_index
from . import details, engines, materials, wings
from .hull import (Hull, MAT_ACCENT, MAT_DARK, MAT_GLASS, MAT_GLOW, MAT_MAIN,
                   MAT_PAINT)
from .mesh import MeshBuilder, add, mul, sub, normalize
from .rng import Rng, clamp, lerp

COLLECTION_NAME = "Spaceship Generator"


# ------------------------------------------------------------------ geometry --
def wing_rolls(count, base_deg, x_shape):
    """Roll angles for a mirrored wing set. Positive angle lifts the wings."""
    base = math.radians(base_deg)
    step = math.radians(40.0 if x_shape else 12.0)
    out = []
    for i in range(max(0, count)):
        a = base + i * step
        out.append(-a)             # right side, lifted
        out.append(math.pi + a)    # mirrored left side
    return out


def engine_units(count, spread):
    pattern = {
        1: [0.0],
        2: [-1.0, 1.0],
        3: [0.0, -1.05, 1.05],
        4: [-1.0, -0.38, 0.38, 1.0],
    }
    return [x * spread for x in pattern.get(clamp(int(count), 1, 4), [0.0])]


def mark(mb):
    """Vertex index before a part is added, so the part can be moved later."""
    return len(mb.verts)


def shift(mb, start, dx=0.0, dy=0.0, dz=0.0):
    """Translate every vertex added since *start* (a part offset)."""
    dx, dy, dz = float(dx), float(dy), float(dz)
    if not (dx or dy or dz):
        return
    verts = mb.verts
    for i in range(start, len(verts)):
        x, y, z = verts[i]
        verts[i] = (x + dx, y + dy, z + dz)


def flame_mesh(radius, length, rng):
    mb = MeshBuilder()
    seg = 14
    rows = 5
    rings = []
    for i in range(rows + 1):
        u = i / rows
        r = radius * (1.0 - u) ** 0.75 * (1.0 + 0.14 * math.sin(u * math.pi * 2.0))
        ring = []
        for j in range(seg):
            a = (j / seg) * math.pi * 2.0
            ring.append((math.cos(a) * r, -u * length, math.sin(a) * r))
        rings.append(ring)
    verts = [v for ring in rings for v in ring]
    faces = []
    for i in range(rows):
        for j in range(seg):
            j2 = (j + 1) % seg
            faces.append((i * seg + j, i * seg + j2, (i + 1) * seg + j2, (i + 1) * seg + j))
    mb.add(verts, faces, mat=0, smooth=True)
    mb.add_convex_fan(rings[0], mat=0, smooth=True, flip=True)
    return mb


def build_geometry(p):
    """Returns dict with the ship mesh builder, flame builders and metadata."""
    q = str(p.quality).lower()
    mb = MeshBuilder()
    hull = Hull(p, q)
    hull.build(mb)
    rng = Rng(int(p.seed) * 31 + 7)

    L = hull.L
    HW = hull.HW
    HH = hull.HH

    # -------------------------------------------------------------- wings --
    if p.big_wings:
        span = L * 0.36 * float(p.big_wing_scale)
        chord = L * 0.24 * float(p.big_wing_scale)
        part = mark(mb)
        for roll in wing_rolls(int(p.big_wing_amount), float(p.big_wing_angle), bool(p.wing_x_shape)):
            wings.add_wing(
                mb, span, chord,
                root_inset=HW * 0.42,
                attach_y=-L * 0.04,
                attach_z=hull.center_z(0.53) - HH * 0.12,
                roll=roll,
                paint_from=0.62,
                sweep=34.0 + float(p.big_wing_angle) * 0.15,
                thickness=0.11,
                chord_ratio=0.40,
                seed=int(p.seed) + int(roll * 1000),
            )
        shift(mb, part, p.big_wing_offset_x, p.big_wing_offset_y, p.big_wing_offset_z)

    # tail fins
    fin_scale = float(getattr(p, 'fin_scale', 1.0))
    part = mark(mb)
    fin_span = L * 0.135 * (0.75 + 0.35 * float(p.small_wing_scale)) * fin_scale
    fin_chord = L * 0.115 * (0.75 + 0.35 * float(p.small_wing_scale)) * fin_scale
    cant = math.radians(20.0)
    for sgn in (-1.0, 1.0):
        wings.add_wing(
            mb, fin_span, fin_chord,
            root_inset=HW * 0.28,
            attach_y=-L * 0.30,
            attach_z=hull.center_z(0.78) + HH * 0.32,
            roll=-math.pi * 0.5 + sgn * cant,
            paint_from=0.55,
            sweep=48.0,
            thickness=0.09,
            chord_ratio=0.34,
            seed=int(p.seed) + 77,
        )
    shift(mb, part, 0.0, p.fin_offset_y, p.fin_offset_z)

    # small wings
    if p.small_wings:
        span = L * 0.16 * float(p.small_wing_scale)
        chord = L * 0.12 * float(p.small_wing_scale)
        part = mark(mb)
        for roll in wing_rolls(int(p.small_wing_amount), float(p.small_wing_angle), bool(p.wing_x_shape)):
            wings.add_wing(
                mb, span, chord,
                root_inset=HW * 0.30,
                attach_y=L * 0.17,
                attach_z=hull.center_z(0.34) - HH * 0.12,
                roll=roll,
                paint_from=0.6,
                sweep=40.0,
                thickness=0.10,
                chord_ratio=0.38,
                seed=int(p.seed) + 211,
            )
        shift(mb, part, p.small_wing_offset_x, p.small_wing_offset_y,
              p.small_wing_offset_z)

    # ------------------------------------------------------------ engines --
    flames = []
    scale = float(p.engine_scale)
    e_len = L * 0.24 * scale
    e_rad = HW * 0.30 * scale
    base_y = -L * 0.5 - e_len * 0.46 + float(p.engine_offset_y)
    base_z = hull.center_z(0.98) - HH * 0.16 + float(p.engine_offset_z)
    spread = HW * 0.60 * float(p.engine_spread)
    for i, x in enumerate(engine_units(int(p.engine_count), spread)):
        center = (x + float(p.engine_offset_x), base_y, base_z)
        rear = engines.build_engine(mb, type_index(p.engine_type), model_index(p.engine_model),
                                    center, e_len, e_rad, rng)
        flames.append((rear, e_rad * 0.56))

    pair_count = int(p.secondary_count)
    if pair_count > 0:
        s_scale = float(p.secondary_scale) * 0.55
        s_len = e_len * s_scale
        s_rad = e_rad * s_scale
        s_off_x = float(getattr(p, 'secondary_offset_x', 0.0))
        s_off_z = float(getattr(p, 'secondary_offset_z', 0.0))
        for i in range(pair_count):
            x = HW * 0.94 * float(p.secondary_spread) + s_rad * 0.55   # mirror this, not the offset
            z = -HH * 0.10 + s_off_z
            y = L * 0.05 - i * s_len * 1.25 + float(p.secondary_offset_y)
            for sgn in (1.0, -1.0):
                center = (sgn * x + s_off_x, y, z)
                rear = engines.build_engine(mb, type_index(p.secondary_type),
                                            model_index(p.secondary_model),
                                            center, s_len, s_rad, rng)
                flames.append((rear, s_rad * 0.62))

    # ------------------------------------------------------------ details --
    part = mark(mb)
    details.add_canopy(mb, hull, p, rng)
    shift(mb, part, 0.0, getattr(p, 'canopy_offset_y', 0.0),
          getattr(p, 'canopy_offset_z', 0.0))
    detail_on = not bool(p.disable_details)
    bool_on = not bool(p.disable_booleans)
    if detail_on:
        if float(p.pipes_amount) > 0:
            details.add_pipes(mb, hull, p, rng)
        details.add_greebles(mb, hull, p, rng)
        details.add_panels(mb, hull, p, rng)
        details.add_antennas(mb, hull, p, rng, 1 if q != 'low' else 0)
    if bool_on:
        n = int(float(p.bool_amount) * 14)
        details.add_bumps(mb, hull, p, rng, n, bump=True)
        details.add_bumps(mb, hull, p, rng, int(n * 0.7), bump=False)

    return {'mesh': mb, 'hull': hull, 'flames': flames}


# --------------------------------------------------------------- bpy objects --
def _collection(context):
    coll = bpy.data.collections.get(COLLECTION_NAME)
    if coll is None:
        coll = bpy.data.collections.new(COLLECTION_NAME)
        target = context.scene.collection
        if context.collection and context.collection is not target:
            try:
                context.collection.children.link(coll)
            except Exception:
                target.children.link(coll)
        else:
            target.children.link(coll)
    return coll


def _mesh_object(name, mb, mats, coll):
    me = bpy.data.meshes.new(name)
    me.from_pydata(mb.verts, [], [tuple(f) for f in mb.faces])
    me.validate(verbose=False, clean_customdata=False)
    for m in mats:
        me.materials.append(m)
    if len(me.polygons) == len(mb.mats):
        for i, poly in enumerate(me.polygons):
            poly.material_index = min(mb.mats[i], len(mats) - 1)
            poly.use_smooth = mb.smooth[i]
    else:  # validate() dropped some faces; fall back to smooth everything
        for poly in me.polygons:
            poly.use_smooth = True
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.update()
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def _remove_previous():
    for ob in list(bpy.data.objects):
        if ob.get("sg_generated"):
            bpy.data.objects.remove(ob, do_unlink=True)
    for me in list(bpy.data.meshes):
        if me.users == 0 and me.name.startswith("Spaceship"):
            bpy.data.meshes.remove(me)


def action_fcurves(act):
    """All F-Curves of an action on any Blender version.

    Blender 4.4 introduced slotted actions and 5.0 removed the flat
    ``Action.fcurves`` collection, so the curves now live in
    ``action.layers[*].strips[*].channelbags[*].fcurves``.  Older releases keep
    using the flat collection.
    """
    flat = getattr(act, "fcurves", None)
    if flat is not None:
        try:
            return list(flat)
        except Exception:
            pass
    curves = []
    for layer in getattr(act, "layers", None) or []:
        for strip in getattr(layer, "strips", None) or []:
            for bag in getattr(strip, "channelbags", None) or []:
                try:
                    curves.extend(bag.fcurves)
                except Exception:
                    continue
    return curves


def _make_cyclic(act):
    """Loop every F-Curve of *act* (used for the flame pulse)."""
    for fc in action_fcurves(act):
        try:
            if any(m.type == 'CYCLES' for m in fc.modifiers):
                continue
            fc.modifiers.new('CYCLES')
        except Exception:
            continue


def animate(ship, flame_objs, p):
    scn = bpy.context.scene
    scn.frame_start = 1
    scn.frame_end = 96
    amp = float(p.animation_strength)
    for i, ob in enumerate(flame_objs):
        base = ob.scale.copy()
        ob.animation_data_clear()
        for k, (frame, factor) in enumerate(((1, 1.0), (14, 1.0 + 0.16 * amp),
                                             (26, 1.0 - 0.08 * amp), (40, 1.0 + 0.11 * amp),
                                             (56, 1.0 + 0.18 * amp), (70, 1.0 - 0.05 * amp),
                                             (84, 1.0 + 0.09 * amp), (96, 1.0))):
            ob.scale = (base[0] * (0.94 + 0.06 * factor), base[1] * factor, base[2] * (0.94 + 0.06 * factor))
            ob.keyframe_insert('scale', frame=frame)
        ob.scale = base
        act = ob.animation_data.action if ob.animation_data else None
        if act:
            act.name = "FlamePulse_%02d" % i
            _make_cyclic(act)
    # glow pulse on the thrust material
    mat = bpy.data.materials.get(materials.MATERIAL_NAMES[5])
    if mat and mat.node_tree:
        for node in mat.node_tree.nodes:
            if node.type == 'BSDF_PRINCIPLED':
                sock = node.inputs.get('Emission Strength')
                if sock is None:
                    continue
                mat.node_tree.animation_data_clear()
                for frame, val in ((1, 5.0), (24, 9.0), (48, 4.0), (72, 8.0), (96, 5.0)):
                    sock.default_value = val * max(0.2, amp)
                    sock.keyframe_insert('default_value', frame=frame)
    if not p.animation:
        scn.frame_set(1)
        for ob in flame_objs:
            ob.animation_data_clear()
        if mat and mat.node_tree and mat.node_tree.animation_data:
            mat.node_tree.animation_data_clear()


def create_ship(p, context=None):
    context = context or bpy.context
    _remove_previous()
    coll = _collection(context)
    mats = materials.build_materials(p)
    data = build_geometry(p)
    mb = data['mesh']

    ship = _mesh_object("Spaceship", mb, mats, coll)
    # whole-ship placement (the flames are parented, so they follow)
    ship.location = (float(getattr(p, 'ship_offset_x', 0.0)),
                     float(getattr(p, 'ship_offset_y', 0.0)),
                     float(getattr(p, 'ship_offset_z', 0.0)))
    ship.rotation_euler[2] = math.radians(float(getattr(p, 'ship_yaw', 0.0)))
    ship["sg_generated"] = True
    ship["sg_seed"] = int(p.seed)
    ship["sg_name"] = str(p.ship_name)
    ship["sg_quality"] = str(p.quality)

    flames = []
    for i, (rear, rad) in enumerate(data['flames']):
        fmb = flame_mesh(rad, rad * (2.6 + 1.3 * float(p.thrust_length)), Rng(int(p.seed) + i))
        fob = _mesh_object("Spaceship Flame %02d" % (i + 1), fmb, [mats[MAT_GLOW]], coll)
        fob["sg_generated"] = True
        fob.location = rear          # ship-local space; parent inverse stays identity
        fob.parent = ship
        flames.append(fob)

    animate(ship, flames, p)

    # give the viewport a sensible starting point
    for ob in bpy.context.scene.objects:
        ob.select_set(False)
    ship.select_set(True)
    context.view_layer.objects.active = ship
    return ship
