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
from lib import motion as M  # noqa: E402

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
        d, e, *ref = spec.get(name, (None, None))
        rest_dir = (b.tail_local - b.head_local).normalized()
        Db = Dp.copy()
        if d is not None:
            dd = Vector(d).normalized()
            if ref and ref[0] in D:
                dd = D[ref[0]] @ dd
            Db = (Dp @ rest_dir).rotation_difference(dd) @ Dp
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
    return finish_props(acts, gold)


# ====================================================================== v2 «Il duello»
FRZ0, FRZ1 = C.FRZ0, C.FRZ1
STORY = CFG["story"]
RC = Vector((*STORY["rose_center"], 0.0))
RAD = STORY["duel_radius_m"]
TR = ACT_CFG["trombettiere"]["trumpet"]
UW = ACT_CFG["uomo"]["watch"]
HAT = ACT_CFG["uomo"]["hat_off"]


def set_visible(obj, ranges):
    """hide_render su oggetto e figli (anche luci): visibile solo negli intervalli [a, b]."""
    for o in [obj] + list(obj.children_recursive):
        o.hide_render = True
        o.keyframe_insert("hide_render", frame=1)
        for a, b in ranges:
            o.hide_render = False
            o.keyframe_insert("hide_render", frame=a)
            if b < F_END:
                o.hide_render = True
                o.keyframe_insert("hide_render", frame=b + 1)


def make_watch(name, col, gold, glow_m):
    w = A._lathe(name, [(0.0, 0.0), (0.024, 0.0), (0.027, 0.004), (0.026, 0.009), (0.02, 0.012), (0.0, 0.013)],
                 col, segs=32)
    C.set_material(w, gold)
    face = A._lathe(name + "_quadrante", [(0.0, 0.0131), (0.019, 0.0131)], col, segs=32)
    C.set_material(face, bpy.data.materials.get("QUADRANTE") or
                   C.toon_material("QUADRANTE", "#f8f0dc", "#d6c8ae", "#7c6d60"))
    face.parent = w
    crown = A._lathe(name + "_corona", [(0.004, 0.0), (0.004, 0.008), (0.0, 0.009)], col, segs=12)
    C.set_material(crown, gold)
    crown.parent = w
    crown.rotation_euler = (math.radians(-90), 0, 0)
    crown.location = (0, 0.03, 0.006)
    halo = A._lathe(name + "_alone", [(0.0, 0.002), (0.06, 0.0065), (0.0, 0.011)],
                    bpy.data.collections["NOINK"], segs=24)
    C.set_material(halo, glow_m)
    halo.parent = w
    halo.visible_shadow = False
    lt = bpy.data.objects.new(name + "_luce", bpy.data.lights.new(name + "_luce", "POINT"))
    lt.data.color = C.hexrgb("#ffd17e")[:3]
    lt.data.shadow_soft_size = 0.02
    lt.data.use_shadow = False
    lt.parent = w
    bpy.data.collections["LUCI"].objects.link(lt)
    return w, lt


def in_palm(obj, act, side="R"):
    """Orologio nel palmo (posa di riposo: il rig è nell'origine), quadrante verso fuori dal palmo."""
    rig = act.rig
    wb = rig.data.bones[f"wrist.{side}"]
    sx = -1.0 if side == "R" else 1.0
    c = wb.head_local.lerp(wb.tail_local, 0.65)
    obj.location = c + Vector((-sx * 0.022, -0.01, 0.0))
    obj.rotation_euler = (0.0, math.radians(-90 * sx), 0.0)
    bpy.context.view_layer.update()
    A.parent_to_bone(obj, rig, f"wrist.{side}")


def finish_props(acts, gold):
    uomo, donna, tromb = acts["uomo"], acts["donna"], acts["trombettiere"]
    # --- orologio: nella mano dell'Uomo, poi in quella della Donna
    glow_m = C.flat_emission("BAGLIORE_OROLOGIO", "#ffd98a", 0.0)
    try:
        glow_m.surface_render_method = "BLENDED"
    except Exception:  # noqa: BLE001
        pass
    em = next(n for n in glow_m.node_tree.nodes if n.type == "EMISSION").inputs["Strength"]
    wu, lu = make_watch("orologio_uomo", uomo.col, gold, glow_m)
    wd, ld = make_watch("orologio_donna", donna.col, gold, glow_m)
    in_palm(wu, uomo)
    in_palm(wd, donna)
    swap = UW["to_woman_frame"]
    set_visible(wu, [(UW["out_frames"][0] + 22, swap - 1)])
    set_visible(wd, [(swap, F_END)])
    op = UW["open_frame"]
    for f, g in ((1, 0.0), (op - 1, 0.0), (op + 2, 14.0), (op + 14, 5.0), (2418, 5.0), (2440, 0.0)):
        em.default_value = g
        em.keyframe_insert("default_value", frame=f)
        for lt in (lu, ld):
            lt.data.energy = g * 1.6
            lt.data.keyframe_insert("energy", frame=f)
    # --- tromba: bassa nella mano, alta alla bocca (puntata sull'Uomo), di nuovo bassa, poi alta sul molo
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
    ta.rotation_euler = (math.radians(90), 0, 0)
    bpy.context.view_layer.update()
    A.parent_to_bone(ta, rt, "head")
    tb = trumpets["bassa"]
    w = rt.data.bones["wrist.R"]
    tb.location = w.tail_local + Vector((0.0, -0.04, -0.06))
    tb.rotation_euler = (math.radians(170), 0, 0)
    bpy.context.view_layer.update()
    A.parent_to_bone(tb, rt, "wrist.R")
    up = (TR["raise_frames"][0] + TR["raise_frames"][1]) // 2 + 12
    down = (TR["lower_frames"][0] + TR["lower_frames"][1]) // 2
    set_visible(tb, [(1, up - 1), (down, TR["play_again_from"] - 1)])
    set_visible(ta, [(up, down - 1), (TR["play_again_from"], F_END)])
    return {"watch_u": wu, "watch_d": wd}


def freeze_cloth(act, frozen, gust):
    """Modificatori Wave: tempo fermo (time_offset) e raffica (ampiezza)."""
    objs = [o for o in bpy.data.objects if o.name.startswith(act.name) or
            (o.parent and o.parent == act.rig)]
    for o in objs:
        for m in o.modifiers:
            if m.type != "WAVE":
                continue
            m.time_offset = 0.0
            m.keyframe_insert("time_offset", frame=1)
            lost = 0
            for a, b in frozen:
                m.time_offset = float(lost)
                m.keyframe_insert("time_offset", frame=a)
                lost += b - a
                m.time_offset = float(lost)
                m.keyframe_insert("time_offset", frame=b)
            h0 = m.height
            for f, k in gust:
                m.height = h0 * k
                m.keyframe_insert("height", frame=f)
            m.height = h0


# ------------------------------------------------------------------ attore v2
ACT_VI0 = next(a for a in CFG["acts"] if a["id"] == "VI")["frames"][0]
# l'Uomo e il Trombettiere restano fermi per tutto il tempo fermo; la Donna si risveglia all'Atto VI
FREEZES = {"uomo": [(FRZ0, FRZ1)], "trombettiere": [(FRZ0, FRZ1)], "donna": [(FRZ0, ACT_VI0 - 1)]}


class Act2:
    def __init__(self, act, key):
        self.act, self.key = act, key
        bl = act.rig.data.bones
        self.thigh = bl["upperleg01.L"].length + bl["upperleg02.L"].length
        self.shin = bl["lowerleg01.L"].length + bl["lowerleg02.L"].length
        self.head_h = bl["head"].head_local.z + 0.08
        self.trk = M.Track(ACT_CFG[key]["blocking"], RC, RAD, FPS, F_END, self.thigh + self.shin,
                           freeze=FREEZES[key][0] if FREEZES[key] else None)

    def head(self, f):
        return self.trk.pos3(f, self.head_h)

    def legs(self, f, crouch=0.0, stance=0.0):
        """Appoggio: l'anca arretra a velocità costante (piede fermo a terra); volo: ritorno morbido.
        Ampiezza dalla durata reale dell'appoggio -> niente piedi che scivolano."""
        trk = self.trk
        ph, w, run = trk.phase[f], trk.w[f], trk.run[f]
        spd = trk.vel[f].length
        L = self.thigh + self.shin
        cps = min(1.5, max(0.62, 0.55 + 0.42 * spd))
        sf = M.lerp(0.62, 0.40, run)
        amp = math.degrees(math.asin(min(0.6, spd * sf / cps / (2 * L)))) if spd > 0.02 else 0.0
        out, ext = {}, []
        for side, off in (("L", 0.0), ("R", 0.5)):
            u = (ph + off) % 1.0
            if u < sf:
                k = u / sf
                hip_n = 1 - 2 * k
                knee_n = 0.0
                foot = -12.0 * M.ss(0.75, 1.0, k)
            else:
                k = (u - sf) / (1 - sf)
                hip_n = -1 + 2 * (k * k * (3 - 2 * k))
                knee_n = math.sin(math.pi * min(1.0, k * 1.12)) ** 1.2
                foot = M.lerp(-12.0, 6.0, k)
            hip = amp * hip_n * w + crouch * 38.0
            knee = (4 + M.lerp(55.0, 105.0, run) * knee_n) * w + 3 + crouch * 72.0
            foot = foot * w - crouch * 30.0
            ab = stance * (1 if side == "L" else -1)
            h, kk = math.radians(hip), math.radians(knee)
            ext.append(self.thigh * math.cos(h) + self.shin * math.cos(h - kk))
            out[f"upperleg01.{side}"] = (None, M.roll(ab) @ M.fwd(hip))
            out[f"lowerleg01.{side}"] = (None, M.fwd(hip - knee) @ M.fwd(hip).inverted())
            out[f"foot.{side}"] = (None, M.roll(-ab) @ M.fwd(foot) @ M.fwd(hip - knee).inverted())
        drop = (self.thigh + self.shin) - max(ext)
        drop -= run * w * 0.025 * (0.5 - 0.5 * math.cos(4 * math.pi * ph))
        return out, drop

    def torso(self, f, lean, breath=1.0, bhz=0.24, sway=0.0, twist_extra=0.0, gaze=None, look_down=0.0):
        trk = self.trk
        t = (f - 1) / FPS
        w, run, ph = trk.w[f], trk.run[f], trk.phase[f]
        br = math.sin(2 * math.pi * t * bhz) * breath
        twist = 6.0 * math.cos(2 * math.pi * ph) * w * (1 + 0.7 * run) + twist_extra
        q = {"spine05": M.yaw(-twist * 0.5) @ M.fwd(lean * 0.35) @ M.roll(sway),
             "spine03": M.fwd(lean * 0.3 + br * 0.6),
             "spine01": M.yaw(twist) @ M.fwd(lean * 0.35 - br * 0.9),
             "neck01": Quaternion(), "head": M.fwd(look_down)}
        if gaze is not None:
            gy, gp = M.gaze_angles(self.head(f), trk.face[f], gaze)
            gp -= lean * 0.6   # la testa compensa l'inclinazione del busto
            for b, sy, sp_ in M.GAZE_SHARE:
                q[b] = M.yaw(gy * sy) @ M.fwd(gp * sp_) @ q[b]
        return {b: (None, qq) for b, qq in q.items()}

    def arms(self, f, layers_l, layers_r):
        g = M.gait_arms(self.trk.phase[f], self.trk.w[f], self.trk.run[f])
        sp = {}
        for side, lay in (("L", layers_l), ("R", layers_r)):
            u, l_ = M.blend_arm(side, [(g[side], 1.0)] + [(M.ARM[n] if isinstance(n, str) else n, wgt)
                                                            for n, wgt in lay])
            sp[f"upperarm01.{side}"] = (u, None, "spine01")
            sp[f"lowerarm01.{side}"] = (l_, None, "spine01")
        return sp




def animate(a2, pose_fn):
    """Chiavi su ogni frame; molle per overlap/follow-through; tempo fermo = posa tenuta."""
    rig = a2.act.rig
    springs = {}
    last = None
    frozen = FREEZES[a2.key]

    def put(f, q, root):
        for b, qq in q.items():
            pb = rig.pose.bones[b]
            pb.rotation_quaternion = qq
            pb.keyframe_insert("rotation_quaternion", frame=f)
        x, y, drop, face = root
        rig.location = (x, y, -drop)
        rig.keyframe_insert("location", frame=f)
        rig.rotation_euler = (0, 0, math.radians(180 + face))
        rig.keyframe_insert("rotation_euler", frame=f)

    for f in range(1, F_END + 1):
        fz = next(((a, b) for a, b in frozen if a <= f <= b), None)
        if fz:
            if f in fz:
                put(f, *last)
            continue
        spec, extra, root = pose_fn(f)
        q = pose_tree(rig, spec)
        q.update(extra)
        cut = f in a2.trk.cut
        out = {}
        for b, qq in q.items():
            k = M.spring_for(b)
            if not k:
                out[b] = qq
                continue
            sp = springs.get(b)
            if sp is None:
                sp = springs[b] = M.Spring(*k)
            v = M.qvec(qq)
            if cut:
                sp.reset(v)
            out[b] = M.vecq(sp.step(v, 1.0 / FPS))
        put(f, out, root)
        last = (out, root)


def fingers(rig, l_amt, r_amt):
    d = {}
    d.update(P.finger_curl(rig, "L", max(0.05, min(1.0, l_amt))))
    d.update(P.finger_curl(rig, "R", max(0.05, min(1.0, r_amt))))
    return d


# ------------------------------------------------------------------ recitazione
def perform_all(acts):
    U, D, T = (Act2(acts[k], k) for k in ("uomo", "donna", "trombettiere"))
    car = Vector(CFG["set"]["carousel"]["pos"]) + Vector((0, 0, 3.0))

    def uomo(f):
        t = (f - 1) / FPS
        E = lambda a, b: M.ss(a, b, f)  # noqa: E731
        B = lambda a, b, c, d: M.bump(a, b, c, d, f)  # noqa: E731
        trk = U.trk
        w, run = trk.w[f], trk.run[f]
        hide, antic = B(1, 2, 106, 121), B(100, 110, 118, 126)
        push, pant = B(250, 258, 318, 334), B(558, 572, 604, 642)
        duel = E(705, 750) * (1 - E(2449, 2520))
        tense = B(1586, 1630, 1945, 1950)
        blast = B(1700, 1712, 2449, 2505)
        reach = B(1905, 1938, 2452, 2505)
        hold = B(2612, 2650, 2735, 2737)
        rail = E(2736, 2737)
        crouch = 0.12 * hide + 0.32 * antic + 0.15 * push + 0.2 * pant + 0.06 * duel * (1 - blast) + 0.24 * blast + \
            0.05 * tense
        lean = 3 * w + 13 * run - 5 * hide + 16 * antic + 18 * push + 26 * pant + 2 * duel + \
            15 * blast * (1 - 0.45 * reach) + 3 * tense
        lean += max(-6.0, min(10.0, -trk.accel(f) * 2.5))
        stance = 4 * duel + 5 * blast
        breath = 1.0 + 2.4 * hide + 3.0 * pant + 1.4 * B(330, 360, 560, 700)
        bhz = 0.24 + 0.32 * max(hide, pant)
        sway = 1.4 * math.sin(2 * math.pi * t * 0.17) * (1 - w) * (1 - blast)
        legs, drop = U.legs(f, crouch, stance)
        # sguardo
        p = trk.pos3(f)
        ahead = p + M.dir_of(trk.face[f]).to_3d() * 8 + Vector((0, 0, 1.6))
        if f < 121:
            g = (p + Vector((0.3, -6, 1.4))).lerp(T.head(f), E(84, 98))
        elif f < 251:
            g = ahead.lerp(T.head(f), B(170, 178, 192, 202))
        elif f < 331:
            g = Vector((0.0, 0.6, 1.5))
        elif f < 561:
            g = ahead.lerp(D.head(f), E(470, 520))
        elif f < 661:
            g = D.head(f)
        elif f < 2449:
            g = D.head(f).lerp(T.head(f), E(661, 690))
        elif f < 2737:
            g = D.head(f).lerp(T.head(f), B(2515, 2530, 2590, 2610))
        else:
            g = car.lerp(D.head(f), B(2795, 2815, 2860, 2880))
        sp = dict(legs)
        sp.update(U.torso(f, lean, breath, bhz, sway, twist_extra=-18 * push, gaze=g,
                          look_down=6 * blast * (1 - reach)))
        clutch = (1 - E(556, 568)) * (1 - push) + B(650, 670, 700, 740)
        ready = B(720, 760, 1875, 1890)
        dig = B(1878, 1890, 1900, 1910)
        sp.update(U.arms(f, [("muro", hide), ("spinta", push), ("ginocchia", pant), ("scudo", blast * (1 - E(2449, 2500))),
                             ("balaustra_avanti", rail)],
                         [("tasca", clutch), ("ginocchia", pant), ("pronto", ready), ("tasca", dig), ("avanti", reach),
                          ("mano_nella_mano", hold), ("balaustra_avanti", rail)]))
        tremor = 0.04 * math.sin(t * 23.0) * B(861, 870, 975, 985)
        fr = fingers(U.act.rig, 0.4 - 0.3 * hide - 0.25 * push - 0.2 * blast,
                     0.4 + 0.45 * clutch + 0.1 * ready + tremor - 0.1 * reach + 0.1 * hold)
        return sp, fr, (p.x, p.y, drop, trk.face[f])

    def donna(f):
        t = (f - 1) / FPS
        E = lambda a, b: M.ss(a, b, f)  # noqa: E731
        B = lambda a, b, c, d: M.bump(a, b, c, d, f)  # noqa: E731
        trk = D.trk
        w = trk.w[f]
        front = 1 - E(556, 575)
        back = E(600, 625) * (1 - E(1192, 1212))
        shield = B(1702, 1716, 2041, 2066)
        reach = B(2183, 2208, 2230, 2246)
        chest = E(2230, 2246) * (1 - E(2326, 2350)) + E(2449, 2470) * (1 - E(2600, 2625))
        raise_w = B(2326, 2362, 2440, 2455)
        close = B(2394, 2416, 2436, 2452)
        hold = B(2615, 2650, 2735, 2737)
        rail = E(2736, 2737)
        windhit = B(2449, 2456, 2520, 2570)
        lean = 2 * w + 10 * windhit + 3 * shield - 3 * back
        stance = 4 * windhit
        sway = 1.8 * math.sin(2 * math.pi * t * 0.13) * (1 - w)
        legs, drop = D.legs(f, 0.05 * windhit, stance)
        if f < 561:
            g = car
        elif f < 1201:
            k = 0.5 + 0.5 * math.sin(t * 0.33)
            g = U.head(f).lerp(T.head(f), M.ss(0.25, 0.75, k) * E(700, 760))
        elif f < 2041:
            g = U.head(f)
        elif f < 2075:
            g = Vector((4.0, 15.8, 1.9)).lerp(U.head(f), E(2058, 2075))
        elif f < 2250:
            hand = U.trk.pos3(f, 1.35) + M.dir_of(U.trk.face[f]).to_3d() * 0.55
            g = U.head(f).lerp(hand, B(2170, 2190, 2238, 2250))
        elif f < 2601:
            g = T.head(f)
        elif f < 2737:
            g = T.head(f).lerp(U.head(f), E(2601, 2625))
        else:
            g = car.lerp(U.head(f), B(2800, 2822, 2866, 2880))
        sp = dict(legs)
        sp.update(D.torso(f, lean, 0.8, 0.22, sway, gaze=g))
        sp.update(D.arms(f, [("balaustra_avanti", front), ("balaustra_dietro", back), ("chiude", close),
                             ("mano_nella_mano", hold), ("balaustra_avanti", rail)],
                         [("balaustra_avanti", front), ("balaustra_dietro", back), ("scudo", shield),
                          ("raggiungi", reach), ("al_petto", chest), ("avanti_alto", raise_w),
                          ("balaustra_avanti", rail)]))
        fr = fingers(D.act.rig, 0.4 + 0.2 * hold, 0.4 - 0.2 * reach + 0.35 * E(2215, 2225) * (1 - rail))
        return sp, fr, (trk.p[f].x, trk.p[f].y, drop, trk.face[f])

    def tromb(f):
        t = (f - 1) / FPS
        E = lambda a, b: M.ss(a, b, f)  # noqa: E731
        B = lambda a, b, c, d: M.bump(a, b, c, d, f)  # noqa: E731
        trk = T.trk
        w = trk.w[f]
        up = E(*TR["raise_frames"]) * (1 - E(*TR["lower_frames"])) + E(TR["play_again_from"] - 1,
                                                                    TR["play_again_from"])
        blow = B(1690, 1700, 2519, 2526)
        inhale = B(1676, 1690, 1694, 1702)
        bow = B(2556, 2576, 2588, 2610)
        duel = E(705, 750) * (1 - E(2560, 2600))
        lean = 3 * w + 6 * blow - 5 * inhale + 26 * bow + 2 * duel
        sway = (2.0 * math.sin(2 * math.pi * t * 0.7) * blow + 1.2 * math.sin(2 * math.pi * t * 0.15)) * (1 - w)
        legs, drop = T.legs(f, 0.04 * duel, 3 * duel)
        if f < 2520:
            g = U.head(f) + Vector((0, 0, 0.1 * up))
        elif f < 2601:
            g = trk.pos3(f, 0.0) + M.dir_of(trk.face[f]).to_3d() * 2.0
        elif f < 2737:
            g = trk.pos3(f, 1.0) + M.dir_of(trk.face[f]).to_3d() * 6.0
        else:
            g = car + Vector((0, 0, 2.0))
        sp = dict(legs)
        sp.update(T.torso(f, lean, 1.0 + 1.5 * inhale + 0.6 * blow, 0.25, sway, gaze=g))
        sp.update(T.arms(f, [("tromba", up)], [("tromba_bassa", (1 - up) * (1 - 0.6 * w)), ("tromba", up)]))
        valves = 0.08 * math.sin(t * 9.0) * blow
        fr = fingers(T.act.rig, 0.6, 0.55 - 0.15 * up + valves)
        return sp, fr, (trk.p[f].x, trk.p[f].y, drop, trk.face[f])

    for a2, fn in ((U, uomo), (D, donna), (T, tromb)):
        animate(a2, fn)
        print("animato", a2.key, flush=True)
    faces(U, D, T)
    return {"uomo": U, "donna": D, "trombettiere": T}


def faces(U, D, T):
    for a2, brows, slit, inner, blinks in (
        (U, [(700, 0), (760, 0.45), (2449, 0.45), (2520, 0.0)],
         [(700, 0), (760, 0.25), (1700, 0.25), (1715, 0.6), (2449, 0.6), (2500, 0.0)],
         [(2520, 0), (2600, 0.3), (2880, 0.3)],
         ACT_CFG["uomo"]["blinks"] + [60, 200, 345, 600, 830, 1290, 1520, 1660, 2560, 2700, 2800, 2860]),
        (T, [(700, 0), (760, 0.5), (2519, 0.5), (2580, 0.0)], [(700, 0), (760, 0.2), (2519, 0.2), (2560, 0)],
         [(2560, 0), (2600, 0.25), (2736, 0.25)],
         ACT_CFG["trombettiere"]["blinks"] + [400, 900, 1400, 2600, 2790]),
        (D, [(2320, 0), (2345, 0.3), (2449, 0.3), (2520, 0.0)], [(1700, 0), (1715, 0.4), (2041, 0.4), (2070, 0)],
         [(561, 0), (620, 0.35), (1200, 0.35), (2041, 0.25), (2320, 0.25), (2345, 0), (2600, 0), (2650, 0.15)],
         ACT_CFG["donna"]["blinks"] + [150, 420, 980, 1640, 2290, 2520, 2690, 2850]),
    ):
        body = a2.act.body
        for s in ("left", "right"):
            shape_key_anim(body, f"eyebrows-{s}-down", brows)
            shape_key_anim(body, f"eye-{s}-slit", slit)
            shape_key_anim(body, f"eyebrows-{s}-inner-up", inner)
        for b in blinks:
            if not any(a <= b <= c for a, c in FREEZES[a2.key]):
                blink(body, b)


# ------------------------------------------------------------------ cappello in volo e raffica dalla tromba
def hat_flight(U):
    sc = bpy.context.scene
    f0, fl = HAT["frame"], HAT["land_frame"]
    parts = [o for o in bpy.data.objects if o.name.startswith("uomo_fedora") or o.name.startswith("uomo_nastro")]
    sc.frame_set(f0)
    bpy.context.view_layer.update()
    mws = {o.name: o.matrix_world.copy() for o in parts}
    root = bpy.data.objects.new("cappello_in_volo", None)
    U.act.col.objects.link(root)
    p0 = sum((m.translation for m in mws.values()), Vector()) / len(mws)
    root.location = p0
    bpy.context.view_layer.update()
    for o in parts:
        c = o.copy()
        c.animation_data_clear()
        c.name = o.name + "_volo"
        U.act.col.objects.link(c)
        c.parent = None
        c.constraints.clear()
        c.matrix_world = mws[o.name]
        c.parent = root
        c.matrix_parent_inverse = root.matrix_world.inverted()
        set_visible(c, [(f0, F_END)])
        set_visible(o, [(1, f0 - 1)])
    land = Vector((*HAT["land"], 0.02))
    w0, w1 = C.warp(f0), C.warp(fl)
    for f in range(f0, F_END + 1):
        s = min(1.0, (C.warp(f) - w0) / (w1 - w0))
        xy = p0.lerp(land, 1 - (1 - s) ** 1.6)
        z = M.lerp(p0.z, land.z, s ** 1.4) + 0.75 * math.sin(math.pi * s) ** 0.8
        root.location = (xy.x, xy.y, z)
        root.rotation_euler = (2 * math.pi * s ** 0.9, 0.35 * math.sin(math.pi * s), 1.4 * s)
        root.keyframe_insert("location", frame=f)
        root.keyframe_insert("rotation_euler", frame=f)


def gust(T):
    """Carte e pulviscolo che escono dalla campana della tromba verso l'Uomo (orologio del vento)."""
    import random
    col = bpy.data.collections.get("FX_vento") or bpy.data.collections["NOINK"]
    paper, mote = bpy.data.meshes.get("foglio"), bpy.data.meshes.get("granello")
    b0 = TR["blow_frames"][0]
    t0 = T.trk.pos3(1800)
    bell = t0 + M.dir_of(T.trk.face[1800]).to_3d() * 0.6 + Vector((0, 0, T.head_h - 0.12))
    fwd_ = M.dir_of(T.trk.face[1800]).to_3d()
    side = Vector((-fwd_.y, fwd_.x, 0.0))
    end_vis = 2560
    frames = C.fx_frames(b0, F_END, 2)
    for k in range(70):
        is_p = k < 34
        r = random.Random(CFG["seeds"]["papers"] * 7 + k)
        o = bpy.data.objects.new(f"raffica_{k:02d}", paper if is_p else mote)
        col.objects.link(o)
        o.visible_shadow = False
        v = r.uniform(5.5, 8.5) if is_p else r.uniform(7.0, 10.0)
        L = r.uniform(16.5, 18.5)
        off = r.random()
        ys, zs = r.uniform(-1.6, 1.6), r.uniform(-0.9, 1.1)
        ph = [r.uniform(0, 6.28) for _ in range(4)]
        prev_n, hide_from, shown = None, None, None
        for f in frames:
            tau = (C.wind_clock(f) - C.wind_clock(b0)) / FPS
            s = off * L + v * tau
            n = int(s // L)
            d = s - n * L
            u = d / L
            pos = bell + fwd_ * d + side * (ys * u ** 0.7 + 0.25 * math.sin(1.7 * tau + ph[0])) + \
                Vector((0, 0, zs * u + 0.22 * math.sin(2.3 * tau + ph[1])))
            pos.z = max(0.05, pos.z)
            o.location = pos
            o.rotation_euler = (3.1 * tau + ph[2], 2.2 * tau + ph[3], 1.1 * tau)
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
            if prev_n is not None and n != prev_n:
                if shown is None:
                    shown = f
                elif f > end_vis and hide_from is None:
                    hide_from = f
                for fc in _fcurves(o):
                    for kp in fc.keyframe_points:
                        if abs(kp.co.x - (f - 2)) < 0.5:
                            kp.interpolation = "CONSTANT"
            prev_n = n
        set_visible(o, [(shown or b0, (hide_from or F_END + 1) - 1)])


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


def catmull(keys, f):
    fr = [k[0] for k in keys]
    i = max(0, min(len(keys) - 2, max(j for j in range(len(fr)) if fr[j] <= f) if f >= fr[0] else 0))
    u = min(1.0, max(0.0, (f - fr[i]) / (fr[i + 1] - fr[i])))
    out = []
    for c in range(1, len(keys[0])):
        p0, p1 = keys[max(i - 1, 0)][c], keys[i][c]
        p2, p3 = keys[i + 1][c], keys[min(i + 2, len(keys) - 1)][c]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u +
                          (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3))
    return out


def build_cameras(acts, A2):
    sc = bpy.context.scene
    col = C.collection("CAMERE")
    U, D, T = A2["uomo"], A2["donna"], A2["trombettiere"]
    rig_u, rig_d, rig_t = acts["uomo"].rig, acts["donna"].rig, acts["trombettiere"].rig
    cams = {}
    lam = bpy.data.objects["LineArt_China"].modifiers["LineArt"]
    rk = []
    V = Vector

    def shot(sid):
        s = SHOTS[sid]
        return s, s["frames"][0], s["frames"][1]

    # I — corridoio: carrellata all'indietro davanti all'Uomo (Dutch 6°), poi panoramica sul portale
    s, f0, f1 = shot("I")
    cam = cams["I"] = make_cam("CAM_01", s["lens_mm"], s["fstop"], col)
    cam.data.dof.focus_object = focus_empty("FUOCO_01", rig_u, "head", col, 0.0)
    br = s["breath"]
    for f in range(f0, f1 + 1):
        p = U.trk.pos3(f)
        t = (f - 1) / FPS
        n = br["amp_m"] * math.sin(2 * math.pi * br["hz"] * t)
        cy = min(p.y + 3.4, -1.9)
        cx = M.lerp(0.45, 0.95, M.ss(-6.0, -2.5, p.y))
        tg = V((-0.5, -15.0, 1.35)).lerp(U.head(f) - V((0, 0, 0.15)), M.ss(96, 126, f))
        look(cam, (cx + n, cy, 1.45 + n * 0.6), tg, s["dutch_deg"], f)
    rk.append((f0, C.line_radius_for(24, 3.4, 2.4)))

    # II — dolly zoom da dietro l'Uomo, attraverso il portale
    s, f0, f1 = shot("II")
    dz = s["dolly_zoom"]
    cam = cams["II"] = make_cam("CAM_02", s["lens_mm"][0], s["fstop"], col)
    cam.data.dof.focus_object = focus_empty("FUOCO_02", rig_u, "head", col, 0.0)
    for f in range(f0, f1 + 1):
        lens = M.lerp(s["lens_mm"][0], s["lens_mm"][1], M.ss(f0, f1, f))
        dist = dz["d0_m"] * lens / dz["f0_mm"]
        p = U.trk.pos3(f)
        cam.data.lens = lens
        cam.data.keyframe_insert("lens", frame=f)
        look(cam, (0.15, p.y - dist, 1.3), (0.15, p.y + 30.0, 1.25), 0.0, f)
    rk.append((f0, C.line_radius_for(65, 6.5, 2.4)))

    # III-a — campo lunghissimo rasoterra 18mm: i due duellanti sui terzi, il mare sullo sfondo
    s, f0, f1 = shot("III-a")
    cam = cams["III-a"] = make_cam("CAM_03", 18, s["fstop"], col)
    fm = (f0 + f1) // 2
    pm, pt = U.trk.pos3(fm, 1.0), T.trk.pos3(fm, 1.0)
    third = math.atan(math.tan(math.atan(18.0 / 18.0)) / 3)
    best = None
    for ix in range(-22, 23):
        for iy in range(2, 66):
            c = V((ix * 0.5, iy * 0.5, s["height_m"]))
            dm, dt_ = (pm - c).length, (pt - c).length
            if min(dm, dt_) < 3.5:
                continue
            am = math.atan2(-(pm.x - c.x), pm.y - c.y)
            at = math.atan2(-(pt.x - c.x), pt.y - c.y)
            sep = abs(M.wrap(math.degrees(am - at)))
            mid = math.radians(math.degrees(at) + M.wrap(math.degrees(am - at)) / 2)
            score = abs(math.radians(sep) - 2 * third) + 0.08 * abs(min(dm, dt_) - 4.5) + 0.35 * (1 - math.cos(mid))
            if best is None or score < best[0]:
                best = (score, c, mid)
    _, cpos, yc = best
    look(cam, cpos, cpos + V((-math.sin(yc), math.cos(yc), 0.0)) * 10 + V((0, 0, 1.75)))
    cam.data.dof.focus_distance = min((pm - cpos).length, (pt - cpos).length)
    print("III-a camera", tuple(round(c, 2) for c in cpos))
    rk.append((f0, C.line_radius_for(18, 5.0, 2.2)))

    # III-b — dettaglio 85mm sulla mano che stringe l'orologio in tasca
    s, f0, f1 = shot("III-b")
    cam = cams["III-b"] = make_cam("CAM_04", 85, s["fstop"], col)
    he = focus_empty("FUOCO_04", rig_u, "wrist.R", col, 1.0)
    cam.data.dof.focus_object = he
    fm = (f0 + f1) // 2
    sc.frame_set(fm)
    bpy.context.view_layer.update()
    hp = he.matrix_world.translation.copy()
    fc = U.trk.face[fm]
    fw = M.dir_of(fc).to_3d()
    right = V((fw.y, -fw.x, 0.0))
    look(cam, hp + right * 0.95 + fw * 0.5 + V((0, 0, 0.14)), hp)
    rk.append((f0, C.line_radius_for(85, 1.1, 2.6)))

    # III-c / III-d — ECU 135mm sugli occhi dell'Uomo e del Trombettiere
    for sid, cname, act in (("III-c", "CAM_05", acts["uomo"]), ("III-d", "CAM_06", acts["trombettiere"])):
        s, f0, f1 = shot(sid)
        cam = cams[sid] = make_cam(cname, 135, s["fstop"], col)
        rig = act.rig
        cam.data.dof.focus_object = focus_empty(f"FUOCO_{cname[-2:]}", rig, "eye.L", col, 0.0)
        fm = (f0 + f1) // 2
        sc.frame_set(fm)
        bpy.context.view_layer.update()
        mw = rig.matrix_world
        mid = (mw @ rig.pose.bones["eye.L"].head + mw @ rig.pose.bones["eye.R"].head) / 2
        fwd_w = (mw.to_3x3() @ V((0, -1, 0)))
        fwd_w.z = 0
        fwd_w.normalize()
        look(cam, mid + fwd_w * 0.74 + V((0, 0, 0.004)), mid)
        rk.append((f0, C.line_radius_for(135, 0.74, 3.0)))
        if sid == "III-d":
            kd = bpy.data.objects.new("chiave_volto_tromb", bpy.data.lights.new("chiave_volto_tromb", "SPOT"))
            kd.data.spot_size = math.radians(30)
            kd.data.color = C.hexrgb("#ffd2a6")[:3]
            kd.data.shadow_soft_size = 0.4
            bpy.data.collections["LUCI"].objects.link(kd)
            look(kd, mid + fwd_w * 1.4 + V((0.3, 0.3, 0.55)), mid)
            for f, e in ((1, 0), (f0 - 1, 0), (f0, 140), (f1, 140), (f1 + 1, 0)):
                kd.data.energy = e
                kd.data.keyframe_insert("energy", frame=f)

    # IV — orbita 360° a 45mm attorno all'Uomo che gira intorno alla rosa
    s, f0, f1 = shot("IV")
    cam = cams["IV"] = make_cam("CAM_07", 45, s["fstop"], col)
    cam.data.dof.focus_object = focus_empty("FUOCO_07", rig_u, "head", col, 0.0)
    R = s["orbit"]["radius_m"]
    for f in range(f0, f1 + 1):
        p = U.trk.pos3(f)
        a = math.radians(-90 + 360 * M.ss(f0 - 60, f1 + 60, f))
        look(cam, p + V((R * math.cos(a), R * math.sin(a), 1.62)), p + V((0, 0, 1.45)), 0.0, f)
    rk.append((f0, C.line_radius_for(45, R, 2.4)))

    # V — la raffica: da dietro il Trombettiere, gru laterale; nel tempo fermo la camera continua a muoversi
    s, f0, f1 = shot("V")
    cam = cams["V"] = make_cam("CAM_08", 32, 4.0, col)
    cam.data.dof.focus_object = focus_empty("FUOCO_08", rig_u, "head", col, 0.0)
    tp, up_ = T.trk.pos3(1700), U.trk.pos3(1800)
    keys = [(f0, tp + V((-2.3, -1.4, 1.62)), up_ + V((-0.5, 0.4, 1.45))),
            (1700, tp + V((-2.1, -1.6, 1.70)), up_ + V((-0.5, 0.4, 1.45))),
            (1830, tp + V((2.5, -5.0, 3.2)), up_ + V((-2.5, 0.3, 1.3))),
            (FRZ0, tp + V((7.5, -5.3, 2.6)), up_ + V((0.6, 0.5, 1.35))),
            (f1, tp + V((11.2, -3.9, 1.9)), up_ + V((1.8, 0.5, 1.45)))]
    for f in range(f0, f1 + 1):
        pos, tg = catmull(keys, f)
        look(cam, pos, tg, 0.0, f)
    rk.append((f0, C.line_radius_for(32, 7.0, 2.4)))
    rk.append((1830, C.line_radius_for(32, 6.0, 2.4)))

    # VI — nel tempo fermo: carrello che accompagna la Donna fino all'orologio e verso la tromba
    s, f0, f1 = shot("VI")
    cam = cams["VI"] = make_cam("CAM_09", s["lens_mm"], s["fstop"], col)
    cam.data.dof.focus_object = focus_empty("FUOCO_09", rig_d, "head", col, 0.0)
    keys = [(f0, V((8.6, 11.2, 1.45)), V((7.9, 20.0, 1.5))),
            (2140, V((8.0, 12.2, 1.5)), V((8.4, 16.8, 1.45))),
            (2250, V((7.0, 12.8, 1.5)), V((8.6, 16.4, 1.4))),
            (2330, V((5.6, 13.6, 1.5)), V((8.0, 15.7, 1.5))),
            (f1, V((5.0, 14.2, 1.55)), V((7.9, 15.6, 1.6)))]
    for f in range(f0, f1 + 1):
        pos, tg = catmull(keys, f)
        look(cam, pos, tg, 0.0, f)
    rk.append((f0, C.line_radius_for(50, 4.5, 2.4)))

    # VII — zenitale sulla rosa dei venti: le tre figure come lancette
    s, f0, f1 = shot("VII")
    cam = cams["VII"] = make_cam("CAM_10", 28, s["fstop"], col)
    zc = s["zenith"]
    cam.rotation_mode = "XYZ"
    for f in range(f0, f1 + 1):
        u = M.ss(f0 - 20, f1 + 20, f)
        cam.location = (RC.x + 1.0, RC.y, M.lerp(16.0, 30.0, u))
        cam.rotation_euler = (0.0, 0.0, math.radians(zc["rotate_deg"] * u))
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)
    cam.data.dof.use_dof = False
    rk.append((f0, C.line_radius_for(28, 16.0, 2.4)))
    rk.append((f1, C.line_radius_for(28, 30.0, 2.2)))

    # VIII — da dietro la coppia alla balaustra: il molo con la tromba e la giostra illuminata
    s, f0, f1 = shot("VIII")
    cam = cams["VIII"] = make_cam("CAM_11", 28, 8.0, col)
    look(cam, (2.5, 27.5, 1.75), (-3.0, 45.0, 2.4))
    cam.data.dof.focus_distance = 6.0
    rk.append((f0, C.line_radius_for(28, 8.0, 2.2)))

    sc.timeline_markers.clear()
    for sid, cam in cams.items():
        m = sc.timeline_markers.new(sid, frame=SHOTS[sid]["frames"][0])
        m.camera = cam
    sc.camera = cams["I"]
    for f, r in sorted(rk):
        lam.radius = r
        lam.keyframe_insert("radius", frame=f)
    ob = bpy.data.objects["LineArt_China"]
    for fcv in _fcurves(ob):
        for kp in fcv.keyframe_points:
            kp.interpolation = "CONSTANT"
            if SHOTS["VII"]["frames"][0] <= kp.co.x < SHOTS["VII"]["frames"][1]:
                kp.interpolation = "LINEAR"
    # luce-chiave morbida per la Donna e la coppia nel tempo fermo e nella scelta
    k2 = bpy.data.objects.new("chiave_coppia", bpy.data.lights.new("chiave_coppia", "AREA"))
    k2.data.size = 2.0
    k2.data.color = C.hexrgb("#ffc99a")[:3]
    bpy.data.collections["LUCI"].objects.link(k2)
    look(k2, (5.2, 13.0, 2.8), (8.2, 15.9, 1.5))
    a, b = SHOTS["VI"]["frames"][0], SHOTS["VII"]["frames"][1]
    for f, e in ((1, 0), (a - 1, 0), (a, 260), (b, 260), (b + 1, 0)):
        k2.data.energy = e
        k2.data.keyframe_insert("energy", frame=f)
    for lt in (k2,) + tuple(o for o in bpy.data.objects if o.name == "chiave_volto_tromb"):
        for fcv in _fcurves(lt.data):
            for kp in fcv.keyframe_points:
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


def clear_lens():
    """Obiettivo pulito: carte e granelli che in un'inquadratura passano a ridosso della camera
    (più grandi del 15% / 2.5% della larghezza del quadro) restano nascosti per tutta quell'inquadratura."""
    fx = [o for o in bpy.data.objects if o.name.startswith(("foglio_", "raffica_", "granello_"))]
    size = {o.name: (0.21 if o.data.name == "foglio" else 0.03) for o in fx}
    thr = {o.name: (0.15 if o.data.name == "foglio" else 0.025) for o in fx}
    loc_fc = {o.name: [next(fc for fc in _fcurves(o) if fc.data_path == "location" and fc.array_index == i)
                       for i in range(3)] for o in fx}
    sc = bpy.context.scene
    aspect = CFG["format"]["resolution"][1] / CFG["format"]["resolution"][0]
    hidden_meshes = [o for o in bpy.data.objects if o.type == "MESH" and o not in fx and not o.hide_viewport]
    for o in hidden_meshes:
        o.hide_viewport = True
    hide = {o.name: [] for o in fx}
    for s in CFG["shots"]:
        a, b = s["frames"]
        cam = bpy.data.objects[s["camera"]]
        hit = set()
        for f in range(a, b + 1):
            sc.frame_set(f)
            inv = cam.matrix_world.inverted()
            k = cam.data.lens / cam.data.sensor_width
            for o in fx:
                if o.name in hit:
                    continue
                p = inv @ Vector([fc.evaluate(f) for fc in loc_fc[o.name]])
                d = -p.z
                if d < 0.02:
                    continue
                frac = size[o.name] * k / d
                if frac > thr[o.name] and abs(p.x * k / d) < 0.5 + frac and abs(p.y * k / d) < aspect / 2 + frac:
                    hit.add(o.name)
        for n in hit:
            hide[n].append((a, b))
        if hit:
            print(f"  obiettivo pulito {s['id']}: {len(hit)} FX nascosti", flush=True)
    for o in hidden_meshes:
        o.hide_viewport = False
    for o in fx:
        if not hide[o.name]:
            continue
        fc = next(fc for fc in _fcurves(o) if fc.data_path == "hide_render")
        orig = [fc.evaluate(f) > 0.5 for f in range(F_END + 2)]
        new = [orig[f] or any(a <= f <= b for a, b in hide[o.name]) for f in range(F_END + 2)]
        while fc.keyframe_points:
            fc.keyframe_points.remove(fc.keyframe_points[0])
        prev = None
        for f in range(1, F_END + 2):
            if new[f] != prev:
                o.hide_render = new[f]
                o.keyframe_insert("hide_render", frame=f)
                prev = new[f]


def main():
    bpy.ops.wm.open_mainfile(filepath=str(ROOT / "cache" / "set.blend"))
    C.enable_addons()
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    ink = bpy.data.collections["INK"]
    acts = {}
    for key in ("uomo", "donna", "trombettiere"):
        act = A.build_actor(key, ink)
        P.prep(act.rig)
        acts[key] = act
        print("attore", key, flush=True)
    build_props(acts)
    gust_k = [(1, 1.0), (1700, 1.0), (1716, 2.6), (2449, 2.6), (2560, 1.0)]
    freeze_cloth(acts["uomo"], [(FRZ0, FRZ1)], gust_k)
    freeze_cloth(acts["trombettiere"], [(FRZ0, FRZ1)], [(1, 1.0)])
    freeze_cloth(acts["donna"], FREEZES["donna"], [(1, 1.0), (2449, 1.0), (2458, 2.8), (2540, 2.8), (2620, 1.0)])
    A2 = perform_all(acts)
    print("recitazione animata", flush=True)
    hat_flight(A2["uomo"])
    gust(A2["trombettiere"])
    build_cameras(acts, A2)
    print("camere pronte", flush=True)
    clear_lens()
    sc = bpy.context.scene
    sc.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "La_Soglia_del_Vento.blend"))
    print("SALVATO La_Soglia_del_Vento.blend")


if __name__ == "__main__":
    main()
