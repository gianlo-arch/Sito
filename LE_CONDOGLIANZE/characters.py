"""
Characters: anatomical base, identity morphs, armature, expression shape keys.

The body starts from the MakeHuman HM08 base mesh (CC0). Every identity is a
weighted sum of morph targets; clothing volumes come from the same mesh's helper
geometry so wardrobe always follows the anatomy.
"""
import gzip, json, functools
import numpy as np
import bpy
from mathutils import Matrix, Vector
from config import MPFB

BODY = (0, 13380); TONGUE = (13380, 13606)
EYE_L, EYE_R = (14598, 14670), (14670, 14742)
LASH_L, LASH_R = (14742, 14867), (14867, 14992)
TEETH_LO, TEETH_UP = (14992, 15060), (15060, 15128)
TIGHTS, SKIRT, HAIRVOL = (15328, 18002), (18002, 18722), (18722, 19150)
NV = 19158

# ---------------------------------------------------------------- base data
@functools.lru_cache(None)
def base():
    """verts (metres, Z-up, facing -Y), quads, per-loop uv, face group ids"""
    v, vt, f, ft, g, groups, cur = [], [], [], [], [], [], 0
    for ln in open(MPFB / "3dobjs" / "base.obj"):
        p = ln.split()
        if not p: continue
        if p[0] == "v": v.append([float(x) for x in p[1:4]])
        elif p[0] == "vt": vt.append([float(x) for x in p[1:3]])
        elif p[0] == "g":
            n = p[-1]
            if n not in groups: groups.append(n)
            cur = groups.index(n)
        elif p[0] == "f":
            q = [x.split("/") for x in p[1:]]
            f.append([int(x[0]) - 1 for x in q]); ft.append([int(x[1]) - 1 for x in q]); g.append(cur)
    return np.array(v), np.array(vt), f, ft, np.array(g), groups

@functools.lru_cache(None)
def target(name):
    fn = MPFB / "targets" / (name + ".target.gz")
    idx, d = [], []
    for ln in gzip.open(fn, "rt"):
        if ln.startswith("#") or not ln.strip(): continue
        a = ln.split(); idx.append(int(a[0])); d.append([float(x) for x in a[1:4]])
    return np.array(idx, int), np.array(d, float).reshape(-1, 3)

def yup(v):                                   # MakeHuman dm Y-up -> metres Z-up, facing -Y
    return np.stack([v[..., 0], -v[..., 2], v[..., 1]], -1) * 0.1

def lerp3(x, names=("min", "average", "max")):
    lo, mid, hi = max(0, 1 - 2 * x), 1 - abs(2 * x - 1), max(0, 2 * x - 1)
    return {names[0]: lo, names[1]: mid, names[2]: hi}

def morph(spec):
    """spec: gender, age, muscle, weight, height, prop in 0..1 (age in years) + detail targets."""
    v = base()[0].copy()
    def add(n, w):
        if abs(w) < 1e-4: return
        i, d = target(n); v[i] += d * w
    g = spec["gender"]
    old = np.clip((spec["age"] - 25) / 65, 0, 1); ages = {"young": 1 - old, "old": old}
    mus, wei, hei = lerp3(spec.get("muscle", .5)), lerp3(spec.get("weight", .5)), spec.get("height", .5)
    for a, wa in ages.items():
        add(f"macrodetails/caucasian-{g}-{a}", wa)
        for m, wm in mus.items():
            for w, ww in wei.items():
                k = wa * wm * ww
                if k < 1e-4: continue
                add(f"macrodetails/universal-{g}-{a}-{m}muscle-{w}weight", k)
                h = "maxheight" if hei > .5 else "minheight"
                add(f"macrodetails/height/{g}-{a}-{m}muscle-{w}weight-{h}", k * abs(2 * hei - 1))
                p = spec.get("prop", .75); pn = "idealproportions" if p > .5 else "uncommonproportions"
                add(f"macrodetails/proportions/{g}-{a}-{m}muscle-{w}weight-{pn}", k * abs(2 * p - 1))
    r = np.random.default_rng(spec.get("asym", int(spec["age"] * 100 + spec.get("weight", .5) * 1000 + len(spec.get("detail", {})))))                   # nobody is symmetrical
    for n in ("brown-1", "brown-2", "eye-1", "eye-3", "eye-5", "eye-7", "jaw-1", "jaw-3", "mouth-1", "mouth-2", "nose-1", "nose-3", "cheek-1", "temple-1", "ear-1", "ear-3"): add(f"asym/asym-{n}-{'lr'[r.integers(2)]}", float(r.uniform(.12, .42)))
    for n, w in spec.get("detail", {}).items():
        if "/lr-" in n:
            add(n.replace("/lr-", "/l-"), w); add(n.replace("/lr-", "/r-"), w)
        else: add(n, w)
    out = yup(v); out[:, 2] -= out[19150:19158, 2].mean()          # stand on the ground plane
    return out

EXPR = ["eye-left-closure", "eye-right-closure", "eye-left-opened-up", "eye-right-opened-up", "eye-left-slit",
        "eye-right-slit", "eyebrows-left-down", "eyebrows-right-down", "eyebrows-left-extern-up",
        "eyebrows-right-extern-up", "eyebrows-left-inner-up", "eyebrows-right-inner-up", "eyebrows-left-up",
        "eyebrows-right-up", "mouth-compression", "mouth-corner-puller", "mouth-depression", "mouth-elevation",
        "mouth-eversion", "mouth-open", "mouth-part-later", "mouth-protusion", "mouth-pursing", "mouth-retraction",
        "mouth-upward-retraction", "mouth-parling", "mouth-depression-retraction", "neck-platysma",
        "nose-compression", "nose-left-elevation", "nose-right-elevation"]

# ---------------------------------------------------------------- meshes
def submesh(name, coords, vrange, faces=None, uv=True, extra=()):
    """Mesh object from a vertex range of the base mesh; returns object + original indices."""
    _, vt, F, FT, _, _ = base()
    lo, hi = vrange
    sel = [i for i, f in enumerate(F) if lo <= f[0] < hi] if faces is None else faces
    used = np.unique(np.concatenate([np.array(F[i]) for i in sel])); remap = -np.ones(NV, int); remap[used] = np.arange(len(used))
    me = bpy.data.meshes.new(name)
    me.from_pydata(coords[used].tolist(), [], [[int(remap[k]) for k in F[i]] for i in sel])
    if uv:
        l = me.uv_layers.new(name="UVMap")
        l.data.foreach_set("uv", np.array([vt[k] for i in sel for k in FT[i]], np.float32).ravel())
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool)); me.update()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    return ob, used

# ---------------------------------------------------------------- armature
@functools.lru_cache(None)
def rig_def():
    r = json.load(open(MPFB / "rigs/standard/rig.default.json"))
    w = json.load(open(MPFB / "rigs/standard/weights.default.json"))["weights"]
    vg = json.load(open(MPFB / "mesh_metadata/basemesh_vertex_groups.json"))
    return r, w, vg

def joint_pos(coords, d):
    _, _, vg = rig_def(); s = d["strategy"]
    if s == "CUBE":
        a, b = vg[d["cube_name"]][0]; return coords[a:b + 1].mean(0)
    if s == "VERTEX": return coords[d["vertex_index"]]
    if s in ("MEAN", "XYZ"):
        ix = d["vertex_indices"]
        if s == "XYZ": return np.array([coords[ix[0]][0], coords[ix[1]][1], coords[ix[2]][2]])
        return coords[ix].mean(0)
    raise ValueError(s)

SKIP = ("toe2", "toe3", "toe4", "toe5")

def build_armature(name, coords):
    r, _, _ = rig_def()
    arm = bpy.data.armatures.new(name); ob = bpy.data.objects.new(name, arm)
    bpy.context.scene.collection.objects.link(ob); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    for b, d in r.items():
        e = arm.edit_bones.new(b); e.head = joint_pos(coords, d["head"]); e.tail = joint_pos(coords, d["tail"])
        if (e.tail - e.head).length < 1e-4: e.tail = e.head + Vector((0, 0, .01))
        e.roll = d["roll"]
    for b, d in r.items():
        if d["parent"]: arm.edit_bones[b].parent = arm.edit_bones[d["parent"]]
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in ob.pose.bones: pb.rotation_mode = "QUATERNION"
    return ob

def bind(ob, used, armob, only=None, weights=None):
    """Vertex groups from the base weights; `weights` overrides with {bone: [(vi, w)]} in local indices."""
    remap = -np.ones(NV, int); remap[used] = np.arange(len(used))
    if weights is None:
        _, W, _ = rig_def()
        for b, lst in W.items():
            pairs = [(remap[i], w) for i, w in lst if remap[i] >= 0 and w > 1e-3]
            if not pairs: continue
            vg = ob.vertex_groups.new(name=b)
            for i, w in pairs: vg.add([int(i)], w, "REPLACE")
    m = ob.modifiers.new("Armature", "ARMATURE"); m.object = armob; m.use_deform_preserve_volume = False
    ob.parent = armob
    return ob

def add_expressions(ob, used, names=EXPR, scale=1.0):
    remap = -np.ones(NV, int); remap[used] = np.arange(len(used))
    n = len(ob.data.vertices); co = np.empty(n * 3, np.float32); ob.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    ob.shape_key_add(name="Basis")
    for e in names:
        i, d = target("expression/units/caucasian/" + e); k = remap[i]; ok = k >= 0
        if not ok.any(): continue
        c = co.copy(); c[k[ok]] += yup(d[ok]) * scale
        sk = ob.shape_key_add(name=e); sk.data.foreach_set("co", c.ravel().astype(np.float32)); sk.slider_min = -1; sk.slider_max = 2; sk.value = 0

def vgroup_verts(name):
    _, _, vg = rig_def(); return np.concatenate([np.arange(a, b + 1) for a, b in vg[name]])
