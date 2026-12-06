"""AGENTE 2 — Attori MPFB2 riggati, recitazione procedurale, oggetti di scena, 11 camere con marker.

Apre cache/set.blend, aggiunge attori/camere e salva La_Soglia_del_Vento.blend.
Uso: .venv/bin/python 02_actors_and_cameras.py [--still F1 F2 ...]
"""
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import bpy  # noqa: E402
import bmesh  # noqa: E402
from mathutils import Quaternion, Vector  # noqa: E402

from lib import common as C  # noqa: E402
from lib import actors as A  # noqa: E402
from lib import posing as P  # noqa: E402

CFG = C.CFG
FPS = C.FPS
F_END = CFG["format"]["frame_end"]
SHOTS = {s["id"]: s for s in CFG["shots"]}
ACT_CFG = CFG["actors"]


def ss(e0, e1, x):
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0))) if e1 != e0 else float(x >= e1)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def fwd(deg):
    """Rotazione sagittale: + = in avanti (il modello a riposo guarda -Y)."""
    return Quaternion((1, 0, 0), math.radians(-deg))


def yaw(deg):
    return Quaternion((0, 0, 1), math.radians(deg))


def roll(deg):
    return Quaternion((0, 1, 0), math.radians(deg))


# ------------------------------------------------------------------ albero di posa generico
def pose_tree(rig, spec):
    """spec: {bone: (desired_dir | None, extra_q | None)} in spazio armatura. Ritorna {bone: q_local}."""
    out, D = {}, {}

    def visit(b, Dp):
        name = b.name
        d, e = spec.get(name, (None, None))
        rest_dir = (b.tail_local - b.head_local).normalized()
        Db = Dp.copy()
        if d is not None:
            Db = (Dp @ rest_dir).rotation_difference(Vector(d).normalized()) @ Dp
        if e is not None:
            Db = e @ Db
        D[name] = Db
        if name in spec:
            out[name] = P.to_local(rig, name, Dp.inverted() @ Db)
        for ch in b.children:
            visit(ch, Db)

    for b in rig.data.bones:
        if b.parent is None:
            visit(b, Quaternion())
    return out


# ------------------------------------------------------------------ performance
class Performer:
    def __init__(self, act):
        self.act = act
        rig = act.rig
        bl = rig.data.bones
        self.thigh = bl["upperleg01.L"].length + bl["upperleg02.L"].length
        self.shin = bl["lowerleg01.L"].length + bl["lowerleg02.L"].length
        self.track = []  # (frame, x, y, facing_deg, walk_w, phase)

    # -------- traiettoria e fase del passo
    def plan(self, blocking, cadence=1.7, turns=None):
        """Calcola per ogni frame posizione, orientamento, peso della camminata e fase."""
        turns = turns or {}
        pos = {}
        phase = 0.0
        last_face = turns.get("start", 0.0)
        for seg in blocking:
            f0, f1 = seg["frames"]
            if "from" in seg:
                a, b = Vector(seg["from"]), Vector(seg["to"])
                d = b - a
                face = math.degrees(math.atan2(-d.x, d.y))
                n = f1 - f0 + 1
                for f in range(f0, f1 + 1):
                    u = (f - f0) / max(n - 1, 1)
                    # velocità trapezoidale: mezzo secondo di accelerazione e di frenata
                    r = min(0.45, 12 / n)
                    vmax = 1.0 / (1.0 - r)
                    if u < r:
                        uu = vmax * u * u / (2 * r)
                    elif u > 1 - r:
                        uu = 1.0 - vmax * (1 - u) ** 2 / (2 * r)
                    else:
                        uu = vmax * (u - r / 2)
                    p = a + d * uu
                    w = ss(0, 10, f - f0) * ss(0, 10, f1 - f)
                    phase += cadence / FPS / 2.0 * (0.25 + 0.75 * w)
                    pos[f] = (p.x, p.y, face, w, phase)
                last_face = face
            else:
                at = seg["at"]
                face = turns.get(seg["action"], last_face)
                for f in range(f0, f1 + 1):
                    # rotazione verso il nuovo orientamento nel primo secondo
                    k = ss(0, 24, f - f0)
                    fc = last_face + ((face - last_face + 180) % 360 - 180) * k
                    pos[f] = (at[0], at[1], fc, 0.0, phase)
                last_face = face
        self.pos = pos
        return pos

    # -------- posa a un frame
    def legs(self, phase, w, amp=17.0):
        """Gambe FK con caduta del bacino calcolata per tenere a terra il piede d'appoggio."""
        spec = {}
        heights = []
        for side, off in (("L", 0.0), ("R", 0.5)):
            ph = 2 * math.pi * (phase + off)
            hip = amp * math.cos(ph) * w
            swing = max(0.0, -math.sin(ph))  # fase di volo
            knee = (6 + 52 * swing ** 1.3) * w + 3
            foot_pitch = (-8 * math.sin(ph) - 6 * swing) * w
            heights.append((side, hip, knee, foot_pitch))
        out = {}
        drop = 0.0
        ext = []
        for side, hip, knee, foot_pitch in heights:
            h = math.radians(hip)
            k = math.radians(knee)
            ext.append(self.thigh * math.cos(h) + self.shin * math.cos(h - k))
        drop = (self.thigh + self.shin) - max(ext)
        for side, hip, knee, foot_pitch in heights:
            out[f"upperleg01.{side}"] = (None, fwd(hip))
            out[f"lowerleg01.{side}"] = (None, fwd(hip - knee) @ fwd(hip).inverted())
            # piede: torna quasi orizzontale (compensa coscia+tibia) + rullata
            out[f"foot.{side}"] = (None, fwd(foot_pitch) @ fwd(hip - knee).inverted())
        return out, drop

    def body_spec(self, t, w, phase, breath=1.0, head=(0.0, 0.0), lean=0.0):
        sp = {}
        ph = 2 * math.pi * phase
        br = math.sin(2 * math.pi * t / 4.2) * breath
        twist = 6.0 * math.cos(ph) * w
        sp["spine05"] = (None, yaw(-twist * 0.5) @ fwd(lean * 0.4))
        sp["spine03"] = (None, fwd(lean * 0.3 + br * 0.6))
        sp["spine01"] = (None, yaw(twist) @ fwd(lean * 0.3 - br * 0.9))
        hy, hp = head
        sp["neck01"] = (None, yaw(hy * 0.4) @ fwd(hp * 0.4))
        sp["head"] = (None, yaw(hy * 0.6 - twist * 0.6) @ fwd(hp * 0.6))
        return sp

    def arms_swing(self, phase, w, amp=16.0, bend=16.0):
        ph = 2 * math.pi * phase
        sl = -amp * math.cos(ph) * w
        sr = amp * math.cos(ph) * w
        sp = {}
        for s, sw, sx in (("L", sl, 1), ("R", sr, -1)):
            a = math.radians(sw)
            up = Vector((sx * 0.12, -math.sin(a), -math.cos(a)))
            b = math.radians(sw + bend + 6 * w)
            fo = Vector((sx * 0.05, -math.sin(b), -math.cos(b)))
            sp[f"upperarm01.{s}"] = (up, None)
            sp[f"lowerarm01.{s}"] = (fo, None)
        return sp

    def fingers(self, side, amount):
        sp = {}
        for f in range(1, 6):
            for seg in range(1, 4):
                n = f"finger{f}-{seg}.{side}"
                if n in self.act.rig.data.bones:
                    sp[n] = (None, None)
        q = P.finger_curl(self.act.rig, side, amount)
        return q

    def key(self, f, spec, extra_local=None, drop=0.0, x=None, y=None, face=None):
        rig = self.act.rig
        q = pose_tree(rig, spec)
        if extra_local:
            q.update(extra_local)
        for b, qq in q.items():
            pb = rig.pose.bones[b]
            pb.rotation_quaternion = qq
            pb.keyframe_insert("rotation_quaternion", frame=f)
        if x is not None:
            rig.location = (x, y, -drop)
            rig.keyframe_insert("location", frame=f)
            rig.rotation_euler = (0, 0, math.radians(180 + face))
            rig.keyframe_insert("rotation_euler", frame=f)


def shape_key_anim(body, name, keys):
    kb = body.data.shape_keys.key_blocks.get(name)
    if not kb:
        return
    for f, v in keys:
        kb.value = v
        kb.keyframe_insert("value", frame=f)


def blink(body, frame, close=3, opn=4, sides=("left", "right")):
    keys = [(frame - close, 0.0), (frame, 1.0), (frame + 1, 1.0), (frame + 1 + opn, 0.0)]
    for s in sides:
        shape_key_anim(body, f"eye-{s}-closure", keys)


# ------------------------------------------------------------------ oggetti di scena
def wave_mod(obj, vgroup=None, height=0.02, width=0.5, speed=0.05, narrow=1.5, axis="X", start=None):
    m = obj.modifiers.new("Vento", "WAVE")
    m.height = height
    m.width = width
    m.speed = speed
    m.narrowness = narrow
    m.use_x = axis in ("X", "XY")
    m.use_y = axis in ("Y", "XY")
    m.use_normal = True
    if vgroup:
        m.vertex_group = vgroup
    # subito dopo l'armatura
    arm = [i for i, mm in enumerate(obj.modifiers) if mm.type == "ARMATURE"]
    target = (arm[0] + 1) if arm else 0
    with bpy.context.temp_override(object=obj):
        bpy.ops.object.modifier_move_to_index(modifier=m.name, index=target)
    return m


def ribbon(name, col, root, length, width, segs, direction, mat):
    """Nastro (coda di sciarpa) con gruppo 'vento' crescente verso l'estremità."""
    bm = bmesh.new()
    rows = []
    d = Vector(direction).normalized()
    side = d.cross(Vector((0, 1, 0))).normalized() if abs(d.y) < 0.9 else Vector((1, 0, 0))
    for i in range(segs + 1):
        c = Vector(root) + d * length * i / segs
        rows.append((bm.verts.new(c - side * width / 2), bm.verts.new(c + side * width / 2)))
    for i in range(segs):
        bm.faces.new((rows[i][0], rows[i][1], rows[i + 1][1], rows[i + 1][0]))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    C.set_material(o, mat)
    vg = o.vertex_groups.new(name="vento")
    for i, v in enumerate(me.vertices):
        vg.add([i], (i // 2 / segs) ** 1.4, "REPLACE")
    s = o.modifiers.new("Spessore", "SOLIDIFY")
    s.thickness = 0.008
    return o


def build_props(acts):
    uomo, donna, tromb = acts["uomo"], acts["donna"], acts["trombettiere"]
    gold = bpy.data.materials.get("ORO") or C.toon_material("ORO", "#f0c45e", "#b8873a", "#5c3b1c")
    # --- sciarpa rossa felliniana della Donna
    red = C.toon_material("SCIARPA_ROSSA", "#c4232f", "#8e1622", "#43070f")
    rig = donna.rig
    nb = rig.data.bones["neck01"]
    nz = nb.head_local.z + 0.02
    ny = nb.head_local.y
    bpy.ops.mesh.primitive_torus_add(major_radius=0.075, minor_radius=0.03, major_segments=32, minor_segments=10,
                                     location=(0, ny, nz))
    ring = bpy.context.active_object
    ring.name = "donna_sciarpa_giro"
    ring.scale = (1.15, 1.05, 0.9)
    C.link_to(ring, donna.col)
    C.set_material(ring, red)
    for p in ring.data.polygons:
        p.use_smooth = True
    tex = bpy.data.textures.new("sciarpa_pieghe", "CLOUDS")
    tex.noise_scale = 0.05
    dpm = ring.modifiers.new("Pieghe", "DISPLACE")
    dpm.texture = tex
    dpm.strength = 0.012
    bpy.context.view_layer.update()
    A.parent_to_bone(ring, rig, "neck01")
    tails = []
    for k, (dx, ln) in enumerate(((0.05, 0.62), (0.085, 0.5))):
        t = ribbon(f"donna_sciarpa_coda_{k}", donna.col, (dx, ny - 0.085, nz - 0.02), ln, 0.11, 14,
                   (0.08 * k, -0.25, -1.0), red)
        wave_mod(t, "vento", height=0.035, width=0.28, speed=0.09 + 0.02 * k, narrow=1.2, axis="XY")
        bpy.context.view_layer.update()
        A.parent_to_bone(t, rig, "neck01")
        tails.append(t)
    # --- falde dei cappotti nel vento
    for act in acts.values():
        falde = act.parts.get("falde")
        if falde:
            wave_mod(falde, "vento", height=0.03 if act.name != "trombettiere" else 0.015, width=0.45, speed=0.06,
                     narrow=1.4, axis="XY")
    for strand in (donna.parts.get("ciocche") or []):
        try:
            m = strand.modifiers.new("Vento", "WAVE")
            m.height, m.width, m.speed = 0.008, 0.06, 0.05
        except Exception:  # noqa: BLE001
            pass
    # --- catenella dell'orologio sul cappotto dell'Uomo (dettaglio per l'85mm)
    rigm = uomo.rig
    hip = rigm.data.bones["upperleg01.R"].head_local
    cu = bpy.data.curves.new("uomo_catenella", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = 0.0025
    spl = cu.splines.new("BEZIER")
    spl.bezier_points.add(2)
    pts = [(hip.x - 0.02, hip.y - 0.16, hip.z + 0.03), (hip.x + 0.05, hip.y - 0.175, hip.z - 0.03),
           (hip.x + 0.11, hip.y - 0.165, hip.z + 0.02)]
    for bp, p in zip(spl.bezier_points, pts):
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = "AUTO"
    chain = bpy.data.objects.new("uomo_catenella", cu)
    uomo.col.objects.link(chain)
    cu.materials.append(gold)
    bpy.context.view_layer.update()
    A.parent_to_bone(chain, rigm, "pelvis.R")
    # --- orologio da tasca levitante (mondo)
    wcol = C.collection("PROPS", bpy.data.collections["INK"])
    watch = A._lathe("orologio", [(0.0, 0.0), (0.024, 0.0), (0.027, 0.004), (0.026, 0.009), (0.02, 0.012),
                                  (0.0, 0.013)], wcol, segs=32)
    watch.rotation_euler = (math.radians(90), 0, 0)
    C.set_material(watch, gold)
    face = A._lathe("orologio_quadrante", [(0.0, 0.0131), (0.019, 0.0131)], wcol, segs=32)
    C.set_material(face, C.toon_material("QUADRANTE", "#f8f0dc", "#d6c8ae", "#7c6d60"))
    face.parent = watch
    face.location = (0, 0, 0.0)
    crown = A._lathe("orologio_corona", [(0.004, 0.0), (0.004, 0.008), (0.0, 0.009)], wcol, segs=12)
    C.set_material(crown, gold)
    crown.parent = watch
    crown.rotation_euler = (math.radians(-90), 0, 0)
    crown.location = (0, 0.0, 0.0)
    crown.location = (0, 0.03, 0.006)
    glow_m = C.flat_emission("BAGLIORE_OROLOGIO", "#ffd98a", 0.0)
    halo = A._lathe("orologio_alone", [(0.0, 0.002), (0.045, 0.0065), (0.0, 0.011)],
                    bpy.data.collections["NOINK"], segs=24)
    C.set_material(halo, glow_m)
    halo.parent = watch
    halo.visible_shadow = False
    try:
        glow_m.surface_render_method = "BLENDED"
    except Exception:  # noqa: BLE001
        pass
    wl = bpy.data.objects.new("luce_orologio", bpy.data.lights.new("luce_orologio", "POINT"))
    wl.data.color = C.hexrgb("#ffd17e")[:3]
    wl.data.shadow_soft_size = 0.02
    wl.parent = watch
    bpy.data.collections["LUCI"].objects.link(wl)
    lev = ACT_CFG["uomo"]["watch_levitation"]
    f0, f1 = lev["frames"]
    meet = Vector((0.0, (33.0 + 33.4) / 2, 1.22))
    pocket = Vector((-0.65, 33.0, 1.0))
    em = next(n for n in glow_m.node_tree.nodes if n.type == "EMISSION").inputs["Strength"]
    watch.hide_render = True
    watch.keyframe_insert("hide_render", frame=1)
    watch.hide_render = False
    watch.keyframe_insert("hide_render", frame=f0)
    for f in range(f0, F_END + 1, 3):
        t = (f - f0) / FPS
        u = ss(f0, f0 + 72, f)
        p = pocket.lerp(meet, u) + Vector((0, 0, lev["rise_m"] * ss(f0 + 40, f0 + 160, f)))
        p.z += 0.02 * math.sin(2 * math.pi * t / 2.7) * ss(f0 + 60, f0 + 120, f)
        fall = ss(f1, f1 + 140, f)
        p.z -= (lev["rise_m"] * 0.85) * fall
        watch.location = p
        watch.keyframe_insert("location", frame=f)
        watch.rotation_euler = (math.radians(90), 0, 0.45 * math.sin(t * 0.9))
        watch.keyframe_insert("rotation_euler", frame=f)
        g = ss(f0, f0 + 60, f) * (1 - 0.7 * fall)
        em.default_value = 3.0 * g
        em.keyframe_insert("default_value", frame=f)
        wl.data.energy = 6.0 * g
        wl.data.keyframe_insert("energy", frame=f)
    # --- tromba d'ottone del Trombettiere (bassa nella mano, poi alla bocca verso il cielo)
    brass = C.toon_material("OTTONE", "#e0b04e", "#a87a2e", "#523617")
    rt = tromb.rig
    trumpets = {}
    for mode in ("bassa", "alta"):
        tr = A._lathe(f"tromba_{mode}", [(0.006, 0.0), (0.008, 0.01), (0.007, 0.3), (0.012, 0.42), (0.03, 0.5),
                                         (0.062, 0.545), (0.064, 0.55)], tromb.col, segs=20)
        C.set_material(tr, brass)
        valves = A._lathe(f"tromba_pistoni_{mode}", [(0.012, -0.06), (0.012, 0.05), (0.015, 0.06)], tromb.col, segs=10)
        C.set_material(valves, brass)
        valves.parent = tr
        valves.location = (0, -0.03, 0.2)
        valves.rotation_euler = (math.radians(90), 0, 0)
        trumpets[mode] = tr
    lips = tromb.lips[0] if tromb.lips else rt.data.bones["head"].head_local + Vector((0, -0.1, 0.0))
    ta = trumpets["alta"]
    ta.location = (lips.x, lips.y - 0.004, lips.z)
    ta.rotation_euler = (math.radians(90), 0, 0)  # campana in avanti (-Y)
    bpy.context.view_layer.update()
    A.parent_to_bone(ta, rt, "head")
    tb = trumpets["bassa"]
    w = rt.data.bones["wrist.R"]
    tb.location = w.tail_local + Vector((0.0, -0.04, -0.06))
    tb.rotation_euler = (math.radians(170), 0, 0)
    bpy.context.view_layer.update()
    A.parent_to_bone(tb, rt, "wrist.R")
    r0 = ACT_CFG["trombettiere"]["trumpet_raise_frames"][0]
    swap = r0 + 25
    for o, vis in ((tb, (1, swap)), (ta, (swap, F_END + 1))):
        o.hide_render = True
        o.keyframe_insert("hide_render", frame=1)
        if vis[0] > 1:
            o.hide_render = True
            o.keyframe_insert("hide_render", frame=1)
        o.hide_render = False
        o.keyframe_insert("hide_render", frame=vis[0])
        if vis[1] <= F_END:
            o.hide_render = True
            o.keyframe_insert("hide_render", frame=vis[1])
    return watch


# ------------------------------------------------------------------ recitazione
def perform_uomo(act):
    pf = Performer(act)
    turns = {"incontro": -90.0, "osserva_giostra": 8.0, "sosta_duello": 1.5, "attesa_portale": 0.0}
    pos = pf.plan(ACT_CFG["uomo"]["blocking"], cadence=1.75, turns=turns)
    body = act.body
    for f in range(1, F_END + 1):
        x, y, face, w, ph = pos[f]
        t = (f - 1) / FPS
        legs, drop = pf.legs(ph, w, amp=15.0 + 4.0 * w)
        sp = {}
        sp.update(legs)
        head = (0.0, 0.0)
        lean = 4.0 * w
        breath = 1.0
        if 261 <= f <= 430:
            head = (6.0 * math.sin(t * 0.7), -3.0)   # aspetta, inquieto
        if 701 <= f <= 1200:
            head = (0.0, -2.0)
            breath = 0.6
        if 1633 <= f <= 2040:
            head = (-4.0, 6.0)                          # alza lo sguardo verso la giostra
        if f >= 2161:
            head = (0.0, -6.0 * ss(2160, 2240, f) + 4.0 * ss(2480, 2560, f))  # guarda l'orologio
        sp.update(pf.body_spec(t, w, ph, breath, head, lean))
        sp.update(pf.arms_swing(ph, w, amp=13.0))
        # mano guantata pronta vicino all'orologio (duello)
        ready = ss(740, 790, f) * (1 - ss(1200, 1230, f))
        if ready > 0:
            up = Vector((-0.12, -0.05, -1.0)).lerp(Vector((-0.32, -0.32, -0.9)), ready)
            fo = Vector((-0.05, -0.3, -0.95)).lerp(Vector((0.25, -0.78, -0.5)), ready)
            sp["upperarm01.R"] = (up, None)
            sp["lowerarm01.R"] = (fo, None)
        if f >= 2170:   # mano aperta verso l'orologio, poi lascia andare
            k = ss(2170, 2230, f) * (1 - ss(2470, 2540, f))
            if k > 0:
                sp["upperarm01.R"] = (Vector((-0.12, -0.05, -1.0)).lerp(Vector((-0.25, -0.5, -0.6)), k), None)
                sp["lowerarm01.R"] = (Vector((-0.05, -0.3, -0.95)).lerp(Vector((0.05, -0.95, -0.1)), k), None)
        extra = {}
        tremor = ready * 6.0 * math.sin(t * 23.0) * (1.0 if 861 <= f <= 980 else 0.3)
        extra.update(P.finger_curl(act.rig, "R", 0.35 + 0.25 * ready + tremor * 0.02))
        extra.update(P.finger_curl(act.rig, "L", 0.45))
        pf.key(f, sp, extra, drop, x, y, face)
    # sopracciglia tese nel duello, palpebre
    shape_key_anim(body, "eyebrows-left-down", [(700, 0.0), (760, 0.45), (1200, 0.45), (1260, 0.0)])
    shape_key_anim(body, "eyebrows-right-down", [(700, 0.0), (760, 0.45), (1200, 0.45), (1260, 0.0)])
    shape_key_anim(body, "eye-left-slit", [(700, 0.0), (760, 0.25), (1200, 0.25), (1260, 0.0)])
    shape_key_anim(body, "eye-right-slit", [(700, 0.0), (760, 0.25), (1200, 0.25), (1260, 0.0)])
    for b in ACT_CFG["uomo"]["blinks"] + [150, 330, 610, 1330, 1520, 1800, 2000, 2350, 2600, 2800]:
        blink(body, b)
    return pf


def perform_donna(act):
    pf = Performer(act)
    d = ACT_CFG["donna"]
    t0, t1 = d["turn_profile_frames"]
    n0, n1 = d["nod_frames"]
    x, y = d["blocking"][0]["at"]
    for f in range(1, F_END + 1, 1):
        t = (f - 1) / FPS
        face = 180.0 + (90.0 - 180.0) * ss(t0, t1, f)
        nod = -9.0 * (ss(n0, (n0 + n1) / 2, f) - ss((n0 + n1) / 2, n1, f))
        look_watch = -5.0 * ss(2170, 2230, f) * (1 - ss(2480, 2560, f))
        head = (2.0 * math.sin(t * 0.31), nod + look_watch)
        sp = pf.body_spec(t, 0.0, 0.0, 0.8, head, 0.0)
        # peso su una gamba, bacino leggermente inclinato, mani appoggiate dietro alla balaustra
        sp["spine05"] = (None, roll(3.0) @ (sp["spine05"][1] or Quaternion()))
        for s, sx in (("L", 1), ("R", -1)):
            sp[f"upperarm01.{s}"] = (Vector((sx * 0.25, 0.28, -1.0)), None)
            sp[f"lowerarm01.{s}"] = (Vector((sx * 0.12, 0.3, -1.0)), None)
        sp["upperleg01.L"] = (None, fwd(-2.0))
        sp["upperleg01.R"] = (None, fwd(6.0) @ yaw(-4))
        sp["lowerleg01.R"] = (None, fwd(-8.0))
        extra = {}
        extra.update(P.finger_curl(act.rig, "L", 0.4))
        extra.update(P.finger_curl(act.rig, "R", 0.4))
        if f % 2 == 1 or (1081 <= f <= 1200) or (2041 <= f):
            pf.key(f, sp, extra, 0.0, x, y, face)
    for b in d["blinks"] + [200, 640, 1290, 1700, 1990, 2290, 2700]:
        blink(act.body, b)
    shape_key_anim(act.body, "eyebrows-left-inner-up", [(1081, 0.0), (1120, 0.35), (1200, 0.35), (2100, 0.15),
                                                        (2300, 0.4), (2600, 0.1)])
    shape_key_anim(act.body, "eyebrows-right-inner-up", [(1081, 0.0), (1120, 0.35), (1200, 0.35), (2100, 0.15),
                                                         (2300, 0.4), (2600, 0.1)])
    return pf


def perform_trombettiere(act):
    pf = Performer(act)
    d = ACT_CFG["trombettiere"]
    r0, r1 = d["trumpet_raise_frames"]
    hold = d["trumpet_hold_until"]
    x, y = d["blocking"][0]["at"]
    for f in range(1, F_END + 1, 2):
        t = (f - 1) / FPS
        k = ss(r0, r1, f) * (1 - ss(hold, hold + 40, f))
        sway = 1.5 * math.sin(t * 0.8) * k
        head = (0.0, 28.0 * k)
        sp = pf.body_spec(t, 0.0, 0.0, 1.0 + 1.5 * k, head, -6.0 * k)
        sp["spine01"] = (None, roll(sway) @ fwd(-10.0 * k))
        for s, sx in (("L", 1), ("R", -1)):
            down_u, down_f = Vector((sx * 0.1, -0.03, -1.0)), Vector((sx * 0.04, -0.25, -0.95))
            up_u = Vector((sx * 0.45, -0.8, 0.15))
            up_f = Vector((-sx * 0.55, -0.45, 0.75))
            sp[f"upperarm01.{s}"] = (down_u.lerp(up_u, k), None)
            sp[f"lowerarm01.{s}"] = (down_f.lerp(up_f, k), None)
        extra = {}
        extra.update(P.finger_curl(act.rig, "L", 0.6))
        extra.update(P.finger_curl(act.rig, "R", 0.6))
        pf.key(f, sp, extra, 0.0, x, y, 0.0)
    return pf


# ------------------------------------------------------------------ camere
def make_cam(name, lens, fstop, col):
    cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    col.objects.link(cam)
    cd = cam.data
    cd.lens = lens
    cd.sensor_width = 36
    cd.sensor_fit = "HORIZONTAL"
    cd.clip_start = 0.03
    cd.clip_end = 3000
    cd.dof.use_dof = True
    cd.dof.aperture_fstop = fstop
    return cam


def look(cam, pos, tgt, roll_deg=0.0, f=None):
    cam.location = pos
    q = (Vector(tgt) - Vector(pos)).to_track_quat("-Z", "Y")
    if roll_deg:
        q = q @ Quaternion((0, 0, 1), math.radians(roll_deg))
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = q
    if f is not None:
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_quaternion", frame=f)


def focus_empty(name, rig, bone, col, head_tail=1.0):
    e = bpy.data.objects.new(name, None)
    col.objects.link(e)
    c = e.constraints.new("COPY_LOCATION")
    c.target = rig
    c.subtarget = bone
    c.head_tail = head_tail
    return e


def actor_pos(pf, f):
    x, y, face, w, ph = pf.pos[min(max(f, 1), F_END)]
    return Vector((x, y, 0.0)), face


def build_cameras(acts, perfs, watch):
    sc = bpy.context.scene
    col = C.collection("CAMERE")
    rig_u, rig_d, rig_t = acts["uomo"].rig, acts["donna"].rig, acts["trombettiere"].rig
    hu = rig_u.data.bones["head"].head_local.z + 0.04
    hd = rig_d.data.bones["head"].head_local.z + 0.04
    eye_u = acts["uomo"].eye_center["L"].z
    eye_d = acts["donna"].eye_center["L"].z
    pu = perfs["uomo"]
    cams = {}
    lam = bpy.data.objects["LineArt_China"].modifiers["LineArt"]
    radius_keys = []

    # I — corridoio: carrellata all'indietro davanti all'Uomo, Dutch 6°, respiro
    s = SHOTS["I"]
    cam = cams["I"] = make_cam("CAM_01", s["lens_mm"], s["fstop"], col)
    cam.data.dof.focus_object = focus_empty("FUOCO_01", rig_u, "head", col, 0.0)
    br = s["breath"]
    for f in range(s["frames"][0], s["frames"][1] + 1, 2):
        p, _ = actor_pos(pu, f)
        t = (f - 1) / FPS
        cy = min(p.y + 3.4, -0.9)
        n = br["amp_m"] * math.sin(2 * math.pi * br["hz"] * t)
        look(cam, (0.35 + n, cy, 1.45 + n * 0.6), (0.0, p.y - 1.5, 1.35), s["dutch_deg"], f)
    radius_keys.append((s["frames"][0], C.line_radius_for(24, 3.4, 2.4)))

    # II — Dolly zoom: d(t) = d0 * f(t) / f0, da dietro l'Uomo
    s = SHOTS["II"]
    dz = s["dolly_zoom"]
    cam = cams["II"] = make_cam("CAM_02", s["lens_mm"][0], s["fstop"], col)
    cam.data.dof.focus_object = focus_empty("FUOCO_02", rig_u, "head", col, 0.0)
    f0, f1 = s["frames"]
    for f in range(f0, f1 + 1):
        u = ss(f0, f1, f)
        lens = lerp(s["lens_mm"][0], s["lens_mm"][1], u)
        dist = dz["d0_m"] * lens / dz["f0_mm"]
        p, _ = actor_pos(pu, f)
        cam.data.lens = lens
        cam.data.keyframe_insert("lens", frame=f)
        look(cam, (0.15, p.y - dist, 1.3), (0.15, p.y + 30.0, 1.25), 0.0, f)
    radius_keys.append((f0, C.line_radius_for(65, 6.5, 2.4)))

    # III-a — campo lunghissimo rasoterra 18mm: Uomo sul terzo sinistro, Donna sul terzo destro
    s = SHOTS["III-a"]
    cam = cams["III-a"] = make_cam("CAM_03", 18, s["fstop"], col)
    man = Vector((0.0, 8.4, 1.0))
    wom = Vector((0.8, 33.4, 1.0))
    half = math.atan(18.0 / 18.0)
    third = math.atan(math.tan(half) / 3)
    best = None
    for ix in range(0, 41):
        for iy in range(0, 31):
            c = Vector((0.6 + ix * 0.07, 3.0 + iy * 0.12, s["height_m"]))
            am = math.atan2(-(man.x - c.x), man.y - c.y)
            aw = math.atan2(-(wom.x - c.x), wom.y - c.y)
            sep = am - aw
            dm = (man - c).length
            score = abs(sep - 2 * third) + 0.2 * abs(dm - 3.7)
            if best is None or score < best[0]:
                best = (score, c, (am + aw) / 2)
    _, cpos, yaw_c = best
    tgt = cpos + Vector((-math.sin(yaw_c), math.cos(yaw_c), 0.0)) * 10 + Vector((0, 0, 1.75))
    look(cam, cpos, tgt)
    cam.data.dof.focus_distance = (man - cpos).length
    radius_keys.append((s["frames"][0], C.line_radius_for(18, 3.7, 2.2)))

    # III-b — dettaglio 85mm sulla mano guantata vicino all'orologio
    s = SHOTS["III-b"]
    cam = cams["III-b"] = make_cam("CAM_04", 85, s["fstop"], col)
    hand_e = focus_empty("FUOCO_04", rig_u, "wrist.R", col, 1.0)
    cam.data.dof.focus_object = hand_e
    bpy.context.scene.frame_set(900)
    bpy.context.view_layer.update()
    hp = hand_e.matrix_world.translation.copy()
    if not (0.0 < hp.x < 0.8 and 7.8 < hp.y < 9.4):
        hp = Vector((0.34, 8.72, 0.97))
    print("mano destra a", tuple(round(c, 3) for c in hp))
    look(cam, hp + Vector((1.0, 0.5, 0.14)), hp)
    radius_keys.append((s["frames"][0], C.line_radius_for(85, 1.2, 2.6)))

    # III-c / III-d — ECU 135mm sugli occhi, f/1.6
    for sid, cname, act, eyez, facing in (("III-c", "CAM_05", acts["uomo"], eye_u, +1),
                                           ("III-d", "CAM_06", acts["donna"], eye_d, -1)):
        s = SHOTS[sid]
        cam = cams[sid] = make_cam(cname, 135, s["fstop"], col)
        rig = act.rig
        cam.data.dof.focus_object = focus_empty(f"FUOCO_{cname[-2:]}", rig, "eye.L", col, 0.0)
        # posizione reale degli occhi a metà inquadratura (il corpo ondeggia)
        fm = (s["frames"][0] + s["frames"][1]) // 2
        bpy.context.scene.frame_set(fm)
        bpy.context.view_layer.update()
        mw = rig.matrix_world
        eL = mw @ rig.pose.bones["eye.L"].head
        eR = mw @ rig.pose.bones["eye.R"].head
        mid = (eL + eR) / 2
        fwd_w = (mw.to_3x3() @ Vector((0, -1, 0))).normalized()
        look(cam, mid + fwd_w * 0.74 + Vector((0, 0, 0.004)), mid)
        radius_keys.append((s["frames"][0], C.line_radius_for(135, 0.74, 3.0)))

    # IV — orbita continua 360° a 45mm attorno all'Uomo che attraversa la piazza
    s = SHOTS["IV"]
    cam = cams["IV"] = make_cam("CAM_07", 45, s["fstop"], col)
    cam.data.dof.focus_object = focus_empty("FUOCO_07", rig_u, "head", col, 0.0)
    f0, f1 = s["frames"]
    R = s["orbit"]["radius_m"]
    for f in range(f0, f1 + 1, 2):
        p, _ = actor_pos(pu, f)
        a = math.radians(-90 + 360 * (f - f0) / (f1 - f0))
        c = p + Vector((R * math.cos(a), R * math.sin(a), 1.62))
        look(cam, c, p + Vector((0, 0, 1.45)), 0.0, f)
    radius_keys.append((f0, C.line_radius_for(45, R, 2.4)))

    # V — gru ascendente 1,6 -> 13,5 m (32mm): scavalca il Trombettiere e svela la giostra
    s = SHOTS["V"]
    cam = cams["V"] = make_cam("CAM_08", 32, s["fstop"], col)
    f0, f1 = s["frames"]
    tp = Vector(ACT_CFG["trombettiere"]["blocking"][0]["at"] + [0.0])
    car = Vector(CFG["set"]["carousel"]["pos"])
    for f in range(f0, f1 + 1, 2):
        u = ss(f0, f1, f)
        c = Vector((lerp(tp.x + 0.6, tp.x + 3.5, u), lerp(tp.y - 3.2, tp.y + 1.5, u),
                    lerp(s["crane"]["z_from"], s["crane"]["z_to"], u)))
        tg = (tp + Vector((0, 0, 1.75))).lerp(car + Vector((0, 0, 3.0)), ss(f0, f0 + 260, f))
        look(cam, c, tg, 0.0, f)
    cam.data.dof.focus_distance = 25.0
    cam.data.dof.aperture_fstop = 8.0
    radius_keys.append((f0, C.line_radius_for(32, 3.5, 2.6)))
    radius_keys.append((f0 + 200, C.line_radius_for(32, 20.0, 2.4)))

    # VI — profilo a due 95mm contro le luci della giostra, carrello in avanti
    s = SHOTS["VI"]
    cam = cams["VI"] = make_cam("CAM_09", 95, s["fstop"], col)
    f0, f1 = s["frames"]
    mid = Vector((0.0, 33.2, 1.62))
    cam.data.dof.focus_object = watch
    for f in range(f0, f1 + 1, 4):
        u = ss(f0, f1, f)
        dist = 6.6 - s["travel_m"] * u
        look(cam, mid + Vector((0.0, -dist, -0.05)), mid + Vector((0, 0, -0.02)), 0.0, f)
    radius_keys.append((f0, C.line_radius_for(95, 6.0, 2.4)))

    # VII — zenitale a piombo, salita 5 -> 24 m con rotazione di 38°
    s = SHOTS["VII"]
    cam = cams["VII"] = make_cam("CAM_10", 28, s["fstop"], col)
    f0, f1 = s["frames"]
    zc = s["zenith"]
    for f in range(f0, f1 + 1, 2):
        u = ss(f0, f1, f)
        z = lerp(zc["z_from"], zc["z_to"], u)
        cx, cy = 0.0, lerp(33.2, 21.0, u)
        cam.location = (cx, cy, z)
        cam.rotation_mode = "XYZ"
        cam.rotation_euler = (0.0, 0.0, math.radians(zc["rotate_deg"] * u))
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)
    cam.data.dof.use_dof = False
    radius_keys.append((f0, C.line_radius_for(28, 5.0, 2.6)))
    radius_keys.append((f1, C.line_radius_for(28, 24.0, 2.2)))

    # VIII — quadro fisso pittorico sull'orizzonte e la giostra
    s = SHOTS["VIII"]
    cam = cams["VIII"] = make_cam("CAM_11", 40, s["fstop"], col)
    look(cam, (6.0, 33.6, 1.85), (car.x, car.y, 2.6))
    cam.data.dof.focus_distance = 33.0
    radius_keys.append((s["frames"][0], C.line_radius_for(40, 30.0, 2.0)))

    # marker -> camera (stacchi netti)
    sc.timeline_markers.clear()
    for sid, cam in cams.items():
        m = sc.timeline_markers.new(sid, frame=SHOTS[sid]["frames"][0])
        m.camera = cam
    sc.camera = cams["I"]
    # spessore del tratto per inquadratura (costante entro lo shot, lineare nelle salite)
    for f, r in sorted(radius_keys):
        lam.radius = r
        lam.keyframe_insert("radius", frame=f)
    ob = bpy.data.objects["LineArt_China"]
    ad = ob.animation_data
    if ad and ad.action:
        for fc in _fcurves(ob):
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT"
                if SHOTS["VII"]["frames"][0] <= kp.co.x < SHOTS["VII"]["frames"][1] or \
                        SHOTS["V"]["frames"][0] <= kp.co.x < SHOTS["V"]["frames"][1]:
                    kp.interpolation = "LINEAR"
    # luci-chiave per i volti in controluce (ECU Donna e profilo a due)
    lc = bpy.data.collections["LUCI"]
    kd = bpy.data.objects.new("chiave_volto_donna", bpy.data.lights.new("chiave_volto_donna", "SPOT"))
    kd.data.spot_size = math.radians(30)
    kd.data.color = C.hexrgb("#ffd2a6")[:3]
    kd.data.shadow_soft_size = 0.4
    lc.objects.link(kd)
    look(kd, (0.35, 31.6, 1.95), (0.8, 33.4, eye_d))
    k2 = bpy.data.objects.new("chiave_coppia", bpy.data.lights.new("chiave_coppia", "AREA"))
    k2.data.size = 2.0
    k2.data.color = C.hexrgb("#ffc99a")[:3]
    lc.objects.link(k2)
    look(k2, (0.0, 30.2, 2.4), (0.0, 33.2, 1.6))
    for light, on in ((kd, [(1081, 1200)]), (k2, [(2041, 2880)])):
        light.data.energy = 0.0
        light.data.keyframe_insert("energy", frame=1)
        for a, b in on:
            light.data.energy = 0.0
            light.data.keyframe_insert("energy", frame=a - 1)
            light.data.energy = 140.0 if light is kd else 260.0
            light.data.keyframe_insert("energy", frame=a)
            light.data.keyframe_insert("energy", frame=b)
            light.data.energy = 0.0
            light.data.keyframe_insert("energy", frame=min(b + 1, F_END))
        for fc in _fcurves(light.data):
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT"
    return cams


def _fcurves(idb):
    ad = idb.animation_data
    if not ad or not ad.action:
        return []
    act = ad.action
    if hasattr(act, "fcurves") and len(getattr(act, "fcurves", [])):
        return list(act.fcurves)
    out = []
    for layer in getattr(act, "layers", []):
        for strip in layer.strips:
            for bag in strip.channelbags:
                out.extend(bag.fcurves)
    return out


def main():
    bpy.ops.wm.open_mainfile(filepath=str(ROOT / "cache" / "set.blend"))
    C.enable_addons()
    ink = bpy.data.collections["INK"]
    acts = {}
    for key in ("uomo", "donna", "trombettiere"):
        act = A.build_actor(key, ink)
        P.prep(act.rig)
        acts[key] = act
        print("attore", key)
    watch = build_props(acts)
    perfs = {"uomo": perform_uomo(acts["uomo"]), "donna": perform_donna(acts["donna"]),
             "trombettiere": perform_trombettiere(acts["trombettiere"])}
    print("recitazione animata")
    build_cameras(acts, perfs, watch)
    print("camere pronte")
    sc = bpy.context.scene
    sc.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "La_Soglia_del_Vento.blend"))
    print("SALVATO La_Soglia_del_Vento.blend")


if __name__ == "__main__":
    main()
