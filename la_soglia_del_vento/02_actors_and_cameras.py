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
from mathutils import Euler, Matrix, Quaternion, Vector  # noqa: E402

from lib import common as C  # noqa: E402
from lib import actors as A  # noqa: E402
from lib import posing as P  # noqa: E402
from lib import motion as M  # noqa: E402
from lib import mocap as MC  # noqa: E402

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


def tip(deg):
    """Inclina in avanti di deg un segmento verticale (busto, collo, testa): la cima va verso -Y.
    Attenzione: fwd(+) fa avanzare l'estremità di un segmento che pende (coscia) ma porta INDIETRO
    la cima di uno eretto; per busto e testa si usa sempre tip()."""
    return M.fwd(-deg)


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
# andatura di ciascuno: stesso motion capture, tre persone diverse
WALK_STYLE = {
    "uomo": {"arm": 1.35, "hip": 1.15, "chest": 1.35, "lean": 1.5, "bounce": 1.1},        # nervoso, normale
    "donna": {"arm": 1.15, "hip": 1.5, "chest": 1.15, "lean": -1.5, "bounce": 0.95},     # eretta, d'anca
    "trombettiere": {"arm": 0.9, "hip": 0.9, "chest": 1.5, "lean": 5.0, "bounce": 0.8},   # pesante, minaccioso
}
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

        bl, rb = act.rig.data.bones, {}
        for side in ("L", "R"):
            for b in ("upperleg01", "upperleg02", "lowerleg01", "lowerleg02", "foot"):
                n = f"{b}.{side}"
                rb[n] = (bl[n].tail_local - bl[n].head_local).normalized()
        self.rest_dir = rb
        self.L = self.thigh + self.shin
        self.ratio = self.L / MC.L_DM
        self.root_head = bl["root"].head_local.copy()
        self.geo = {}
        for side in ("L", "R"):
            hip, knee, ank = (bl[f"upperleg01.{side}"].head_local.copy(), bl[f"lowerleg01.{side}"].head_local.copy(),
                              bl[f"foot.{side}"].head_local.copy())
            toe = bl[f"toe1-1.{side}"].head_local
            self.geo[side] = (hip, knee - hip, ank - knee, Vector((0, 0.025, -ank.z)),
                              Vector((toe.x, toe.y, 0.0)) - ank)
        self.seed = {"uomo": 3, "donna": 11, "trombettiere": 23}[key]
        self.gy_prev = None
        self.gspring = (M.Spring(1.6, 1.0), M.Spring(1.6, 1.0), M.Spring(2.0, 1.0))
        self.g_first = True
        self.br_log, self.fx, self.eye_log = {}, {}, {}   # respiro, tromba, occhi: per il volto a posa finita
        self.gaze_log = {}   # bersaglio dello sguardo per frame: lo usano gli occhi, a posa finita
        self.mp, self.mw, self.ws, self.off_w = None, 0.0, 0.0, Vector((0, 0))
        # le braccia entrano nel passo più tardi e più lente delle gambe (prima il passo, poi l'oscillazione)
        self.wa, self.wa_sp = 0.0, M.Spring(1.3, 1.0)

    def head(self, f):
        return self.trk.pos3(f, self.head_h)

    def legs(self, f, crouch=0.0, stance=0.0, idle=1.0):
        """Gambe e bacino dal motion capture (camminata/corsa mescolate per velocità, falcata scalata alla
        gamba); da fermi, spostamento del peso da una gamba all'altra. Altezza del corpo dalla cinematica
        delle gambe: il piede più basso tocca terra, la corsa conserva la sua fase di volo."""
        trk = self.trk
        ph, w, run = trk.phase[f], trk.w[f], trk.run[f]
        spd = trk.vel[f].length
        _, k = MC.cadence(spd, run, self.L)
        # ampiezza delle braccia con la velocità: piena alla velocità naturale del ciclo, metà da fermi
        v_nat = (1 - run) * MC.nat("walk", self.L)[0] + run * MC.nat("run", self.L)[0]
        arm_amp = min(1.0, max(0.6, spd / max(0.1, v_nat))) ** 0.6
        st = WALK_STYLE[self.key]
        mp = MC.pose(ph, run, k, arm_amp * st["arm"], st["hip"], st["chest"])
        I = Quaternion()
        t = (f - 1) / FPS
        ws = M.noise(t * 0.14, self.seed) * (1 - w) * idle
        self.mp, self.mw, self.ws = mp, w, ws
        if f == 1 or f in trk.cut:
            self.wa_sp.reset(w)
        self.wa = max(0.0, min(1.0, self.wa_sp.step(w, 1.0 / FPS)))
        dx = 0.035 * ws                                      # bacino verso la gamba che porta il peso
        Qc = Quaternion((0, 1, 0), math.atan2(dx, self.L))   # le gambe compensano: piedi fermi
        Y = M.yaw(trk.legyaw[f] * w)                         # gambe sulla direzione di marcia
        P = Y @ Quaternion((0, 1, 0), math.radians(-3.0 * ws)) @ tip(-15.0 * run * w) @ I.slerp(mp["pelvis"], w)
        self.P = P
        out, sole = {}, []
        for side in ("L", "R"):
            sgn = 1.0 if side == "L" else -1.0
            free = max(0.0, -ws * sgn)                       # gamba scarica: ginocchio morbido
            Qab = Quaternion((0, 1, 0), math.radians(-stance * sgn))
            st_t = Qc @ Qab @ M.fwd(4.0 * free)
            st_s = Qc @ Qab @ M.fwd(4.0 * free - 3.0 - 9.0 * free)
            Rt = Y @ M.fwd(crouch * 38.0) @ st_t.slerp(mp[f"thigh.{side}"], w)
            Rs = Y @ M.fwd(crouch * 38.0 - crouch * 72.0) @ st_s.slerp(mp[f"shin.{side}"], w)
            Rf = Y @ M.fwd(-crouch * 6.0) @ I.slerp(mp[f"foot.{side}"], w)
            for b, R in (("upperleg01", Rt), ("upperleg02", Rt), ("lowerleg01", Rs), ("lowerleg02", Rs),
                         ("foot", Rf)):
                out[f"{b}.{side}"] = (R @ self.rest_dir[f"{b}.{side}"], None)
            hip, thigh_v, shin_v, heel_o, ball_o = self.geo[side]
            hip_w = self.root_head + P @ (hip - self.root_head)
            ank = hip_w + Rt @ thigh_v + Rs @ shin_v
            sole.append(min((ank + Rf @ heel_o).z, (ank + Rf @ ball_o).z))
        drop = min(sole) - mp["gap"] * self.ratio * min(1.0, k) * w
        off = mp["off"] * self.ratio * w
        off.z *= WALK_STYLE[self.key]["bounce"]
        o = Y @ off + Vector((dx, 0, 0))
        a = math.radians(180 + trk.face[f])
        self.off_w = Vector((o.x * math.cos(a) - o.y * math.sin(a), o.x * math.sin(a) + o.y * math.cos(a)))
        out["root"] = (None, P)
        return out, drop

    def root(self, f, drop):
        p = self.trk.p[f]
        return (p.x + self.off_w.x, p.y + self.off_w.y, drop, self.trk.face[f])

    def torso(self, f, lean, breath=1.0, bhz=0.24, sway=0.0, twist_extra=0.0, gaze=None, look_down=0.0):
        trk = self.trk
        t = (f - 1) / FPS
        w = self.mw
        I = Quaternion()
        # respiro: frequenza che respira anch'essa, mai un metronomo
        ph_br = math.sin(2 * math.pi * (t * bhz + 0.35 * M.noise(t * 0.11, self.seed + 5)))
        br = ph_br * breath
        self.br_log[f] = (ph_br, breath)
        nz = lambda s, fr: M.noise(t * fr, self.seed + s)  # noqa: E731
        sway = sway * (0.6 + 0.4 * nz(7, 0.09)) + 1.1 * nz(8, 0.21) * (1 - w)
        mp = self.mp
        Rc = tip(-15.0 * trk.run[f] * w + WALK_STYLE[self.key]["lean"] * w * (1 - trk.run[f])) @ \
            I.slerp(mp["chest"], w)
        Dc = Rc @ self.P.inverted()
        # contrapposto: le spalle si inclinano al contrario del bacino
        cp = Quaternion((0, 1, 0), math.radians(2.0 * self.ws))
        share = {"spine05": 0.15, "spine04": 0.2, "spine03": 0.25, "spine02": 0.2, "spine01": 0.2}
        q = {b: I.slerp(Dc, s) for b, s in share.items()}
        q["spine05"] = M.yaw(-twist_extra * 0.5) @ tip(lean * 0.35) @ M.roll(sway) @ q["spine05"]
        q["spine04"] = I.slerp(cp, 0.5) @ q["spine04"]
        q["spine03"] = tip(lean * 0.3 - br * 0.6) @ q["spine03"]
        q["spine02"] = I.slerp(cp, 0.5) @ q["spine02"]
        q["spine01"] = M.yaw(twist_extra) @ tip(lean * 0.35 + br * 0.9) @ q["spine01"]
        q["neck01"] = M.yaw(1.6 * nz(9, 0.17)) @ M.fwd(1.0 * nz(10, 0.23))
        q["head"] = tip(look_down + 1.2 * nz(11, 0.31)) @ M.roll(1.4 * nz(12, 0.13))
        up = Rc @ Vector((0, 0, 1))
        mo_pitch = math.degrees(math.atan2(-up.y, up.z))      # busto in avanti nella corsa
        # sguardo: la testa gira come una persona (≈0.5 s per 90°), gli occhi arrivano prima (vedi eyes());
        # l'angolo resta continuo e satura dalla parte da cui si arrivava: mai una frustata da +105° a -105°
        if gaze is not None:
            gy, gp = M.gaze_angles(self.head(f), trk.face[f], gaze)
            raw = M.wrap(M.face_of((gaze - self.head(f)).xy) - trk.face[f])
            if self.gy_prev is not None and f not in trk.cut:
                raw = max(-200.0, min(200.0, self.gy_prev + M.wrap(raw - self.gy_prev)))
            self.gy_prev = raw
            gy = max(-105.0, min(105.0, raw))
        else:
            self.gy_prev = None
            gy, gp = 0.0, 0.0
        sy_, sp2, sw_ = self.gspring
        if f == 1 or f in trk.cut or self.g_first:
            sy_.reset(gy)
            sp2.reset(gp)
            sw_.reset(1.0 if gaze is not None else 0.0)
            self.g_first = False
        gy, gp = sy_.step(gy, 1.0 / FPS), sp2.step(gp, 1.0 / FPS)
        gw = max(0.0, min(1.0, sw_.step(1.0 if gaze is not None else 0.0, 1.0 / FPS)))
        gp -= (lean * 0.6 + mo_pitch * 0.85) * gw   # la testa compensa: chi corre guarda avanti
        for b, sy, sp_ in M.GAZE_SHARE:
            q[b] = M.yaw(gy * sy) @ tip(gp * sp_) @ q[b]
        self.gaze_log[f] = gaze.copy() if gaze is not None else None
        return {b: (None, qq) for b, qq in q.items()}

    def arms(self, f, layers_l, layers_r):
        """Base: braccia del motion capture (relative al petto) sopra la posa rilassata; poi i gesti."""
        mp, w = self.mp, self.wa
        t = (f - 1) / FPS
        Ci = mp["chest"].inverted()
        sp = {}
        for side, lay in (("L", layers_l), ("R", layers_r)):
            sx = 1.0 if side == "L" else -1.0
            u = Ci @ mp[f"uparm.{side}"] @ Vector((0, 0, -1))
            lo = Ci @ mp[f"forearm.{side}"] @ Vector((0, 0, -1))
            mo = ((u.x * sx + 0.10, u.y, u.z), (lo.x * sx + 0.04, lo.y, lo.z))
            # posa di riposo da disegno animato: gomito piegato, braccio staccato dal fianco, mai fermo
            idle = M.noise(t * 0.19, self.seed + (31 if side == "L" else 37)) * 0.09 * (1 - 0.6 * w)
            idle2 = M.noise(t * 0.43, self.seed + (41 if side == "L" else 43)) * 0.05
            rel = ((0.17 + 0.5 * idle2, -0.05 + idle, -1.0), (0.12, -0.42 + 1.6 * idle + idle2, -0.9))
            u_, l_ = M.blend_arm(side, [(rel, 1.0), (mo, w)] + [(M.ARM[n] if isinstance(n, str) else n, wgt)
                                                               for n, wgt in lay])
            sp[f"upperarm01.{side}"] = (u_, None, "spine01")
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

    poses = {}
    for f in range(1, F_END + 1):
        if any(a <= f <= b for a, b in frozen):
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
        poses[f] = (out, list(root))
    # sobbalzo della corsa: metà ampiezza e niente spigoli (i piedi li rimette a terra l'IK)
    segs, cur = [], []
    for f in range(1, F_END + 1):
        if f not in poses or f in a2.trk.cut:
            if cur:
                segs.append(cur)
            cur = [f] if f in poses else []
        else:
            cur.append(f)
    if cur:
        segs.append(cur)
    for seg in segs:
        z = [poses[f][1][2] for f in seg]
        n = len(z)
        base = [sum(z[max(0, i - 10):i + 11]) / len(z[max(0, i - 10):i + 11]) for i in range(n)]
        r = [a2.trk.run[f] * a2.trk.w[f] for f in seg]
        z2 = [base[i] + (z[i] - base[i]) * (1 - 0.5 * r[i]) for i in range(n)]
        for _ in range(2):
            sm = [0.25 * z2[max(0, i - 1)] + 0.5 * z2[i] + 0.25 * z2[min(n - 1, i + 1)] for i in range(n)]
            z2 = sm   # niente spigoli nell'altezza del corpo (avvio del passo, cambi di appoggio)
        for i, f in enumerate(seg):
            poses[f][1][2] = z2[i]
    for f in range(1, F_END + 1):
        fz = next(((a, b) for a, b in frozen if a <= f <= b), None)
        if fz:
            if f in fz:
                put(f, *last)
            continue
        out, root = poses[f]
        put(f, out, root)
        last = (out, root)


# il mocap fa scivolare il piede fino a ~20 cm nei primi frame d'appoggio: il blocco lo tiene fermo
# e restituisce lo scarto nei primi frame di volo, dove non si vede
LEASH = 0.15


def foot_lock(A2):
    """Piedi piantati: dalla cinematica diretta valutata frame per frame trova gli appoggi; durante
    ogni appoggio l'avampiede resta nel punto dove ha preso terra e la suola non entra nel suolo.
    Un vincolo IK (anca->caviglia) insegue un bersaglio animato, un Copy Rotation tiene il piede com'era."""
    sc = bpy.context.scene
    col = bpy.data.collections.get("NOINK") or sc.collection
    rigs = {k: a.act.rig for k, a in A2.items()}
    feet = [(k, s) for k in rigs for s in ("L", "R")]
    pts = {}
    for k, s in feet:
        bl = rigs[k].data.bones
        fb = bl[f"foot.{s}"]
        ank, toe = fb.head_local, bl[f"toe1-1.{s}"].head_local
        inv = fb.matrix_local.inverted()
        pts[(k, s)] = (inv @ Vector((ank.x, ank.y + 0.025, 0.0)), inv @ Vector((toe.x, toe.y, 0.0)))
    hidden = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_viewport]
    for o in hidden:
        o.hide_viewport = True
    data = {fs: {"ank": [None], "rot": [None], "ball": [None], "heel": [None], "sole": [None]} for fs in feet}
    look = {k: {} for k in rigs}
    for f in range(1, F_END + 1):
        sc.frame_set(f)
        for k, s in feet:
            rig = rigs[k]
            mw = rig.matrix_world
            fm = mw @ rig.pose.bones[f"foot.{s}"].matrix
            heel, ball = fm @ pts[(k, s)][0], fm @ pts[(k, s)][1]
            d = data[(k, s)]
            d["ank"].append(fm.translation.copy())
            d["rot"].append(fm.to_quaternion())
            d["ball"].append(ball)
            d["heel"].append(heel)
            d["sole"].append(min(heel.z, ball.z))
        for k, rig in rigs.items():
            mw = rig.matrix_world
            hb = rig.data.bones["head"]
            Hw = mw.to_quaternion().to_matrix() @ rig.pose.bones["head"].matrix.to_3x3() @ \
                hb.matrix_local.to_3x3().inverted()
            look[k][f] = (Hw, {s: mw @ rig.pose.bones[f"eye.{s}"].head for s in ("L", "R")},
                          mw @ rig.pose.bones["spine05"].head, mw.to_quaternion(),
                          {s: mw @ rig.pose.bones[f"wrist.{s}"].tail for s in ("L", "R")},
                          mw @ rig.pose.bones["spine02"].head)
    for o in hidden:
        o.hide_viewport = False
    for k in rigs:
        A2[k].wlog = look[k]
    n_lock = {}
    for k, s in feet:
        d = data[(k, s)]
        rig = rigs[k]
        cuts = A2[k].trk.cut
        contact = [False] * (F_END + 2)
        for f in range(2, F_END + 1):
            pt = "heel" if d["heel"][f].z <= d["ball"][f].z else "ball"   # il punto che tocca terra
            v = (d[pt][f].xy - d[pt][f - 1].xy).length * FPS
            contact[f] = d["sole"][f] < 0.025 and v < 1.2 and f not in cuts
        contact[1] = contact[2]
        # intervalli (minimo 3 frame), mai attraverso uno stacco
        iv, a = [], None
        for f in range(1, F_END + 2):
            on = f <= F_END and contact[f] and (a is None or f not in cuts)
            if on and a is None:
                a = f
            elif not on and a is not None:
                if f - a >= 3:
                    iv.append((a, f - 1))
                a = f if (f <= F_END and contact[f]) else None
        # l'appoggio comincia quando il tallone tocca, anche se sta ancora frenando
        ext = []
        for a, b in iv:
            while a > 2 and d["sole"][a - 1] < 0.03 and a not in cuts and \
                    (d["heel"][a - 1].xy - d["heel"][a - 2].xy).length * FPS < 3.0 and \
                    not any(x <= a - 1 <= y for x, y in ext):
                a -= 1
            ext.append((a, b))
        # due appoggi a meno di 5 frame: è lo stesso piede che non si è mai alzato davvero
        merged = []
        for a, b in sorted(ext):
            if merged and a - merged[-1][1] <= 5 and not any(merged[-1][1] < c <= a for c in cuts):
                merged[-1] = (merged[-1][0], b)
            else:
                merged.append((a, b))
        iv = merged
        acc = {f: [] for f in range(1, F_END + 1)}
        for a, b in iv:
            # perno = il punto davvero a terra: tallone all'appoggio, poi avampiede fino allo stacco
            cc, pivot, ref = {}, None, None
            for f in range(a, b + 1):
                pt = "heel" if d["heel"][f].z <= d["ball"][f].z + 0.004 else "ball"
                if pt != pivot:
                    off = cc[f - 1] if f - 1 in cc else Vector((0, 0))
                    ref = d[pt][f].xy + off
                    pivot = pt
                c = ref - d[pt][f].xy
                if c.length > LEASH:   # guinzaglio: un piede trascinato oltre LEASH segue, non scatta
                    ref = d[pt][f].xy + c.normalized() * LEASH
                    c = ref - d[pt][f].xy
                cc[f] = c
            for f in range(max(1, a - 4), min(F_END, b + 6) + 1):
                g = min(b, max(a, f))
                if any(c in cuts for c in range(min(f, g) + 1, max(f, g) + 1)):
                    continue   # la rampa non attraversa uno stacco
                wgt = 1.0 if f == g else M.ss(0, 1, 1 - abs(f - g) / (5.0 if f < g else 7.0))
                c = cc[g]
                acc[f].append((Vector((c.x, c.y, -d["sole"][g])), wgt))
        corr = {}
        for f in range(1, F_END + 1):
            if not acc[f]:
                corr[f] = (Vector((0, 0, 0)), 0.0)
                continue
            ws_ = sum(w_ for _, w_ in acc[f])
            wmax = max(w_ for _, w_ in acc[f])
            corr[f] = (sum((v * w_ for v, w_ in acc[f]), Vector((0, 0, 0))) / ws_ * wmax, wmax)
        tgt = bpy.data.objects.new(f"piede_{k}_{s}", None)
        col.objects.link(tgt)
        tgt.empty_display_size = 0.05
        tgt.rotation_mode = "QUATERNION"
        prev_q = None
        for f in range(1, F_END + 1):
            c, wgt = corr[f]
            tgt.location = d["ank"][f] + c
            q = d["rot"][f].copy()
            if prev_q is not None and q.dot(prev_q) < 0:
                q.negate()
            prev_q = q
            tgt.rotation_quaternion = q
            tgt.keyframe_insert("location", frame=f)
            tgt.keyframe_insert("rotation_quaternion", frame=f)
        pb = rig.pose.bones[f"lowerleg02.{s}"]
        ik = pb.constraints.new("IK")
        ik.target = tgt
        ik.chain_count = 4
        ik.use_tail = True
        ik.use_stretch = False
        cr = rig.pose.bones[f"foot.{s}"].constraints.new("COPY_ROTATION")
        cr.target = tgt
        for f in range(1, F_END + 1):
            ik.influence = cr.influence = 1.0 if corr[f][1] > 0 else 0.0
            ik.keyframe_insert("influence", frame=f)
            cr.keyframe_insert("influence", frame=f)
        n_lock[f"{k}.{s}"] = len(iv)
    print("piedi bloccati (appoggi):", n_lock, flush=True)
    eyes(A2, look)
    faces(A2)
    coat_swing(A2, look)


def eyes(A2, look):
    """Occhi, calcolati a posa finita dall'orientamento vero della testa: puntano il bersaglio anche
    mentre la testa (più lenta) sta ancora arrivando, come nelle persone; senza bersaglio tengono fermo
    lo sguardo contro i sobbalzi della testa (riflesso vestibolo-oculare) e seguono solo le rotazioni
    lente. Micro-saccadi sempre: un occhio non sta mai fermo."""
    def soft(x, lim):
        return lim * math.tanh(x / lim)

    for k, a2 in A2.items():
        rig, trk, seed = a2.act.rig, a2.trk, a2.seed
        frozen = FREEZES[k]
        stab, wt = M.Spring(0.8, 1.0), M.Spring(2.5, 1.0)
        last_t, last_q = None, None
        pbs = {s: rig.pose.bones[f"eye.{s}"] for s in ("L", "R")}
        for pb in pbs.values():
            pb.rotation_mode = "QUATERNION"

        def key(f, qs):
            for s_, pb_ in pbs.items():
                pb_.rotation_quaternion = qs[s_]
                pb_.keyframe_insert("rotation_quaternion", frame=f)

        for f in range(1, F_END + 1):
            fz = next(((a, b) for a, b in frozen if a <= f <= b), None)
            if fz:
                if f in fz and last_q:
                    key(f, last_q)
                continue
            Hw, ep_w = look[k][f][:2]
            hf = Hw @ Vector((0, -1, 0))
            g = a2.gaze_log.get(f)
            if last_q is None or f in trk.cut:
                stab.reset(hf)
                wt.reset(1.0 if g is not None else 0.0)
            sv = stab.step(hf, 1.0 / FPS).normalized()
            if g is not None:
                last_t = g
            wv = max(0.0, min(1.0, wt.step(1.0 if g is not None else 0.0, 1.0 / FPS)))
            t = (f - 1) / FPS
            u = t / 0.62 + 0.45 * M.noise(t * 0.3, seed + 41)
            i_, e_ = math.floor(u), M.ss(0.0, 0.1, u - math.floor(u))
            my = M.lerp(M._hash(i_ - 1, seed + 43), M._hash(i_, seed + 43), e_) * 1.6
            mp = M.lerp(M._hash(i_ - 1, seed + 47), M._hash(i_, seed + 47), e_) * 1.0
            Hi = Hw.inverted()
            qs = {}
            for s in ("L", "R"):
                d = sv
                if last_t is not None and wv > 0.0:
                    d = sv.lerp((last_t - ep_w[s]).normalized(), wv).normalized()
                lo = Hi @ d
                ey = soft(math.degrees(math.atan2(lo.x, -lo.y)), 30.0) + my
                ep = math.degrees(math.asin(max(-1.0, min(1.0, -lo.z))))
                ep = (soft(ep, 24.0) if ep > 0 else soft(ep, 18.0))
                if s == "L":
                    a2.eye_log[f] = (ey - my, ep)
                ep += mp
                qs[s] = P.to_local(rig, f"eye.{s}", M.yaw(ey) @ tip(ep))
            key(f, qs)
            last_q = qs
    print("occhi: sguardo calcolato sulla testa vera", flush=True)


def fingers(rig, l_amt, r_amt):
    d = {}
    d.update(P.finger_curl(rig, "L", max(0.05, min(1.0, l_amt))))
    d.update(P.finger_curl(rig, "R", max(0.05, min(1.0, r_amt))))
    return d


# ------------------------------------------------------------------ recitazione
def kick(f, f0, hz=2.2, zeta=0.38):
    """Colpo da anime: scatto in 2-3 frame e rimbalzo smorzato (impulso di una molla), picco = 1."""
    if f < f0:
        return 0.0
    t = (f - f0) / FPS
    w = 2 * math.pi * hz
    wd = w * math.sqrt(1 - zeta * zeta)
    tp = math.atan2(wd, zeta * w) / wd
    return math.exp(-zeta * w * t) * math.sin(wd * t) / (math.exp(-zeta * w * tp) * math.sin(wd * tp))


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
        push, pant = B(246, 259, 318, 334), B(558, 572, 604, 642)
        duel = E(705, 750) * (1 - E(2449, 2520))
        tense = B(1586, 1630, 1945, 1950)
        blast = B(1700, 1712, 2449, 2505)
        reach = B(1905, 1938, 2452, 2505)
        hold = B(2612, 2650, 2736, 2737)
        rail = E(2736, 2737)
        crouch = 0.12 * hide + 0.32 * antic + 0.15 * push + 0.2 * pant + 0.06 * duel * (1 - blast) + 0.24 * blast + \
            0.05 * tense
        lean = -5 * hide + 16 * antic + 18 * push + 26 * pant + 2 * duel + \
            15 * blast * (1 - 0.45 * reach) + 3 * tense
        lean += max(-6.0, min(10.0, -trk.accel(f) * 2.5))
        # colpi: rimbalzo sul portale, sussulto quando si volta, la raffica, il cappello strappato, il tempo che riparte
        lean += -9 * kick(f, 256) - 6 * kick(f, 662, 2.6) - 24 * kick(f, 1700, 2.0, 0.35) - 12 * kick(f, 1928) - \
            14 * kick(f, 2449, 2.0, 0.35)
        crouch += 0.08 * max(0.0, kick(f, 1700, 2.0, 0.35)) + 0.06 * max(0.0, kick(f, 2449, 2.0, 0.35))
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
        return sp, fr, U.root(f, drop)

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
        raise_w = B(2336, 2346, 2440, 2455)   # scatto, non sollevamento: l'orologio contro la tromba
        close = B(2408, 2418, 2436, 2452)
        hold = B(2615, 2650, 2736, 2737)
        rail = E(2736, 2737)
        windhit = B(2449, 2456, 2520, 2570)
        lean = 10 * windhit + 3 * shield - 3 * back
        lean += -16 * kick(f, 2449, 2.0, 0.35) + 6 * kick(f, 2250) - 7 * kick(f, 2338, 2.4) - 5 * kick(f, 2419, 3.0)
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
        return sp, fr, D.root(f, drop)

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
        bow = B(2556, 2566, 2588, 2610)
        duel = E(705, 750) * (1 - E(2560, 2600))
        lean = 6 * blow - 5 * inhale + 26 * bow + 2 * duel
        lean += 12 * kick(f, 1700, 2.0, 0.35) - 8 * kick(f, 2470) + 8 * kick(f, 2556, 1.8)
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
        sp.update(T.arms(f, [("tromba", up)], [("tromba_bassa", (1 - up) * (1 - 0.6 * T.wa)), ("tromba", up)]))
        T.fx[f] = (up, blow)
        valves = 0.08 * math.sin(t * 9.0) * blow
        fr = fingers(T.act.rig, 0.6, 0.55 - 0.15 * up + valves)
        return sp, fr, T.root(f, drop)

    for a2, fn in ((U, uomo), (D, donna), (T, tromb)):
        animate(a2, fn)
        print("animato", a2.key, flush=True)
    return {"uomo": U, "donna": D, "trombettiere": T}


# espressioni composte dalle unità FACS di MPFB ("*" = left e right)
EXPR = {
    "neutro": {},
    "paura": {"eye-*-opened-up": 0.6, "eyebrows-*-inner-up": 0.8, "eyebrows-*-up": 0.4, "mouth-retraction": 0.35,
              "mouth-open": 0.15, "neck-platysma": 0.35},
    "terrore": {"eye-*-opened-up": 1.0, "eyebrows-*-inner-up": 1.0, "eyebrows-*-up": 0.7, "mouth-open": 0.55,
                "mouth-retraction": 0.6, "neck-platysma": 0.7},
    "sorpresa": {"eye-*-opened-up": 0.85, "eyebrows-*-up": 0.95, "mouth-open": 0.45, "mouth-parling": 0.3},
    "rabbia": {"eyebrows-*-down": 0.9, "eye-*-slit": 0.3, "nose-*-elevation": 0.35, "nose-compression": 0.3,
               "mouth-compression": 0.45, "mouth-depression": 0.25},
    "sfida": {"eyebrows-*-down": 0.65, "eye-*-slit": 0.35, "mouth-compression": 0.5, "nose-*-dilatation": 0.3},
    "minaccia": {"eyebrows-left-down": 0.75, "eyebrows-right-down": 0.45, "eyebrows-right-extern-up": 0.35,
                 "eye-*-slit": 0.4, "mouth-corner-puller": 0.3, "mouth-upward-retraction": 0.15},
    "ghigno": {"eyebrows-left-down": 0.8, "eyebrows-right-extern-up": 0.6, "eye-*-slit": 0.45,
               "mouth-corner-puller": 0.6, "mouth-upward-retraction": 0.35, "nose-*-elevation": 0.2},
    "sforzo": {"eye-*-slit": 0.55, "eye-*-closure": 0.25, "eyebrows-*-down": 0.75, "mouth-retraction": 0.7,
               "mouth-open": 0.12, "nose-compression": 0.45, "neck-platysma": 0.6},
    "soffio": {"mouth-compression": 0.8, "mouth-pursing": 0.5, "mouth-protusion": 0.35, "eye-*-slit": 0.4,
               "eyebrows-*-down": 0.45, "nose-*-dilatation": 0.5},
    "determinazione": {"eyebrows-*-down": 0.45, "eye-*-slit": 0.25, "mouth-compression": 0.45},
    "fierezza": {"eyebrows-*-down": 0.6, "eyebrows-*-extern-up": 0.25, "eye-*-opened-up": 0.25,
                 "mouth-compression": 0.6, "nose-*-dilatation": 0.35},
    "pena": {"eyebrows-*-inner-up": 0.7, "mouth-depression": 0.5, "mouth-depression-retraction": 0.3,
             "eye-*-slit": 0.2},
    "sollievo": {"eyebrows-*-inner-up": 0.35, "mouth-corner-puller": 0.25, "mouth-open": 0.12, "eye-*-slit": 0.1},
    "dolcezza": {"mouth-corner-puller": 0.55, "eye-*-slit": 0.25, "eyebrows-*-inner-up": 0.25},
    "preoccupazione": {"eyebrows-*-inner-up": 0.45, "mouth-depression": 0.15, "mouth-compression": 0.15},
}
# chi prova cosa, quando: (frame d'inizio, espressione, intensità, frame di passaggio)
# i passaggi sono brevi e con un piccolo rimbalzo, come negli anime; i momenti forti scattano in 3-4 frame
EXPR_TL = {
    "uomo": [(1, "paura", 0.75, 1), (100, "terrore", 0.8, 4), (121, "sforzo", 0.5, 8), (183, "terrore", 1.0, 3),
             (205, "sforzo", 0.6, 8), (250, "sforzo", 1.0, 4), (334, "sforzo", 0.55, 10), (561, "sorpresa", 0.6, 4),
             (590, "paura", 0.35, 14), (661, "paura", 0.8, 4), (700, "sfida", 0.7, 20), (861, "rabbia", 0.55, 20),
             (1201, "sfida", 0.75, 20), (1550, "paura", 0.55, 12), (1700, "sforzo", 1.0, 3), (1880, "sorpresa", 1.0, 3),
             (1915, "terrore", 0.7, 10), (2449, "sorpresa", 0.8, 4), (2480, "sollievo", 0.7, 20),
             (2620, "dolcezza", 0.6, 16), (2737, "dolcezza", 0.45, 1)],
    "trombettiere": [(1, "minaccia", 0.7, 1), (721, "minaccia", 0.9, 20), (1081, "ghigno", 0.8, 6),
                     (1201, "minaccia", 0.85, 15), (1550, "ghigno", 1.0, 10), (1676, "sorpresa", 0.3, 4),
                     (1700, "soffio", 1.0, 3), (2449, "soffio", 1.0, 1), (2470, "sorpresa", 0.7, 4),
                     (2520, "pena", 0.85, 14), (2620, "pena", 0.5, 30), (2737, "soffio", 0.6, 1)],
    "donna": [(1, "preoccupazione", 0.3, 1), (561, "sorpresa", 0.5, 5), (600, "preoccupazione", 0.5, 20),
              (1201, "determinazione", 0.55, 20), (1700, "paura", 0.5, 4), (1760, "sforzo", 0.45, 10),
              (2041, "determinazione", 0.7, 20), (2190, "fierezza", 0.6, 8), (2250, "fierezza", 1.0, 4),
              (2420, "determinazione", 0.8, 6), (2449, "sforzo", 0.8, 3), (2500, "fierezza", 0.8, 10),
              (2620, "dolcezza", 0.8, 14), (2737, "dolcezza", 0.6, 1)],
}
BLINKS_SCRIPT = {
    "uomo": ACT_CFG["uomo"]["blinks"] + [60, 200, 345, 600, 830, 1290, 1520, 1660, 2560, 2700, 2800, 2860],
    "trombettiere": ACT_CFG["trombettiere"]["blinks"] + [400, 900, 1400, 2600, 2790],
    "donna": ACT_CFG["donna"]["blinks"] + [150, 420, 980, 1640, 2290, 2520, 2690, 2850],
}


EXPR_GAIN = 1.45   # recitazione da anime: le unità vanno oltre il loro 100% (slider fino a 2)


def _expand(d):
    out = {}
    for n, v in d.items():
        for side in (("left", "right") if "*" in n else (None,)):
            out[n.replace("*", side) if side else n] = v
    return out


def _ease_back(u, over=1.25):
    u = max(0.0, min(1.0, u))
    return 1 + (over + 1) * (u - 1) ** 3 + over * (u - 1) ** 2


def expr_track(tl):
    """{unità: [valore per frame]} dalla linea temporale delle espressioni."""
    units = sorted({u for _, n, _, _ in tl for u in _expand(EXPR[n])})
    vals = {u: [0.0] * (F_END + 2) for u in units}
    prev = {u: 0.0 for u in units}
    for idx, (f0, n, inten, tr) in enumerate(tl):
        tgt = {u: _expand(EXPR[n]).get(u, 0.0) * inten * EXPR_GAIN for u in units}
        f1 = tl[idx + 1][0] if idx + 1 < len(tl) else F_END + 1
        for f in range(f0, f1):
            e = _ease_back((f - f0) / max(1, tr)) if tr > 1 else 1.0
            for u in units:
                vals[u][f] = prev[u] + (tgt[u] - prev[u]) * e
        prev = tgt
    return vals


BLINK = {-2: 0.35, -1: 0.8, 0: 1.0, 1: 1.0, 2: 0.72, 3: 0.42, 4: 0.16}   # chiude in 2 frame, riapre in 4


def _pw(keys, f):
    if f <= keys[0][0]:
        return keys[0][1]
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if f <= b:
            return va + (vb - va) * (f - a) / max(1, b - a)
    return keys[-1][1]


def faces(A2):
    """Volto vivo, a posa finita, frame per frame:
    - ammiccamenti: quelli del copione, più un ritmo naturale (2-6 s, meno frequente nel duello, dove si fissa)
      e quelli che accompagnano i grandi spostamenti dello sguardo, come nelle persone;
    - palpebre che seguono lo sguardo verso il basso; sopracciglia che salgono guardando in alto e a ogni
      spostamento d'attenzione; micro-movimenti continui;
    - bocca che respira: socchiusa a riposo, aperta col fiato corto (affanno, corsa); il trombettiere che suona
      chiude le labbra sul bocchino."""
    import random
    for k, a2 in A2.items():
        scripted = BLINKS_SCRIPT[k]
        ex = expr_track(EXPR_TL[k])
        body, rig, trk, seed = a2.act.body, a2.act.rig, a2.trk, a2.seed
        kbs = body.data.shape_keys.key_blocks
        frozen = FREEZES[k]
        frz = lambda f: any(a <= f <= b for a, b in frozen)  # noqa: E731
        rng = random.Random(seed * 7919 + 1)
        # sguardo per frame (tenuto nei frame fermi)
        eye, last = {}, (0.0, 0.0)
        for f in range(1, F_END + 1):
            last = a2.eye_log.get(f, last)
            eye[f] = last
        # ammiccamenti: copione (prioritari), naturali, legati alle saccadi
        cand = [(b, 0) for b in scripted]
        f = 1 + rng.randint(12, 60)
        while f <= F_END:
            cand.append((f, 2))
            stare = 1.7 if 705 <= f <= 2449 else 1.0
            f += int(max(1.8, 1.0 + rng.expovariate(1 / 2.4)) * stare * FPS)
        for f in range(3, F_END + 1):
            d = math.hypot(eye[f][0] - eye[f - 2][0], eye[f][1] - eye[f - 2][1])
            if d > 9.0 and not frz(f) and rng.random() < 0.65:
                cand.append((f, 1))
        cand.sort(key=lambda x: (x[1], x[0]))
        chosen = []
        for b, pri in cand:
            if frz(b) or any(a - 8 <= b <= c for a, c in frozen) and pri:
                continue
            if all(abs(b - c) >= (int(0.55 * FPS) if pri else 1) for c in chosen):
                chosen.append(b)
        # attenzione: impulso a ogni saccade grande, decade in ~0.5 s
        att, a_ = {}, 0.0
        for f in range(1, F_END + 1):
            d = math.hypot(eye[f][0] - eye[max(1, f - 2)][0], eye[f][1] - eye[max(1, f - 2)][1])
            a_ = max(a_ * math.exp(-1.0 / (0.5 * FPS)), M.ss(6.0, 20.0, d))
            att[f] = a_
        life = ("eye-left-closure", "eye-right-closure", "eyebrows-left-down", "eyebrows-right-down",
                "eyebrows-left-inner-up", "eyebrows-right-inner-up", "eye-left-slit", "eye-right-slit",
                "mouth-compression", "mouth-open")
        names = {n: kbs.get(n) for n in set(life) | set(ex)}
        names = {n: kb for n, kb in names.items() if kb is not None}
        for kb in names.values():
            kb.slider_max = 2.0
        jaw = rig.pose.bones.get("jaw")
        if jaw:
            jaw.rotation_mode = "QUATERNION"
        jsp = M.Spring(3.5, 1.0)
        held = None
        for f in range(1, F_END + 1):
            fz = next(((a, b) for a, b in frozen if a <= f <= b), None)
            if fz:
                if f in fz and held:
                    vals, jq = held
                    for n, v in vals.items():
                        names[n].value = v
                        names[n].keyframe_insert("value", frame=f)
                    if jaw:
                        jaw.rotation_quaternion = jq
                        jaw.keyframe_insert("rotation_quaternion", frame=f)
                continue
            t = (f - 1) / FPS
            nz = lambda sd, fr: M.noise(t * fr, seed + sd)  # noqa: E731
            ey, ep = eye[f]
            blink = max((BLINK.get(f - b, 0.0) for b in chosen if -2 <= f - b <= 4), default=0.0)
            lid = 0.36 * M.ss(2.0, 28.0, ep) + 0.03 * (1 + nz(61, 0.4))
            up_look = M.ss(4.0, 22.0, -ep)
            vals = {u: v[f] for u, v in ex.items()}
            for side, sg in (("left", 1.0), ("right", -1.0)):
                lid_s = max(lid, vals.get(f"eye-{side}-closure", 0.0))
                vals[f"eye-{side}-closure"] = min(1.0, lid_s + (1 - lid_s) * blink)
                vals[f"eyebrows-{side}-down"] = max(0.0, min(1.0, vals.get(f"eyebrows-{side}-down", 0.0)
                                                              + 0.06 * nz(63, 0.37) + 0.02 * sg * nz(64, 0.21)
                                                              - 0.12 * up_look))
                vals[f"eyebrows-{side}-inner-up"] = max(0.0, min(1.0, vals.get(f"eyebrows-{side}-inner-up", 0.0)
                                                                  + 0.2 * up_look + 0.16 * att[f]
                                                                  + 0.05 * (1 + nz(65, 0.29)) + 0.02 * sg * nz(66, 0.5)))
                vals[f"eye-{side}-slit"] = max(0.0, min(1.0, vals.get(f"eye-{side}-slit", 0.0)
                                                        + 0.04 * (1 + nz(67, 0.23))))
            # bocca
            ph_br, breath = a2.br_log.get(f, (0.0, 1.0))
            effort = max(min(1.0, max(0.0, breath - 1.2) / 2.4), 0.55 * trk.run[f] * trk.w[f])
            jd = 0.9 + 0.5 * nz(68, 0.17) + effort * (3.0 + 5.0 * max(0.0, ph_br))
            up, blow = a2.fx.get(f, (0.0, 0.0))
            jd += 5.0 * vals.get("mouth-open", 0.0)   # le espressioni a bocca aperta portano giù anche la mandibola
            jd *= (1.0 - up)
            vals["mouth-compression"] = min(1.0, max(vals.get("mouth-compression", 0.0), 0.7 * up + 0.25 * blow))
            vals["mouth-open"] = vals.get("mouth-open", 0.0) * (1.0 - up)
            vals = {n: max(0.0, min(1.0 if "closure" in n else 1.8, v)) for n, v in vals.items()}
            vals = {n: v for n, v in vals.items() if n in names}
            for n, v in vals.items():
                names[n].value = v
                names[n].keyframe_insert("value", frame=f)
            jq = None
            if jaw:
                if f == 1 or f in trk.cut:
                    jsp.reset(jd)
                jd = jsp.step(jd, 1.0 / FPS)
                jq = P.to_local(rig, "jaw", tip(max(0.0, jd)))
                jaw.rotation_quaternion = jq
                jaw.keyframe_insert("rotation_quaternion", frame=f)
            held = (vals, jq)
        print(f"volto {k}: {len(chosen)} ammiccamenti", flush=True)


def coat_swing(A2, look):
    """Falde del cappotto con inerzia: un pendolo smorzato (≈1.1 Hz, rimbalzo da stoffa) spinto dalle
    accelerazioni del corpo e trascinato indietro dalla corsa; agisce sull'orlo (gruppo "vento") con un
    Hook dopo l'armatura. Il vento (Wave) resta sopra, più leggero."""
    for k, a2 in A2.items():
        falde = a2.act.parts.get("falde")
        if not falde or "vento" not in falde.vertex_groups:
            continue
        rig, trk = a2.act.rig, a2.trk
        frozen = FREEZES[k]
        emp = bpy.data.objects.new(f"falde_{k}_inerzia", None)
        a2.act.col.objects.link(emp)
        emp.empty_display_size = 0.05
        emp.parent = rig
        emp.matrix_parent_inverse = Matrix.Identity(4)
        emp.location = (0.0, 0.0, 0.0)
        bpy.context.view_layer.update()
        m = falde.modifiers.new("Inerzia", "HOOK")
        m.object = emp
        m.vertex_group = "vento"
        m.matrix_inverse = emp.matrix_world.inverted() @ falde.matrix_world
        arm = [i for i, mm in enumerate(falde.modifiers) if mm.type == "ARMATURE"]
        with bpy.context.temp_override(object=falde):
            bpy.ops.object.modifier_move_to_index(modifier=m.name, index=(arm[0] + 1) if arm else 0)
        for mm in falde.modifiers:
            if mm.type == "WAVE":
                mm.height *= 0.6
        om, ze, sub = 2 * math.pi * 1.1, 0.3, 4
        h = 1.0 / FPS / sub
        x, v = Vector((0, 0, 0)), Vector((0, 0, 0))
        vel_p, held = None, None
        vb_sp = M.Spring(4.0, 1.0)
        for f in range(1, F_END + 1):
            fz = next(((a, b) for a, b in frozen if a <= f <= b), None)
            if fz:
                if f in fz and held is not None:
                    emp.location = held
                    emp.keyframe_insert("location", frame=f)
                continue
            pel, rq = look[k][f][2], look[k][f][3]
            prev = look[k].get(f - 1)
            if prev is None or f in trk.cut:
                vel = Vector((0, 0, 0))
                vb_sp.reset(vel)
                vel_p = vel.copy()
                x, v = Vector((0, 0, 0)), Vector((0, 0, 0))
            else:
                vel = vb_sp.step((pel - prev[2]) * FPS, 1.0 / FPS)
            acc = (vel - vel_p) * FPS
            vel_p = vel.copy()
            eq = Vector((-vel.x, -vel.y, 0.0)) * 0.05
            if eq.length > 0.16:
                eq = eq.normalized() * 0.16
            drive = Vector((acc.x, acc.y, 0.3 * acc.z)) * 0.03
            for _ in range(sub):
                a_ = (eq - x) * (om * om) - v * (2 * ze * om) - drive * (om * om)
                v += a_ * h
                x += v * h
            if x.length > 0.22:
                x = x.normalized() * 0.22
            loc = rq.inverted() @ x
            emp.location = loc
            emp.keyframe_insert("location", frame=f)
            held = loc.copy()
        print(f"falde {k}: inerzia", flush=True)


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
    cam.data.dof.focus_object = focus_empty("FUOCO_01", rig_u, "eye.L", col, 0.0)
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
    cam.data.dof.focus_object = focus_empty("FUOCO_02", rig_u, "eye.L", col, 0.0)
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
    cam.data.dof.focus_object = focus_empty("FUOCO_07", rig_u, "eye.L", col, 0.0)
    R = s["orbit"]["radius_m"]
    for f in range(f0, f1 + 1):
        p = U.trk.pos3(f)
        a = math.radians(-90 + 360 * M.ss(f0 - 60, f1 + 60, f))
        look(cam, p + V((R * math.cos(a), R * math.sin(a), 1.62)), p + V((0, 0, 1.45)), 0.0, f)
    rk.append((f0, C.line_radius_for(45, R, 2.4)))

    # V — la raffica: da dietro il Trombettiere, gru laterale; nel tempo fermo la camera continua a muoversi
    s, f0, f1 = shot("V")
    cam = cams["V"] = make_cam("CAM_08", 32, 4.0, col)
    cam.data.dof.focus_object = focus_empty("FUOCO_08", rig_u, "eye.L", col, 0.0)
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
    cam.data.dof.focus_object = focus_empty("FUOCO_09", rig_d, "eye.L", col, 0.0)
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

    edit_cameras(A2, cams, col, rk, lam)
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


EDIT = CFG["edit"]
LINE_BOLD = 1.3   # v5: china più decisa, da pennino pieno
CUT_CAM = {}   # id del taglio -> camera


def _gauss(seq, sigma):
    """Media gaussiana a fase zero (niente ritardo): toglie il sobbalzo della testa senza far inseguire la camera."""
    if sigma <= 0 or len(seq) < 3:
        return list(seq)
    r = int(3 * sigma)
    w = [math.exp(-0.5 * (i / sigma) ** 2) for i in range(-r, r + 1)]
    out = []
    for i in range(len(seq)):
        acc, ws = None, 0.0
        for j, wj in zip(range(i - r, i + r + 1), w):
            v = seq[max(0, min(len(seq) - 1, j))]
            acc = v * wj if acc is None else acc + v * wj
            ws += wj
        out.append(acc / ws)
    return out


def _shake_q(e, f, seed):
    """Scossone: rumore veloce (7-9 Hz) che decade dopo ogni impatto, più un tremito lento da camera a mano.
    Il primo frame d'impatto dà un colpo secco verso il basso."""
    t = (f - 1) / FPS
    yaw = pitch = roll = 0.0
    for f0, amp, dec in e.get("shake", []):
        if f >= f0:
            env = amp * math.exp(-(f - f0) / dec)
            yaw += env * M.noise(t * 8.0, seed + 3, 2)
            pitch += env * (M.noise(t * 9.0, seed + 5, 2) - (0.8 if f - f0 < 2 else 0.0))
            roll += 0.6 * env * M.noise(t * 7.0, seed + 7, 2)
    h = e.get("hand", 0.0)
    if h:
        yaw += h * M.noise(t * 0.7, seed + 11)
        pitch += h * 0.8 * M.noise(t * 0.9, seed + 13)
        roll += h * 0.5 * M.noise(t * 0.5, seed + 17)
    return Euler((math.radians(pitch), math.radians(yaw), math.radians(roll)), "XYZ").to_quaternion()


def _ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def _recipe_cam(e, A2, col):
    """Camera di un taglio dalla sua ricetta (posizioni da quanto registrato frame per frame sugli attori):
    occhi (primissimo piano) / volto (primo piano) / basso (dal basso, grandangolo) / fianco (carrello laterale)
    / spalla (controcampo sopra la spalla) / mano (inserto). Angoli relativi a dove guarda il personaggio."""
    V = Vector
    a, b = e["f"]
    kind, who = e["cam"], A2[e["who"]]
    W = who.wlog
    lens = e.get("lens", 50)
    fstop = e.get("fstop", 2.0 if lens >= 85 else (2.8 if lens >= 40 else 4.5))
    cam = make_cam(f"CAM_{e['id']}", lens, fstop, col)
    frames = list(range(a, b + 1))
    ref = e.get("ref", (a + b) // 2)

    def eyes(w, f):
        return (W_[w][f][1]["L"] + W_[w][f][1]["R"]) / 2

    W_ = {k: A2[k].wlog for k in A2}

    def point(f, aim):
        if aim in ("occhi", "testa"):
            return eyes(e["who"], f) - V((0, 0, 0.0 if aim == "occhi" else 0.06))
        if aim == "petto":
            return W[f][5]
        if aim == "bacino":
            return W[f][2]
        if aim == "mano":
            return W[f][4][e.get("side", "R")]
        raise ValueError(aim)

    def face_dir(f):
        d = W[f][0] @ V((0, -1, 0))
        d.z = 0
        return d.normalized() if d.length > 1e-4 else V((0, -1, 0))

    def body_dir(f):
        d = M.dir_of(who.trk.face[f]).to_3d()
        return d.normalized()

    def rot(d, deg):
        return Matrix.Rotation(math.radians(deg), 3, "Z") @ d

    aim = {"occhi": "occhi", "volto": "testa", "mano": "mano"}.get(kind, e.get("aim", "testa"))
    pts = _gauss([point(f, aim) for f in frames], e.get("smooth", 3.0 if kind == "mano" else 4.0))
    yaw = e.get("yaw", 0.0)
    dist0 = e.get("dist", 2.0)
    if kind == "spalla":
        to = A2[e["to"]]
        tgt = _gauss([eyes(e["to"], f) for f in frames], 4.0)
        src = _gauss([eyes(e["who"], f) for f in frames], 6.0)
        i = frames.index(ref)
        dab = tgt[i] - src[i]
        dab.z = 0
        dab.normalize()
        side = V((dab.y, -dab.x, 0.0))
        poss = [s_ - dab * 0.85 + side * 0.42 + V((0, 0, 0.1)) for s_ in src]
        tg = tgt
        fo = focus_empty(f"FUOCO_{e['id']}", to.act.rig, "eye.L", col, 0.0)
        dist_ref = (tgt[i] - poss[i]).length
    else:
        if e.get("follow"):
            dirs = _gauss([body_dir(f) for f in frames], 8.0)
            dirs = [d.normalized() for d in dirs]
        elif e.get("dir_to"):
            d = eyes(e["dir_to"], ref) - eyes(e["who"], ref)
            d.z = 0
            dirs = [d.normalized()] * len(frames)
        else:
            d = face_dir(ref) if kind in ("occhi", "volto", "mano") else body_dir(ref)
            dirs = [d] * len(frames)
        h = e.get("h", 0.0)
        poss, tg = [], []
        for n, (f, pt, d) in enumerate(zip(frames, pts, dirs)):
            u = _ease((f - a) / max(1, b - a))
            dist = dist0 * M.lerp(1.0, e.get("push", 1.0), u)
            off = rot(d, yaw) * dist
            if kind in ("basso", "fianco"):
                cp = V((pt.x + off.x, pt.y + off.y, h))
            else:
                cp = pt + off + V((0, 0, h))
            poss.append(cp)
            tg.append(pt)
        if kind == "basso" and not e.get("follow"):
            poss = [poss[frames.index(ref)]] * len(frames)   # macchina ferma a terra, solo panoramica
        bone = {"mano": f"wrist.{e.get('side', 'R')}"}.get(kind, "eye.L")  # v6: fuoco sugli occhi, non sulla nuca
        fo = focus_empty(f"FUOCO_{e['id']}", who.act.rig, bone, col, 1.0 if kind == "mano" else 0.0)
        dist_ref = dist0
    cam.data.dof.focus_object = fo
    zoom = e.get("zoom")
    seed = 977 * int(e["id"][1:])
    for n, f in enumerate(frames):
        look(cam, poss[n], tg[n], e.get("roll", 0.0))
        cam.rotation_quaternion = cam.rotation_quaternion @ _shake_q(e, f, seed)
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_quaternion", frame=f)
        if zoom:
            l0, l1, nz_ = zoom
            u = min(1.0, (f - a) / max(1, nz_))
            cam.data.lens = l0 + (l1 - l0) * (1 - (1 - u) ** 3)
            cam.data.keyframe_insert("lens", frame=f)
    return cam, C.line_radius_for(lens, dist_ref, 2.6 if lens >= 85 else 2.4)


def _shake_setup(cam, e):
    """Scossone su una camera già animata: moltiplica la rotazione chiave per chiave dentro il taglio."""
    a, b = e["f"]
    fcs = [fc for fc in _fcurves(cam) if fc.data_path == "rotation_quaternion"]
    seed = 977 * int(e["id"][1:])
    base = {}
    for f in range(a - 1, b + 2):
        if len(fcs) == 4:
            q = Quaternion([sorted(fcs, key=lambda c: c.array_index)[i].evaluate(f) for i in range(4)])
        else:
            q = cam.rotation_quaternion.copy()
        base[f] = q.normalized()
    cam.rotation_mode = "QUATERNION"
    for f in range(a - 1, b + 2):
        cam.rotation_quaternion = base[f] @ (_shake_q(e, f, seed) if a <= f <= b else Quaternion())
        cam.keyframe_insert("rotation_quaternion", frame=f)


def edit_cameras(A2, cams, col, rk, lam):
    """Montaggio v5: i movimenti di camera originali (setup) restano, tagliati e intercalati con primi piani,
    inserti, controcampi e riprese dal basso; un marker per taglio; tratto della china calibrato per taglio."""
    sc = bpy.context.scene
    sc.timeline_markers.clear()
    rk_by = {}
    starts = {sid: SHOTS[sid]["frames"][0] for sid in SHOTS}
    for f, r in rk:
        sid = max((sid for sid in SHOTS if SHOTS[sid]["frames"][0] <= f <= SHOTS[sid]["frames"][1]),
                  key=lambda x: starts[x])
        rk_by.setdefault(sid, []).append((f, r))

    def rk_setup(sid, f):
        ks = sorted(rk_by[sid])
        if sid == "VII" and len(ks) == 2:
            (f0, r0), (f1, r1) = ks
            return M.lerp(r0, r1, (f - f0) / (f1 - f0))
        return [r for fk, r in ks if fk <= f][-1] if any(fk <= f for fk, _ in ks) else ks[0][1]

    keys, lin = [], set()
    for e in EDIT:
        a, b = e["f"]
        if "setup" in e:
            cam = cams[e["setup"]]
            if e.get("shake") or e.get("hand"):
                _shake_setup(cam, e)
            keys.append((a, rk_setup(e["setup"], a)))
            for fk, r in rk_by[e["setup"]]:
                if a < fk <= b:
                    keys.append((fk, r))
            if e["setup"] == "VII":
                keys.append((b, rk_setup("VII", b)))
                lin.add(a)
        else:
            cam, r = _recipe_cam(e, A2, col)
            keys.append((a, r))
        CUT_CAM[e["id"]] = cam
        m = sc.timeline_markers.new(e["id"], frame=a)
        m.camera = cam
    sc.camera = CUT_CAM[EDIT[0]["id"]]
    for f, r in sorted(keys):
        lam.radius = r * LINE_BOLD
        lam.keyframe_insert("radius", frame=f)
    ob = bpy.data.objects["LineArt_China"]
    for fcv in _fcurves(ob):
        for kp in fcv.keyframe_points:
            kp.interpolation = "LINEAR" if int(round(kp.co.x)) in lin else "CONSTANT"
    print(f"montaggio: {len(EDIT)} tagli, {sum('setup' not in e for e in EDIT)} camere nuove", flush=True)
    camera_key(A2)


def _cam_matrix(cam, f):
    """Matrice mondo della camera al frame f dalle sue curve (niente frame_set: le camere non hanno genitori)."""
    fcs = {(fc.data_path, fc.array_index): fc for fc in _fcurves(cam)}
    loc = Vector([fcs[("location", i)].evaluate(f) if ("location", i) in fcs else cam.location[i] for i in range(3)])
    if cam.rotation_mode == "QUATERNION":
        q = Quaternion([fcs[("rotation_quaternion", i)].evaluate(f) if ("rotation_quaternion", i) in fcs
                        else cam.rotation_quaternion[i] for i in range(4)]).normalized()
    else:
        q = Euler([fcs[("rotation_euler", i)].evaluate(f) if ("rotation_euler", i) in fcs
                   else cam.rotation_euler[i] for i in range(3)], cam.rotation_euler.order).to_quaternion()
    return loc, q


def camera_key(A2):
    """Luce-chiave da anime: un sole che arriva sempre dall'alto a sinistra della camera attiva e illumina
    solo gli attori (light linking), così i volti si leggono anche sotto i portici senza appiattire il set."""
    col = bpy.data.collections.new("chiave_attori")
    for a2 in A2.values():
        col.children.link(a2.act.col)
    k = bpy.data.objects.new("chiave_camera", bpy.data.lights.new("chiave_camera", "SUN"))
    k.data.energy = 3.5
    k.data.color = C.hexrgb("#ffe2bf")[:3]
    k.data.angle = math.radians(8)
    k.data.use_shadow = False
    bpy.data.collections["LUCI"].objects.link(k)
    k.light_linking.receiver_collection = col
    k.rotation_mode = "QUATERNION"
    # verso trovato sui render di prova (con il verso opposto la luce sfiora solo i contorni)
    q_loc = Vector((0, 0, -1)).rotation_difference(Vector((-0.4, 0.5, 1.0)).normalized())
    for e in EDIT:
        cam = CUT_CAM[e["id"]]
        for f in range(e["f"][0], e["f"][1] + 1):
            _, q = _cam_matrix(cam, f)
            k.rotation_quaternion = q @ q_loc
            k.keyframe_insert("rotation_quaternion", frame=f)
    for fc in _fcurves(k):
        for kp in fc.keyframe_points:
            kp.interpolation = "CONSTANT"
    print("luce-chiave sulla camera attiva (solo attori)", flush=True)
    split_sun(col)


def split_sun(col_actors):
    """v6: il sole diviso in due. «Sole» illumina il set con tutte le ombre (anche quelle degli attori a terra);
    «Sole_attori», stessa direzione, illumina solo gli attori e prende ombra solo dal set. Niente auto-ombra
    sui corpi: con 3 campioni era grana sulla pelle; il cel-shading resta (soglie sul N·L)."""
    excl = bpy.data.collections.new("senza_attori")
    for c in col_actors.children:
        excl.children.link(c)
    for it in excl.collection_children:
        it.light_linking.link_state = "EXCLUDE"
    sole = bpy.data.objects["Sole"]
    sa = sole.copy()
    sa.data = sole.data.copy()
    sa.name = sa.data.name = "Sole_attori"
    for c in sole.users_collection:
        c.objects.link(sa)
    sole.light_linking.receiver_collection = excl
    sa.light_linking.receiver_collection = col_actors
    sa.light_linking.blocker_collection = excl
    print("sole diviso: set con ombre, attori senza auto-ombra", flush=True)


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
    for s in EDIT:
        a, b = s["f"]
        cam = CUT_CAM[s["id"]]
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
    foot_lock(A2)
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
