"""Property definitions, defaults and UI layout for the generator."""

from types import SimpleNamespace

import bpy

ENGINE_TYPES = [
    ('LINEAR', "Linear", "Klasszikus szívócsatornás hajtómű"),
    ('ION', "Ion ring", "Ion gyűrűs hajtómű, fénygyűrűvel"),
    ('CLUSTER', "Vector cluster", "Három fúvókás vektoros köteg"),
    ('RING', "Warp ring", "Nagy gyűrű, vékony tartókon"),
]
MODEL_ITEMS = [
    ('M0', "Model 1", "Alap: rövid fúvóka"),
    ('M1', "Model 2", "Hosszú, háromgyűrűs"),
    ('M2', "Model 3", "Széles, bandázs nélküli"),
    ('M3', "Model 4", "Bordázott, külső merevítőkkel"),
    ('M4', "Model 5", "Ikerfúvókás, rövid"),
    ('M5', "Model 6", "Gyűrűs, hosszú nyakú"),
    ('M6', "Model 7", "Hármas fúvóka, hátúszókkal"),
    ('M7', "Model 8", "Páncélozott köpeny, hatszög-panelekkel"),
]
PANEL_STYLES = [
    ('FRAME', "Framed inset", "Süllyesztett panel emelt kerettel (lemezhatás)"),
    ('RAISED', "Raised plate", "Kiemelkedő lemez"),
    ('MIXED', "Mixed", "Vegyes: keretezett és kiemelkedő panelek"),
]
HULL_SHAPES = [
    ('NEEDLE', "Needle", "Hosszú, tűhegyes orr, keskeny törzs"),
    ('DART', "Dart", "Széles farok, hegyes orr"),
    ('BRICK', "Brick", "Szögletes, téglatest-szerű teherhajó"),
    ('POD', "Pod", "Rövid, vaskos, tompa orrú"),
    ('BULB', "Bulb", "Gömbölyű, kidudorodó középső rész"),
    ('SLUG', "Slug", "Hengeres, lekerekített végű"),
    ('CIGAR', "Cigar", "Egyenletes, szivar alakú"),
    ('HAMMERHEAD', "Hammerhead", "Széles, kalapácsvégű orr, keskeny farok"),
    ('SPINDLE', "Spindle", "Vastag végek, vékony derék"),
]
WINDOW_STYLES = [
    ('STRIP', "Deck strip", "Hosszú, keskeny ablakcsík"),
    ('GRID', "Grid", "Ablakmátrix keretben"),
    ('MIXED', "Mixed", "Vegyes ablakformák"),
    ('ROUND', "Round", "Kerek ablakok sora"),
    ('SQUARE', "Rectangular", "Szögletes ablakok"),
    ('PORTHOLE', "Porthole", "Kis kerek, keretezett ablakok"),
]
CANOPY_SHAPES = [
    ('BUBBLE', "Bubble", "Klasszikus buborék pilótafülke"),
    ('SLIT', "Slit", "Keskeny, haránt irányú rés-ablak"),
    ('BRIDGE', "Bridge", "Szögletes, hajóhíd-szerű felépítmény"),
]
PIPE_STYLES = [
    ('TUBES', "Tubes", "Vékony, kanyargó csövek a törzsön"),
    ('HOSES', "Hoses", "Bordázott, hajlékony tömlők"),
    ('EXHAUST', "Exhaust", "Vastag, kiálló kipufogó-csövek"),
    ('GRILLES', "Vents", "Szellőzőrácsok / lamellák"),
    ('MIXED', "Mixed", "Csövek, kipufogók és rácsok vegyesen"),
]
RADIATOR_STYLES = [
    ('FIN', "Fin stack", "Egymás fölötti hőleadó bordák"),
    ('SOLAR', "Solar array", "Napelem-panel cellaráccsal"),
    ('WING', "Wing panel", "Nagy, bordázott hőleadó lap"),
    ('MIXED', "Mixed", "Vegyesen bordák, napelemek és lapok"),
]
WEAPON_TYPES = [
    ('CANNON', "Cannon", "Kétcsövű gépágyú"),
    ('BEAM', "Beam emitter", "Hosszú sugárvető, hűtőgyűrűkkel"),
    ('MINIGUN', "Rotary", "Hatcsövű forgó gépágyú"),
    ('PLASMA', "Plasma projector", "Izzó gömb, ív-konzolokkal"),
    ('TURRET', "Turret", "Forgó torony, ikercsővel"),
    ('MISSILE', "Missile pod", "Rakétakonténer csőköteggel"),
    ('RAILGUN', "Railgun", "Hosszú, párhuzamos sínpár"),
    ('PD', "Point defence", "Kis, gyors tüzelő pontvédelmi torony"),
]
WEAPON_PLACEMENT = [
    ('SIDES', "Sides", "Oldalanként, tükrözve"),
    ('TOP', "Top", "A hátgerincre"),
    ('BOTTOM', "Belly", "A hasra"),
    ('NOSE', "Nose", "Az orrba"),
    ('ANYWHERE', "Anywhere", "Véletlen helyekre, tükrözve"),
]
WING_SHAPES = [
    ('DELTA', "Delta", "Háromszög, nagy nyilazással"),
    ('SWEPT', "Swept", "Hátranyilazott, klasszikus"),
    ('STRAIGHT', "Straight", "Egyenes, téglalap-szerű"),
    ('ELLIPTICAL', "Elliptical", "Lekerekített, ívelt végű"),
    ('FORWARD', "Forward swept", "Előrenyilazott"),
    ('SCYTHE', "Scythe", "Sarló alakú, keskeny végű"),
    ('BAT', "Bat", "Szaggatott, denevérszerű kilépőél"),
    ('LAMBDA', "Lambda", "Dupla-delta, nagy nyilazás"),
]
WING_LAYOUTS = [
    ('PAIRS', "Pairs", "Hagyományos, tükrözött szárnypárok"),
    ('FISH', "Fish", "Hát-, has-, farok- és mellúszók (páratlan is)"),
    ('RADIAL', "Radial", "Sugaras elrendezés a törzs körül"),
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
        return max(0, min(len(MODEL_ITEMS) - 1, int(str(value)[1:])))
    except Exception:
        return 0


# name: (kind, default, extra kwargs)
SPECS = {
    # --- main shape / base hull -------------------------------------------
    'seed': ('int', 7, dict(description="Fő mag – ugyanaz a mag ugyanazt a hajót adja")),
    'quality': ('enum', 'MID', dict(items=QUALITY_ITEMS, description="Hálósűrűség")),
    'live_update': ('bool', True, dict(description="A csúszkák mozgatására azonnal újragenerál")),
    'shape_amount': ('int', 1, dict(description="Hány kiegészítő hajótest-dudor kerüljön a törzsre")),
    'shape_scale': ('float', 1.0, dict(description="A dudorok mérete")),
    'shape_random': ('float', 0.4, dict(description="A dudorok véletlenszerűsége")),
    'shape_offset': ('float', 0.1, dict(description="A dudorok kiülésének iránya")),
    'length': ('float', 13.0, dict(description="A hajó hossza méterben")),
    'width': ('float', 3.0, dict(description="A törzs szélessége")),
    'height': ('float', 2.05, dict(description="A törzs magassága")),
    'roundness': ('float', 0.55, dict(description="Keresztmetszet gömbölyűsége")),
    'nose_sharpness': ('float', 0.55, dict(description="Orr kihegyesedése")),
    'tail_taper': ('float', 0.45, dict(description="Farok elvékonyodása")),
    'spine_curve': ('float', 0.3, dict(description="Gerinc íve")),
    'belly_flat': ('float', 0.25, dict(description="Has lapítása")),

    # --- hull modules / shape archetypes -----------------------------------
    'hull_facets': ('int', 0, dict(description="Szögletes keresztmetszet (0 = sima, 6..16 = hard-surface lapok)")),
    'panel_lift': ('float', 1.35, dict(description="Mennyire álljanak ki a panelek (0 = lapos)")),
    'bool_lift': ('float', 1.0, dict(description="Mennyire álljanak ki a dudorok/booleans")),
    'greeble_lift': ('float', 1.0, dict(description="Mennyire álljanak ki a greeble-ök")),
    'vent_lift': ('float', 1.0, dict(description="Mennyire legyenek mélyek a szellőzők")),
    'window_lift': ('float', 1.0, dict(description="Ablakkeretek kiülése")),
    'panel_lines': ('float', 1.0, dict(description="Lemezhézagok / panelvonalak sűrűsége (0 = nincs)")),
    'hull_shape': ('enum', 'DART', dict(items=HULL_SHAPES, description="Hajótest alapforma")),
    'hull_segments': ('int', 0, dict(description="Hány különálló modulra tagolódjon a törzs (0 = sima)")),
    'segment_seam': ('float', 0.35, dict(description="A modulok közötti váll/illés mélysége")),
    'segment_jitter': ('float', 0.55, dict(description="A modulok méretének véletlen szórása")),
    'hull_swell': ('float', 0.0, dict(description="Extra dudor a törzs közepén (negatív = karcsúsít)")),
    'hull_waist': ('float', 0.0, dict(description="Bevágás a törzs derekán")),
    'outrigger_count': ('int', 0, dict(description="Oldalsó gondolák száma oldalanként")),
    'outrigger_scale': ('float', 1.0, dict(description="Az oldalsó gondolák mérete")),
    'outrigger_spread': ('float', 1.0, dict(description="Milyen messze álljanak ki a gondolák")),
    'cargo_count': ('int', 0, dict(description="Konténerblokkok száma")),
    'cargo_scale': ('float', 1.0, dict(description="A konténerek mérete")),
    'truss_amount': ('float', 0.0, dict(description="Exponált tartószerkezet / ketrec mennyisége")),
    'mirror_details': ('bool', True, dict(description="Minden részlet tükrözve, mindkét oldalra")),
    # --- windows / canopy ---------------------------------------------------
    'window_count': ('int', 18, dict(description="Ablakok száma (mindkét oldalon)")),
    'window_scale': ('float', 1.0, dict(description="Ablakok mérete")),
    'window_style': ('enum', 'STRIP', dict(items=WINDOW_STYLES, description="Ablakstílus")),
    'window_spread': ('float', 1.0, dict(description="Milyen hosszan oszoljanak el az ablakok")),
    'canopy_count': ('int', 1, dict(description="Pilótafülkék / hidak száma")),
    'canopy_shape': ('enum', 'BUBBLE', dict(items=CANOPY_SHAPES, description="Pilótafülke formája")),
    # --- pipes / vents ------------------------------------------------------
    'pipe_style': ('enum', 'MIXED', dict(items=PIPE_STYLES, description="Cső- és szellőzőstílus")),
    'pipe_protrude': ('float', 1.0, dict(description="Mennyire álljanak ki a csövek")),
    'pipe_bends': ('int', 1, dict(description="90°-os kanyarok száma csövönként (0 = egyenes)")),
    'cable_count': ('int', 6, dict(description="Kábelek száma (random elhelyezés)")),
    'cable_thickness': ('float', 1.2, dict(description="Kábelek vastagsága")),
    'cable_color': ('color', (0.10, 0.095, 0.09), dict(description="Kábelek színe")),
    'vent_count': ('int', 8, dict(description="Szellőzőrácsok száma")),
    'vent_scale': ('float', 1.0, dict(description="Szellőzőrácsok mérete")),
    # --- weapons ------------------------------------------------------------
    'weapon_count': ('int', 2, dict(description="Fegyverek száma")),
    'weapon_type': ('enum', 'CANNON', dict(items=WEAPON_TYPES, description="Fegyvertípus")),
    'weapon_scale': ('float', 1.0, dict(description="Fegyverek mérete")),
    'weapon_placement': ('enum', 'SIDES', dict(items=WEAPON_PLACEMENT, description="Fegyverek helye")),
    'weapon_angle': ('float', 0.0, dict(description="Fegyverek dőlésszöge")),
    'weapon_offset_y': ('float', 0.0, dict(description="Fegyverek eltolása hosszirányban")),
    # --- wings --------------------------------------------------------------
    'wing_shape': ('enum', 'SWEPT', dict(items=WING_SHAPES, description="Szárnyforma")),
    'wing_layout': ('enum', 'PAIRS', dict(items=WING_LAYOUTS, description="Szárnyelrendezés")),
    'radial_wing_count': ('int', 6, dict(description="Sugaras elrendezésnél az úszók száma (páratlan is lehet)")),
    'fin_count': ('int', 2, dict(description="Halfarok-elrendezésnél a hát- és hasúszók száma")),
    # --- extras -------------------------------------------------------------
    'radiator_count': ('int', 0, dict(description="Radiátorlapok száma")),
    'radiator_scale': ('float', 1.0, dict(description="Radiátorlapok mérete")),
    'radiator_style': ('enum', 'FIN', dict(items=RADIATOR_STYLES, description="Radiátor / napelem stílus")),
    'rcs_count': ('int', 4, dict(description="RCS manőverfúvóka-kötegek száma")),
    'lightstrip_count': ('int', 3, dict(description="Világító csíkok száma oldalanként")),

    # --- main engines ------------------------------------------------------
    'engine_type': ('enum', 'LINEAR', dict(items=ENGINE_TYPES, description="Hajtómű család")),
    'engine_model': ('enum', 'M0', dict(items=MODEL_ITEMS, description="Hajtómű modell")),
    'engine_count': ('int', 2, dict(description="Fő hajtóművek száma")),
    'engine_scale': ('float', 1.0, dict(description="Hajtómű méret")),
    'engine_spread': ('float', 1.0, dict(description="Hajtóművek széttartása")),
    'engine_offset_x': ('float', 0.0, dict(description="Eltolás oldalra")),
    'engine_offset_y': ('float', 0.0, dict(description="Eltolás hosszirányban")),
    'engine_offset_z': ('float', 0.0, dict(description="Eltolás függőlegesen")),

    # --- secondary engines -------------------------------------------------
    'secondary_count': ('int', 1, dict(description="Segéd hajtómű párok száma (oldalanként)")),
    'secondary_type': ('enum', 'ION', dict(items=ENGINE_TYPES, description="Segéd hajtómű család")),
    'secondary_model': ('enum', 'M1', dict(items=MODEL_ITEMS, description="Segéd hajtómű modell")),
    'secondary_scale': ('float', 0.8, dict(description="Segéd hajtómű méret")),
    'secondary_spread': ('float', 1.0, dict(description="Segéd hajtóművek széttartása")),
    'secondary_offset_y': ('float', 0.0, dict(description="Segéd hajtómű eltolás")),

    # --- big wings ---------------------------------------------------------
    'big_wings': ('bool', True, dict(description="Nagy szárnyak be/ki")),
    'big_wing_amount': ('int', 1, dict(description="Szárnyak száma oldalanként")),
    'big_wing_scale': ('float', 1.1, dict(description="Szárny méret")),
    'big_wing_angle': ('float', 6.0, dict(description="Szárny állásszöge")),
    'wing_x_shape': ('bool', False, dict(description="X-elrendezés (forgatott szárnyállás)")),

    # --- small wings -------------------------------------------------------
    'small_wings': ('bool', True, dict(description="Kis szárnyak be/ki")),
    'small_wing_amount': ('int', 1, dict(description="Kis szárnyak száma oldalanként")),
    'small_wing_scale': ('float', 1.0, dict(description="Kis szárny méret")),
    'small_wing_angle': ('float', 14.0, dict(description="Kis szárny állásszöge")),

    # --- details -----------------------------------------------------------
    'disable_details': ('bool', False, dict(description="Minden díszítőelem kikapcsolása (gyors előnézet)")),
    'disable_booleans': ('bool', False, dict(description="Minden dudor és mélyedés kikapcsolása")),
    'bool_amount': ('float', 0.8, dict(description="Dudorok és mélyedések mennyisége")),
    'bool_scale': ('float', 1.0, dict(description="Dudorok mérete")),
    'bool_random': ('float', 0.5, dict(description="Dudorok véletlenszerűsége")),
    'panels_amount': ('float', 2.0, dict(description="Panelok mennyisége")),
    'panels_scale': ('float', 1.0, dict(description="Panelok mérete")),
    'panels_random': ('float', 0.4, dict(description="Panelok véletlenszerűsége")),
    'panel_style': ('enum', 'MIXED', dict(items=PANEL_STYLES, description="Panelstílus")),
    'pipes_length': ('float', 0.7, dict(description="Csövek hossza")),
    'pipes_radius': ('float', 1.2, dict(description="Csövek vastagsága")),
    'pipes_amount': ('float', 3.0, dict(description="Csövek száma")),
    'greeble_amount': ('float', 1.8, dict(description="Greeble-ök mennyisége")),
    'greeble_cluster': ('float', 0.7, dict(description="Greeble-ök klaszterezése (0 = egyenletes, 1 = csoportos)")),
    'greeble_scale': ('float', 1.0, dict(description="Greeble-ök mérete")),
    'canopy_scale': ('float', 1.0, dict(description="Pilótafülke mérete")),
    'trim_bands': ('float', 1.0, dict(description="Strukturális övgyűrűk erőssége (0 = nincs)")),

    # --- placement (minden alkatrész mozgatható) ---------------------------
    'ship_offset_x': ('float', 0.0, dict(description="Az egész hajó eltolása oldalra (X)")),
    'ship_offset_y': ('float', 0.0, dict(description="Az egész hajó eltolása előre/hátra (Y)")),
    'ship_offset_z': ('float', 0.0, dict(description="Az egész hajó eltolása fel/le (Z)")),
    'ship_yaw': ('float', 0.0, dict(description="Az egész hajó elforgatása függőleges tengely körül (fok)")),

    'big_wing_offset_x': ('float', 0.0, dict(description="Nagy szárnyak eltolása kifelé")),
    'big_wing_offset_y': ('float', 0.0, dict(description="Nagy szárnyak eltolása előre/hátra")),
    'big_wing_offset_z': ('float', 0.0, dict(description="Nagy szárnyak eltolása fel/le")),

    'small_wing_offset_x': ('float', 0.0, dict(description="Kis szárnyak eltolása kifelé")),
    'small_wing_offset_y': ('float', 0.0, dict(description="Kis szárnyak eltolása előre/hátra")),
    'small_wing_offset_z': ('float', 0.0, dict(description="Kis szárnyak eltolása fel/le")),

    'fin_scale': ('float', 1.0, dict(description="Vezérsíkok mérete")),
    'fin_offset_y': ('float', 0.0, dict(description="Vezérsíkok eltolása előre/hátra")),
    'fin_offset_z': ('float', 0.0, dict(description="Vezérsíkok eltolása fel/le")),

    'secondary_offset_x': ('float', 0.0, dict(description="Segéd hajtóművek eltolása oldalra")),
    'secondary_offset_z': ('float', 0.0, dict(description="Segéd hajtóművek eltolása fel/le")),

    'canopy_offset_y': ('float', 0.0, dict(description="Pilótafülke eltolása előre/hátra")),
    'canopy_offset_z': ('float', 0.0, dict(description="Pilótafülke eltolása fel/le")),

    # --- paint -------------------------------------------------------------
    'main_color': ('color', (0.62, 0.64, 0.66), dict(description="Fő szín")),
    'paint_color': ('color', (0.13, 0.27, 0.36), dict(description="Festésminta színe")),
    'accent_color': ('color', (0.90, 0.45, 0.15), dict(description="Hajónév / kiegészítő szín")),
    'metallic': ('float', 0.55, dict(description="Fémesség")),
    'roughness': ('float', 0.42, dict(description="Érdesség")),
    'top_gradient': ('float', 0.6, dict(description="Felülről lefelé színátmenet")),
    'bump_strength': ('float', 0.12, dict(description="Felületi bump ereje")),
    'thrust_color': ('color', (0.32, 0.66, 1.0), dict(description="Hajtómű fény színe")),

    # --- name & animation --------------------------------------------------
    'ship_name': ('str', "Halcyon Osprey", dict(description="A hajó neve")),
    'animation': ('bool', True, dict(description="Hajtómű láng animáció ki/be")),
    'animation_strength': ('float', 1.0, dict(description="Láng lüktetés ereje")),
    'thrust_length': ('float', 1.0, dict(description="Láng hossza")),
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
        ('bool_lift', "Protrusion"),
    ]),
    ("7  Random Panels", [
        ('panels_amount', "Amount"),
        ('panels_scale', "Scale"),
        ('panels_random', "Randomness"),
        ('panel_style', ""),
        ('panel_lift', "Protrusion"),
    ]),
    ("8  Pipes", [
        ('pipes_length', "Length"),
        ('pipes_radius', "Radius"),
        ('pipes_amount', "Amount"),
        ('pipe_style', ""),
        ('pipe_protrude', "Protrusion"),
        ('pipe_bends', "90° Bends"),
    ]),
    ("9  Cables", [
        ('cable_count', "Amount"),
        ('cable_thickness', "Thickness"),
        ('cable_color', "Color"),
    ]),
    ("10  Greebles", [
        ('greeble_amount', "Amount"),
        ('greeble_scale', "Scale"),
        ('greeble_lift', "Protrusion"),
        ('greeble_cluster', "Clustering"),
        ('trim_bands', "Trim Bands"),
        ('disable_details', "Disable All Details"),
        ('canopy_scale', "Canopy"),
    ]),
    ("11  Paint", [
        ('main_color', "Main Color"),
        ('paint_color', "Paint Pattern"),
        ('accent_color', "Name Color"),
        ('metallic', "Metallic"),
        ('roughness', "Roughness"),
        ('top_gradient', "Top Gradient"),
        ('bump_strength', "Bump"),
        ('thrust_color', "Thrust Color"),
    ]),
    ("12  Ship Name", [
        ('ship_name', "Name"),
    ]),
    ("13  Animation", [
        ('animation', "Engine Animation"),
        ('animation_strength', "Flame Pulse"),
        ('thrust_length', "Flame Length"),
    ]),
    ("14  Ship Position", [
        ('ship_offset_x', "Ship X"),
        ('ship_offset_y', "Ship Y"),
        ('ship_offset_z', "Ship Z"),
        ('ship_yaw', "Ship Yaw (deg)"),
    ]),
    ("15  Hull Modules", [
        ('hull_facets', "Facets (0=smooth)"),
        ('panel_lines', "Panel Lines"),
        ('hull_shape', "Shape"),
        ('hull_segments', "Modules"),
        ('segment_seam', "Seam Depth"),
        ('segment_jitter', "Module Variance"),
        ('hull_swell', "Swell"),
        ('hull_waist', "Waist"),
    ]),
    ("16  Outriggers & Cargo", [
        ('outrigger_count', "Outriggers"),
        ('outrigger_scale', "Outrigger Scale"),
        ('outrigger_spread', "Outrigger Spread"),
        ('cargo_count', "Cargo Blocks"),
        ('cargo_scale', "Cargo Scale"),
        ('truss_amount', "Truss"),
    ]),
    ("17  Windows & Canopy", [
        ('window_count', "Windows"),
        ('window_scale', "Window Scale"),
        ('window_style', ""),
        ('window_spread', "Window Spread"),
        ('window_lift', "Window Lift"),
        ('canopy_count', "Canopies"),
        ('canopy_shape', ""),
        ('canopy_scale', "Canopy Scale"),
    ]),
    ("18  Weapons", [
        ('weapon_count', "Amount"),
        ('weapon_type', ""),
        ('weapon_scale', "Scale"),
        ('weapon_placement', ""),
        ('weapon_angle', "Tilt (deg)"),
        ('weapon_offset_y', "Y Offset"),
    ]),
    ("19  Vents, Radiators, RCS", [
        ('vent_count', "Vents"),
        ('vent_scale', "Vent Scale"),
        ('vent_lift', "Vent Depth"),
        ('radiator_count', "Radiators"),
        ('radiator_scale', "Radiator Scale"),
        ('radiator_style', ""),
        ('rcs_count', "RCS Clusters"),
        ('lightstrip_count', "Light Strips"),
    ]),
    ("20  Wing Shape", [
        ('wing_shape', ""),
        ('wing_layout', ""),
        ('radial_wing_count', "Radial Count"),
        ('fin_count', "Fish Fins"),
    ]),
    ("21  Symmetry", [
        ('mirror_details', "Mirror Details"),
    ]),
    ("22  Part Position", [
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
