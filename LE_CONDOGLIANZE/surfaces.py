"""Weighted surfaces: small mesh algebra used by wardrobe, grooming and props.

A Surf is points + polygons + a sparse bone-weight matrix (and optional expression
offsets), so anything built on top of the body inherits its deformation.
"""
import numpy as np, scipy.sparse as sp, bpy
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from characters import rig_def, NV, base, target, yup, EXPR

BONES = list(rig_def()[0]); BI = {b: i for i, b in enumerate(BONES)}
_W = None
def base_weights():
    global _W
    if _W is None:
        r, c, d = [], [], []
        for b, l in rig_def()[1].items():
            for i, w in l:
                if w > 1e-4: r.append(i); c.append(BI[b]); d.append(w)
        _W = sp.csr_matrix((d, (r, c)), shape=(NV, len(BONES)))
        s = np.asarray(_W.sum(1)).ravel(); s[s == 0] = 1; _W = sp.diags(1 / s) @ _W
    return _W

LOD = 0                                    # 1 = background figures: one subdivision level less
class Surf:
    def __init__(s, P, F, W=None, X=None, uv=None):
        s.P, s.F, s.W, s.X = np.asarray(P, float), F, W, X or {}
        s._b = None
    @classmethod
    def from_base(c, coords, vrange, expr=False, keep=None):
        F = [f for f in base()[2] if vrange[0] <= f[0] < vrange[1]]
        if keep is not None: F = [f for f in F if keep(coords[f].mean(0))]
        used = np.unique(np.concatenate([np.array(f) for f in F])); m = -np.ones(NV, int); m[used] = np.arange(len(used))
        X = {}
        if expr:
            for e in EXPR:
                i, d = target("expression/units/caucasian/" + e); D = np.zeros((NV, 3)); D[i] = yup(d); X[e] = D[used]
        o = c(coords[used], [[int(m[i]) for i in f] for f in F], base_weights()[used], X); o.idx = used
        return o
    @property
    def N(s):
        n = np.zeros_like(s.P)
        for f in s.F:
            p = s.P[f]; k = np.cross(p[2] - p[0], (p[3] if len(f) > 3 else p[1]) - p[1] if len(f) > 3 else p[1] - p[0])
            if len(f) == 3: k = np.cross(p[1] - p[0], p[2] - p[0])
            for i in f: n[i] += k
        return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    def offset(s, d):
        o = Surf(s.P + s.N * (d[:, None] if np.ndim(d) else d), s.F, s.W, s.X); return o
    @property
    def bvh(s):
        if s._b is None: s._b = BVHTree.FromPolygons([tuple(p) for p in s.P], s.F)
        return s._b
    def attach(s, pts, faces=None):
        """Sparse matrix M so that pts ~= M @ P (inverse-distance inside the nearest polygon)."""
        r, c, d = [], [], []
        for k, p in enumerate(pts):
            fi = s.bvh.find_nearest(Vector(p))[2] if faces is None else faces[k]; f = s.F[fi]
            w = 1 / (np.linalg.norm(s.P[f] - p, axis=1) + 1e-5) ** 2; w /= w.sum()
            r += [k] * len(f); c += f; d += list(w)
        return sp.csr_matrix((d, (r, c)), shape=(len(pts), len(s.P)))
    def child(s, pts, F, faces=None):
        M = s.attach(pts, faces); return Surf(pts, F, M @ s.W, {k: M @ v for k, v in s.X.items()})
    def clip(s, val):
        """Keep the region val >= 0; new vertices are interpolated, edges stay clean."""
        v = np.asarray(val(s.P) if callable(val) else val, float)
        v = np.where(np.abs(v) < 1e-7, 1e-7, v)
        rows, cache, n = [], {}, len(s.P); F = []
        def cut(a, b):
            k = (min(a, b), max(a, b))
            if k not in cache: cache[k] = n + len(rows); t = v[k[0]] / (v[k[0]] - v[k[1]]); rows.append((k[0], k[1], t))
            return cache[k]
        for f in s.F:
            q = []
            for a, b in zip(f, f[1:] + f[:1]):
                if v[a] >= 0: q.append(a)
                if (v[a] >= 0) != (v[b] >= 0): q.append(cut(a, b))
            if len(q) >= 3: F.append(q)
        M = sp.lil_matrix((n + len(rows), n)); M.setdiag(1)
        for i, (a, b, t) in enumerate(rows): M[n + i, a] = 1 - t; M[n + i, b] = t
        M = M.tocsr(); used = np.unique(np.concatenate([np.array(f) for f in F])); m = -np.ones(M.shape[0], int); m[used] = np.arange(len(used))
        M = M[used]
        return Surf(M @ s.P, [[int(m[i]) for i in f] for f in F], M @ s.W if s.W is not None else None, {k: M @ x for k, x in s.X.items()})
    def __add__(s, o):
        n = len(s.P)
        return Surf(np.vstack([s.P, o.P]), s.F + [[i + n for i in f] for f in o.F], sp.vstack([s.W, o.W]).tocsr(),
                    {k: np.vstack([s.X[k], o.X[k]]) for k in s.X if k in o.X})
    def smooth(s, it=5, lam=.5, mask=None):
        n = len(s.P); r, c = [], []
        for f in s.F:
            for a, b in zip(f, f[1:] + f[:1]): r += [a, b]; c += [b, a]
        A = sp.csr_matrix((np.ones(len(r)), (r, c)), shape=(n, n)); A.data[:] = 1; A = sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
        P = s.P.copy(); m = 1 if mask is None else np.asarray(mask)[:, None]
        for _ in range(it): P += lam * m * (A @ P - P)
        return Surf(P, s.F, s.W, s.X)

    def build(s, name, arm, mat, subsurf=1, solid=0., attrs=None, expr=False, bevel=0.):
        me = bpy.data.meshes.new(name); me.from_pydata(s.P.tolist(), [], s.F)
        me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool)); me.update()
        ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
        if mat: me.materials.append(mat)
        add_attr(me, "rest", s.P)
        for k, v in (attrs or {}).items(): add_attr(me, k, v)
        if s.W is not None and arm is not None:
            W = s.W.tocsc()
            for j in range(W.shape[1]):
                a, b = W.indptr[j], W.indptr[j + 1]
                if a == b: continue
                g = ob.vertex_groups.new(name=BONES[j])
                for i, w in zip(W.indices[a:b], W.data[a:b]):
                    if w > 1e-3: g.add([int(i)], float(w), "REPLACE")
            m = ob.modifiers.new("Armature", "ARMATURE"); m.object = arm; ob.parent = arm
        if expr and s.X:
            ob.shape_key_add(name="Basis")
            for k, d in s.X.items():
                if np.abs(d).max() < 1e-6: continue
                sk = ob.shape_key_add(name=k); sk.slider_min = -1; sk.slider_max = 2; sk.value = 0
                sk.data.foreach_set("co", (s.P + d).ravel().astype(np.float32))
        if solid:
            m = ob.modifiers.new("Solid", "SOLIDIFY"); m.thickness = solid; m.offset = 1; m.use_even_offset = False
        if bevel:
            m = ob.modifiers.new("Bevel", "BEVEL"); m.width = bevel; m.segments = 2
        subsurf = max(0, subsurf - LOD) if subsurf < 3 else (3, 1, 0)[min(LOD, 2)]        # tailoring is subdivided enough to carry real folds
        if subsurf:
            m = ob.modifiers.new("Sub", "SUBSURF"); m.levels = m.render_levels = subsurf
        return ob

def add_attr(me, name, v):
    v = np.asarray(v, np.float32)
    if v.ndim == 2:
        a = me.attributes.new(name, "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", v.ravel())
    else:
        a = me.attributes.new(name, "FLOAT", "POINT"); a.data.foreach_set("value", v)

def grid_faces(n, m, off=0, close=False):
    return [[off + i * m + j, off + i * m + (j + 1) % m, off + (i + 1) * m + (j + 1) % m, off + (i + 1) * m + j]
            for i in range(n - 1) for j in range(m if close else m - 1)]

def project(surf, xz, offset, front=True):
    """Lay an (n, m, 2) grid of x,z points on the front (or back) of a surface."""
    n, m, _ = xz.shape; P, fc = [], []; y0, dy = (-2., 1.) if front else (2., -1.)
    off = np.broadcast_to(offset, (n, m))
    for i in range(n):
        for j in range(m):
            h = surf.bvh.ray_cast(Vector((xz[i, j, 0], y0, xz[i, j, 1])), Vector((0, dy, 0)))
            if h[0] is None:
                q = surf.bvh.find_nearest(Vector((xz[i, j, 0], y0 * .1, xz[i, j, 1]))); h = q
            nn = Vector(h[1]); 
            if nn.y * dy > 0: nn = -nn
            P.append(np.array(h[0] + nn * float(off[i, j]))); fc.append(h[2])
    F = grid_faces(n, m); F = F if not front else [f[::-1] for f in F]
    return surf.child(np.array(P), F, fc)
