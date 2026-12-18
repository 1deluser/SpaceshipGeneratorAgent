"""Panels: N-panel, object properties and a modifier-tab style panel."""

import bpy

from .props import SECTIONS

SECTION_MAP = dict(SECTIONS)


_ICON_SET = None


def _icon_set():
    """Icon identifiers available in this Blender build, or None if unknown.

    Blender occasionally drops icons (``IMAGE_REFRESH`` vanished in 5.0) and a
    missing icon raises TypeError in the middle of a draw call, which kills the
    whole panel.  When we cannot ask the RNA enum we simply trust the caller,
    because every icon used below exists in 4.2 ... 5.0.
    """
    global _ICON_SET
    if _ICON_SET is None:
        found = set()
        try:
            fn = bpy.types.UILayout.bl_rna.functions.get("operator")
            prop = fn.parameters.get("icon") if fn is not None else None
            if prop is not None:
                found = {item.identifier for item in prop.enum_items}
        except Exception:
            found = set()
        _ICON_SET = found or None
    return _ICON_SET


def icon(name, fallback='NONE'):
    """Return *name* when this Blender has that icon, else *fallback*."""
    valid = _icon_set()
    if valid is None or name in valid:
        return name
    return fallback if fallback in valid else 'NONE'


def _params(context):
    return getattr(context.scene, "spaceship", None)


def _buttons(layout, context):
    col = layout.column(align=True)
    row = col.row(align=True)
    row.scale_y = 1.4
    row.operator("spaceship.generate", text="Generate Ship",
                 icon=icon('FILE_REFRESH'))
    row = col.row(align=True)
    row.operator("spaceship.randomize", text="Randomize",
                 icon=icon('RNDCURVE', 'FILE_REFRESH'))
    row = col.row(align=True)
    row.operator("spaceship.apply", text="Apply", icon=icon('CHECKMARK'))
    row.operator("spaceship.delete", text="Delete", icon=icon('TRASH'))
    row = col.row(align=True)
    row.operator("spaceship.export_glb", text="Export GLB", icon=icon('EXPORT'))


def _by_name(layout, params, name):
    items = SECTION_MAP.get(name)
    if items:
        _section(layout, params, name, items)


def _section(layout, params, title, items):
    box = layout.box()
    box.label(text=title)
    col = box.column(align=True)
    for name, label in items:
        if name in params.bl_rna.properties:
            col.prop(params, name, text=label if label else "")


def _toggle(layout, params, prop, text):
    row = layout.row()
    value = bool(getattr(params, prop))
    arrow = 'TRIA_DOWN' if value else 'TRIA_RIGHT'
    row.prop(params, prop, text=text, icon=icon(arrow), emboss=False)
    return value


def draw_body(layout, context):
    p = _params(context)
    if p is None:
        layout.label(text="Spaceship properties are missing", icon=icon('ERROR'))
        return

    _buttons(layout, context)
    layout.separator()

    _section(layout, p, *SECTIONS[0])          # main shape
    if _toggle(layout, p, "show_advanced", "Base Hull"):
        _by_name(layout, p, "Base Hull")
        _by_name(layout, p, "15  Hull Modules")
        _by_name(layout, p, "16  Outriggers & Cargo")
    _section(layout, p, *SECTIONS[2])          # main engine
    _section(layout, p, *SECTIONS[3])          # secondary engines
    _section(layout, p, *SECTIONS[4])          # big wings
    _by_name(layout, p, "20  Wing Shape")
    _section(layout, p, *SECTIONS[5])          # small wings

    if _toggle(layout, p, "show_position", "Position & Offsets"):
        _section(layout, p, *SECTIONS[13])     # whole ship
        _section(layout, p, *SECTIONS[14])     # every part

    if _toggle(layout, p, "show_details", "Details & Greebles"):
        _section(layout, p, *SECTIONS[6])      # booleans
        _section(layout, p, *SECTIONS[7])      # panels
        _section(layout, p, *SECTIONS[8])      # pipes
        _by_name(layout, p, "19  Vents, Radiators, RCS")
        _section(layout, p, *SECTIONS[9])      # greebles
        _by_name(layout, p, "17  Windows & Canopy")
        _by_name(layout, p, "18  Weapons")
        _by_name(layout, p, "21  Symmetry")

    if _toggle(layout, p, "show_paint", "Paint & Name"):
        _section(layout, p, *SECTIONS[10])
        _section(layout, p, *SECTIONS[11])
    _section(layout, p, *SECTIONS[12])         # animation


def _safe_draw(panel, context):
    """Draw the body; a failure inside draw() must never leave a dead panel."""
    try:
        draw_body(panel.layout, context)
    except Exception as exc:  # pragma: no cover - defensive, version differences
        col = panel.layout.column()
        col.label(text="Spaceship panel error", icon=icon('ERROR'))
        for line in str(exc).splitlines()[:4]:
            col.label(text=line[:80])


class SPACESHIP_PT_view3d(bpy.types.Panel):
    bl_idname = "SPACESHIP_PT_view3d"
    bl_label = "Spaceship Generator"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Spaceship"

    def draw(self, context):
        _safe_draw(self, context)


class SPACESHIP_PT_object(bpy.types.Panel):
    bl_idname = "SPACESHIP_PT_object"
    bl_label = "Spaceship Generator"
    bl_space_type = 'PROPERTIES'
    bl_region_type = 'WINDOW'
    bl_context = "object"
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        _safe_draw(self, context)


class SPACESHIP_PT_modifier(bpy.types.Panel):
    bl_idname = "SPACESHIP_PT_modifier"
    bl_label = "Spaceship based geometry"
    bl_space_type = 'PROPERTIES'
    bl_region_type = 'WINDOW'
    bl_context = "modifier"

    def draw(self, context):
        _safe_draw(self, context)


CLASSES = (
    SPACESHIP_PT_view3d,
    SPACESHIP_PT_object,
    SPACESHIP_PT_modifier,
)
