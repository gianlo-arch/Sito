"""«Il duello del vento» — versione VFX in Blender.

Costruisce tutto da codice: deserto, sole, due pistoleri MPFB con costumi western, recitazione
procedurale (respiro, sguardi, sudore, mano che trema, estrazione, rinculo, caduta), camere per
ogni inquadratura con marker, luce chiave per inquadratura, china (Line Art) e salva duello.blend.

Uso:  EGL_PLATFORM=surfaceless <python-con-bpy> build_scene.py
"""
import math
import os
import sys
from pathlib import Path

os.environ.setdefault("EGL_PLATFORM", "surfaceless")
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

import bpy  # noqa: E402  (prima di bmesh: col modulo bpy, bmesh esiste solo dopo import bpy)
import bmesh  # noqa: E402
from mathutils import Euler, Matrix, Quaternion, Vector, noise  # noqa: E402

import cast  # noqa: E402
import timeline  # noqa: E402,F401
import set_desert  # noqa: E402

C, A, P = cast.C, cast.A, cast.P
from timeline import (F_B_FALL, F_B_GROUND, F_FLASH, F_HAT, F_LOWER, F_SHOT, FPS, MONTAGE_CUTS,  # noqa: E402
                      N_FRAMES, SHOTS, T, montage_shot)
from timeline import R as SR  # noqa: E402

POS_A, POS_B = (-9.0, 0.0), (9.0, 0.0)


# ------------------------------------------------------------------ utilità
def n1(f, seed, rate):
    return noise.noise(Vector((f * rate, seed * 7.31, seed * 1.7)))


def look_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def key_const(id_data, path, frame, index=-1):
    id_data.keyframe_insert(path, frame=frame, index=index)


def set_interp(id_data, kind="CONSTANT", path_prefix=None):
    ad = id_data.animation_data
    if not ad or not ad.action:
        return
    for fc in _fcurves(ad.action):
        if path_prefix and not fc.data_path.startswith(path_prefix):
            continue
        for kp in fc.keyframe_points:
            kp.interpolation = kind


def _fcurves(action):
    if hasattr(action, "fcurves") and len(getattr(action, "fcurves", [])):
        return list(action.fcurves)
    out = []
    for layer in getattr(action, "layers", []):
        for strip in layer.strips:
            for bag in getattr(strip, "channelbags", []):
                out.extend(bag.fcurves)
    return out


def vis_keys(obj, ranges, frames=N_FRAMES):
    """Visibile solo negli intervalli [a, b] (render e viewport)."""
    def visible(f):
        return any(a <= f <= b for a, b in ranges)
    marks = {1}
    for a, b in ranges:
        marks |= {a, b + 1}
    for f in sorted(m for m in marks if 1 <= m <= frames + 1):
        h = not visible(f)
        obj.hide_render = h
        obj.hide_viewport = h
        obj.keyframe_insert("hide_render", frame=f)
        obj.keyframe_insert("hide_viewport", frame=f)
    set_interp(obj, "CONSTANT")


def fade_material(name, color, alpha_attr="color"):
    """Materiale toon morbido che sfuma con l'alpha di object.color (fumo, polvere)."""
    mat = C.toon_material(name, color, color, color, tone=0.0)
    nt = mat.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    src = out.inputs["Surface"].links[0].from_socket
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_type = "OBJECT"
    attr.attribute_name = alpha_attr
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    # bordi morbidi: l'opacità cala dove la superficie si gira di taglio (niente sagome a poligoni)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs["Facing"], inv.inputs[1])
    pw = nt.nodes.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = 2.2
    nt.links.new(inv.outputs[0], pw.inputs[0])
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    nt.links.new(attr.outputs["Alpha"], mul.inputs[0])
    nt.links.new(pw.outputs[0], mul.inputs[1])
    nt.links.new(mul.outputs[0], mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(src, mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    try:
        mat.surface_render_method = "BLENDED"
    except Exception:  # noqa: BLE001
        mat.blend_method = "BLEND"
    return mat


def puff_mesh(name, col, mat, r=1.0, seed=0):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=r)
    for v in bm.verts:
        v.co *= 1.0 + 0.18 * noise.noise(v.co * 2.3 + Vector((seed, 0, 0))) + 0.07 * noise.noise(v.co * 6.1 + Vector((0, seed, 0)))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    me.materials.append(mat)
    o.lineart.usage = "EXCLUDE"
    o.visible_shadow = False
    return o


# ------------------------------------------------------------------ recitazione procedurale
class Perf:
    """Calcola la posa completa di un attore a un frame (tutte le ossa animate, sempre)."""

    def __init__(self, act, who):
        self.act, self.rig, self.who = act, act.rig, who
        b = self.rig.data.bones
        self.S_R = b["upperarm01.R"].head_local.copy()
        self.pivot = b["spine03"].head_local.copy()
        spread, knee = (9.0, 6.0) if who == "A" else (10.0, 8.0)
        self.spread, self.knee = spread, knee
        # la fondina segue la coscia aperta dalla posa a gambe larghe
        hip = b["upperleg01.R"].head_local
        q = Quaternion((0, 1, 0), math.radians(spread)) @ Quaternion((1, 0, 0), math.radians(-knee * 0.5))
        top = hip + q @ (act.parts["fondina_top"] - hip)
        self.hover_hi = top + Vector((-0.03, -0.02, 0.27))
        self.hover_lo = top + Vector((-0.02, -0.02, 0.21))
        self.grip = top + Vector((-0.012, -0.012, 0.13))
        self.aim = self.S_R + Vector((0.11, -0.55, -0.05))
        self.lowered = self.S_R + Vector((0.05, -0.30, -0.46))

    # -- blocchi
    def legs(self, f):
        knee = self.knee
        if self.who == "B" and f >= F_B_FALL:
            u = smooth01(F_B_FALL, F_B_FALL + 7, f)
            v = smooth01(F_B_GROUND - 2, F_B_GROUND + 6, f)
            knee = self.knee + 34.0 * u - 22.0 * v
        return cast.stance(self.rig, spread=self.spread, knee=knee)

    def torso(self, f):
        """(flessione, torsione, inclinazione) in gradi."""
        if self.who == "A":
            br = math.sin(2 * math.pi * f / (3.8 * FPS))
            bend = 2.0 + 0.7 * br
            twist = 0.8 * n1(f, 1, 0.01)
            side = 0.4 * n1(f, 2, 0.008)
            if f >= F_FLASH:
                k = math.exp(-(f - F_SHOT) / 5.0) * smooth01(F_SHOT - 1, F_SHOT + 1, f) if f >= F_SHOT else 0.0
                bend -= 4.0 * k            # il busto accusa il rinculo
                twist -= 6.0
            return bend, twist, side
        nerv = smooth01(T(601), T(1200), f)
        per = (3.0 - 1.2 * nerv) * FPS
        br = math.sin(2 * math.pi * f / per)
        bend = 4.0 + (0.8 + 0.8 * nerv) * br
        twist = 1.2 * n1(f, 3, 0.02)
        side = 0.6 * n1(f, 4, 0.02)
        if f >= F_FLASH:
            bend += 3.0 * smooth01(F_FLASH, F_FLASH + 4, f)       # si piega per estrarre
        if f >= F_B_FALL:
            bend += -16.0 * smooth01(F_B_FALL, F_B_GROUND, f) + 10.0 * smooth01(F_B_GROUND, F_B_GROUND + 6, f)
        return bend, twist, side

    def spine_Q(self, bend, twist, side):
        names = [n for n in ("spine05", "spine04", "spine03", "spine02", "spine01") if n in self.rig.data.bones]
        n = len(names)
        qd = (Quaternion((0, 0, 1), math.radians(twist / n)) @ Quaternion((1, 0, 0), math.radians(bend / n))
              @ Quaternion((0, 1, 0), math.radians(side / n)))
        Q = Quaternion()
        for _ in range(n):
            Q = Q @ qd
        return Q

    def head(self, f, twist):
        if self.who == "A":
            pitch = 3.5 + 0.5 * n1(f, 5, 0.012)
            yaw = 0.8 * n1(f, 6, 0.01) - twist     # lo sguardo resta sul bandito
            roll = 0.0
        else:
            pitch = 1.0 + 0.8 * n1(f, 7, 0.03)
            yaw = 1.5 * n1(f, 8, 0.025) - 0.6 * twist
            roll = 0.6 * n1(f, 9, 0.02)
            if f >= F_B_GROUND - 2:
                k = smooth01(F_B_GROUND - 2, F_B_GROUND + 8, f)
                yaw += 28.0 * k
                pitch -= 10.0 * k
        qa = (Quaternion((0, 0, 1), math.radians(yaw)) @ Quaternion((1, 0, 0), math.radians(pitch))
              @ Quaternion((0, 1, 0), math.radians(roll)))
        half = Quaternion().slerp(qa, 0.5)
        return {"neck01": P.to_local(self.rig, "neck01", half), "head": P.to_local(self.rig, "head", half)}

    def eyes(self, f):
        """Sguardi (ossa degli occhi). A fisso; B guizza a destra e sinistra durante S3 e il montaggio."""
        yaw = pitch = 0.0
        if self.who == "B":
            darts = [(T(fr), v) for fr, v in ((640, 7), (664, 0), (702, -8), (724, 0), (770, 6), (784, 0),
                                              (812, -5), (820, 0), (1050, 6), (1058, 0), (1117, -6), (1123, 0))]
            mc = MONTAGE_CUTS
            darts += [(mc[i] + 3, (-1) ** i * 7) for i in range(1, len(mc) - 4, 2)] + [(mc[-4], 0)]
            darts.sort()
            cur, prev, start = 0.0, 0.0, None
            for fr, v in darts:
                if f >= fr:
                    prev, cur, start = cur, v, fr
            if start is not None:
                yaw = prev + (cur - prev) * smooth01(start, start + 2, f)
            pitch = -1.0
        q = Quaternion((0, 0, 1), math.radians(yaw)) @ Quaternion((1, 0, 0), math.radians(pitch))
        return {f"eye.{s}": P.to_local(self.rig, f"eye.{s}", q) for s in ("L", "R")}

    def arm(self, s, T, pole, Q, wrist_extra=None):
        """IK a due ossa con il busto già ruotato di Q (attorno a spine03)."""
        S0 = self.rig.data.bones[f"upperarm01.{s}"].head_local
        S2 = self.pivot + Q @ (S0 - self.pivot)
        L1, L2 = cast.arm_lengths(self.rig, s)
        E, W = cast.ik2(S2, Vector(T), L1, L2, Vector(pole))
        return P.arm_pose(self.rig, s, E - S2, W - E, wrist_extra, spine_delta=Q)

    def right_arm(self, f, Q):
        if self.who == "A":
            if f < F_FLASH:
                u = smooth01(T(850), T(960), f)
                tgt = self.hover_hi.lerp(self.hover_lo, u)
                tgt = tgt + Vector((0.004 * n1(f, 11, 0.07), 0.004 * n1(f, 12, 0.07), 0.006 * n1(f, 13, 0.05)))
                return self.arm("R", tgt, (-0.45, 1.0, -0.2), Q), "hover"
            # estrazione avvenuta durante il lampo; mira, rinculo, poi abbassa
            rec = math.exp(-(f - F_SHOT) / 3.5) * smooth01(F_SHOT - 1, F_SHOT + 1, f) if f >= F_SHOT else 0.0
            lo = smooth01(*F_LOWER, f)
            tgt = self.aim.lerp(self.lowered, lo) + Vector((0, 0.02, 0.07)) * rec
            kick = Quaternion((1, 0, 0), math.radians(-28.0 * rec + 38.0 * lo))
            return self.arm("R", tgt, (-0.6, 0.1, -1), Q, kick), "gun"
        if f < F_FLASH - 3:
            u = smooth01(T(820), T(1000), f)
            tgt = self.hover_hi.lerp(self.hover_lo, u)
            tgt = tgt + Vector((0.006 * n1(f, 21, 0.12), 0.006 * n1(f, 22, 0.12), 0.008 * n1(f, 23, 0.1)))
            return self.arm("R", tgt, (-0.45, 1.0, -0.2), Q), "hover"
        if f < F_B_FALL:
            tgt = self.hover_lo.lerp(self.grip, smooth01(F_FLASH - 3, F_FLASH + 2, f))
            return self.arm("R", tgt, (-0.45, 1.0, -0.2), Q), "grip"
        return self.fall_arm(f, "R", Q), "fall"

    def fall_arm(self, f, s, Q):
        u = smooth01(F_B_FALL, F_B_GROUND, f)
        v = smooth01(F_B_GROUND, F_B_GROUND + 8, f)
        swing = 70.0 * u - 40.0 * v
        out = 0.12 + 0.35 * u + 0.25 * v
        bend = 18.0 + 20.0 * u - 20.0 * v
        q = P.relaxed_arms(self.rig, swing_l=swing, swing_r=swing * 0.8, bend=bend, out=out, spine_delta=Q)
        return {k: val for k, val in q.items() if k.endswith(f".{s}")}

    def left_arm(self, f, Q):
        if self.who == "B" and f >= F_B_FALL:
            return self.fall_arm(f, "L", Q)
        q = P.relaxed_arms(self.rig, swing_l=2.0 + 1.5 * n1(f, 31, 0.01), bend=14, out=0.12, spine_delta=Q)
        return {k: v for k, v in q.items() if k.endswith(".L")}

    def hands(self, f, state):
        q = cast.fingers(self.rig, "L", curl=0.32, spread=0.3, thumb=0.15)
        if state == "hover":
            # tremito: ogni dito per conto suo, piccolo (una mano vera non si chiude a pugno)
            amp = 0.0
            if self.who == "A" and T(880) <= f < F_FLASH:
                amp = 0.09
            if self.who == "B":
                amp = 0.15 * smooth01(T(700), T(1000), f)
            base = 40 if self.who == "A" else 60
            per = {k: amp * 2.0 * max(0.0, n1(f, base + 3 * k, 0.21)) for k in (2, 3, 4, 5)}
            q.update(cast.fingers(self.rig, "R", curl=0.22, spread=1.0, index_curl=0.12, thumb=0.12, per=per))
        elif state == "grip":
            q.update(cast.fingers(self.rig, "R", curl=0.85, index_curl=0.55, thumb=0.45))
        elif state == "gun":
            pull = 0.55 + (0.3 if F_SHOT - 1 <= f <= F_SHOT + 1 else 0.0)   # l'indice preme il grilletto
            q.update(cast.fingers(self.rig, "R", curl=0.85, index_curl=pull, thumb=0.45))
        else:
            q.update(cast.fingers(self.rig, "R", curl=0.3, spread=0.6))
        return q

    def pose(self, f):
        bend, twist, side = self.torso(f)
        Q = self.spine_Q(bend, twist, side)
        q = {}
        q.update(self.legs(f))
        q.update(cast.spine_twist(self.rig, bend, twist, side))
        q.update(self.head(f, twist))
        q.update(self.eyes(f))
        ra, state = self.right_arm(f, Q)
        q.update(ra)
        q.update(self.left_arm(f, Q))
        q.update(self.hands(f, state))
        return q


def smooth01(a, b, x):
    if b == a:
        return 1.0 if x >= b else 0.0
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def bake_performance(perf, frames):
    rig = perf.rig
    P.prep(rig)
    for f in frames:
        P.apply(rig, perf.pose(f), f)


def bake_frames():
    fr = set(range(1, N_FRAMES + 1, 2))
    fr |= set(range(F_FLASH - 4, F_SHOT + 30))            # sparo e rinculo frame per frame
    fr |= set(range(F_B_FALL - 2, F_B_GROUND + 14))       # caduta
    fr |= set(range(T(880), T(1200)))                     # mano che trema, sguardi rapidi
    return sorted(fr)


# ------------------------------------------------------------------ espressioni
def expressions(a_act, b_act):
    E = cast.set_expr
    # straniero: occhi socchiusi, sopracciglia basse, bocca serrata; si stringono nel montaggio
    for f, sl, bd, mc in ((1, 0.55, 0.45, 0.25), (T(600), 0.6, 0.5, 0.3), (T(1033), 0.62, 0.55, 0.35),
                          (T(1190), 0.85, 0.7, 0.45), (F_SHOT, 0.9, 0.75, 0.6), (F_SHOT + 12, 0.6, 0.5, 0.3)):
        E(a_act, {"eye-left-slit": sl, "eye-right-slit": sl, "eyebrows-left-down": bd, "eyebrows-right-down": bd,
                  "mouth-compression": mc}, f)
    # battito di ciglia dello straniero (lento, uno solo: chi non sbatte le palpebre fa paura)
    for f, v in ((T(466), 0.0), (T(466) + 2, 1.0), (T(466) + 4, 1.0), (T(466) + 7, 0.0)):
        E(a_act, {"eye-left-closure": v, "eye-right-closure": v}, f)
    # bandito: preoccupazione crescente
    for f, iu, ou, md, nd in ((1, 0.2, 0.1, 0.1, 0.0), (T(601), 0.35, 0.2, 0.15, 0.1), (T(840), 0.7, 0.35, 0.3, 0.4),
                              (T(1033), 0.8, 0.4, 0.35, 0.5), (T(1190), 1.0, 0.55, 0.45, 0.7), (F_SHOT + 60, 1.0, 0.7, 0.5, 0.2)):
        E(b_act, {"eyebrows-left-inner-up": iu, "eyebrows-right-inner-up": iu,
                  "eye-left-opened-up": ou, "eye-right-opened-up": ou, "mouth-depression": md,
                  "nose-left-dilatation": nd, "nose-right-dilatation": nd}, f)
    # il bandito sbatte le palpebre spesso
    for fb in (630, 690, 745, 800, 1060, 1140):
        for df, v in ((0, 0.0), (2, 1.0), (3, 1.0), (5, 0.0)):
            E(b_act, {"eye-left-closure": v, "eye-right-closure": v}, T(fb) + df)
    # colpito: bocca che si apre, occhi che si chiudono a metà nella caduta
    for f, mo, cl in ((F_B_FALL - 4, 0.0, 0.0), (F_B_FALL + 4, 0.5, 0.2), (F_B_GROUND + 4, 0.35, 0.65)):
        E(b_act, {"mouth-open": mo, "eye-left-closure": cl, "eye-right-closure": cl}, f)


# ------------------------------------------------------------------ caduta del bandito
def fall_keys(b_act):
    rig = b_act.rig
    base_z = rig.location.z
    keys = [(1, 0.0, 0.0), (F_B_FALL, 0.0, 0.0), (F_B_FALL + 4, -3.0, -0.03), (F_B_FALL + 9, -16.0, -0.10),
            (F_B_FALL + 14, -46.0, -0.12), (F_B_GROUND - 1, -86.0, 0.02), (F_B_GROUND, -92.0, 0.11),
            (F_B_GROUND + 3, -88.5, 0.13), (F_B_GROUND + 6, -92.0, 0.11)]
    for f, deg, dz in keys:
        rig.rotation_euler.x = math.radians(deg)
        rig.location.z = base_z + dz
        rig.keyframe_insert("rotation_euler", index=0, frame=f)
        rig.keyframe_insert("location", index=2, frame=f)


def flying_hat(b_act, col):
    """Copia libera del cappello che parte dalla testa al frame F_HAT e vola via."""
    sc = bpy.context.scene
    sc.frame_set(F_HAT)
    parts = [o for o in b_act.col.objects if o.name.startswith(f"{b_act.name}_cappello") or
             o.name.startswith(f"{b_act.name}_nastro")]
    crown = b_act.parts["cappello"]
    Mc = crown.matrix_world.copy()
    M0 = Matrix.Translation(Mc.translation) @ Mc.to_quaternion().to_matrix().to_4x4()
    E = bpy.data.objects.new("cappello_volante", None)
    col.objects.link(E)
    E.matrix_world = M0
    bpy.context.view_layer.update()
    copies = []
    for p in parts:
        c = p.copy()
        col.objects.link(c)
        mw = p.matrix_world.copy()
        c.parent = None
        c.parent_type = "OBJECT"
        c.matrix_world = mw
        c.parent = E
        c.matrix_parent_inverse = E.matrix_world.inverted()
        c.animation_data_clear()
        copies.append(c)
        vis_keys(p, [(1, F_HAT - 1)])
    for c in copies:
        vis_keys(c, [(F_HAT, N_FRAMES)])
    # volo balistico: su e indietro (+X), con rotazione; atterra e scivola
    p0 = M0.translation.copy()
    e0 = M0.to_euler("XYZ")
    E.rotation_mode = "XYZ"
    g = 9.81
    v = Vector((2.6, -0.4, 2.2))
    land = 0.05
    t_land = (v.z + math.sqrt(v.z * v.z + 2 * g * (p0.z - land))) / g
    f_land = F_HAT + int(round(t_land * FPS))
    for f in range(F_HAT, f_land + 1):
        t = (f - F_HAT) / FPS
        E.location = p0 + v * t + Vector((0, 0, -0.5 * g * t * t))
        k = t / t_land
        E.rotation_euler = Euler((e0.x * (1 - k), e0.y * (1 - k) - 2 * math.pi * k, e0.z + 0.6 * k))
        E.keyframe_insert("location", frame=f)
        E.keyframe_insert("rotation_euler", frame=f)
    pl = E.location.copy()
    el = Euler((0.0, -2.0 * math.pi, e0.z + 0.6))
    for i, (df, dx, rz, tilt) in enumerate(((0, 0, 0, 0.0), (4, 0.18, 0.15, 0.2), (9, 0.32, 0.3, -0.1),
                                             (16, 0.4, 0.4, 0.05), (26, 0.43, 0.45, 0.0))):
        f = f_land + df
        E.location = pl + Vector((dx, -0.05 * dx, land - pl.z))
        E.rotation_euler = Euler((tilt, el.y, el.z + rz))
        E.keyframe_insert("location", frame=f)
        E.keyframe_insert("rotation_euler", frame=f)
    return E, f_land


# ------------------------------------------------------------------ FX 3D
def muzzle_fx(a_act, col):
    sc = bpy.context.scene
    gun = a_act.parts["revolver_mano"]
    # vampa: stella a 9 punte + cono, emissiva, contornata dalla china
    bm = bmesh.new()
    rng = __import__("random").Random(9)
    pts = []
    for i in range(18):
        a = 2 * math.pi * i / 18
        r = (0.16 + 0.1 * rng.random()) if i % 2 == 0 else 0.045
        pts.append(bm.verts.new((0.0, r * math.cos(a), r * math.sin(a))))
    c0 = bm.verts.new((0.0, 0, 0))
    for i in range(18):
        bm.faces.new((c0, pts[i], pts[(i + 1) % 18]))
    tip = bm.verts.new((0.34, 0, 0))
    ring = [bm.verts.new((0.02, 0.05 * math.cos(2 * math.pi * i / 10), 0.05 * math.sin(2 * math.pi * i / 10)))
            for i in range(10)]
    for i in range(10):
        bm.faces.new((ring[i], ring[(i + 1) % 10], tip))
    me = bpy.data.meshes.new("vampa")
    bm.to_mesh(me)
    bm.free()
    flash = bpy.data.objects.new("vampa", me)
    col.objects.link(flash)
    me.materials.append(C.flat_emission("VAMPA", "#fffbe8", 6.0))
    flash.visible_shadow = False
    flash.parent = gun
    flash.location = cast.MUZZLE_LOCAL
    vis_keys(flash, [(F_SHOT, F_SHOT + 1)])
    # luce della vampa
    L = bpy.data.objects.new("luce_vampa", bpy.data.lights.new("luce_vampa", "POINT"))
    col.objects.link(L)
    L.parent = gun
    L.location = cast.MUZZLE_LOCAL + Vector((0.05, 0, 0))
    L.data.color = C.hexrgb("#fff1c4")[:3]
    L.data.use_shadow = False
    for f, e in ((1, 0.0), (F_SHOT - 1, 0.0), (F_SHOT, 350.0), (F_SHOT + 1, 180.0), (F_SHOT + 2, 0.0)):
        L.data.energy = e
        L.data.keyframe_insert("energy", frame=f)
    set_interp(L.data, "CONSTANT")
    # fumo: sbuffi che escono dalla volata, si gonfiano, salgono e svaniscono
    sc.frame_set(F_SHOT)
    bpy.context.view_layer.update()
    mw = gun.matrix_world
    muzzle = mw @ cast.MUZZLE_LOCAL
    fwd = (mw.to_3x3() @ Vector((1, 0, 0))).normalized()
    smoke = fade_material("FUMO", "#e9e6e0")
    rng = __import__("random").Random(21)
    for i in range(14):
        o = puff_mesh(f"fumo_{i}", col, smoke, r=1.0, seed=i)
        f0 = F_SHOT + (i // 4)
        life = 40 + rng.randint(0, 22)
        d = fwd * rng.uniform(0.25, 1.1) + Vector((rng.uniform(-0.15, 0.15), rng.uniform(-0.2, 0.2), rng.uniform(0.05, 0.35)))
        for k in range(0, life + 1, 3):
            u = k / life
            f = f0 + k
            ease = 1 - (1 - min(1.0, k / 8.0)) ** 3
            o.location = muzzle + d * ease + Vector((0.0, 0.0, 0.25 * u * u)) + fwd * 0.12 * u
            s = 0.02 + (0.05 + 0.03 * rng.random()) * ease + 0.07 * u
            o.scale = (s, s * 0.85, s * 0.9)
            o.color = (1, 1, 1, max(0.0, 0.85 * (1 - u) ** 1.6))
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("scale", frame=f)
            o.keyframe_insert("color", frame=f)
        vis_keys(o, [(f0, f0 + life)])


def dust_burst(col, center, f0, n=10, seed=3):
    dust = bpy.data.materials.get("POLVERE") or fade_material("POLVERE", "#d8c29c")
    rng = __import__("random").Random(seed)
    for i in range(n):
        o = puff_mesh(f"polvere_{seed}_{i}", col, dust, r=1.0, seed=i + 40)
        a = rng.uniform(0, 2 * math.pi)
        d = Vector((math.cos(a) * rng.uniform(0.4, 1.3), math.sin(a) * rng.uniform(0.3, 0.9), rng.uniform(0.1, 0.5)))
        life = rng.randint(30, 48)
        for k in range(0, life + 1, 3):
            u = k / life
            ease = 1 - (1 - min(1.0, k / 10.0)) ** 3
            o.location = Vector(center) + d * ease + Vector((0, 0, 0.2 * u))
            s = 0.1 + 0.3 * ease + 0.15 * u
            o.scale = (s, s, s * 0.7)
            o.color = (1, 1, 1, max(0.0, 0.8 * (1 - u) ** 1.4))
            o.keyframe_insert("location", frame=f0 + k)
            o.keyframe_insert("scale", frame=f0 + k)
            o.keyframe_insert("color", frame=f0 + k)
        vis_keys(o, [(f0, f0 + life)])


def sweat_drop(b_act, col, f_start=T(690), f_end=T(800)):
    """Goccia di sudore che scivola dalla tempia lungo la guancia (raycast sulla pelle del bandito)."""
    sc = bpy.context.scene
    sc.frame_set(f_start)
    dg = bpy.context.evaluated_depsgraph_get()
    rig = b_act.rig
    head = rig.pose.bones["head"]
    em = cast.eyes_mid(b_act, f_start)
    mw3 = rig.matrix_world.to_3x3()
    fwd = (mw3 @ Vector((0, -1, 0))).normalized()
    right = (mw3 @ Vector((-1, 0, 0))).normalized()   # la destra del bandito
    up = Vector((0, 0, 1))
    body = b_act.body
    path = []
    for i in range(12):
        u = i / 11
        side = 0.064 + 0.006 * math.sin(u * 2.4)
        p = em + right * side + up * (0.036 - 0.1 * u) + fwd * 0.3
        ok, loc, nrm, idx, obj, _ = sc.ray_cast(dg, p, -fwd)
        if ok and obj and obj.name == body.name:
            path.append((loc + nrm * 0.0025, nrm))
    if len(path) < 4:
        print("WARN goccia: pochi punti", len(path))
        return None
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=1.0)
    for v in bm.verts:
        z = v.co.z
        k = (1.0 - z) * 0.5
        v.co.x *= 0.55 + 0.45 * k
        v.co.y *= 0.55 + 0.45 * k
        if z > 0:
            v.co.z = z * 1.6
    me = bpy.data.meshes.new("goccia")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new("goccia", me)
    col.objects.link(o)
    me.materials.append(C.toon_material("SUDORE", "#ffffff", "#cfd8de", "#6d7a84", mid_t=0.2, light_t=0.75, tone=0.0))
    o.scale = (0.0032, 0.0032, 0.0032)
    o.matrix_world = Matrix.Identity(4)
    bpy.context.view_layer.update()
    A.parent_to_bone(o, rig, "head")
    nrm = path[len(path) // 2][1]
    rot = nrm.to_track_quat("Y", "Z").to_euler()
    o.rotation_euler = rot
    o.scale = (0.0034, 0.0026, 0.0034)
    n = len(path)
    for i, (loc, _) in enumerate(path):
        u = i / (n - 1)
        f = f_start + int(round((u ** 1.6) * (f_end - f_start)))
        o.location = loc
        o.keyframe_insert("location", frame=f)
    vis_keys(o, [(f_start - 1, F_FLASH - 1)])
    return o


# ------------------------------------------------------------------ vento sulle falde, rotolacampo
def wind(acts, col):
    tex = bpy.data.textures.new("vento_nuvole", "CLOUDS")
    tex.noise_scale = 0.32
    tex.noise_depth = 1
    drv = bpy.data.objects.new("vento_campo", None)
    col.objects.link(drv)
    for f in range(1, N_FRAMES + 2, 12):
        gust = 1.0 + 2.2 * smooth01(T(255), T(285), f) * (1 - smooth01(T(345), T(380), f))
        drv.location = (0.35 * math.sin(f * 0.01), -0.04 * f * (1 + 0.5 * gust), 0.02 * math.sin(f * 0.03))
        drv.keyframe_insert("location", frame=f)
    for a in acts:
        sk = a.parts["falde"]
        d1 = sk.modifiers.new("Vento", "DISPLACE")
        d1.texture = tex
        d1.texture_coords = "OBJECT"
        d1.texture_coords_object = drv
        d1.vertex_group = "vento"
        d1.direction = "NORMAL"
        d1.mid_level = 0.5
        d2 = sk.modifiers.new("Vento_spinta", "DISPLACE")
        d2.vertex_group = "vento"
        d2.direction = "Y"
        d2.space = "GLOBAL"
        d2.mid_level = 0.0
        for f, s1, s2 in ((1, 0.035, -0.03), (T(250), 0.035, -0.03), (T(275), 0.09, -0.14), (T(350), 0.08, -0.12),
                          (T(380), 0.035, -0.035), (T(1033), 0.045, -0.04), (T(1200), 0.05, -0.05),
                          (N_FRAMES, 0.035, -0.03)):
            d1.strength, d2.strength = s1, s2
            sk.keyframe_insert('modifiers["Vento"].strength', frame=f)
            sk.keyframe_insert('modifiers["Vento_spinta"].strength', frame=f)
    return drv


def roll_tumbleweed(o, r, path, f0, f1, hops=4, hop_h=0.35):
    """Rotola da path[0] a path[1] tra f0 e f1, con piccoli rimbalzi."""
    p0, p1 = Vector(path[0]), Vector(path[1])
    d = p1 - p0
    L = d.length
    axis = Vector((0, 0, 1)).cross(d.normalized()).normalized()
    o.rotation_mode = "QUATERNION"
    for f in range(f0, f1 + 1, 2):
        u = (f - f0) / (f1 - f0)
        ph = (u * hops) % 1.0
        z = r + hop_h * 4 * ph * (1 - ph) * (1 - 0.4 * u)
        o.location = p0 + d * u + Vector((0, 0, z))
        o.rotation_quaternion = Quaternion(axis, L * u / r)
        o.keyframe_insert("location", frame=f)
        o.keyframe_insert("rotation_quaternion", frame=f)
    vis_keys(o, [(f0, f1)])


# ------------------------------------------------------------------ camere
class Cams:
    def __init__(self, col):
        self.col = col
        self.cams = {}

    def make(self, name, lens, loc, tgt, fstop=None, focus=None, clip_end=6000.0):
        cd = bpy.data.cameras.new(name)
        cd.lens = lens
        cd.sensor_width = 36.0
        cd.clip_start = 0.02 if lens > 60 else 0.08
        cd.clip_end = clip_end
        o = bpy.data.objects.new(name, cd)
        self.col.objects.link(o)
        o.location = loc
        look_at(o, tgt)
        if fstop:
            cd.dof.use_dof = True
            cd.dof.aperture_fstop = fstop
            if focus is not None:
                if isinstance(focus, bpy.types.Object):
                    cd.dof.focus_object = focus
                else:
                    cd.dof.focus_distance = focus
        self.cams[name] = o
        return o


def cam_dir(az_deg, el_deg=0.0):
    """direzione da azimut (0 = +X, positivo verso +Y) ed elevazione, in gradi"""
    a, e = math.radians(az_deg), math.radians(el_deg)
    return Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))


def key_cam(o, f, loc, tgt, lens=None):
    o.location = loc
    look_at(o, tgt)
    o.keyframe_insert("location", frame=f)
    o.keyframe_insert("rotation_euler", frame=f)
    if lens:
        o.data.lens = lens
        o.data.keyframe_insert("lens", frame=f)


def focus_empty(name, rig, bone, col):
    e = bpy.data.objects.new(name, None)
    col.objects.link(e)
    e.parent = rig
    e.parent_type = "BONE"
    e.parent_bone = bone
    e.location = (0, -rig.data.bones[bone].length, 0)
    return e


def shake(o, f0, f1, amp, seed=0):
    """Scossone della camera allo sparo (delta_location, decresce in f1-f0 frame)."""
    o.delta_location = (0, 0, 0)
    o.keyframe_insert("delta_location", frame=f0 - 1)
    for f in range(f0, f1 + 1):
        k = amp * (1 - (f - f0) / max(1, f1 - f0)) ** 2
        o.delta_location = Vector((n1(f, seed + 1, 0.9), n1(f, seed + 2, 0.9), n1(f, seed + 3, 0.9))) * k
        o.keyframe_insert("delta_location", frame=f)
    o.delta_location = (0, 0, 0)
    o.keyframe_insert("delta_location", frame=f1 + 1)


# ------------------------------------------------------------------ costruzione
def main(out_blend=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.enable_addons()
    sc = bpy.context.scene
    C.setup_render(samples=8)
    sc.frame_start, sc.frame_end = 1, N_FRAMES
    sc.render.fps = FPS
    sc.render.resolution_x, sc.render.resolution_y = 1920, 816
    sc.render.filepath = str(ROOT / "render" / "####")
    try:
        sc.eevee.shadow_resolution_scale = 1.0
    except Exception:  # noqa: BLE001
        pass
    sc.render.film_transparent = False

    # colori dei materiali toon esatti: la post legge la luminanza come valore di tavola
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    S = set_desert.build()
    col_act = C.collection("ATTORI")
    col_fx = C.collection("FX")
    col_cam = C.collection("CAMERE")
    a = cast.build("straniero", col_act)
    b = cast.build("bandito", col_act)
    A.place(a, POS_A, -90)   # guarda +X
    A.place(b, POS_B, 90)    # guarda -X
    bpy.context.view_layer.update()

    # niente sassi o cactus addosso alle camere (la china in primo piano sarebbe enorme)
    keep_out = [Vector((0, -26)), Vector((0, -22)), Vector((-10.6, -0.8)), Vector((10.6, 0.8)), Vector((0, -55)),
                Vector((1, -19)), Vector((-13.2, -1.6))]
    for o in list(S["props"]):
        if o.name.startswith(("sasso", "ciuffo", "sassolino")) and any((o.location.xy - k).length < 6.0 for k in keep_out):
            bpy.data.objects.remove(o, do_unlink=True)

    # --- recitazione
    pa, pb = Perf(a, "A"), Perf(b, "B")
    frames = bake_frames()
    bake_performance(pa, frames)
    bake_performance(pb, frames)
    expressions(a, b)
    fall_keys(b)
    print("recitazione: frame chiave", len(frames), flush=True)

    # --- revolver in mano allo straniero: compare con il lampo, la fondina resta vuota
    cast.hand_gun_attach(a, F_SHOT, (0.0, -1.0, -0.012))
    vis_keys(a.parts["revolver_mano"], [(F_FLASH, N_FRAMES)])
    vis_keys(a.parts["revolver_fondina"], [(1, F_FLASH - 1)])
    vis_keys(b.parts["revolver_mano"], [])

    # --- FX
    muzzle_fx(a, col_fx)
    hat, f_land = flying_hat(b, col_fx)
    sc.frame_set(F_B_GROUND)
    hips = b.rig.matrix_world @ b.rig.pose.bones["spine03"].head
    dust_burst(col_fx, (hips.x, hips.y, 0.05), F_B_GROUND - 1, n=10, seed=3)
    dust_burst(col_fx, (hat.location.x, hat.location.y, 0.03), f_land, n=4, seed=5)
    sweat_drop(b, col_fx)
    wind([a, b], col_fx)
    tw = S["tumbleweeds"]
    roll_tumbleweed(tw[0], 0.38, ((1.5, 16.0, 0), (3.0, -14.0, 0)), T(268), T(356), hops=6)
    roll_tumbleweed(tw[1], 0.46, ((14.0, 10.0, 0), (12.5, -12.0, 0)), T(1340), T(1340) + 190, hops=6, hop_h=0.25)

    # --- camere e marker
    cams = Cams(col_cam)
    sc.frame_set(T(450))
    eA = cast.eyes_mid(a, T(450))
    eB = cast.eyes_mid(b, T(700))
    fA = focus_empty("fuoco_A", a.rig, "eye.L", col_cam)
    fB = focus_empty("fuoco_B", b.rig, "eye.L", col_cam)
    sc.frame_set(T(960))
    hand = a.rig.matrix_world @ a.rig.pose.bones["wrist.R"].tail
    hand_b = b.rig.matrix_world @ b.rig.pose.bones["wrist.R"].tail
    sc.frame_set(F_SHOT)
    gun_w = a.parts["revolver_mano"].matrix_world @ cast.MUZZLE_LOCAL
    sc.frame_set(1)

    c0 = cams.make("CAM_S0", 45, (0, -58, 2.2), (0, 0, 13))
    key_cam(c0, 1, (0.0, -58.0, 2.2), (0, 0, 13.0))
    key_cam(c0, T(30), (0.0, -57.6, 2.2), (0, 0, 12.0))
    key_cam(c0, T(105), (0.0, -54.0, 1.9), (0, 0, 1.6))
    key_cam(c0, T(120), (0.0, -53.6, 1.9), (0, 0, 1.5))
    c1 = cams.make("CAM_S1", 28, (0, -26, 1.0), (0, 0, 3.0))
    key_cam(c1, T(121), (0.0, -26.0, 1.0), (0, 0, 3.0))
    key_cam(c1, T(264), (0.0, -22.5, 1.0), (0, 0, 3.0))
    c1b = cams.make("CAM_S1b", 35, (-13.2, -1.6, 0.28), (9.0, 0.4, 0.9))
    key_cam(c1b, T(265), (-13.35, -1.65, 0.27), (9.0, 0.45, 0.9))
    key_cam(c1b, T(360), (-12.95, -1.55, 0.29), (9.0, 0.45, 0.9))
    c2 = cams.make("CAM_S2", 135, eA + Vector((1.05, 0, 0.004)), eA, fstop=2.8, focus=fA)
    key_cam(c2, T(361), eA + Vector((0.78, 0.0, 0.004)), eA + Vector((0, 0, -0.004)))
    key_cam(c2, T(600), eA + Vector((0.60, 0.0, 0.004)), eA + Vector((0, 0, -0.004)))
    c3 = cams.make("CAM_S3", 135, eB + Vector((-1.0, 0, 0.0)), eB, fstop=2.8, focus=fB)
    key_cam(c3, T(601), eB + Vector((-0.78, 0.0, 0.0)), eB + Vector((0, 0, -0.012)))
    key_cam(c3, T(840), eB + Vector((-0.60, 0.0, 0.0)), eB + Vector((0, 0, -0.012)))
    # dietro la mano, guardando verso il bandito: la mano a sinistra, lui piccolo a destra
    l0, l1 = hand + Vector((-0.95, -0.30, -0.05)), hand + Vector((-0.72, -0.25, -0.05))
    c4 = cams.make("CAM_S4", 45, l0, l0 + cam_dir(10, 0.6) * 5, fstop=5.6)
    c4.data.dof.focus_distance = 0.9
    key_cam(c4, T(841), l0, l0 + cam_dir(10, 0.6) * 5)
    key_cam(c4, T(1032), l1, l1 + cam_dir(11.5, 0.6) * 5)
    m_a = cams.make("CAM_M_occhiA", 150, eA + Vector((0.56, 0, 0.003)), eA, fstop=2.8, focus=fA)
    m_b = cams.make("CAM_M_occhiB", 150, eB + Vector((-0.56, 0, 0.0)), eB + Vector((0, 0, -0.01)), fstop=2.8, focus=fB)
    lm = hand + Vector((-0.6, -0.22, -0.05))
    m_h = cams.make("CAM_M_mano", 60, lm, lm + cam_dir(14, 0.3) * 5, fstop=4.0)
    m_h.data.dof.focus_distance = 0.62
    # la mano del bandito, speculare: da dietro il suo fianco destro, verso lo straniero
    lb = hand_b + Vector((0.6, 0.22, -0.05))
    m_hb = cams.make("CAM_M_manoB", 60, lb, lb + cam_dir(194, 0.3) * 5, fstop=4.0)
    m_hb.data.dof.focus_distance = 0.62
    for cam, lens0, lens1 in ((m_a, 140, 180), (m_b, 140, 180), (m_h, 55, 72), (m_hb, 55, 72)):
        cam.data.lens = lens0
        cam.data.keyframe_insert("lens", frame=SR["S5"][0])
        cam.data.lens = lens1
        cam.data.keyframe_insert("lens", frame=SR["S5"][1])
    # quasi sulla linea di tiro, dal fianco sinistro dello straniero: il volto resta accanto alla pistola
    c7 = cams.make("CAM_S7", 35, gun_w + Vector((1.9, 0.45, -0.05)), gun_w + Vector((-0.45, 0.05, 0.08)), fstop=5.6)
    c7.data.dof.focus_distance = 2.2
    key_cam(c7, T(1207), gun_w + Vector((1.9, 0.45, -0.05)), gun_w + Vector((-0.45, 0.05, 0.08)))
    key_cam(c7, T(1272), gun_w + Vector((2.15, 0.5, -0.06)), gun_w + Vector((-0.45, 0.05, 0.07)))
    shake(c7, F_SHOT, F_SHOT + 10, 0.05, seed=7)
    c8 = cams.make("CAM_S8", 26, (1.0, -18.5, 0.5), (1.2, 0.0, 1.3))
    key_cam(c8, T(1273), (1.0, -18.3, 0.5), (1.2, 0.0, 1.3))
    key_cam(c8, T(1380), (1.0, -20.3, 0.56), (1.2, 0.0, 1.35))

    sched = [(1, c0), (SR["S1"][0], c1), (SR["S1b"][0], c1b), (SR["S2"][0], c2), (SR["S3"][0], c3), (SR["S4"][0], c4)]
    mcam = {"occhiA": m_a, "occhiB": m_b, "manoA": m_h, "manoB": m_hb}
    for i, f in enumerate(MONTAGE_CUTS):
        sched.append((f, mcam[montage_shot(i)]))
    sched += [(F_FLASH, c7), (F_SHOT, c7), (SR["S8"][0], c8)]
    for f, cam in sched:
        mk = sc.timeline_markers.new(f"{cam.name}_{f}", frame=f)
        mk.camera = cam
    sc.camera = c0

    # --- luce chiave sui volti (solo attori), accesa a camera stretta
    key = bpy.data.objects.new("Luce_chiave", bpy.data.lights.new("Luce_chiave", "SUN"))
    col_act.objects.link(key)
    key.data.use_shadow = False
    key.data.color = C.hexrgb("#fff4e4")[:3]
    key.light_linking.receiver_collection = col_act
    key.rotation_mode = "XYZ"
    sun_dir = Vector((0.0, -math.cos(set_desert.SUN_ELEV), -math.sin(set_desert.SUN_ELEV)))
    plan = {  # frame: (energia, direzione della luce)
        1: (0.0, sun_dir), SR["S2"][0]: (1.0, Vector((-0.75, 0.25, -0.55))), SR["S3"][0]: (1.0, Vector((0.8, 0.3, -0.5))),
        SR["S4"][0]: (0.9, Vector((0.4, 0.8, -0.45))), F_FLASH: (1.2, Vector((-0.6, 0.6, -0.4))), SR["S8"][0]: (0.0, sun_dir),
    }
    for i, fcut in enumerate(MONTAGE_CUTS):
        c = mcam[montage_shot(i)]
        plan[fcut] = {m_a: (1.05, Vector((-0.75, 0.25, -0.55))), m_b: (1.0, Vector((0.8, 0.3, -0.5))),
                      m_h: (0.9, Vector((0.4, 0.8, -0.45))), m_hb: (0.9, Vector((-0.4, -0.8, -0.45)))}[c]
    for f in sorted(plan):
        e, d = plan[f]
        key.data.energy = e
        key.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler()
        key.data.keyframe_insert("energy", frame=f)
        key.keyframe_insert("rotation_euler", frame=f)
    set_interp(key, "CONSTANT")
    set_interp(key.data, "CONSTANT")

    # --- materiali toon: (1) niente retino nello shader, lo fa la post a 45° alla risoluzione finale;
    # (2) l'ingresso Normal del gruppo, se lasciato libero, vale (0,0,0) e spegne la luce diretta:
    #     gli colleghiamo la normale di shading vera (sole e luce chiave tornano a contare)
    for m in bpy.data.materials:
        if not m.node_tree:
            continue
        for n in list(m.node_tree.nodes):
            if n.type == "GROUP" and n.node_tree and "ToneStrength" in n.inputs:
                n.inputs["ToneStrength"].default_value = 0.0
                if "Normal" in n.inputs and not n.inputs["Normal"].is_linked:
                    geo = m.node_tree.nodes.new("ShaderNodeNewGeometry")
                    m.node_tree.links.new(geo.outputs["Normal"], n.inputs["Normal"])

    # --- china: tutta la scena tranne il terreno
    S["ground"].lineart.usage = "EXCLUDE"
    gp, lmod = C.setup_lineart(None, thickness=0.002, crease_deg=140)
    rad = {}
    for f, cam in sched:
        d = {c0: 55, c1: 24, c1b: 8, c2: 0.7, c3: 0.7, c4: 1.0, m_a: 0.56, m_b: 0.56, m_h: 0.6, m_hb: 0.6,
             c7: 2.2, c8: 19}[cam]
        lens = cam.data.lens if cam not in (m_a, m_b, m_h, m_hb) else {m_a: 160, m_b: 160, m_h: 63, m_hb: 63}[cam]
        rad[f] = C.line_radius_for(lens, d)
    for f in sorted(rad):
        lmod.radius = rad[f]
        gp.keyframe_insert('modifiers["LineArt"].radius', frame=f)
    set_interp(gp, "CONSTANT")
    for c in (c0, c1, c1b, c2, c3, c4, c7, c8, m_a, m_b, m_h, m_hb):
        set_interp(c.data, "LINEAR", "lens")

    # Simplify: corpi a suddivisione 1 nelle inquadrature larghe, 2 nei primi piani
    sc.render.use_simplify = True
    sc.render.simplify_subdivision = 2
    for f, cam in sched:
        sc.render.simplify_subdivision_render = 1 if cam in (c0, c1, c1b, c8) else 2
        sc.keyframe_insert('render.simplify_subdivision_render', frame=f)
    set_interp(sc, "CONSTANT")

    sc.frame_set(1)
    out_blend = out_blend or str(ROOT / "duello.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    print("salvato", out_blend, flush=True)
    return {"a": a, "b": b, "set": S, "cams": cams.cams, "sched": sched}


if __name__ == "__main__":
    main()
