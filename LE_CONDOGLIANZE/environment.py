"""Vegetation, sky, wind-blown paper."""
import numpy as np, bpy, math
import materials as mt
from materials import G, srgb
from architecture import inst
from surfaces import Surf

def cypress_mesh(name, h=11., r=1.15, n=26000, seed=0):
    """Mediterranean cypress: tens of thousands of scale-leaf sprays on a flame-shaped volume."""
    rg = np.random.default_rng(seed); t = rg.random(n) ** .85; prof = lambda t: r * np.maximum(np.sin(np.pi * np.clip(t * .93 + .055, 0, 1) ** .62) ** .75, .74 * np.clip(1 - t * 2.2, 0, 1)) * (1 - .18 * t)
    a = rg.uniform(0, 2 * np.pi, n); lob = 1 + .16 * np.sin(a * 3 + t * 11 + seed) + .10 * np.sin(a * 7 - t * 23); rad = prof(t) * lob * (1 - .45 * rg.random(n) ** 2.2)
    c = np.stack([rad * np.cos(a), rad * np.sin(a), .16 + t * (h - .16)], 1); out = np.stack([np.cos(a), np.sin(a), 0 * a], 1); d = out * .42 + np.array([0, 0, 1.]) + rg.normal(0, .22, (n, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True)
    s = np.cross(d, out + rg.normal(0, .5, (n, 3))); s /= np.linalg.norm(s, axis=1, keepdims=True); L = rg.uniform(.16, .34, n)[:, None] * (1 - .35 * t[:, None]); w = L * .20; nn = np.cross(d, s) * L * .10
    P = np.stack([c, c + d * L * .45 + s * w + nn, c + d * L, c + d * L * .45 - s * w + nn], 1).reshape(-1, 3); me = bpy.data.meshes.new(name); F = np.arange(4 * n).reshape(-1, 4); me.from_pydata(P.tolist(), [], F.tolist())
    sh = me.attributes.new("shade", "FLOAT", "POINT"); sh.data.foreach_set("value", np.repeat(np.clip(rad / (prof(t) * lob + 1e-6), 0, 1), 4).astype(np.float32)); me.materials.append(cypress_mat()); 
    # trunk and a dark core that stops light leaking through
    k = 16; q = np.linspace(0, 2 * np.pi, k, endpoint=False); T = np.linspace(0, 1, 18); R = np.where(T < .01, .20, prof(np.clip(T, 0, .98)) * .62); V = np.stack([np.stack([rr * np.cos(q), rr * np.sin(q), np.full(k, z * h)], -1) for rr, z in zip(R, T)]).reshape(-1, 3)
    from surfaces import grid_faces
    co = bpy.data.meshes.new(name + ".core"); co.from_pydata(V.tolist(), [], grid_faces(18, k, close=True)); co.materials.append(mt.simple("LC.cycore", "0d130a", .95)); return me, co

def cypress_mat():
    g = G("LC.cypress")
    if not g.fresh: return g.m
    r = g.new("ShaderNodeObjectInfo", None).outputs["Random"]; geo = g.new("ShaderNodeNewGeometry", None); isl = geo.outputs["Random Per Island"]
    c = g.mix(isl, srgb("1b2614"), srgb("3b4a26")); c = g.mix(g.math("MULTIPLY", g.step(isl, .93, .97), .8), c, srgb("6e6a38")); c = g.mix(g.math("SUBTRACT", 1.0, g.attr("shade")), c, srgb("0b1008"))
    return g.done(g.bsdf(Base_Color=c, Roughness=.72, Specular_IOR_Level=.22, Transmission_Weight=0.0, Subsurface_Weight=0.0))

TREES = [(-9.5, -11.2, 1.18), (-31, 24.5, 1.0), (-34.8, 25.3, .86), (-38.4, 24.2, 1.05), (36.0, 28.4, 1.1), (47, 9, 1.0), (47.6, 14, 1.12), (48.2, 19.2, .93), (-64, 4, 1.1), (-66, 12, .95), (30.4, 50, 1.2), (-12, 52, 1.05), (3, 55, 1.2), (60, 52, 1.1), (-45, 53, 1.15)]
def build(trees=TREES):
    V = [cypress_mesh(f"cypress{k}", 11. + k * .7, 1.1 + .08 * k, 24000, k) for k in range(2)]
    for i, (x, y, s) in enumerate(trees):
        m, c = V[i % 2]
        for me in (m, c): inst(f"cyp.{i}", me, (x, y, 0), (0, 0, i * 1.9), (s, s, s * (1 + .06 * math.sin(i * 3))))
    # sparse dry grass pushing through the joints
    r = np.random.default_rng(8); n = 5200; k = r.integers(0, 26, n); cx, cy = r.uniform(-40, 40, 26), r.choice([-13.98, 16.84, 33.95, 21.18], 26); p = np.stack([cx[k] + r.normal(0, .35, n), cy[k] - np.abs(r.normal(0, .05, n)), 0 * cx[k]], 1)
    d = r.normal(0, .35, (n, 3)); d[:, 2] = 1; L = r.uniform(.05, .20, n)[:, None]; s = np.cross(d, r.normal(0, 1, (n, 3))); s /= np.linalg.norm(s, axis=1, keepdims=True); P = np.stack([p - s * .0022, p + s * .0022, p + d * L * .6 + s * .0014, p + d * L + np.c_[d[:, :2] * L * .5, 0 * L]], 1).reshape(-1, 3)
    me = bpy.data.meshes.new("weeds"); me.from_pydata(P.tolist(), [], np.arange(4 * n).reshape(-1, 4).tolist()); me.materials.append(mt.simple("LC.weed", "9c8a4e", .9)); inst("weeds", me, (0, 0, 0))
