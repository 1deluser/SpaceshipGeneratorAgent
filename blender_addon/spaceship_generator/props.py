"""Property definitions, defaults and UI layout for the generator."""

from types import SimpleNamespace

import bpy

ENGINE_TYPES = [
    ('LINEAR', "Linear", "Klasszikus szívócsatornás hajtómű"),
    ('ION', "Ion ring", "Ion gyűrűs hajtómű, fénygyűrűvel"),
    ('CLUSTER', "Vector cluster", "Három fúvókás vektoros köteg"),
]
MODEL_ITEMS = [
    ('M0', "Model 1", "Első modell"),
    ('M1', "Model 2", "Második modell"),
    ('M2', "Model 3", "Harmadik modell"),
    ('M3', "Model 4", "Negyedik modell"),
]
QUALITY_ITEMS = [
    ('LOW', "Low", "Kevés poligon, gyors generálás"),
    ('MID', "Mid", "Ajánlott, kiegyensúlyozott háló"),
    ('HIGH', "High", "Sűrű háló, szép közelikhez"),
]


def type_index(value):
    names = [e[0] for e in ENGINE_TYPES]
    return names.index(value) if value in names else 0


def model_index(value):
    try:
        return max(0, min(3, int(str(value)[1:])))
    except Exception:
        return 0


# name: (kind, default, extra kwargs)
SPECS = {
    # --- main shape / base hull -------------------------------------------
    'seed': ('int', 7, dict(min=0, max=999999, description="Fő mag – ugyanaz a mag ugyanazt a hajót adja")),
    'quality': ('enum', 'MID', dict(items=QUALITY_ITEMS, description="Hálósűrűség")),
    'live_update': ('bool', True, dict(description="A csúszkák mozgatására azonnal újragenerál")),
    'shape_amount': ('int', 1, dict(min=0, max=8, description="Hány kiegészítő hajótest-dudor kerüljön a törzsre")),
    'shape_scale': ('float', 1.0, dict(min=0.2, max=3.0, description="A dudorok mérete")),
    'shape_random': ('float', 0.4, dict(min=0.0, max=1.0, description="A dudorok véletlenszerűsége")),
    'shape_offset': ('float', 0.1, dict(min=-1.0, max=1.0, description="A dudorok kiülésének iránya")),
    'length': ('float', 13.0, dict(min=4.0, max=30.0, description="A hajó hossza méterben")),
    'width': ('float', 3.0, dict(min=1.0, max=10.0, description="A törzs szélessége")),
    'height': ('float', 2.05, dict(min=0.8, max=8.0, description="A törzs magassága")),
    'roundness': ('float', 0.55, dict(min=0.0, max=1.0, description="Keresztmetszet gömbölyűsége")),
    'nose_sharpness': ('float', 0.55, dict(min=0.0, max=1.0, description="Orr kihegyesedése")),
    'tail_taper': ('float', 0.45, dict(min=0.0, max=0.9, description="Farok elvékonyodása")),
    'spine_curve': ('float', 0.3, dict(min=-0.6, max=1.0, description="Gerinc íve")),
    'belly_flat': ('float', 0.25, dict(min=0.0, max=1.0, description="Has lapítása")),

    # --- main engines ------------------------------------------------------
    'engine_type': ('enum', 'LINEAR', dict(items=ENGINE_TYPES, description="Hajtómű család")),
    'engine_model': ('enum', 'M0', dict(items=MODEL_ITEMS, description="Hajtómű modell")),
    'engine_count': ('int', 2, dict(min=1, max=4, description="Fő hajtóművek száma")),
    'engine_scale': ('float', 1.0, dict(min=0.4, max=2.0, description="Hajtómű méret")),
    'engine_spread': ('float', 1.0, dict(min=0.3, max=1.8, description="Hajtóművek széttartása")),
    'engine_offset_x': ('float', 0.0, dict(min=-2.0, max=2.0, description="Eltolás oldalra")),
    'engine_offset_y': ('float', 0.0, dict(min=-3.0, max=3.0, description="Eltolás hosszirányban")),
    'engine_offset_z': ('float', 0.0, dict(min=-2.0, max=2.0, description="Eltolás függőlegesen")),

    # --- secondary engines -------------------------------------------------
    'secondary_count': ('int', 1, dict(min=0, max=3, description="Segéd hajtómű párok száma (oldalanként)")),
    'secondary_type': ('enum', 'ION', dict(items=ENGINE_TYPES, description="Segéd hajtómű család")),
    'secondary_model': ('enum', 'M1', dict(items=MODEL_ITEMS, description="Segéd hajtómű modell")),
    'secondary_scale': ('float', 0.8, dict(min=0.2, max=1.5, description="Segéd hajtómű méret")),
    'secondary_spread': ('float', 1.0, dict(min=0.3, max=1.8, description="Segéd hajtóművek széttartása")),
    'secondary_offset_y': ('float', 0.0, dict(min=-3.0, max=3.0, description="Segéd hajtómű eltolás")),

    # --- big wings ---------------------------------------------------------
    'big_wings': ('bool', True, dict(description="Nagy szárnyak be/ki")),
    'big_wing_amount': ('int', 1, dict(min=1, max=4, description="Szárnyak száma oldalanként")),
    'big_wing_scale': ('float', 1.1, dict(min=0.4, max=2.0, description="Szárny méret")),
    'big_wing_angle': ('float', 6.0, dict(min=-40.0, max=80.0, description="Szárny állásszöge")),
    'wing_x_shape': ('bool', False, dict(description="X-elrendezés (forgatott szárnyállás)")),

    # --- small wings -------------------------------------------------------
    'small_wings': ('bool', True, dict(description="Kis szárnyak be/ki")),
    'small_wing_amount': ('int', 1, dict(min=1, max=4, description="Kis szárnyak száma oldalanként")),
    'small_wing_scale': ('float', 1.0, dict(min=0.3, max=2.0, description="Kis szárny méret")),
    'small_wing_angle': ('float', 14.0, dict(min=-30.0, max=80.0, description="Kis szárny állásszöge")),

    # --- details -----------------------------------------------------------
    'disable_details': ('bool', False, dict(description="Minden díszítőelem kikapcsolása (gyors előnézet)")),
    'disable_booleans': ('bool', False, dict(description="Minden dudor és mélyedés kikapcsolása")),
    'bool_amount': ('float', 0.8, dict(min=0.0, max=3.0, description="Dudorok és mélyedések mennyisége")),
    'bool_scale': ('float', 1.0, dict(min=0.3, max=3.0, description="Dudorok mérete")),
    'bool_random': ('float', 0.5, dict(min=0.0, max=1.0, description="Dudorok véletlenszerűsége")),
    'panels_amount': ('float', 0.7, dict(min=0.0, max=3.0, description="Panelok mennyisége")),
    'panels_scale': ('float', 1.0, dict(min=0.2, max=2.0, description="Panelok mérete")),
    'panels_random': ('float', 0.4, dict(min=0.0, max=1.0, description="Panelok véletlenszerűsége")),
    'pipes_length': ('float', 0.7, dict(min=0.1, max=2.0, description="Csövek hossza")),
    'pipes_radius': ('float', 0.8, dict(min=0.2, max=3.0, description="Csövek vastagsága")),
    'pipes_amount': ('float', 1.0, dict(min=0.0, max=4.0, description="Csövek száma")),
    'greeble_amount': ('float', 0.5, dict(min=0.0, max=3.0, description="Greeble-ök mennyisége")),
    'greeble_scale': ('float', 1.0, dict(min=0.3, max=3.0, description="Greeble-ök mérete")),
    'canopy_scale': ('float', 1.0, dict(min=0.5, max=1.6, description="Pilótafülke mérete")),

    # --- placement (minden alkatrész mozgatható) ---------------------------
    'ship_offset_x': ('float', 0.0, dict(min=-20.0, max=20.0, description="Az egész hajó eltolása oldalra (X)")),
    'ship_offset_y': ('float', 0.0, dict(min=-20.0, max=20.0, description="Az egész hajó eltolása előre/hátra (Y)")),
    'ship_offset_z': ('float', 0.0, dict(min=-20.0, max=20.0, description="Az egész hajó eltolása fel/le (Z)")),
    'ship_yaw': ('float', 0.0, dict(min=-180.0, max=180.0, description="Az egész hajó elforgatása függőleges tengely körül (fok)")),

    'big_wing_offset_x': ('float', 0.0, dict(min=-8.0, max=8.0, description="Nagy szárnyak eltolása kifelé")),
    'big_wing_offset_y': ('float', 0.0, dict(min=-10.0, max=10.0, description="Nagy szárnyak eltolása előre/hátra")),
    'big_wing_offset_z': ('float', 0.0, dict(min=-8.0, max=8.0, description="Nagy szárnyak eltolása fel/le")),

    'small_wing_offset_x': ('float', 0.0, dict(min=-8.0, max=8.0, description="Kis szárnyak eltolása kifelé")),
    'small_wing_offset_y': ('float', 0.0, dict(min=-10.0, max=10.0, description="Kis szárnyak eltolása előre/hátra")),
    'small_wing_offset_z': ('float', 0.0, dict(min=-8.0, max=8.0, description="Kis szárnyak eltolása fel/le")),

    'fin_scale': ('float', 1.0, dict(min=0.4, max=2.0, description="Vezérsíkok mérete")),
    'fin_offset_y': ('float', 0.0, dict(min=-10.0, max=10.0, description="Vezérsíkok eltolása előre/hátra")),
    'fin_offset_z': ('float', 0.0, dict(min=-8.0, max=8.0, description="Vezérsíkok eltolása fel/le")),

    'secondary_offset_x': ('float', 0.0, dict(min=-6.0, max=6.0, description="Segéd hajtóművek eltolása oldalra")),
    'secondary_offset_z': ('float', 0.0, dict(min=-6.0, max=6.0, description="Segéd hajtóművek eltolása fel/le")),

    'canopy_offset_y': ('float', 0.0, dict(min=-8.0, max=8.0, description="Pilótafülke eltolása előre/hátra")),
    'canopy_offset_z': ('float', 0.0, dict(min=-4.0, max=4.0, description="Pilótafülke eltolása fel/le")),

    # --- paint -------------------------------------------------------------
    'main_color': ('color', (0.62, 0.64, 0.66), dict(description="Fő szín")),
    'paint_color': ('color', (0.13, 0.27, 0.36), dict(description="Festésminta színe")),
    'accent_color': ('color', (0.90, 0.45, 0.15), dict(description="Hajónév / kiegészítő szín")),
    'metallic': ('float', 0.55, dict(min=0.0, max=1.0, description="Fémesség")),
    'roughness': ('float', 0.42, dict(min=0.0, max=1.0, description="Érdesség")),
    'top_gradient': ('float', 0.6, dict(min=0.0, max=1.0, description="Felülről lefelé színátmenet")),
    'bump_strength': ('float', 0.12, dict(min=0.0, max=1.0, description="Felületi bump ereje")),
    'thrust_color': ('color', (0.32, 0.66, 1.0), dict(description="Hajtómű fény színe")),

    # --- name & animation --------------------------------------------------
    'ship_name': ('str', "Halcyon Osprey", dict(description="A hajó neve")),
    'animation': ('bool', True, dict(description="Hajtómű láng animáció ki/be")),
    'animation_strength': ('float', 1.0, dict(min=0.0, max=3.0, description="Láng lüktetés ereje")),
    'thrust_length': ('float', 1.0, dict(min=0.2, max=2.5, description="Láng hossza")),
}

SECTIONS = [
    ("1  Main Shape", [
        ('seed', "Main Seed"),
        ('live_update', "Live Update"),
        ('shape_amount', "Shape Amount"),
        ('shape_scale', "Shape Scale"),
        ('shape_random', "Random Scale"),
        ('shape_offset', "Offset"),
        ('quality', ""),
    ]),
    ("Base Hull", [
        ('length', "Length"),
        ('width', "Width"),
        ('height', "Height"),
        ('roundness', "Roundness"),
        ('nose_sharpness', "Nose"),
        ('tail_taper', "Tail Taper"),
        ('spine_curve', "Spine Curve"),
        ('belly_flat', "Flat Belly"),
    ]),
    ("2  Main Engine", [
        ('engine_type', ""),
        ('engine_model', ""),
        ('engine_count', "Amount"),
        ('engine_scale', "Scale"),
        ('engine_spread', "Spread"),
        ('engine_offset_x', "Offset X"),
        ('engine_offset_y', "Offset Y"),
        ('engine_offset_z', "Offset Z"),
    ]),
    ("3  Secondary Engines", [
        ('secondary_type', ""),
        ('secondary_model', ""),
        ('secondary_count', "Amount"),
        ('secondary_scale', "Scale"),
        ('secondary_spread', "Spread"),
        ('secondary_offset_y', "Offset Y"),
    ]),
    ("4  Big Wings", [
        ('big_wings', "Enable"),
        ('big_wing_amount', "Wing Amount"),
        ('big_wing_scale', "Wing Scale"),
        ('big_wing_angle', "Wing Angle"),
        ('wing_x_shape', "X Shape Rotation"),
    ]),
    ("5  Small Wings", [
        ('small_wings', "Enable"),
        ('small_wing_amount', "Wing Amount"),
        ('small_wing_scale', "Wing Scale"),
        ('small_wing_angle', "Wing Angle"),
    ]),
    ("6  Random Booleans", [
        ('disable_booleans', "Disable All Booleans"),
        ('bool_amount', "Amount"),
        ('bool_scale', "Scale"),
        ('bool_random', "Randomness"),
    ]),
    ("7  Random Panels", [
        ('panels_amount', "Amount"),
        ('panels_scale', "Scale"),
        ('panels_random', "Randomness"),
    ]),
    ("8  Pipes", [
        ('pipes_length', "Length"),
        ('pipes_radius', "Radius"),
        ('pipes_amount', "Amount"),
    ]),
    ("9  Greebles", [
        ('greeble_amount', "Amount"),
        ('greeble_scale', "Scale"),
        ('disable_details', "Disable All Details"),
        ('canopy_scale', "Canopy"),
    ]),
    ("10  Paint", [
        ('main_color', "Main Color"),
        ('paint_color', "Paint Pattern"),
        ('accent_color', "Name Color"),
        ('metallic', "Metallic"),
        ('roughness', "Roughness"),
        ('top_gradient', "Top Gradient"),
        ('bump_strength', "Bump"),
        ('thrust_color', "Thrust Color"),
    ]),
    ("11  Ship Name", [
        ('ship_name', "Name"),
    ]),
    ("12  Animation", [
        ('animation', "Engine Animation"),
        ('animation_strength', "Flame Pulse"),
        ('thrust_length', "Flame Length"),
    ]),
    ("13  Ship Position", [
        ('ship_offset_x', "Ship X"),
        ('ship_offset_y', "Ship Y"),
        ('ship_offset_z', "Ship Z"),
        ('ship_yaw', "Ship Yaw (deg)"),
    ]),
    ("14  Part Position", [
        ('big_wing_offset_x', "Big Wing X"),
        ('big_wing_offset_y', "Big Wing Y"),
        ('big_wing_offset_z', "Big Wing Z"),
        ('small_wing_offset_x', "Small Wing X"),
        ('small_wing_offset_y', "Small Wing Y"),
        ('small_wing_offset_z', "Small Wing Z"),
        ('fin_scale', "Fin Scale"),
        ('fin_offset_y', "Fin Y"),
        ('fin_offset_z', "Fin Z"),
        ('engine_offset_x', "Main Engine X"),
        ('engine_offset_y', "Main Engine Y"),
        ('engine_offset_z', "Main Engine Z"),
        ('secondary_offset_x', "Sec. Engine X"),
        ('secondary_offset_y', "Sec. Engine Y"),
        ('secondary_offset_z', "Sec. Engine Z"),
        ('canopy_offset_y', "Canopy Y"),
        ('canopy_offset_z', "Canopy Z"),
    ]),
]


# properties that must not trigger a rebuild
_NO_LIVE = {'live_update', 'show_advanced', 'show_details', 'show_paint',
             'show_position'}


def _param_changed(self, context):
    """Any slider moved -> debounced live rebuild (see live.py)."""
    try:
        from . import live
        live.request()
    except Exception:
        pass


def _annotations():
    ann = {}
    for name, (kind, default, spec_extra) in SPECS.items():
        extra = dict(spec_extra)
        if name not in _NO_LIVE:
            extra['update'] = _param_changed
        if kind == 'int':
            ann[name] = bpy.props.IntProperty(default=default, **extra)
        elif kind == 'float':
            ann[name] = bpy.props.FloatProperty(default=default, **extra)
        elif kind == 'bool':
            ann[name] = bpy.props.BoolProperty(default=default, **extra)
        elif kind == 'str':
            ann[name] = bpy.props.StringProperty(default=default, **extra)
        elif kind == 'enum':
            ann[name] = bpy.props.EnumProperty(default=default, **extra)
        elif kind == 'color':
            ann[name] = bpy.props.FloatVectorProperty(
                default=default, size=3, subtype='COLOR', min=0.0, max=1.0, **extra)
    return ann


def _full_annotations():
    ann = _annotations()
    ann['show_advanced'] = bpy.props.BoolProperty(
        default=False, name="Advanced Hull", description="Törzs finombeállítások megjelenítése")
    ann['show_details'] = bpy.props.BoolProperty(
        default=True, name="Details", description="Részletek panel megjelenítése")
    ann['show_paint'] = bpy.props.BoolProperty(
        default=True, name="Paint", description="Festés panel megjelenítése")
    ann['show_position'] = bpy.props.BoolProperty(
        default=True, name="Position", description="Pozíció / eltolás panelek megjelenítése")
    return ann


SpaceshipParams = type('SpaceshipParams', (bpy.types.PropertyGroup,), {'__annotations__': _full_annotations()})


def make_params(**overrides):
    """Plain-object params for headless tests and quick prototypes."""
    data = {}
    for name, (kind, default, extra) in SPECS.items():
        data[name] = default
    data.update(overrides)
    return SimpleNamespace(**data)
