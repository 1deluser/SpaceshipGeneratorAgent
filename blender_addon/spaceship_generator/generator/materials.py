"""Materials: labelled node groups, paint gradients, metallic/roughness matrices."""

import bpy

GROUP_NAME = "SG Paint Controls"

MAT_MAIN = 0
MAT_PAINT = 1
MAT_ACCENT = 2
MAT_DARK = 3
MAT_GLASS = 4
MAT_GLOW = 5

SLOT_NAMES = ("Hull", "Paint", "Accent", "Details", "Canopy", "Thrust", "Cable")
MATERIAL_NAMES = ("SG Hull", "SG Paint", "SG Accent", "SG Details", "SG Canopy",
                  "SG Thrust", "SG Cable")


def _socket(collection, names, default=None):
    for n in names:
        if n in collection:
            return collection[n]
    return None


def _set(node, names, value):
    sock = _socket(node.inputs, names)
    if sock is not None:
        sock.default_value = value
        return True
    return False


GROUP_INPUTS = (
    ("Base Color", 'NodeSocketColor'),
    ("Paint Color", 'NodeSocketColor'),
    ("Accent Color", 'NodeSocketColor'),
    ("Metallic", 'NodeSocketFloat'),
    ("Roughness", 'NodeSocketFloat'),
    ("Top Gradient", 'NodeSocketFloat'),
    ("Bump Strength", 'NodeSocketFloat'),
)
# Every control is passed through as an output too, so a material can *read* a
# control (a group input socket cannot be the source of a link - Blender 4.5+
# rejects "same input/output direction" links with an error).
GROUP_OUTPUTS = GROUP_INPUTS

# Controls that go straight through, and the two that pass a multiplier node.
_DIRECT = ("Base Color", "Paint Color", "Accent Color", "Top Gradient", "Bump Strength")
_MATRIX = ("Metallic", "Roughness")


def ensure_group():
    """Node group holding the shared, labelled paint controls."""
    tree = bpy.data.node_groups.get(GROUP_NAME)
    if tree is not None:
        outs = {item.name for item in tree.interface.items_tree
                if getattr(item, "in_out", "") == 'OUTPUT'}
        if all(name in outs for name, _kind in GROUP_OUTPUTS):
            return tree
        # an older/incomplete group (e.g. from v1.2.0): drop it and rebuild below
        bpy.data.node_groups.remove(tree)

    tree = bpy.data.node_groups.new(GROUP_NAME, 'ShaderNodeTree')
    tree.use_fake_user = True
    itf = tree.interface
    for name, kind in GROUP_INPUTS:
        itf.new_socket(name=name, in_out='INPUT', socket_type=kind)
    for name, kind in GROUP_OUTPUTS:
        itf.new_socket(name=name, in_out='OUTPUT', socket_type=kind)

    group_in = tree.nodes.new('NodeGroupInput')
    group_in.location = (-420, 0)
    group_out = tree.nodes.new('NodeGroupOutput')
    group_out.location = (420, 0)

    for name in _DIRECT:
        tree.links.new(group_in.outputs[name], group_out.inputs[name])

    # metallic / roughness matrices (the video's Multiply nodes)
    for src in _MATRIX:
        mul = tree.nodes.new('ShaderNodeMath')
        mul.operation = 'MULTIPLY'
        mul.label = src + " Matrix"
        mul.location = (0, -200 if src == "Metallic" else -320)
        mul.inputs[1].default_value = 1.0
        tree.links.new(group_in.outputs[src], mul.inputs[0])
        tree.links.new(mul.outputs[0], group_out.inputs[src])
    return tree


def _group_node(tree, p):
    node = tree.nodes.new('ShaderNodeGroup')
    node.node_tree = ensure_group()
    node.location = (-900, 0)
    node.label = "Spaceship Controls"
    node.inputs["Base Color"].default_value = tuple(p.main_color) + (1.0,)
    node.inputs["Paint Color"].default_value = tuple(p.paint_color) + (1.0,)
    node.inputs["Accent Color"].default_value = tuple(p.accent_color) + (1.0,)
    node.inputs["Metallic"].default_value = float(p.metallic)
    node.inputs["Roughness"].default_value = float(p.roughness)
    node.inputs["Top Gradient"].default_value = float(p.top_gradient)
    node.inputs["Bump Strength"].default_value = float(p.bump_strength)
    return node


def _new_material(name):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.use_backface_culling = False
    nt = mat.node_tree
    nt.nodes.clear()
    return mat, nt


def _principled(nt, x=200, y=0):
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.location = (x, y)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    out.location = (x + 320, y)
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return bsdf


def _gradient_color(nt, ctrl, x=-500):
    tex = nt.nodes.new('ShaderNodeTexCoord')
    tex.location = (x - 500, 120)
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    sep.location = (x - 320, 120)
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.label = "Top-down Gradient"
    ramp.location = (x - 140, 120)
    ramp.color_ramp.elements[0].position = 0.18
    ramp.color_ramp.elements[0].color = (0.62, 0.64, 0.68, 1.0)
    ramp.color_ramp.elements[1].position = 0.86
    ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    mix = nt.nodes.new('ShaderNodeMixRGB')
    mix.blend_type = 'MULTIPLY'
    mix.label = "Paint Gradient"
    mix.location = (x + 40, 60)
    strength = nt.nodes.new('ShaderNodeMath')
    strength.operation = 'MULTIPLY'
    strength.label = "Gradient Strength"
    strength.location = (x + 40, 320)
    strength.inputs[1].default_value = 1.0
    mix.inputs['Fac'].default_value = 0.55
    nt.links.new(ctrl.outputs['Top Gradient'], strength.inputs[0])
    nt.links.new(strength.outputs[0], mix.inputs['Fac'])
    nt.links.new(tex.outputs['Generated'], sep.inputs['Vector'])
    nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])
    nt.links.new(ctrl.outputs['Base Color'], mix.inputs['Color1'])
    nt.links.new(ramp.outputs['Color'], mix.inputs['Color2'])
    return mix


def _bump(nt, ctrl, bsdf, strength_scale=1.0):
    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.location = (-500, -300)
    noise.label = "Surface Noise"
    noise.inputs['Scale'].default_value = 22.0
    noise.inputs['Detail'].default_value = 4.0
    bump = nt.nodes.new('ShaderNodeBump')
    bump.location = (-100, -300)
    bump.inputs['Distance'].default_value = 0.012
    bump.inputs['Strength'].default_value = strength_scale
    nt.links.new(noise.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(ctrl.outputs['Bump Strength'], bump.inputs['Strength'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])


def _mat_metal(name, p, tint_key=None, roughness_mul=1.0):
    mat, nt = _new_material(name)
    ctrl = _group_node(nt, p)
    bsdf = _principled(nt)
    if tint_key is None:
        col = _gradient_color(nt, ctrl)
        nt.links.new(col.outputs['Color'], bsdf.inputs['Base Color'])
    else:
        nt.links.new(ctrl.outputs[tint_key], bsdf.inputs['Base Color'])
    nt.links.new(ctrl.outputs['Metallic'], bsdf.inputs['Metallic'])
    if roughness_mul != 1.0:
        mul = nt.nodes.new('ShaderNodeMath')
        mul.operation = 'MULTIPLY'
        mul.inputs[1].default_value = roughness_mul
        mul.location = (-200, -80)
        nt.links.new(ctrl.outputs['Roughness'], mul.inputs[0])
        nt.links.new(mul.outputs[0], bsdf.inputs['Roughness'])
    else:
        nt.links.new(ctrl.outputs['Roughness'], bsdf.inputs['Roughness'])
    _bump(nt, ctrl, bsdf)
    return mat


def build_materials(p):
    mats = []
    mats.append(_mat_metal(MATERIAL_NAMES[0], p))
    mats.append(_mat_metal(MATERIAL_NAMES[1], p, tint_key='Paint Color', roughness_mul=0.9))
    mats.append(_mat_metal(MATERIAL_NAMES[2], p, tint_key='Accent Color', roughness_mul=0.8))

    dark = _mat_metal(MATERIAL_NAMES[3], p, roughness_mul=1.25)
    mats.append(dark)

    glass, nt = _new_material(MATERIAL_NAMES[4])
    ctrl = _group_node(nt, p)
    bsdf = _principled(nt)
    _set(bsdf, ('Base Color',), (0.035, 0.06, 0.095, 1.0))
    _set(bsdf, ('Metallic',), 0.6)
    _set(bsdf, ('Roughness',), 0.10)
    _set(bsdf, ('Coat Weight', 'Clearcoat'), 0.6)
    _set(bsdf, ('Coat Roughness', 'Clearcoat Roughness'), 0.05)
    _set(bsdf, ('Alpha',), 1.0)
    mats.append(glass)

    thrust, nt = _new_material(MATERIAL_NAMES[5])
    _group_node(nt, p)
    bsdf = _principled(nt)
    _set(bsdf, ('Base Color',), (0.02, 0.03, 0.05, 1.0))
    _set(bsdf, ('Metallic',), 0.0)
    _set(bsdf, ('Roughness',), 0.4)
    _set(bsdf, ('Emission Color', 'Emission'), tuple(p.thrust_color) + (1.0,))
    _set(bsdf, ('Emission Strength',), 3.5)
    mats.append(thrust)

    # cables: flexible, matte, colour set by the user
    cable, nt = _new_material(MATERIAL_NAMES[6])
    _group_node(nt, p)
    bsdf = _principled(nt)
    col = tuple(float(c) for c in getattr(p, 'cable_color', (0.05, 0.05, 0.06)))
    _set(bsdf, ('Base Color',), col + (1.0,))
    _set(bsdf, ('Metallic',), 0.05)
    _set(bsdf, ('Roughness',), 0.62)
    mats.append(cable)

    for i, m in enumerate(mats):
        if i == 5:
            m.diffuse_color = tuple(p.thrust_color) + (1.0,)
        elif i == 6:
            m.diffuse_color = tuple(float(c) for c in getattr(p, 'cable_color', (0.05, 0.05, 0.06))) + (1.0,)
        else:
            m.diffuse_color = (0.5, 0.55, 0.6, 1.0)
    return mats
