"""Posa e animazione procedurale: rotazioni analitiche dalle matrici di riposo (niente update per-osso)."""
import math

import bpy
from mathutils import Quaternion, Vector

ARM_CHAIN = ["clavicle", "shoulder01", "upperarm01", "upperarm02", "lowerarm01", "lowerarm02", "wrist"]


def _rest_rot(rig, bone):
    return rig.data.bones[bone].matrix_local.to_3x3().to_quaternion()


def _rest_dir(rig, bone):
    b = rig.data.bones[bone]
    return (b.tail_local - b.head_local).normalized()


def to_local(rig, bone, q_arm):
    """Rotazione delta in spazio armatura -> quaternione basis nello spazio locale di riposo dell'osso."""
    R = _rest_rot(rig, bone)
    return R.inverted() @ q_arm @ R


def axis_rot(axis, deg):
    return Quaternion(Vector(axis).normalized(), math.radians(deg))


def solve_chain(rig, items, parent_delta=None):
    """items: [(bone, desired_dir_arm | None, extra_q_arm | None)]. Ritorna {bone: q_local}.

    Ogni osso eredita la rotazione delta accumulata del genitore (P). Se desired_dir è dato, l'osso
    viene orientato in quella direzione (spazio armatura, modello a riposo che guarda -Y).
    """
    P = parent_delta or Quaternion()
    out = {}
    for bone, desired, extra in items:
        cur = P @ _rest_dir(rig, bone)
        D = P.copy()
        if desired is not None:
            D = cur.rotation_difference(Vector(desired).normalized()) @ P
        if extra is not None:
            D = extra @ D
        out[bone] = to_local(rig, bone, P.inverted() @ D)
        P = D
    return out, P


def prep(rig):
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = Quaternion()
        pb.location = (0, 0, 0)


def apply(rig, qmap, frame=None):
    for b, q in qmap.items():
        pb = rig.pose.bones[b]
        pb.rotation_quaternion = q
        if frame is not None:
            pb.keyframe_insert("rotation_quaternion", frame=frame)


def arm_pose(rig, side, upper_dir, fore_dir, wrist_extra=None, spine_delta=None):
    s = side
    items = [(f"upperarm01.{s}", upper_dir, None), (f"upperarm02.{s}", None, None),
             (f"lowerarm01.{s}", fore_dir, None), (f"lowerarm02.{s}", None, None),
             (f"wrist.{s}", None, wrist_extra)]
    q, _ = solve_chain(rig, items, spine_delta)
    return q


def relaxed_arms(rig, swing_l=0.0, swing_r=0.0, bend=18.0, out=0.1, spine_delta=None):
    """Braccia lungo i fianchi. swing in gradi (+ = in avanti, verso -Y del modello)."""
    res = {}
    for s, sw, sx in (("L", swing_l, 1), ("R", swing_r, -1)):
        a = math.radians(sw)
        up = Vector((sx * out, -math.sin(a), -math.cos(a)))
        b = math.radians(sw + bend)
        fo = Vector((sx * out * 0.5, -math.sin(b), -math.cos(b)))
        res.update(arm_pose(rig, s, up, fo, spine_delta=spine_delta))
    return res


def finger_curl(rig, side, amount=0.35):
    """Dita leggermente piegate (mano rilassata)."""
    res = {}
    for f in range(1, 6):
        for seg in range(1, 4):
            name = f"finger{f}-{seg}.{side}"
            if name not in rig.data.bones:
                continue
            b = rig.data.bones[name]
            # piega attorno all'asse X locale dell'osso
            deg = (40 if seg > 1 else 18) * amount * (0.6 if f == 1 else 1.0)
            res[name] = Quaternion((1, 0, 0), math.radians(deg))
    return res


def rest_pose(act, frame=None):
    rig = act.rig
    prep(rig)
    q = relaxed_arms(rig)
    q.update(finger_curl(rig, "L"))
    q.update(finger_curl(rig, "R"))
    apply(rig, q, frame)
    bpy.context.view_layer.update()
    return q
