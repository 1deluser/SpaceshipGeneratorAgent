bl_info = {
    "name": "Spaceship Generator",
    "author": "Arena Agent (original clean-room implementation)",
    "version": (1, 4, 0),
    "blender": (4, 2, 0),
    "location": "3D Viewport > Sidebar (N) > Spaceship, or Properties > Modifiers",
    "description": "Procedural mid-poly spaceship generator: hull, wings, engines, details and paint",
    "category": "Add Mesh",
}

import bpy

from . import live, operators, panels, props

CLASSES = (props.SpaceshipParams,) + operators.CLASSES + panels.CLASSES


def register():
    if bpy.app.version < (4, 2, 0):
        print("[Spaceship Generator] Tested on Blender 4.2 - 5.0, older versions may fail")
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.spaceship = bpy.props.PointerProperty(type=props.SpaceshipParams)


def unregister():
    live.cancel()
    del bpy.types.Scene.spaceship
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)


if __name__ == "__main__":
    register()
