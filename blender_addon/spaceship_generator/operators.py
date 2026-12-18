"""Operators: generate, randomize, apply, delete, export."""

import os
import random
import re
import traceback

import bpy
from bpy.props import BoolProperty

from .generator.build import create_ship
from .generator.rng import Rng


def _scene_params(context):
    scene = context.scene
    if not hasattr(scene, "spaceship"):
        raise RuntimeError("Spaceship parameters are not registered")
    return scene.spaceship


def _generated_objects():
    return [ob for ob in bpy.data.objects if ob.get("sg_generated")]


class SPACESHIP_OT_generate(bpy.types.Operator):
    bl_idname = "spaceship.generate"
    bl_label = "Generate Spaceship"
    bl_description = "Felépíti a hajót az aktuális beállításokkal"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        params = _scene_params(context)
        try:
            ship = create_ship(params, context)
        except Exception as exc:  # keep the UI alive, report the reason
            traceback.print_exc()
            self.report({'ERROR'}, "Generálási hiba: %s" % exc)
            return {'CANCELLED'}
        count = len(ship.data.polygons)
        self.report({'INFO'}, "Spaceship: %s – %d poligon · %d+%d szárny · %d+%d hajtómű"
                    % (params.ship_name, count,
                       int(params.big_wing_amount), int(params.small_wing_amount),
                       int(params.engine_count), int(params.secondary_count) * 2))
        return {'FINISHED'}


class SPACESHIP_OT_randomize(bpy.types.Operator):
    bl_idname = "spaceship.randomize"
    bl_label = "Randomize Seed"
    bl_description = "Új véletlen mag, majd újragenerálás"
    bl_options = {'REGISTER', 'UNDO'}

    keep_style: BoolProperty(name="Keep Style", default=True,
                             description="Csak a magot cseréli, a csúszkákat megtartja")

    def execute(self, context):
        params = _scene_params(context)
        params.seed = random.randint(0, 999999)
        if not self.keep_style:
            rng = Rng(params.seed)
            params.big_wing_amount = rng.int(1, 2)
            params.small_wing_amount = rng.int(1, 2)
            params.engine_count = rng.int(1, 3)
            params.secondary_count = rng.int(0, 3)
            params.shape_amount = rng.int(0, 4)
            params.big_wing_angle = rng.float(-8.0, 26.0)
            params.engine_type = rng.pick(['LINEAR', 'ION', 'CLUSTER'])
            params.secondary_type = rng.pick(['ION', 'LINEAR', 'CLUSTER'])
        try:
            return bpy.ops.spaceship.generate()
        except RuntimeError as exc:  # the generate operator already reported it
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}


class SPACESHIP_OT_apply(bpy.types.Operator):
    bl_idname = "spaceship.apply"
    bl_label = "Apply Ship"
    bl_description = "A generált hajót végleges, önálló objektummá teszi"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        params = _scene_params(context)
        ship = None
        for ob in _generated_objects():
            if not ob.parent:
                ship = ob
                break
        if ship is None:
            self.report({'WARNING'}, "Nincs generált hajó")
            return {'CANCELLED'}
        name = re.sub(r"[^A-Za-z0-9_\- ]", "", params.ship_name).strip() or "Spaceship"
        for ob in _generated_objects():
            ob["sg_generated"] = False
            ob["sg_applied"] = True
        ship.name = name
        ship.data.name = name
        for ob in list(bpy.data.objects):
            if ob.parent is ship:
                ob.parent = None
                ob["sg_generated"] = False
                ob["sg_applied"] = True
        bpy.ops.object.select_all(action='DESELECT')
        ship.select_set(True)
        context.view_layer.objects.active = ship
        self.report({'INFO'}, "Hajó alkalmazva: %s" % name)
        return {'FINISHED'}


class SPACESHIP_OT_delete(bpy.types.Operator):
    bl_idname = "spaceship.delete"
    bl_label = "Delete Ship"
    bl_description = "A generált hajó törlése"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        objs = _generated_objects()
        if not objs:
            self.report({'WARNING'}, "Nincs generált hajó")
            return {'CANCELLED'}
        for ob in objs:
            bpy.data.objects.remove(ob, do_unlink=True)
        for me in list(bpy.data.meshes):
            if me.users == 0 and me.name.startswith("Spaceship"):
                bpy.data.meshes.remove(me)
        self.report({'INFO'}, "Hajó törölve")
        return {'FINISHED'}


class SPACESHIP_OT_export_glb(bpy.types.Operator):
    bl_idname = "spaceship.export_glb"
    bl_label = "Export GLB"
    bl_description = "A hajó exportálása .glb fájlba"
    bl_options = {'REGISTER'}

    def execute(self, context):
        params = _scene_params(context)
        objs = [ob for ob in _generated_objects() if ob.get("sg_generated")]
        if not objs:
            self.report({'WARNING'}, "Először generálj hajót")
            return {'CANCELLED'}
        if bpy.data.filepath:
            base = os.path.dirname(bpy.data.filepath)
        else:
            base = bpy.app.tempdir or os.path.expanduser("~")
        safe = re.sub(r"[^A-Za-z0-9_\-]", "_", params.ship_name) or "spaceship"
        path = os.path.join(base, safe + ".glb")
        bpy.ops.object.select_all(action='DESELECT')
        for ob in objs:
            ob.select_set(True)
        context.view_layer.objects.active = objs[0]
        try:
            bpy.ops.export_scene.gltf(filepath=path, export_format='GLB',
                                      use_selection=True, export_apply=True)
        except Exception as exc:
            self.report({'ERROR'}, "GLB export hiba: %s" % exc)
            return {'CANCELLED'}
        self.report({'INFO'}, "Exportálva: %s" % path)
        return {'FINISHED'}


CLASSES = (
    SPACESHIP_OT_generate,
    SPACESHIP_OT_randomize,
    SPACESHIP_OT_apply,
    SPACESHIP_OT_delete,
    SPACESHIP_OT_export_glb,
)
