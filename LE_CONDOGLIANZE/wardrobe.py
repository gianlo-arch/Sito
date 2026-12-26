"""Human assembly: faces, tailoring, shoes and accessories for the whole cast."""
import numpy as np, bpy, json
from mathutils import Vector, Matrix
import materials as mt, grooming as gr
from characters import *
from surfaces import Surf, project, grid_faces, add_attr, BONES, BI
from grooming import smoothstep as ss, unit, bone_parent

def gauss(P, c, r):
    r = np.broadcast_to(r, 3); return np.exp(-(((P - c) / r) ** 2).sum(1))

def ribbons(roots, dirs, nrm, L, w, segs=3, curl=0.):
    """Tapered hair ribbons as mesh; returns points, faces and strand index per point."""
    n = len(roots); t = np.linspace(0, 1, segs + 1); side = unit(np.cross(dirs, nrm))
    c = roots[:, None] + dirs[:, None] * (L[:, None] * t)[..., None] + nrm[:, None] * (curl * L[:, None] * t ** 2)[..., None]
    wd = (np.asarray(w) * (1 - .85 * t) * np.ones((n, 1)))[:, :, None] * side[:, None] / 2
    P = np.stack([c - wd, c + wd], 2).reshape(-1, 3); F = []
    for i in range(n):
        o = i * 2 * (segs + 1)
        for k in range(segs): a = o + 2 * k; F.append([a, a + 1, a + 3, a + 2])
    return P, F, np.repeat(np.arange(n), 2 * (segs + 1))

def gauss1(x, c, w): return np.exp(-((x - c) / w) ** 2)

class Human:
    def __init__(s, name, spec):
        s.name, s.spec = name, spec; s.c = morph(spec); s.arm = build_armature(name, s.c); s.ob = {}
        s.male = spec["gender"] == "male"; s.age = float(np.clip((spec["age"] - 25) / 45, 0, 1))
        c = s.c; s.eL, s.eR = c[14598:14670].mean(0), c[14670:14742].mean(0); s.eyec = (s.eL + s.eR) / 2
        s.mouth = c[14590:14598].mean(0); s.J = lambda b, e="head": joint_pos(c, rig_def()[0][b][e])
        s.skin = Surf.from_base(c, BODY, expr=True); s.T = Surf.from_base(c, TIGHTS)
        near = (np.abs(c[:13380, 0]) < .004) & (c[:13380, 2] < s.eyec[2]) & (c[:13380, 2] > s.mouth[2])
        i = np.where(near)[0]; s.nose = c[i[np.argmin(c[i, 1])]]
        zs = np.linspace(s.nose[2] - .014, s.nose[2] - .043, 60); hy = [s.skin.bvh.ray_cast(Vector((0, -1, z)), Vector((0, 1, 0)))[0] for z in zs]; hy = np.array([q.y if q else 9 for q in hy])
        k = min(range(2, 58), key=lambda j: -(hy[j] - .5 * (hy[max(0, j - 8):j].min() + hy[j + 1:j + 9].min()))); s.lips = np.array([0, float(hy[k]), float(zs[k])])      # the crease between the lips, on the surface
        t = s.T.P; m = (np.abs(t[:, 0]) < .012) & (t[:, 2] > .4); s.crotch = t[m, 2].min()
        for S, g in (("L", EYE_L), ("R", EYE_R)): q = c[g[0]:g[1]]; x = np.linalg.lstsq(np.c_[2 * q, np.ones(len(q))], (q ** 2).sum(1), rcond=None)[0]; setattr(s, "ec" + S, x[:3]); s.eye_r = float(np.sqrt(x[3] + x[:3] @ x[:3]))      # eyeballs as spheres
        s.neckz = s.J("neck01")[2]; s.waist = s.J("spine04")[2]

    # ------------------------------------------------------------- the face
    def body(s, tone, hands=True, legs=False, sub=1, fore_from=.80, **kw):
        P = s.skin.P; hb = [BI[b] for b in BONES if b.startswith(("wrist", "metacarpal", "finger"))]
        hand = np.asarray(s.skin.W[:, hb].sum(1)).ravel()
        lim = s.neckz - .19 if not s.male else s.neckz - .10
        torso = (P[:, 2] > lim) & (np.abs(P[:, 0]) < .15)
        leg = (P[:, 2] < s.crotch - .10) & (P[:, 2] > .0) & (np.abs(P[:, 0]) < .3) if legs == "bare" else np.zeros(len(P), bool)
        el, wr = s.J("lowerarm01.L"), s.J("wrist.L"); ax = wr - el; q = P.copy(); q[:, 0] = np.abs(q[:, 0])
        fore = ((q - el) @ ax / (ax @ ax) > fore_from) & (q[:, 0] > .3)
        full = legs == "nude"
        keep = np.ones(len(P), bool) if full else torso | ((hand > .3) | fore if hands else False) | leg
        F = [f for f in s.skin.F if keep[f].all()]; S = Surf(P, F, s.skin.W, s.skin.X); S = S.clip(np.ones(len(P)))
        P = S.P; A = {}
        e = np.maximum(gauss(P, s.eL, (.020, .05, .017)), gauss(P, s.eR, (.020, .05, .017)))
        A["socket"] = e
        A["lid"] = np.maximum(gauss(P, s.eL + (0, 0, .011), (.019, .05, .0075)), gauss(P, s.eR + (0, 0, .011), (.019, .05, .0075)))
        ck = lambda e: gauss(P, np.array([e[0] * 1.45, s.nose[1] + .035, s.nose[2] + .004]), (.022, .04, .020))
        ear = ss(.066, .078, np.abs(P[:, 0])) * (P[:, 2] > s.mouth[2]) * (P[:, 1] > s.eyec[1] + .04)
        A["blush"] = np.clip(ck(s.eL) + ck(s.eR) + .8 * gauss(P, s.nose, (.014, .02, .012)) + .6 * ear, 0, 1)
        jaw = ss(s.nose[2] - .004, s.nose[2] - .016, P[:, 2]) * ss(s.neckz + .03, s.neckz + .06, P[:, 2]) * ss(s.eyec[1] + .085, s.eyec[1] + .05, P[:, 1])
        A["beard"] = jaw if s.male else 0 * jaw
        A["oily"] = np.clip(gauss(P, s.nose, .02) + gauss(P, s.eyec + (0, -.02, .05), (.03, .03, .02)), 0, 1)
        fore_l = ss(s.eyec[2] + .030, s.eyec[2] + .040, P[:, 2]) * ss(s.eyec[2] + .085, s.eyec[2] + .06, P[:, 2]) * (P[:, 1] < s.eyec[1] + .02)
        neck_l = ss(s.mouth[2] - .045, s.mouth[2] - .06, P[:, 2]) * (P[:, 2] > s.neckz - .02); A["lines"] = np.clip(fore_l + .7 * neck_l, 0, 1)
        import gzip
        sf = np.unique(np.array([base()[2][i] for i in gr.scalp_faces()]).ravel()); hv = np.zeros(13380); hv[sf] = 1
        hv *= ss(.001, .024, gr.hairline(s.c[:13380], s.eyec, *s.spec.get("hairline", (.058, 0.))))
        kk = {tuple(np.round(p, 6)): i for i, p in enumerate(s.c[:13380])}; 
        for _ in range(3):                                         # soft hairline
            acc, cnt = np.zeros(13380), np.zeros(13380)
            FF = np.array(s.skin.F); m4 = hv[FF].mean(1); [np.add.at(acc, FF[:, j], m4) for j in range(4)]; [np.add.at(cnt, FF[:, j], 1) for j in range(4)]; hv = acc / np.maximum(cnt, 1)
        A["scalp"] = np.array([hv[kk[tuple(np.round(p, 6))]] for p in P])
        import skinmaps as K
        idx = np.array([kk[tuple(np.round(p, 6))] for p in P]); suv, conf = K.wrap(); HL = K.hand_layout(); A["scanw"] = ss(.12, .5, conf[idx]); A["handw"] = np.array([HL["w"][i] if i in HL["vert"] else 0. for i in idx])
        A["smudge"] = gauss(P, s.mouth + (.0235, -.02, -.0045), (.0035, .05, .0022))
        ob = S.build(s.name + ".body", s.arm, mt.skin(s.name + ".skin", tone, crease_lines=s.lid_crease(), age=s.age, who=s.name, male=s.male, **kw), sub, attrs=A, expr=True)
        # default UVs for the painted masks
        remap = {tuple(np.round(p, 6)): i for i, p in enumerate(s.c[:13380])}; _, vt, F0, FT, _, _ = base()
        fuv = {tuple(sorted(f)): (f, t) for f, t in zip(F0, FT) if f[0] < 13380}
        idx = [remap[tuple(np.round(p, 6))] for p in P]; uv = ob.data.uv_layers.new(name="UVMap"); buf = []
        for f in S.F:
            g = [idx[i] for i in f]; f0, t0 = fuv[tuple(sorted(g))]; d = dict(zip(f0, t0)); buf += [vt[d[k]] for k in g]
        uv.data.foreach_set("uv", np.array(buf, np.float32).ravel()); s.ob["body"] = ob; fl = np.array([idx[i] for f in S.F for i in f]); u2 = ob.data.uv_layers.new(name="scan"); u2.data.foreach_set("uv", np.c_[suv[fl, 0], 1 - suv[fl, 1]].astype(np.float32).ravel())
        u3 = ob.data.uv_layers.new(name="hand"); u3.data.foreach_set("uv", np.array([HL["vert"].get(int(i), (0., 0.)) for i in fl], np.float32).ravel())
        # expressions slide over the bone of the head
        return ob

    def eyes(s, iris="3b2413", sub=0):
        for side, rng, b in (("L", EYE_L, "eye.L"), ("R", EYE_R, "eye.R")):
            q = s.c[rng[0]:rng[1]]; A = np.c_[2 * q, np.ones(len(q))]; x = np.linalg.lstsq(A, (q ** 2).sum(1), rcond=None)[0]
            C = x[:3]; r = np.sqrt(x[3] + C @ C); s.eye_r = r; n, m = 40, 48
            th = np.linspace(0, np.pi, n); ph = np.linspace(0, 2 * np.pi, m, endpoint=False)
            U = np.stack([np.sin(th)[:, None] * np.cos(ph), -np.cos(th)[:, None] * np.ones(m), np.sin(th)[:, None] * np.sin(ph)], -1).reshape(-1, 3)
            bulge = .055 * np.exp(-(np.repeat(th, m) / .42) ** 4)
            P = C + U * (r * (1 + bulge))[:, None]; F = grid_faces(n, m, close=True)
            W = np.zeros((len(P), len(BONES))); W[:, BI[b]] = 1; import scipy.sparse as sp
            s.ob["eye" + side] = Surf(P, F, sp.csr_matrix(W)).build(f"{s.name}.eye{side}", s.arm, mt.eye(s.name + ".iris", iris), 0, attrs={"eyeco": U})
            setattr(s, "ec" + side, C)

    def mouth_in(s):
        for nm, r, m in (("teethU", TEETH_UP, mt.simple("LC.teeth", "d8cbb4", .25, coat=.5)), ("teethD", TEETH_LO, mt.simple("LC.teeth", "d8cbb4", .25, coat=.5)),
                         ("tongue", TONGUE, mt.simple("LC.tongue", "8c3f3c", .35, coat=.4))):
            S = Surf.from_base(s.c, r, expr=True); S.P = S.P + {"teethU": [0, -.0016, -.0030], "teethD": [0, -.0008, .0004]}.get(nm, [0, 0, 0]); s.ob[nm] = S.build(f"{s.name}.{nm}", s.arm, m, 1, expr=True)

    def lid_edge(s, side, n=96):
        """The rim of the eye opening, found by looking straight at the face: [n] points, skin faces."""
        C = getattr(s, "ec" + side); r = s.eye_r * 1.03; out, fc = [], []
        for a in np.linspace(0, 2 * np.pi, n, endpoint=False):
            for q in np.arange(.0008, .024, .0002):
                x, z = C[0] + q * np.cos(a), C[2] + q * np.sin(a); h = s.skin.bvh.ray_cast(Vector((x, C[1] - .06, z)), Vector((0, 1, 0)), .12); ye = C[1] - np.sqrt(max(r * r - q * q, 0))
                if h[0] is not None and h[0].y < ye + .0006: out.append(np.array(h[0])); fc.append(h[2]); break
            else: out.append(np.array([x, C[1], z])); fc.append(fc[-1] if fc else 0)
        return np.array(out), np.array(fc)
    def _rims(s):
        if not hasattr(s, "rim"):
            s.rim = {}
            for S in "LR":
                E, fc = s.lid_edge(S); sg = 1 if S == "L" else -1; i, o = E[np.argmin(E[:, 0] * sg)], E[np.argmax(E[:, 0] * sg)]; t = (E[:, 0] - i[0]) / (o[0] - i[0]); up = E[:, 2] > i[2] + (o[2] - i[2]) * t; s.rim[S] = (E, fc, t, up, i, o, sg)
        return s.rim
    def lid_crease(s):
        """The fold above each open eye, expressed in the coordinates of the skin maps."""
        import skinmaps as K; uv, _ = K.wrap(); out = []
        for S, (E, fc, t, up, i, o, sg) in s._rims().items():
            k = np.where(up)[0]; k = k[np.argsort(t[k])]; k = k[(t[k] > .06) & (t[k] < .97)][::3]; P = E[k] + np.stack([0 * k, 0 * k, .0030 + .0016 * np.sin(np.pi * t[k])], 1); h = [s.skin.bvh.ray_cast(Vector((p[0], p[1] - .05, p[2])), Vector((0, 1, 0))) for p in P]; M = s.skin.attach([np.array(q[0]) for q in h], [q[2] for q in h]); q = M @ uv[s.skin.idx] * 1024; out.append(q[np.r_[True, np.linalg.norm(np.diff(q, axis=0), axis=1) > 1.5]])
        return out

    def lashes(s, colour="0b0807", L=1.0, up=90, lo=45):
        """Lashes leave the lid margin forwards, then curl; they gather in small wet-looking points. Also the tear film and the caruncle."""
        r = np.random.default_rng(4)
        for S, (E, fc, t, isup, inn, outr, sg) in s._rims().items():
            R, D, N, Ln, FC, W = [], [], [], [], [], []
            for upper, n in ((True, int(up * 1.5)), (False, int(lo * 1.4))):
                pool = np.where(isup if upper else ~isup)[0]; pool = pool[np.argsort(t[pool])]; T = t[pool]; g = np.sort(r.uniform(.07, .985, n)); cl = np.round(g * (26 if upper else 17)) / (26 if upper else 17); nz_ = r.normal(0, 1, (60, 2))
                for a, c in zip(g, cl):
                    e = np.array([np.interp(a, T, E[pool][:, k]) for k in range(3)]); f = fc[pool[np.argmin(np.abs(T - a))]]; j = nz_[int(round(c * 26)) % 60]; u = (c - .42) * 1.5 + (c - a) * 5.
                    if upper: d = np.array([sg * (u * .62 + .05 * j[0]), -1., -.10 + .10 * j[1]]); ll = (.0062 + .0036 * np.sin(np.pi * np.clip(a * .8 + .12, 0, 1)) + .0010 * a) * L * r.uniform(.72, 1.06)
                    else: d = np.array([sg * (u * .55 + .08 * j[0]), -.75, -.62 + .10 * j[1]]); ll = (.0030 + .0014 * a) * L * r.uniform(.6, 1.08)
                    d = unit(d + r.normal(0, .045, 3)); R.append(e + np.array([0, -.0002, (.00015 if upper else -.0003) + r.uniform(0, .0004) * (1 if upper else -1)])); D.append(d); N.append(np.array([0, .12, 1.]) if upper else np.array([0, -.4, .9])); Ln.append(ll); FC.append(f); W.append(.000078 if upper else .000055)
            R, D, N, Ln = np.array(R), np.array(D), np.array(N), np.array(Ln); sgm = 6; tt = np.linspace(0, 1, sgm + 1); curl = np.where(np.array(W) > .00006, .78, .30); P = R[:, None] + D[:, None] * (Ln[:, None] * tt)[..., None] + N[:, None] * ((curl * Ln)[:, None] * tt ** 2.1)[..., None]
            a1 = unit(np.cross(D, N)); a2 = unit(np.cross(a1, D)); q = np.linspace(0, 2 * np.pi, 3, endpoint=False); rad = (np.array(W)[:, None] * (1 - .82 * tt ** 1.5)); V = (P[:, :, None] + rad[:, :, None, None] * (np.cos(q)[None, None, :, None] * a1[:, None, None] + np.sin(q)[None, None, :, None] * a2[:, None, None])).reshape(-1, 3); F = []
            for k in range(len(R)): F += grid_faces(sgm + 1, 3, k * 3 * (sgm + 1), close=True)
            s.ob["lash" + S] = s.skin.child(V, F, np.repeat(FC, 3 * (sgm + 1))).build(f"{s.name}.lash{S}", s.arm, mt.strand("LC.lash" + colour, colour), 0, expr=True)
            C = getattr(s, "ec" + S); k = np.where(~isup)[0]; k = k[np.argsort(t[k])]; k = k[(t[k] > .05) & (t[k] < .97)]; c = E[k]; to = C - c; to[:, 1] = 0; c = c + unit(to) * .00012; rr = np.hypot(c[:, 0] - C[0], c[:, 2] - C[2]); c[:, 1] = C[1] - np.sqrt(np.maximum((s.eye_r * 1.012) ** 2 - rr ** 2, 0)); q = np.linspace(0, 2 * np.pi, 6, endpoint=False); w = .00034 * np.sin(np.pi * np.clip(t[k], .05, .95)) ** .4; V = (c[:, None] + w[:, None, None] * np.stack([0 * q, np.cos(q), np.sin(q)], -1)[None]).reshape(-1, 3)
            s.ob["tear" + S] = s.skin.child(V, grid_faces(len(k), 6, close=True), np.repeat(fc[k], 6)).build(f"{s.name}.tear{S}", s.arm, mt.tear(), 1, expr=True)
            th, ph = np.linspace(.15, np.pi - .15, 8), np.linspace(0, 2 * np.pi, 12, endpoint=False); U = np.stack([np.sin(th)[:, None] * np.cos(ph), np.sin(th)[:, None] * np.sin(ph), np.cos(th)[:, None] * np.ones(12)], -1).reshape(-1, 3); c = inn + np.array([sg * .0013, .0014, .0]); V = c + U * [.0019, .0014, .0013] * (1 + .10 * np.sin(U[:, :1] * 9 + U[:, 2:] * 7)); fi = int(fc[np.argmin(np.linalg.norm(E - inn, axis=1))])
            s.ob["caruncle" + S] = s.skin.child(V, [f[::-1] for f in grid_faces(8, 12, close=True)], [fi] * len(V)).build(f"{s.name}.caruncle{S}", s.arm, mt.simple("LC.caruncle", "b9675c", .22, coat=.6), 1, expr=True)

    def brows(s, colour="1a0f0a", thick=1.0, n=300, arch=1.0, dz=0., wide=1.0):
        """Three growth directions: upright near the nose, lying along the arch, combed down at the tail. Fine, overlapping, uneven."""
        r = np.random.default_rng(5); R, D, N, L, FC, W = [], [], [], [], [], []
        for sg in (1, -1):
            e = s.eL if sg > 0 else s.eR; x0 = abs(e[0])
            for _ in range(int(n * 2.1)):
                t = r.beta(1.15, 1.25); half = .0030 * thick * np.interp(t, [0, .12, .45, 1], [.62, 1., .85, .22]); v = r.uniform(-1, 1); fine = r.random() < .30 + .35 * abs(v)
                x = (x0 - .017 * wide) + .041 * wide * t; z = e[2] + .0185 + dz + .0065 * arch * np.sin(np.pi * min(1, t * .86 + .05)) - .004 * t + v * half + r.normal(0, .0003)
                h = s.skin.bvh.ray_cast(Vector((sg * x, -1, z)), Vector((0, 1, 0)))
                if h[0] is None: continue
                a = np.radians(np.interp(t, [0, .10, .30, .65, 1], [82, 62, 30, 4, -24]) - 26 * v * np.interp(t, [0, .25, 1], [.1, 1., .5]) + r.normal(0, 10)); nn = np.array(h[1]); nn = nn if nn[1] < 0 else -nn
                d = np.array([sg * np.cos(a), 0, np.sin(a)]); d -= nn * (d @ nn); d = unit(d) + nn * r.uniform(.10, .30)
                R.append(np.array(h[0]) - nn * .0001); D.append(unit(d)); N.append(nn); L.append(r.uniform(.0040, .0088) * (.62 if fine else 1.) * np.interp(t, [0, .2, 1], [.72, 1., .75])); FC.append(h[2]); W.append(.000075 if fine else .00013)
        W = np.array(W); P, F, sid = ribbons(np.array(R), np.array(D), np.array(N), np.array(L), W[:, None], 4, -.16)
        s.ob["brows"] = s.skin.child(P, F, np.array(FC)[sid]).build(s.name + ".brows", s.arm, mt.strand(s.name + ".browm", colour), 0, expr=True)

    def hair(s, style, mat, sway=False, r0=.00008, **kw):
        g = gr.Groom(s.c, sum(map(ord, s.name))); s.groom = g
        s.ob["hair"] = gr.to_curves(s.name + ".hair", style(g, **kw), mat, s.arm, r0, r0 * .45, sway); return s.ob["hair"]

    # ------------------------------------------------------------- tailoring
    def _arm_t(s, P):
        el, wr = s.J("lowerarm01.L"), s.J("wrist.L"); q = P.copy(); q[:, 0] = np.abs(q[:, 0]); ax = wr - el
        return np.where(q[:, 0] > el[0] * .93, (q - el) @ ax / (ax @ ax), -1)
    def folds(s, P, kind="top", lapel=None):
        """Directional folds. fq: coordinates in which every fold is a level line; fe: strength of limb rings, armpit rays, waist gathers (and the armhole seam)."""
        q = P.copy(); sg = np.sign(q[:, 0] + 1e-9); q[:, 0] = np.abs(q[:, 0]); J = s.J; z = P[:, 2]; ny = J("neck01")[1]; unit_ = lambda v: v / np.linalg.norm(v); fq, fe = np.zeros((len(P), 3)), np.zeros((len(P), 3)); seam = np.zeros(len(P))
        if kind == "top":
            sh, el, wr = J("upperarm01.L"), J("lowerarm01.L"), J("wrist.L"); L1, L2 = np.linalg.norm(el - sh), np.linalg.norm(wr - el); a1, a2 = unit_(el - sh), unit_(wr - el); u1, u2 = (q - sh) @ a1, (q - el) @ a2; low = u2 > 0; u = np.where(low, L1 + u2, u1); c = np.where(low[:, None], el + a2 * u2[:, None], sh + a1 * u1[:, None]); d = q - c
            ex = unit_(np.cross(a1, [0, 1., 0])); ey = unit_(np.cross(a1, ex)); ph = np.arctan2(d @ ey, d @ ex); fr = -(d @ np.array([0, 1., 0])) / np.maximum(np.linalg.norm(d, axis=1), 1e-6)
            arm = (u1 > .012) & (q[:, 0] > sh[0] - .01); pit = sh + np.array([-.035, 0, -.085]); v = q - pit; th = np.arctan2(v[:, 2], -v[:, 0]); r = np.hypot(v[:, 0], v[:, 2]); side = np.where(P[:, 1] < ny + .03, 0., 7.)
            A = np.stack([1.2 * np.cos(ph) + 3 * sg, 1.2 * np.sin(ph), u * 34 + 1.1 * np.cos(ph + .8) + 5 * sg], 1); B = np.stack([th * 3.6 + 9 * sg, r * 5, side + 3 * sg], 1); fq = np.where(arm[:, None], A, B)
            eA = 1.0 * gauss1(u, L1, .070) * (.62 + .38 * fr) + .55 * gauss1(u, .075, .055) + .55 * gauss1(u, L1 + L2 * .80, .055) + .16; eB = (np.exp(-(r / .15) ** 2) * .62 + .08) * ss(.030, .085, r) * ss(.015, .070, q[:, 0])                  # rays start a hand away from the armpit and die before the centre line
            fe[:, 0] = np.where(arm, eA, 0); fe[:, 1] = np.where(arm, 0, eB); fe[:, 2] = np.where(arm, 0, gauss1(z, s.waist + .02, .050)); seam = np.exp(-((u1 - .010) / .007) ** 2) * (np.linalg.norm(q - sh, axis=1) < .12) * (q[:, 0] > sh[0] - .05)
            neck = ss(.03, .10, np.linalg.norm((P - [0, ny, s.neckz]) * [1, 1, .8], axis=1)); fe *= neck[:, None]
            if lapel is not None: fr_ = (P[:, 1] < ny + .03); m = np.where(fr_ & (z > lapel - .12), ss(.115, .165, q[:, 0]), 1.); fe[:, 1:] *= m[:, None]
        else:
            hip, kn, an = J("upperleg01.L"), J("lowerleg01.L"), J("foot.L"); cx = np.interp(z, [an[2], kn[2], hip[2]], [an[0], kn[0], hip[0]]); cy = np.interp(z, [an[2], kn[2], hip[2]], [an[1], kn[1], hip[1]]); ph = np.arctan2(P[:, 1] - cy, q[:, 0] - cx)
            if kind == "legs": fq = np.stack([1.3 * np.cos(ph) + 3 * sg, 1.3 * np.sin(ph), z * 26 + 1.3 * np.cos(ph) + 5 * sg], 1); fe[:, 0] = .55 * gauss1(z, kn[2], .08) + .85 * ss(.20, .05, z) + .50 * gauss1(z, s.crotch - .03, .06) + .10
            else: fq = np.stack([np.cos(np.arctan2(P[:, 1], P[:, 0])) * 5, np.sin(np.arctan2(P[:, 1], P[:, 0])) * 5, z * 1.6], 1); fe[:, 0] = .10 + .38 * ss(s.crotch + .12, s.crotch - .25, z); fe[:, 2] = .8 * gauss1(z, s.crotch + .05, .05)
        return {"fq": fq, "fe": fe, "seam": seam}
    def _crease(s, P):
        q = P.copy(); q[:, 0] = np.abs(q[:, 0]); k = 0
        for b, r in (("lowerarm01.L", .07), ("upperarm01.L", .09), ("lowerleg01.L", .09), ("upperleg01.L", .12)): k = k + gauss(q, s.J(b), r)
        return np.clip(k + .5 * gauss(P, np.array([0, 0, s.waist]), (.2, .3, .07)), 0, 1)

    def dress(s, mat, hem=.40, neck=(.035, .0), vneck=0., sleeve=1.0, flare=.0, belt=None):
        """neck=(drop below the throat, extra width); vneck = depth of a V at the front"""
        T = s.T; hip = s.crotch + .03; nz, ny = s.neckz, s.J("neck01")[1]
        def f(P):
            r = np.abs(P[:, 0]); front = P[:, 1] < ny; fk = ss(ny + .045, ny - .035, P[:, 1])
            line = nz + .012 - neck[0] * fk + .10 * np.maximum(0, r - .055 - neck[1]) - 0. * r
            line = np.where(front & (r < .10), np.minimum(line, nz + .01 - vneck + r * (vneck / .075 if vneck else 0) + (0 if vneck else 9)), line)
            neckv = np.where(r < .115, line - P[:, 2], 1.)
            return np.minimum(np.minimum(neckv, P[:, 2] - hip), (sleeve - s._arm_t(P)) * .2)
        top = T.offset(.0035).clip(f); w = 1 - ss(.004, .050, f(top.P)); w *= (np.abs(top.P[:, 0]) < .20) * (top.P[:, 2] > nz - .25)          # the neckline lies on the skin
        for i in np.where(w > 0)[0]: h = s.skin.bvh.find_nearest(Vector(top.P[i])); q = np.array(h[0]); n_ = np.array(h[1]); top.P[i] = top.P[i] * (1 - w[i]) + (q + n_ * .0022) * w[i]
        K = Surf.from_base(s.c, SKIRT).offset(.002); z = K.P[:, 2]; k = ss(s.crotch, hem, z) * flare; cx = 0
        K.P[:, 0] *= 1 + k; K.P[:, 1] = K.P[:, 1].mean() + (K.P[:, 1] - K.P[:, 1].mean()) * (1 + k)
        a = np.arctan2(K.P[:, 1] - K.P[:, 1].mean(), K.P[:, 0]); gore = .004 * np.sin(a * 9) * ss(s.crotch + .1, hem, z)   # soft gores
        K.P += K.N * gore[:, None]; K = K.clip(K.P[:, 2] - hem)
        s.ob["dress"] = top.build(s.name + ".dress", s.arm, mat, 3, .0016, {"crease": s._crease(top.P), **s.folds(top.P)})
        s.ob["skirt"] = K.build(s.name + ".skirt", s.arm, mat, 3, .0016, {"crease": .35 * np.ones(len(K.P)), **s.folds(K.P, "skirt")})
        if belt:
            zz = s.waist + .035; B = K.P[(np.abs(K.P[:, 2] - zz) < .02)]; tz = top.P[np.abs(top.P[:, 2] - zz) < .02]; tz = tz[np.abs(tz[:, 0]) < .2]
            ax, ay = np.abs(tz[:, 0]).max() + .006, (tz[:, 1].max() - tz[:, 1].min()) / 2 + .007; cy = (tz[:, 1].max() + tz[:, 1].min()) / 2
            t = np.linspace(0, 2 * np.pi, 48, endpoint=False); hs = np.array([-.016, -.013, .013, .016]); ro = np.array([-.003, 0, 0, -.003])
            P = np.stack([np.stack([(ax + o) * np.cos(t), cy + (ay + o) * np.sin(t), np.full(48, zz + h)], -1) for h, o in zip(hs, ro)]).reshape(-1, 3)
            s.ob["belt"] = top.child(P, [f[::-1] for f in grid_faces(4, 48, close=True)]).build(s.name + ".belt", s.arm, belt, 1)
        return top

    def gloves(s, mat, only=None):
        hb = [BI[b] for b in BONES if b.startswith(("wrist", "metacarpal", "finger"))]; P = s.skin.P
        t = s._arm_t(P); val = np.where(np.abs(P[:, 0]) > .3, t - .82, -1); S = Surf(P, s.skin.F, s.skin.W); S = S.clip(val).offset(.0014)
        s.ob["gloves"] = S.build(s.name + ".gloves", s.arm, mat, 1, .0008)

    def stockings(s, mat):
        S = s.T.offset(-.0035) if False else Surf(s.skin.P, s.skin.F, s.skin.W); P = S.P
        val = np.where(np.abs(P[:, 0]) < .35, s.crotch - .02 - P[:, 2], -1); S = S.clip(val).offset(.0008)
        s.ob["legs"] = S.build(s.name + ".legs", s.arm, mat, 1)

    def shoes(s, mat, heel=.0, male=False, sole=None):
        """Built around the foot; with heels the foot bones are pitched by body_animation."""
        ank = s.J("foot.L"); T = s.T; out = []
        for sg, tag in ((1, "L"), (-1, "R")):
            S = T.offset(.0025).clip(lambda P: np.minimum(.13 - P[:, 2], sg * P[:, 0]))
            P = S.P; y0, y1 = P[P[:, 2] < .05][:, 1].min(), P[P[:, 2] < .05][:, 1].max(); t = (y1 - P[:, 1]) / (y1 - y0)      # heel 0 -> toe 1
            top = (np.interp(t, [0, .08, .3, .52, .66, 1], [.095, .092, .070, .085, .13, .13]) if male else
                   np.interp(t, [0, .10, .30, .55, .64, .70, 1], [.066, .060, .036, .031, .042, .13, .13]))
            S = S.clip(top - P[:, 2]).smooth(3, .4); P = S.P; t = (y1 - P[:, 1]) / (y1 - y0)
            cx = np.interp(t, *(lambda a: (a[0], a[1]))(_centre(P, t)))
            if not male:                                                                      # almond toe
                w = ss(.74, 1.02, t); P[:, 0] = cx + (P[:, 0] - cx) * (1 - .30 * w); P[:, 1] -= .010 * w
            else: P[:, 1] -= .012 * ss(.8, 1, t)
            P[:, 2] = np.maximum(P[:, 2], .004)
            s.ob["shoe" + tag] = S.build(f"{s.name}.shoe{tag}", s.arm, mat, 2, .002)
            foot = "foot." + tag; sm = sole or mt.simple("LC.sole", "120d0a", .55)
            # outsole
            t0 = np.linspace(.02, .985, 14); wd = np.interp(t0, [0, .12, .4, .72, 1], [.020, .029, .026, .042, .020] if not male else [.026, .034, .032, .048, .026])
            c0 = np.interp(t0, *_centre(P, t)); a = []
            for h in (.0055, -.001): a += [np.stack([c0 + q * wd, y1 - t0 * (y1 - y0) - (.010 if t0[-1] > .9 else 0) * ss(.7, 1, t0), np.full(14, h)], -1) for q in (-1, 1)]
            V = np.concatenate(a); n = 14; F = []
            for i in range(n - 1):
                F += [[i, i + 1, n + i + 1, n + i], [2 * n + i, 3 * n + i, 3 * n + i + 1, 2 * n + i + 1], [i, 2 * n + i, 2 * n + i + 1, i + 1], [n + i, n + i + 1, 3 * n + i + 1, 3 * n + i]]
            F += [[0, n, 3 * n, 2 * n], [n - 1, 3 * n - 1, 4 * n - 1, 2 * n - 1]]
            s.ob["sole" + tag] = S.child(V, F).build(f"{s.name}.sole{tag}", s.arm, sm, 1)
            hh = max(heel, .022 if male else .006); pitch = np.arcsin(min(.6, heel / .165)) if heel else 0
            tc = .115 if not male else .15; hc = np.array([np.interp(tc, *_centre(P, t)), y1 - tc * (y1 - y0), .002]); down = np.array([0, np.sin(pitch), -np.cos(pitch)])
            rings, m = [], 20; q = np.linspace(0, 2 * np.pi, m, endpoint=False)
            for u in np.linspace(0, 1, 6):
                w = (.027 if not male else .036) * (1 - (.55 if heel else 0) * ss(0, .8, u) + (.06 * u if heel else 0)); l = (.026 if not male else .034) * (1 - (.5 if heel else 0) * ss(0, .8, u))
                rings.append(hc + down * hh * u + np.stack([w * np.sign(np.cos(q)) * np.abs(np.cos(q)) ** .75, l * np.sign(np.sin(q)) * np.abs(np.sin(q)) ** .75, 0 * q], -1))
            V = np.concatenate(rings); F = grid_faces(6, m, close=True) + [list(range(5 * m, 6 * m))[::-1]]
            import scipy.sparse as sp; W = np.zeros((len(V), len(BONES))); W[:, BI[foot]] = 1
            s.ob["heel" + tag] = Surf(V, F, sp.csr_matrix(W)).build(f"{s.name}.heel{tag}", s.arm, mat if not male else sm, 0)
        s.heel = heel

    def suit(s, cloth, shirt, tie, trouser=None, shoes=None, lapel=.092, button_dz=.045, loose=.013, tie_mat=True, handkerchief=None):
        T = s.T; cr = s.crotch; nz, ny = s.neckz, s.J("neck01")[1]; zb = s.waist + button_dz; zc = nz - .012; Tz = T.P[:, 2]
        hip, kn, an = s.J("upperleg01.L"), s.J("lowerleg01.L"), s.J("foot.L")
        # ---- trousers: straight fall, pressed crease, slight 1974 flare
        S = T.clip(lambda P: np.minimum(np.where(np.abs(P[:, 0]) < .33, s.waist + .03 - P[:, 2], -1), P[:, 2] - .035)); P = S.P; q = np.abs(P[:, 0]); z = P[:, 2]
        axx = np.interp(z, [an[2], kn[2], hip[2]], [an[0], kn[0], hip[0]]); axy = np.interp(z, [an[2], kn[2], hip[2]], [an[1], kn[1], hip[1]])
        leg = ss(cr + .02, cr - .10, z); dx, dy = q - axx, P[:, 1] - axy; rr = np.hypot(dx, dy) + 1e-9
        goal = np.interp(z, [.03, .12, kn[2], cr - .12], [.104, .096, .078, .084]) * (.92 if s.spec.get("weight", .5) < .55 else 1.0); r2 = np.maximum(rr + .010, goal)
        r2 = r2 + .010 * np.exp(-(dx / .012) ** 2); f = rr * (1 - leg) + r2 * leg; q2 = axx + dx / rr * f; P[:, 1] = axy + dy / rr * f - .008 * leg * ss(.3, 0, z)
        q2 = np.where(z < cr - .02, np.maximum(q2, .0025), q2); P[:, 0] = np.sign(P[:, 0] + 1e-9) * np.where(leg > 0, q2, q)
        tr = Surf(P, S.F, S.W).offset(.006 * (1 - leg)).smooth(2, .35)
        s.ob["trousers"] = tr.build(s.name + ".trousers", s.arm, trouser or cloth, 3, .0015, {"crease": .6 * s._crease(tr.P), **s.folds(tr.P, "legs")})
        # ---- jacket
        J = T.clip(lambda P: np.minimum(np.where(np.abs(P[:, 0]) < .3, P[:, 2] - cr - .010, 1), (.965 - s._arm_t(P)) * .2)); P = J.P; z = P[:, 2]
        tor = np.abs(P[:, 0]) < np.interp(z, [cr, nz], [.30, .17]); yc = np.interp(z, [cr, s.waist, nz], [np.median(P[(np.abs(z - v) < .03) & tor, 1]) for v in (cr + .05, s.waist, nz - .05)])
        armw = np.clip(s._arm_t(P) + 1, 0, 1); d = np.where(tor, loose + .010 * ss(s.waist + .02, cr, z), loose * .75)
        J = J.offset(d); P = J.P; w = ss(.70, .93, s._arm_t(P)) * (np.abs(P[:, 0]) > .3)            # the sleeve ends close to the cuff
        for i in np.where(w > 0)[0]: h = s.skin.bvh.find_nearest(Vector(P[i])); P[i] = P[i] * (1 - w[i]) + (np.array(h[0]) + np.array(h[1]) * .0105) * w[i]
        for z0 in np.linspace(cr, s.waist, 12):                                            # drape over the seat, not into it
            m = tor & (np.abs(P[:, 2] - z0) < .02)
            if m.sum() < 8: continue
            a, b = np.abs(P[m, 0]).max(), (P[m, 1].max() - P[m, 1].min()) / 2; cy = (P[m, 1].max() + P[m, 1].min()) / 2
            e = np.sqrt((P[m, 0] / a) ** 2 + ((P[m, 1] - cy) / b) ** 2); k = np.maximum(1, (.97 / np.maximum(e, .3))); k = 1 + (np.minimum(k, 1.3) - 1) * .5
            P[m, 0] *= k; P[m, 1] = cy + (P[m, 1] - cy) * k
        sh = s.J("upperarm01.L"); q = P.copy(); q[:, 0] = np.abs(q[:, 0]); P[:, 2] += .006 * gauss(q, sh + (0, 0, .05), (.05, .07, .05))   # shoulder padding
        if s.name == "ALBERTO":                                                           # a good jacket hangs: straight from the shoulder blades over the seat, a hand longer
            zu = s.waist + .25; Z = np.linspace(cr + .012, zu, 36); L = [P[tor & (np.abs(P[:, 2] - v) < .016)] for v in Z]; yb, yf, hw = (np.array([fn(q) for q in L]) for fn in (lambda q: q[:, 1].max(), lambda q: q[:, 1].min(), lambda q: np.abs(q[:, 0]).max())); low = Z < s.waist
            i = int(np.argmax(np.where(low, yb, -9))); e = int(np.argmin(np.where(Z < s.waist + .08, yf, 9))); h = int(np.argmax(np.where(low, hw, 0))); m2 = Z < s.waist + .14; jt = int(np.where(m2)[0][-1])
            fb = np.maximum(0, np.interp(Z, [Z[i], zu], [yb[i], yb[-1]]) - yb); ff = np.maximum(0, yf - yf[e]) * (Z < Z[e]); fs_ = np.maximum(0, np.interp(Z, [Z[h], Z[jt]], [hw[h], hw[jt]]) - hw) * m2; z = P[:, 2].copy(); on = tor & (z < zu); c_ = np.interp(z, Z, (yb + yf) / 2); k = (P[:, 1] - c_) / np.maximum(np.where(P[:, 1] > c_, np.interp(z, Z, yb) - c_, c_ - np.interp(z, Z, yf)), .02)
            P[:, 1] += on * (.85 * np.interp(z, Z, fb) * ss(.05, .75, k) - .8 * np.interp(z, Z, ff) * ss(.05, .75, -k)); P[:, 0] += on * .55 * np.interp(z, Z, fs_) * np.clip(P[:, 0] / np.interp(z, Z, hw), -1, 1); P[:, 2] -= tor * .050 * ss(s.waist, cr, z)
            for _ in range(2):                                                            # and never sinks into the trousers
                for i in np.where(tor & (P[:, 2] < s.waist + .02))[0]:
                    o, n, *_r = tr.bvh.find_nearest(Vector(P[i])); g = float((Vector(P[i]) - o).dot(n)); out = np.array([n[0], n[1], 0.]); m_ = np.linalg.norm(out)
                    if g < .012 and m_ > .3: P[i] += out / m_ * (.012 - g)
                k_ = (ss(s.waist + .06, s.waist - .02, P[:, 2]) * tor)[:, None]; P = P * (1 - k_) + Surf(P.copy(), J.F, J.W).smooth(2, .4).P * k_       # only below the waist: smoothing would shrink the shoulders
        J = Surf(P, J.F, J.W).smooth(4, .4)
        xe = lambda z: np.interp(z, [zb, zc], [.0, .082]); 
        def opening(P):
            r = np.abs(P[:, 0]); fr = P[:, 1] < ny + .015; cut = np.minimum(zb - P[:, 2], 0) ; v1 = np.where(fr & (P[:, 2] > zb), r - xe(P[:, 2]), 1.)
            v2 = np.where(fr & (P[:, 2] < zb - .16), r - .10 * ss(zb - .16, cr - .02, P[:, 2]) ** 2, 1.)
            nk = np.where(r < .12, nz + .020 + .05 * (P[:, 1] - ny) - .55 * np.maximum(0, r - .055) * 0 - P[:, 2], 1.); return np.minimum(np.minimum(v1, v2), nk)
        full = J; J = J.clip(opening)
        s.ob["jacket"] = J.build(s.name + ".jacket", s.arm, cloth, 3, .003, {"crease": s._crease(J.P), **s.folds(J.P, "top", zb)})
        # ---- shirt, collar with long points, tie
        Sh = T.offset(.004).clip(lambda P: np.minimum(np.minimum(P[:, 2] - zb + .06, nz + .020 + .25 * (P[:, 1] - ny) - P[:, 2]), .135 - np.abs(P[:, 0])))          # only as much shirt as the jacket shows
        s.ob["shirt"] = Sh.build(s.name + ".shirt", s.arm, shirt, 1)
        Cf = s.skin.clip(lambda P: np.where(np.abs(P[:, 0]) > .3, np.minimum(s._arm_t(P) - .74, 1.035 - s._arm_t(P)), -1.) * .2).offset(.0042).smooth(8, .5); Cf.X = {}; s.ob["cuffs"] = Cf.build(s.name + ".cuffs", s.arm, shirt, 1, .0014)
        hd = s.skin; n = 61; th = np.linspace(-1, 1, n) * np.pi * .994; pt = np.abs(th) / np.pi; tp = nz + .024                       # 0 back .. 1 front
        m = (np.abs(hd.P[:, 2] - nz - .022) < .008) & (np.abs(hd.P[:, 0]) < .1); cy = (hd.P[m, 1].min() + hd.P[m, 1].max()) / 2
        def neck_r(th, z, sm=5):                                 # distance from the neck axis to the skin, eased round the neck
            out = []
            for a, zz in zip(th, np.broadcast_to(z, th.shape)):
                hit = hd.bvh.ray_cast(Vector((0, cy, float(zz))), Vector((np.sin(a), np.cos(a), 0)), .2); out.append(min(hit[3], .080) if hit[0] else .06)
            o = np.array(out); k = np.exp(-np.linspace(-2, 2, 2 * sm + 1) ** 2); k /= k.sum(); return np.maximum(np.convolve(np.pad(o, sm, "edge"), k, "valid"), o - .0015)
        def rest_on(surf, R, w, gap):                              # let the points of a collar lie on the cloth beneath
            gap = np.broadcast_to(gap, len(R))
            for i in range(len(R)):
                if w[i] <= 0: continue
                o = (Vector((R[i, 0], cy - .16, R[i, 2])), Vector((0, 1, 0)), .30); hit, sk = surf.bvh.ray_cast(*o), hd.bvh.ray_cast(*o); y = min([q[0].y - e for q, e in ((hit, 0.), (sk, .0065)) if q[0]] or [R[i, 1] + gap[i]]); R[i, 1] = R[i, 1] * (1 - w[i]) + (y - gap[i]) * w[i]
            k = np.exp(-np.linspace(-1.6, 1.6, 7) ** 2); k /= k.sum(); y = np.convolve(np.pad(R[:, 1], 3, "reflect", reflect_type="odd"), k, "valid"); R[:, 1] = np.where(w > .02, np.minimum(y, R[:, 1] + .002), R[:, 1]); return R
        zt = nz + .034 - .026 * ss(.15, 1., pt); r_ = neck_r(th, zt) + .0045; ring = lambda o, dz=0.: np.stack([np.sin(th) * (r_ + o), cy + np.cos(th) * (r_ + o), zt + dz], -1); base_ = np.stack([np.sin(th) * (neck_r(th, zt - .022) + .0040), cy + np.cos(th) * (neck_r(th, zt - .022) + .0040), zt - .024], -1)
        g = ss(.60, .985, pt); fall = .038 + .036 * ss(.50, .93, pt); edge = ring(.0125); edge[:, 2] = zt - fall; edge[:, 0] += np.sign(th) * (.052 * ss(.62, .975, pt)); f_ = ss(.55, .80, pt); edge = rest_on(Sh, edge, f_, .0045); rows = [base_, ring(0., -.004), ring(.0016, .0015)]; top_ = ring(.0040, .0)
        for v in (.0, .12, .35, .62, .85, 1.0): q = top_ * (1 - v) + edge * v; q = q + np.stack([np.sin(th), np.cos(th), 0 * th], -1) * (.0045 * np.sin(np.pi * v ** .7))[..., None]; rows.append(rest_on(Sh, q, f_ * ss(.15, .8, v), .0050 + .0035 * np.sin(np.pi * v)))
        collar_ = Sh.child(np.concatenate(rows), grid_faces(9, n)); s.ob["collar"] = collar_.build(s.name + ".collar", s.arm, shirt, 1, .0010)
        if tie_mat:
            kz = nz - .004; u = np.linspace(0, 1, 16)[:, None]; v = np.linspace(-1, 1, 7)[None]; w = np.interp(u, [0, .1, 1], [.014, .020, .048])
            G = np.stack([v * w, kz - .012 - u * (kz - .012 - zb + .02) + 0 * v], -1); s.ob["tie"] = project(Sh, G, .007 + .004 * (1 - np.abs(v) ** 2) + 0 * u).build(s.name + ".tie", s.arm, tie, 1, .002)
            nu, nv = 9, 11; u2, v2 = np.linspace(0, 1, nu)[:, None], np.linspace(-1, 1, nv)[None]; hw = np.interp(u2, [0, .15, .55, 1], [.0165, .0225, .0205, .0135]); X, Z = v2 * hw * .92, kz + .013 - u2 * .043 + 0 * v2; Y = np.full(X.shape, 9.)      # four-in-hand, wide as in 1974
            for a in range(nu):
                for b in range(nv): Y[a, b] = min([q[0].y for q in (Sh.bvh.ray_cast(Vector((X[a, b], cy - .16, Z[a, b])), Vector((0, 1, 0)), .3), hd.bvh.ray_cast(Vector((X[a, b], cy - .16, Z[a, b])), Vector((0, 1, 0)), .3)) if q[0]] or [cy - .05])
            y0 = Y.min(1, keepdims=True); y0 = np.minimum(y0, np.interp(u2, [0, 1], [y0[1:-1].min(), y0[-1, 0]])); Y = y0 - .0045 - .0095 * np.maximum(0, 1 - np.abs(v2) ** 2.4) ** .6 * np.interp(u2, [0, .2, .8, 1], [.55, 1., .95, .6]) + .006 * np.abs(v2) ** 4
            s.ob["knot"] = Sh.child(np.stack([X, Y, Z], -1).reshape(-1, 3), [f[::-1] for f in grid_faces(nu, nv)]).build(s.name + ".knot", s.arm, tie, 1, .003)
        # ---- wide lapels and jacket collar
        for sg, tag in ((1, "L"), (-1, "R")):
            u = np.linspace(0, 1, 18)[:, None]; v = np.linspace(0, 1, 7)[None]; zz = zb + u * (zc - .045 - zb); wd = lapel * (u ** .85) * np.where(u > .97, .97, 1)
            G = np.stack([sg * (xe(zz) - .002 + v * wd), zz - .012 * v * u + .0 * v], -1); L = project(full, G, .0035 + .0045 * np.clip(v * 1.6, 0, 1) + 0 * u)
            if sg < 0: L.F = [f[::-1] for f in L.F]
            s.ob["lapel" + tag] = L.build(f"{s.name}.lapel{tag}", s.arm, cloth, 1, .0012)
        th = np.linspace(-1, 1, 33) * np.pi * (.43 if s.name != "ALBERTO" else .33); pt = np.abs(th) / np.pi; rows = []                      # his ends stay under the linen
        for o, h, g in ((.010, .0, 0), (.014, .003, .1), (.020, -.012, .5), (.026, -.022, 1.0)):
            z = nz + .012 - .050 * ss(.20, .60, pt) + h - .010 * g * ss(.4, .6, pt); rr = neck_r(th, nz + .02) + o + .003; rows.append(np.stack([np.sin(th) * (rr + .024 * ss(.25, .6, pt)), cy + np.cos(th) * rr - .010 * ss(.35, .6, pt), z], -1)); q = rows[-1]; q[:, 0] = np.sign(th) * np.maximum(np.abs(q[:, 0]), .082 * ss(.28, .46, pt)); rows[-1] = rest_on(full, rows[-1], ss(.40, .60, pt), .004 + .5 * o * .4)

        Q = np.concatenate(rows); lv = collar_.bvh                                      # the shirt's points were worn over the jacket: the wool stays beneath the linen
        for i in range(len(Q)):
            h = [q[0].y for dx, dz in ((0, 0), (.006, 0), (-.006, 0), (0, .006), (0, -.006)) for q in (lv.ray_cast(Vector((Q[i, 0] + dx, cy - .20, Q[i, 2] + dz)), Vector((0, 1, 0)), .20),) if q[0]]
            if h: Q[i, 1] = max(Q[i, 1], max(h) + .005)
        s.ob["jcollar"] = full.child(Q, grid_faces(4, 33)).build(s.name + ".jcollar", s.arm, cloth, 1, .002)
        bt = mt.simple("LC.button", "2c1a0e", .3, coat=.4)
        for k, z in enumerate((zb - .012, zb - .105)):
            G = np.stack(np.meshgrid(np.linspace(-1, 1, 7), np.linspace(1, -1, 7)), -1); r = np.maximum(np.abs(G).max(-1), 1e-6)[..., None]; G = G * (r / np.maximum(np.linalg.norm(G, axis=-1, keepdims=True), 1e-6)) * .0105
            G = G + np.array([.012, z]); s.ob[f"btn{k}"] = project(full, G, .006).build(f"{s.name}.btn{k}", s.arm, bt, 1, .003)

def chest_hair(h, colour="15100c", n=2600):
    """Curls over the breastbone and down to the navel."""
    r = np.random.default_rng(8); z1, z0 = h.neckz - .085, h.waist - .02; R, D, N, L, FC = [], [], [], [], []
    for _ in range(n * 3):
        z = r.uniform(z0, z1); v = (z - z0) / (z1 - z0); w = np.interp(v, [0, .35, .72, 1], [.022, .030, .088, .040]); x = r.normal(0, w * .62)
        if abs(x) > w * 1.6 or len(R) >= n: continue
        q = h.skin.bvh.ray_cast(Vector((x, -1, z)), Vector((0, 1, 0)))
        if q[0] is None: continue
        nn = np.array(q[1]); nn = nn if nn[1] < 0 else -nn; a = r.uniform(0, 6.28); d = np.array([np.cos(a) * .7 - np.sign(x) * .5, 0, np.sin(a) * .7 - .5]); d -= nn * (d @ nn); R.append(np.array(q[0])); D.append(unit(unit(d) + nn * .55)); N.append(nn); L.append(r.uniform(.009, .022)); FC.append(q[2])
    P, F, sid = ribbons(np.array(R), np.array(D), np.array(N), np.array(L), .00016, 5, -.55); h.ob["chest"] = h.skin.child(P, F, np.array(FC)[sid]).build(h.name + ".chest", h.arm, mt.strand(h.name + ".chestm", colour), 0)

def trunks(h, mat):
    T = h.T; S = T.offset(.004).clip(lambda P: np.minimum(np.where(np.abs(P[:, 0]) < .33, h.waist - .055 - P[:, 2], -1), P[:, 2] - h.crotch + .055)); h.ob["trunks"] = S.build(h.name + ".trunks", h.arm, mat, 1, .0015)

def _centre(P, t):
    b = np.linspace(0, 1, 9); c = [np.median(P[np.abs(t - x) < .09, 0]) if (np.abs(t - x) < .09).any() else np.median(P[:, 0]) for x in b]; return b, np.array(c)

# ------------------------------------------------------------------ rigid accessories
def lathe(name, prof, mat, seg=24, smooth=True):
    pr = np.array(prof, float); a = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    P = np.stack([pr[:, :1] * np.cos(a), pr[:, :1] * np.sin(a), np.repeat(pr[:, 1:], seg, 1)], -1).reshape(-1, 3)
    return Surf(P, [f[::-1] for f in grid_faces(len(pr), seg, close=True)]).build(name, None, mat, 1 if smooth else 0)

def sunglasses(name, frame, lens, w=.0315, h=.0275, bridge=.0105, wrap=.30, temple=.125, thick=.0042):
    """Large 1970s frames. Origin at the bridge, facing -Y."""
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root); parts = []; n = 48; a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    def rim(o):                                                               # soft square, dropped outwards
        c, s_ = np.cos(a), np.sin(a); e = .70; x = np.sign(c) * np.abs(c) ** e * (w + o); z = np.sign(s_) * np.abs(s_) ** e * (h + o); return x, z - .10 * x * (z < 0) * 1
    for sg in (1, -1):
        cx = sg * (bridge + w); curve = lambda x: wrap * np.maximum(0, np.abs(x) - bridge) ** 2 * 7
        rows = []
        for o, d in ((0, 0), (thick * .5, -.0022), (thick, 0), (thick * .5, .0022)):
            x, z = rim(o); X = cx + sg * x; rows.append(np.stack([X, curve(X) + d, z], -1))
        rows.append(rows[0]); F = grid_faces(5, n, close=True); F = F if sg < 0 else [f[::-1] for f in F]
        parts.append(Surf(np.concatenate(rows), F).build(name + f".rim{sg}", None, frame, 1))
        x, z = rim(.0006); P = [];
        for k in np.linspace(0, 1, 7): X = cx + sg * x * k; P.append(np.stack([X, curve(X) - .0035 * (1 - k ** 2), z * k], -1))
        F = grid_faces(7, n, close=True); parts.append(Surf(np.concatenate(P), F if sg > 0 else [f[::-1] for f in F]).build(name + f".lens{sg}", None, lens, 1))
        xo = bridge + 2 * w + thick * .6; y0 = float(curve(np.array([xo]))[0]); t = np.linspace(0, 1, 14); yy = y0 + t * temple
        zc = .010 - .030 * ss(.72, 1, t); xx = sg * (xo + .0025 - .002 * t); hh = np.interp(t, [0, .15, 1], [.0075, .0045, .0040]); sec = [(-1, -1), (-1, 1), (1, 1), (1, -1)]
        P = np.stack([np.stack([xx + q * .0016, yy, zc + r * hh], -1) for q, r in sec], 1).reshape(-1, 3); parts.append(Surf(P, grid_faces(14, 4, close=True) + [[0, 1, 2, 3], [55, 54, 53, 52]]).build(name + f".temple{sg}", None, frame, 1))
    t = np.linspace(-1, 1, 9); P = []
    for q, r in ((-1, -1), (-1, 1), (1, 1), (1, -1)): P.append(np.stack([t * (bridge + .001), .0005 + q * .0022 + 0 * t, .009 + .003 * (1 - t ** 2) + r * .003], -1))
    P = np.stack(P, 1).reshape(-1, 3); parts.append(Surf(P, grid_faces(9, 4, close=True)).build(name + ".bridge", None, frame, 1))
    for p in parts: p.parent = root
    return root

def earrings(h, mat, r=.0042):
    for sg in (1, -1):
        P = h.skin.P; m = (P[:, 0] * sg > .055) & (P[:, 2] < h.nose[2] + .012) & (P[:, 2] > h.mouth[2] - .02) & (P[:, 1] > h.eyec[1] + .03)
        q = P[m]; k = q[np.argmin(q[:, 2] - .25 * q[:, 0] * sg)]; a = np.linspace(-np.pi / 2, np.pi / 2, 10)
        o = lathe(f"{h.name}.pearl{sg}", np.c_[np.maximum(np.cos(a), .001) * r, np.sin(a) * r], mat); o.location = k + np.array([sg * .0015, -.002, -.004]); bpy.context.view_layer.update(); bone_parent(o, h.arm, "head")

def headscarf(h, mat):
    """Black kerchief: the skull enlarged, relaxed, with an opening for the face and knotted under the chin."""
    S = Surf(h.skin.P, h.skin.F, h.skin.W); e, m = h.eyec, h.mouth; zc = (e[2] + .012 + m[2]) / 2
    def f(P):
        front = P[:, 1] < h.groom.C[1] + .02; ell = (np.abs(P[:, 0]) / .063) ** 2 + ((P[:, 2] - zc) / .083) ** 2 - 1
        return np.where(front, np.minimum(ell * .05, 9), 9) + 0 * ell
    S = S.clip(lambda P: np.minimum(P[:, 2] - h.neckz - .005, .14 - np.abs(P[:, 0]))).offset(.013).smooth(14, .5).clip(f).offset(.004)
    P = S.P; back = ss(h.groom.C[1], h.groom.C[1] + .09, P[:, 1]) * ss(e[2] + .01, h.neckz + .01, P[:, 2]); P[:, 1] += .030 * back; P[:, 0] *= 1 + .16 * back
    h.ob["scarf"] = S.build(h.name + ".scarf", h.arm, mat, 1, .0018, {"crease": np.full(len(P), .8)}); return S

def cassock_collar(h, mat):
    """Roman collar."""
    z = h.neckz + .030; q = h.skin.P[np.abs(h.skin.P[:, 2] - z) < .010]; q = q[np.abs(q[:, 0]) < .1]; ax, cy, ay = np.abs(q[:, 0]).max() + .004, (q[:, 1].max() + q[:, 1].min()) / 2, (q[:, 1].max() - q[:, 1].min()) / 2 + .004
    a = np.linspace(0, 2 * np.pi, 40, endpoint=False); P = np.concatenate([np.stack([(ax + o) * np.cos(a), cy + (ay + o) * np.sin(a), np.full(40, z + d) - .014 * (np.sin(a) < 0) * -np.sin(a)], 1) for d, o in ((-.022, .003), (-.02, .004), (.016, .002), (.017, 0))])
    h.ob["roman"] = h.skin.child(P, [f[::-1] for f in grid_faces(4, 40, close=True)]).build(h.name + ".roman", h.arm, mat, 1)

def stole(h, mat, surf):
    """Violet stole hanging over the cassock."""
    for sg, tag in ((1, "L"), (-1, "R")):
        u = np.linspace(0, 1, 26)[:, None]; v = np.linspace(-1, 1, 5)[None]; z = h.neckz + .01 - u * .78; x = sg * np.interp(u, [0, .12, 1], [.070, .085, .080]) + v * np.interp(u, [0, 1], [.032, .050])
        G = np.stack([x, z + 0 * v], -1); o = project(surf, G, .010)
        o.P[:, 1] = np.minimum(o.P[:, 1], np.repeat(np.minimum.accumulate(o.P.reshape(26, 5, 3)[:, :, 1], 0)[:, :], 1, 0).ravel() + .0); h.ob["stole" + tag] = o.build(f"{h.name}.stole{tag}", h.arm, mat, 1, .002)
