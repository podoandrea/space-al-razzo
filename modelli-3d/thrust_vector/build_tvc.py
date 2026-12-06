"""Modulo TVC (thrust vector control) per razzo ad acqua - parti stampabili 3D.

Il modulo si avvita alla bottiglia (collo PCO-1881) al posto del tappo.
L'acqua esce da un ugello fisso e attraversa un tubo deflettore montato su
cardano: inclinando il tubo si devia il getto e quindi la direzione del razzo.

    servo X (diretto)  -> anello cardanico, ruota attorno all'asse X (pitch)
    servo Y (pushrod)  -> tubo deflettore, ruota attorno all'asse Y (yaw)

Il tubo NON e' in pressione (c'e' un gioco di 2 mm tra ugello e tubo), quindi
il cardano non ha bisogno di guarnizioni.

Unita': 1 unita' Blender = 1 mm. Asse Z verso la bottiglia (il getto esce verso -Z).

Uso:
    blender --python tools/blender/build_tvc.py
Gli STL finiscono in stampe-3d/thrust_vector/ (oppure in OUT_DIR se definita prima di eseguire).
"""
import math
import os

import bmesh
import bpy

# ---------------------------------------------------------------------------
# Parametri (mm)

SEG = 128                   # segmenti delle superfici di rivoluzione

# Collo bottiglia PCO-1881 (misurare il proprio con il calibro!)
NECK_ID = 21.7              # diametro interno collo
THREAD_OD = 27.43           # diametro esterno filetto bottiglia
THREAD_ROOT = 25.07         # diametro di fondo filetto bottiglia
THREAD_PITCH = 2.7
THREAD_STARTS = 1
THREAD_CLEAR = 0.35         # gioco radiale filetto stampato

CAP_R = 17.0                # raggio esterno tappo
CAP_TOP = 15.0              # quota bocca del tappo
SEAT_Z = 4.0                # fondo del tappo (appoggio guarnizione 1.5 mm)

NOZZLE_EXIT_R = 7.5         # ugello d=15 mm
NOZZLE_EXIT_Z = -13.0

PIVOT_Z = -20.0             # centro del cardano
RING_RI, RING_RO, RING_H = 14.0, 17.0, 6.0
TUBE_RI, TUBE_RO = 9.5, 11.5
TUBE_TOP, TUBE_BOT = -20.0, -50.0

M2_CLEAR = 1.1              # raggio foro passante M2
M2_TAP = 0.8                # raggio foro per vite M2 autofilettante
ROD_HOLE = 0.8              # raggio foro per pushrod in filo d=1 mm

# SG90
SERVO_L, SERVO_W, SERVO_H = 22.5, 12.2, 22.7
SERVO_SHAFT_FROM_END = 5.9  # albero rispetto all'estremita' corta
SERVO_TAB_DEPTH = 6.8       # piano alette sotto la faccia superiore
SERVO_TAB_EXT = 4.85        # sporgenza alette oltre il corpo
SERVO_HOLE_SPACING = 27.6
SERVO_HORN_GAP = 7.0        # faccia superiore servo -> piano squadretta

OUT_DIR = globals().get("OUT_DIR") or os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "stampe-3d", "thrust_vector")

# ---------------------------------------------------------------------------
# Primitive mesh

COLL_NAME = "TVC"


def _coll():
    coll = bpy.data.collections.get(COLL_NAME)
    if coll is None:
        coll = bpy.data.collections.new(COLL_NAME)
        bpy.context.scene.collection.children.link(coll)
    return coll


def _obj(name, verts, faces):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    _coll().objects.link(ob)
    return ob


def lathe(name, profile, seg=SEG):
    """Solido di rivoluzione attorno a Z da un profilo chiuso [(r, z), ...], r > 0."""
    n = len(profile)
    verts = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        c, s = math.cos(a), math.sin(a)
        verts += [(r * c, r * s, z) for r, z in profile]
    faces = []
    for i in range(seg):
        i2 = (i + 1) % seg
        for j in range(n):
            j2 = (j + 1) % n
            faces.append((i * n + j, i * n + j2, i2 * n + j2, i2 * n + j))
    return _obj(name, verts, faces)


def box(name, x0, x1, y0, y1, z0, z1):
    v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return _obj(name, v, f)


def cyl(name, axis, c1, c2, a0, a1, r, seg=48):
    """Cilindro lungo `axis` ('x','y','z') da a0 ad a1, centrato in (c1, c2) sugli altri due assi."""
    def p(a, u, w):
        return {"x": (a, u, w), "y": (u, a, w), "z": (u, w, a)}[axis]
    verts = []
    for a in (a0, a1):
        for i in range(seg):
            t = 2 * math.pi * i / seg
            verts.append(p(a, c1 + r * math.cos(t), c2 + r * math.sin(t)))
    faces = [tuple(range(seg)), tuple(range(2 * seg - 1, seg - 1, -1))]
    faces += [(i, (i + 1) % seg, seg + (i + 1) % seg, seg + i) for i in range(seg)]
    return _obj(name, verts, faces)


def helix_ridge(name, r_base, r_crest, w_base, w_crest, z0, z1, pitch, start_deg=0.0, steps_per_turn=96):
    """Filetto interno destrorso: profilo trapezoidale spazzato lungo un'elica."""
    turns = (z1 - z0) / pitch
    steps = max(8, int(turns * steps_per_turn))
    prof = [(r_base, -w_base / 2), (r_crest, -w_crest / 2), (r_crest, w_crest / 2), (r_base, w_base / 2)]
    verts = []
    for k in range(steps + 1):
        t = k / steps
        a = math.radians(start_deg) + 2 * math.pi * turns * t
        zc = z0 + (z1 - z0) * t
        c, s = math.cos(a), math.sin(a)
        verts += [(r * c, r * s, zc + dz) for r, dz in prof]
    faces = [(0, 1, 2, 3), tuple(4 * steps + i for i in (3, 2, 1, 0))]
    for k in range(steps):
        for j in range(4):
            j2 = (j + 1) % 4
            faces.append((4 * k + j, 4 * (k + 1) + j, 4 * (k + 1) + j2, 4 * k + j2))
    return _obj(name, verts, faces)


def boolean(target, others, op):
    for o in others:
        m = target.modifiers.new("bool", "BOOLEAN")
        m.operation = op
        m.object = o
        m.solver = "EXACT"
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(target.evaluated_get(dg))
    old = target.data
    target.modifiers.clear()
    target.data = me
    me.name = target.name
    bpy.data.meshes.remove(old)
    for o in others:
        bpy.data.meshes.remove(o.data)
    return target


def material(name, rgba):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.diffuse_color = rgba
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        if rgba[3] < 1.0:
            bsdf.inputs["Alpha"].default_value = rgba[3]
    return mat


def paint(ob, mat):
    ob.data.materials.clear()
    ob.data.materials.append(mat)


# ---------------------------------------------------------------------------
# Geometria derivata dei servo

# Servo X: albero coassiale all'asse X del cardano, corpo verso +X.
SX_TOP = 24.0 + SERVO_HORN_GAP                       # faccia superiore corpo
SX_ZTOP = PIVOT_Z + SERVO_SHAFT_FROM_END             # estremita' corpo vicina all'albero
SX_ZC = SX_ZTOP - SERVO_L / 2
SX_TAB = SX_TOP + SERVO_TAB_DEPTH                    # piano alette (x)

# Servo Y: albero lungo Y (verso -Y), squadretta nel piano XZ, pushrod verticale.
SY_SHAFT_X, SY_SHAFT_Z = -32.0, -16.0
SY_HORN = 12.0                                       # raggio squadretta
SY_HORN_Y = 8.0                                      # piano squadretta/pushrod
SY_TOP = SY_HORN_Y + SERVO_HORN_GAP                  # faccia superiore corpo (y)
SY_ZTOP = SY_SHAFT_Z + SERVO_SHAFT_FROM_END
SY_ZC = SY_ZTOP - SERVO_L / 2
SY_TAB = SY_TOP + SERVO_TAB_DEPTH

LEVER_X, LEVER_Z = SY_SHAFT_X + SY_HORN, -46.5      # foro leva sul tubo
BR_T = 2.5                                           # spessore staffe
PLATE_Z0, PLATE_Z1 = -4.0, 0.0


# ---------------------------------------------------------------------------
# Parti

def build_base():
    """Tappo filettato + ugello + piastra + staffe servo + braccio cardano."""
    neck_r = NECK_ID / 2
    bore_r = THREAD_OD / 2 + 0.3
    body = lathe("TVC_base", [
        (NOZZLE_EXIT_R, NOZZLE_EXIT_Z),
        (NOZZLE_EXIT_R + 1.5, NOZZLE_EXIT_Z),
        (11.5, PLATE_Z0),
        (24.0, PLATE_Z0),
        (24.0, PLATE_Z0 + 1.0),
        (CAP_R, PLATE_Z0 + 1.0 + (24.0 - CAP_R)),       # raccordo a 45 gradi: stampabile senza supporti
        (CAP_R, CAP_TOP),
        (bore_r, CAP_TOP),
        (bore_r, SEAT_Z),
        (neck_r, SEAT_Z),
        (NOZZLE_EXIT_R, NOZZLE_EXIT_Z + 2.0),           # convergente
    ])

    crest_r = THREAD_ROOT / 2 + THREAD_CLEAR
    adds = [helix_ridge("thr%d" % k, bore_r + 0.3, crest_r, 1.6, 0.6,
                        SEAT_Z + 2.8, CAP_TOP - 1.4, THREAD_PITCH,
                        start_deg=360.0 * k / THREAD_STARTS)
            for k in range(THREAD_STARTS)]

    # Piastra: lingue verso le staffe dei servo
    adds.append(box("tongue_x", 20.0, SX_TAB + BR_T, -8.0, 8.0, PLATE_Z0, PLATE_Z1))
    adds.append(box("tongue_y", SY_SHAFT_X - 8.0, -18.0, 0.0, SY_TAB + BR_T, PLATE_Z0, PLATE_Z1))

    # Braccio -X del cardano
    adds.append(box("arm", -25.0, -22.0, -5.0, 5.0, PIVOT_Z - 6.0, PLATE_Z0 + 0.5))

    # Staffa servo X (piano YZ)
    adds.append(box("brk_x", SX_TAB, SX_TAB + BR_T, -8.0, 8.0, SX_ZC - SERVO_HOLE_SPACING / 2 - 3.0, PLATE_Z0 + 0.5))
    # Staffa servo Y (piano XZ)
    adds.append(box("brk_y", SY_SHAFT_X - 8.0, SY_SHAFT_X + 8.0, SY_TAB, SY_TAB + BR_T,
                    SY_ZC - SERVO_HOLE_SPACING / 2 - 3.0, PLATE_Z0 + 0.5))
    boolean(body, adds, "UNION")

    hw, hl = SERVO_W / 2 + 0.15, SERVO_L / 2 + 0.15
    cuts = [
        # passaggio acqua attraverso la piastra (sicurezza: nessuna lingua nel getto)
        cyl("flow", "z", 0, 0, NOZZLE_EXIT_Z - 1, SEAT_Z + 0.01, NOZZLE_EXIT_R, seg=SEG),
        # foro perno braccio
        cyl("arm_hole", "x", 0, PIVOT_Z, -26.0, -21.0, M2_CLEAR),
        # finestra + fori servo X
        box("win_x", SX_TAB - 1, SX_TAB + BR_T + 1, -hw, hw, SX_ZC - hl, SX_ZC + hl),
        cyl("hx1", "x", 0, SX_ZC + SERVO_HOLE_SPACING / 2, SX_TAB - 1, SX_TAB + BR_T + 1, M2_TAP),
        cyl("hx2", "x", 0, SX_ZC - SERVO_HOLE_SPACING / 2, SX_TAB - 1, SX_TAB + BR_T + 1, M2_TAP),
        # finestra + fori servo Y
        box("win_y", SY_SHAFT_X - hw, SY_SHAFT_X + hw, SY_TAB - 1, SY_TAB + BR_T + 1, SY_ZC - hl, SY_ZC + hl),
        cyl("hy1", "y", SY_SHAFT_X, SY_ZC + SERVO_HOLE_SPACING / 2, SY_TAB - 1, SY_TAB + BR_T + 1, M2_TAP),
        cyl("hy2", "y", SY_SHAFT_X, SY_ZC - SERVO_HOLE_SPACING / 2, SY_TAB - 1, SY_TAB + BR_T + 1, M2_TAP),
    ]
    return boolean(body, cuts, "DIFFERENCE")


def build_ring():
    """Anello cardanico: perno -X nel braccio, squadretta servo X su +X, fori Y per il tubo."""
    z0, z1 = PIVOT_Z - RING_H / 2, PIVOT_Z + RING_H / 2
    ring = lathe("TVC_anello", [(RING_RI, z0), (RING_RO, z0), (RING_RO, z1), (RING_RI, z1)])
    adds = [
        cyl("boss_mx", "x", 0, PIVOT_Z, -21.5, -RING_RO + 1.0, 3.5),
        box("bridge_px", RING_RO - 1.0, 21.5, -5.0, 5.0, PIVOT_Z - 7.0, PIVOT_Z + 7.0),
        box("horn_plate", 21.0, 24.0, -5.0, 5.0, PIVOT_Z - 18.0, PIVOT_Z + 7.0),
    ]
    boolean(ring, adds, "UNION")
    cuts = [
        cyl("pin_mx", "x", 0, PIVOT_Z, -22.0, -17.0, M2_TAP),
        cyl("pin_py", "y", 0, PIVOT_Z, RING_RI - 0.5, RING_RO + 0.5, M2_CLEAR),
        cyl("pin_my", "y", 0, PIVOT_Z, -RING_RO - 0.5, -RING_RI + 0.5, M2_CLEAR),
        # sede squadretta singola SG90 (mozzo + braccio verso -Z), profonda 1.6 mm
        cyl("horn_hub", "x", 0, PIVOT_Z, 24.0 - 1.6, 25.0, 3.8),
        box("horn_arm", 24.0 - 1.6, 25.0, -3.0, 3.0, PIVOT_Z - 17.0, PIVOT_Z),
        # accesso cacciavite alla vite centrale della squadretta
        cyl("horn_screw", "x", 0, PIVOT_Z, RING_RI - 1.0, 25.0, 2.6),
    ]
    return boolean(ring, cuts, "DIFFERENCE")


def build_tube():
    """Tubo deflettore con perni Y e leva per il pushrod del servo Y."""
    tube = lathe("TVC_deflettore", [(TUBE_RI, TUBE_BOT), (TUBE_RO, TUBE_BOT), (TUBE_RO, TUBE_TOP), (TUBE_RI, TUBE_TOP)])
    adds = [
        cyl("boss_py", "y", 0, PIVOT_Z, TUBE_RO - 1.0, RING_RI - 0.5, 3.0),
        cyl("boss_my", "y", 0, PIVOT_Z, -RING_RI + 0.5, -TUBE_RO + 1.0, 3.0),
        box("lever", LEVER_X - 2.5, -TUBE_RO + 1.0, -3.0, SY_HORN_Y + 3.0, LEVER_Z - 1.5, LEVER_Z + 1.5),
    ]
    boolean(tube, adds, "UNION")
    cuts = [
        cyl("bore", "z", 0, 0, TUBE_BOT - 1, TUBE_TOP + 5, TUBE_RI, seg=SEG),
        cyl("tap_py", "y", 0, PIVOT_Z, TUBE_RI + 1.0, RING_RI, M2_TAP),
        cyl("tap_my", "y", 0, PIVOT_Z, -RING_RI, -TUBE_RI - 1.0, M2_TAP),
        cyl("rod", "z", LEVER_X, SY_HORN_Y, LEVER_Z - 3, LEVER_Z + 3, ROD_HOLE),
    ]
    return boolean(tube, cuts, "DIFFERENCE")


def build_servo_x():
    """SG90 (solo riferimento): albero lungo -X."""
    hw = SERVO_W / 2
    b = box("SG90_X", SX_TOP, SX_TOP + SERVO_H, -hw, hw, SX_ZC - SERVO_L / 2, SX_ZC + SERVO_L / 2)
    boolean(b, [
        box("tab", SX_TAB - 2.5, SX_TAB, -hw, hw, SX_ZC - SERVO_L / 2 - SERVO_TAB_EXT, SX_ZC + SERVO_L / 2 + SERVO_TAB_EXT),
        cyl("tower", "x", 0, PIVOT_Z, SX_TOP - 4.0, SX_TOP, 2.8),
        cyl("hub", "x", 0, PIVOT_Z, 24.0 - 1.6, SX_TOP - 4.0, 3.5),
    ], "UNION")
    return b


def build_servo_y():
    """SG90 (solo riferimento): albero lungo -Y, squadretta verso +X."""
    hw = SERVO_W / 2
    b = box("SG90_Y", SY_SHAFT_X - hw, SY_SHAFT_X + hw, SY_TOP, SY_TOP + SERVO_H, SY_ZC - SERVO_L / 2, SY_ZC + SERVO_L / 2)
    boolean(b, [
        box("tab", SY_SHAFT_X - hw, SY_SHAFT_X + hw, SY_TAB - 2.5, SY_TAB,
            SY_ZC - SERVO_L / 2 - SERVO_TAB_EXT, SY_ZC + SERVO_L / 2 + SERVO_TAB_EXT),
        cyl("tower", "y", SY_SHAFT_X, SY_SHAFT_Z, SY_TOP - 4.0, SY_TOP, 2.8),
        cyl("hub", "y", SY_SHAFT_X, SY_SHAFT_Z, SY_HORN_Y - 0.8, SY_TOP - 4.0, 3.5),
        box("horn", SY_SHAFT_X, LEVER_X + 2.0, SY_HORN_Y - 0.8, SY_HORN_Y + 0.8, SY_SHAFT_Z - 2.5, SY_SHAFT_Z + 2.5),
    ], "UNION")
    return b


def build():
    # Pulisce solo la collezione TVC (il resto della scena non viene toccato)
    coll = _coll()
    for ob in list(coll.objects):
        me = ob.data
        bpy.data.objects.remove(ob)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)

    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 0.001
    sc.unit_settings.length_unit = "MILLIMETERS"

    m_print = material("TVC_PETG", (0.95, 0.45, 0.10, 1.0))
    m_ring = material("TVC_PETG_2", (0.15, 0.45, 0.95, 1.0))
    m_tube = material("TVC_PETG_3", (0.85, 0.85, 0.85, 1.0))
    m_servo = material("TVC_servo", (0.10, 0.20, 0.65, 0.6))
    m_rod = material("TVC_acciaio", (0.6, 0.6, 0.6, 1.0))

    parts = {"base": build_base(), "anello": build_ring(), "deflettore": build_tube()}
    paint(parts["base"], m_print)
    paint(parts["anello"], m_ring)
    paint(parts["deflettore"], m_tube)

    for s in (build_servo_x(), build_servo_y()):
        paint(s, m_servo)
        s.show_transparent = True
    rod = cyl("pushrod_Y", "z", LEVER_X, SY_HORN_Y, LEVER_Z, SY_SHAFT_Z, 0.5, seg=12)
    paint(rod, m_rod)

    os.makedirs(OUT_DIR, exist_ok=True)
    report = {}
    for key, ob in parts.items():
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        manifold = all(e.is_manifold for e in bm.edges)
        vol = bm.calc_volume()
        bm.free()
        path = os.path.join(OUT_DIR, "tvc_%s.stl" % key)
        bpy.ops.object.select_all(action="DESELECT")
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.wm.stl_export(filepath=path, export_selected_objects=True, global_scale=1.0)
        report[key] = {"tris": sum(len(p.vertices) - 2 for p in ob.data.polygons),
                       "manifold": manifold, "volume_cm3": round(vol / 1000.0, 2), "stl": path}
    return report


result = build()
