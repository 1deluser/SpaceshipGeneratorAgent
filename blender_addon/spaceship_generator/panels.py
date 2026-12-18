"""Panels: N-panel, object properties and a modifier-tab style panel."""

import bpy

from .props import SECTIONS


def _params(context):
    return getattr(context.scene, "spaceship", None)


def _buttons(layout, context):
    col = layout.column(align=True)
    row = col.row(align=True)
    row.scale_y = 1.4
    row.operator("spaceship.generate", text="Generate Ship", icon='FILE_REFRESH')
    row = col.row(align=True)
    row.operator("spaceship.randomize", text="Randomize", icon='IMAGE_REFRESH')
    row = col.row(align=True)
    row.operator("spaceship.apply", text="Apply", icon='CHECKMARK')
    row.operator("spaceship.delete", text="Delete", icon='TRASH')
    row = col.row(align=True)
    row.operator("spaceship.export_glb", text="Export GLB", icon='EXPORT')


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
    row.prop(params, prop, text=text, icon='TRIA_DOWN' if value else 'TRIA_RIGHT',
             emboss=False)
    return value


def draw_body(layout, context):
    p = _params(context)
    if p is None:
        layout.label(text="Spaceship properties are missing", icon='ERROR')
        return

    _buttons(layout, context)
    layout.separator()

    _section(layout, p, *SECTIONS[0])          # main shape
    if _toggle(layout, p, "show_advanced", "Base Hull"):
        _section(layout, p, *SECTIONS[1])
    _section(layout, p, *SECTIONS[2])          # main engine
    _section(layout, p, *SECTIONS[3])          # secondary engines
    _section(layout, p, *SECTIONS[4])          # big wings
    _section(layout, p, *SECTIONS[5])          # small wings

    if _toggle(layout, p, "show_details", "Details & Greebles"):
        for idx in (6, 7, 8, 9):
            _section(layout, p, *SECTIONS[idx])

    if _toggle(layout, p, "show_paint", "Paint & Name"):
        _section(layout, p, *SECTIONS[10])
        _section(layout, p, *SECTIONS[11])
    _section(layout, p, *SECTIONS[12])         # animation


class SPACESHIP_PT_view3d(bpy.types.Panel):
    bl_idname = "SPACESHIP_PT_view3d"
    bl_label = "Spaceship Generator"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Spaceship"

    def draw(self, context):
        draw_body(self.layout, context)


class SPACESHIP_PT_object(bpy.types.Panel):
    bl_idname = "SPACESHIP_PT_object"
    bl_label = "Spaceship Generator"
    bl_space_type = 'PROPERTIES'
    bl_region_type = 'WINDOW'
    bl_context = "object"
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        draw_body(self.layout, context)


class SPACESHIP_PT_modifier(bpy.types.Panel):
    bl_idname = "SPACESHIP_PT_modifier"
    bl_label = "Spaceship based geometry"
    bl_space_type = 'PROPERTIES'
    bl_region_type = 'WINDOW'
    bl_context = "modifier"

    def draw(self, context):
        draw_body(self.layout, context)


CLASSES = (
    SPACESHIP_PT_view3d,
    SPACESHIP_PT_object,
    SPACESHIP_PT_modifier,
)
