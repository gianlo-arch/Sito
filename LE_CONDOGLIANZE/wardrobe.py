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
    wd = (w * (1 - .85 * t))[None, :, None] * side[:, None] / 2
    P = np.stack([c - wd, c + wd], 2).reshape(-1, 3); F = []
    for i in range(n):
        o = i * 2 * (segs + 1)
        for k in range(segs): a = o + 2 * k; F.append([a, a + 1, a + 3, a + 2])
    return P, F, np.repeat(np.arange(n), 2 * (segs + 1))

class Human:
    def __init__(s, name, spec):
        s.name, s.spec = name, spec; s.c = morph(spec); s.arm = build_armature(name, s.c); s.ob = {}
        s.male = spec["gender"] == "male"; s.age = float(np.clip((spec["age"] - 25) / 45, 0, 1))
        c = s.c; s.eL, s.eR = c[14598:14670].mean(0), c[14670:14742].mean(0); s.eyec = (s.eL + s.eR) / 2
        s.mouth = c[14590:14598].mean(0); s.J = lambda b, e="head": joint_pos(c, rig_def()[0][b][e])
        s.skin = Surf.from_base(c, BODY, expr=True); s.T = Surf.from_base(c, TIGHTS)
        near = (np.abs(c[:13380, 0]) < .004) & (c[:13380, 2] < s.eyec[2]) & (c[:13380, 2] > s.mouth[2])
        i = np.where(near)[0]; s.nose = c[i[np.argmin(c[i, 1])]]
        t = s.T.P; m = (np.abs(t[:, 0]) < .012) & (t[:, 2] > .4); s.crotch = t[m, 2].min()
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
        line = s.eyec[2] + s.spec.get("hairline", .043); hv *= np.where((s.c[:13380, 1] < s.eyec[1] + .075) & (np.abs(s.c[:13380, 0]) < .066), ss(line, line + .010, s.c[:13380, 2]), 1)
        kk = {tuple(np.round(p, 6)): i for i, p in enumerate(s.c[:13380])}; 
        for _ in range(3):                                         # soft hairline
            acc, cnt = np.zeros(13380), np.zeros(13380)
            FF = np.array(s.skin.F); m4 = hv[FF].mean(1); [np.add.at(acc, FF[:, j], m4) for j in range(4)]; [np.add.at(cnt, FF[:, j], 1) for j in range(4)]; hv = acc / np.maximum(cnt, 1)
        A["scalp"] = np.array([hv[kk[tuple(np.round(p, 6))]] for p in P])
        A["smudge"] = gauss(P, s.mouth + (.0235, -.02, -.0045), (.0035, .05, .0022))
        ob = S.build(s.name + ".body", s.arm, mt.skin(s.name + ".skin", tone, age=s.age, **kw), sub, attrs=A, expr=True)
        # default UVs for the painted masks
        remap = {tuple(np.round(p, 6)): i for i, p in enumerate(s.c[:13380])}; _, vt, F0, FT, _, _ = base()
        fuv = {tuple(sorted(f)): (f, t) for f, t in zip(F0, FT) if f[0] < 13380}
        idx = [remap[tuple(np.round(p, 6))] for p in P]; uv = ob.data.uv_layers.new(name="UVMap"); buf = []
        for f in S.F:
            g = [idx[i] for i in f]; f0, t0 = fuv[tuple(sorted(g))]; d = dict(zip(f0, t0)); buf += [vt[d[k]] for k in g]
        uv.data.foreach_set("uv", np.array(buf, np.float32).ravel()); s.ob["body"] = ob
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
            s.ob[nm] = Surf.from_base(s.c, r, expr=True).build(f"{s.name}.{nm}", s.arm, m, 1, expr=True)

    def lashes(s, colour="0b0807", L=1.0, up=90, lo=45):
        r = np.random.default_rng(4)
        for side, rng, C in (("L", LASH_L, s.ecL), ("R", LASH_R, s.ecR)):
            S = Surf.from_base(s.c, rng, expr=True); q = S.P[np.array(S.F)]; d = np.linalg.norm(q - C, axis=2)
            isup = q.mean(1)[:, 2] > np.median(q.mean(1)[:, 2]); roots, dirs, nr, ln, fc = [], [], [], [], []
            w = np.linalg.norm(q[:, 0] - q[:, 2], axis=1)
            for k in range(up + lo):
                pool = np.where(isup if k < up else ~isup)[0]; f = r.choice(pool); o = np.argsort(d[f]); a, b, c, e = q[f][o]
                if np.linalg.norm(a - c) > np.linalg.norm(a - e): c, e = e, c
                u = r.random(); p0, p1 = a * (1 - u) + b * u, c * (1 - u) + e * u; v = p1 - p0; ll = np.linalg.norm(v) + 1e-9
                roots.append(p0); dirs.append(v / ll); nr.append(np.array([0, 0, 1. if k < up else -1.])); ln.append((.0085 if k < up else .0045) * L * r.uniform(.8, 1.1)); fc.append(f)
            P, F, sid = ribbons(np.array(roots), np.array(dirs), np.array(nr), np.array(ln), .00022, 4, .38)
            s.ob["lash" + side] = S.child(P, F, np.array(fc)[sid]).build(f"{s.name}.lash{side}", s.arm, mt.strand("LC.lash", colour), 0, expr=True)

    def brows(s, colour="1a0f0a", thick=1.0, n=300, arch=1.0, dz=0., wide=1.0):
        r = np.random.default_rng(5); R, D, N, L, FC = [], [], [], [], []
        for sg in (1, -1):
            e = s.eL if sg > 0 else s.eR; x0 = abs(e[0])
            for _ in range(n):
                t = r.random() ** .9; sp_ = r.normal(0, .0017 * thick * (1 - .55 * t))
                x = (x0 - .017 * wide) + .040 * wide * t; z = e[2] + .0185 + dz + .0065 * arch * np.sin(np.pi * min(1, t * .86 + .05)) ** 1.0 - .004 * t + sp_
                h = s.skin.bvh.ray_cast(Vector((sg * x, -1, z)), Vector((0, 1, 0)))
                if h[0] is None: continue
                a = np.radians(72 - 78 * ss(0, .45, t) - 14 * t + r.normal(0, 9)); nn = np.array(h[1]); nn = nn if nn[1] < 0 else -nn
                d = np.array([sg * np.cos(a), 0, np.sin(a)]); d -= nn * (d @ nn); d = unit(d) + nn * .22
                R.append(np.array(h[0])); D.append(unit(d)); N.append(nn); L.append(r.uniform(.0055, .0085)); FC.append(h[2])
        P, F, sid = ribbons(np.array(R), np.array(D), np.array(N), np.array(L), .00020, 3, -.12)
        s.ob["brows"] = s.skin.child(P, F, np.array(FC)[sid]).build(s.name + ".brows", s.arm, mt.strand(s.name + ".browm", colour), 0, expr=True)

    def hair(s, style, mat, sway=False, r0=.00008, **kw):
        g = gr.Groom(s.c, sum(map(ord, s.name))); s.groom = g
        s.ob["hair"] = gr.to_curves(s.name + ".hair", style(g, **kw), mat, s.arm, r0, r0 * .45, sway); return s.ob["hair"]

    # ------------------------------------------------------------- tailoring
    def _arm_t(s, P):
        el, wr = s.J("lowerarm01.L"), s.J("wrist.L"); q = P.copy(); q[:, 0] = np.abs(q[:, 0]); ax = wr - el
        return np.where(q[:, 0] > el[0] * .93, (q - el) @ ax / (ax @ ax), -1)
    def _crease(s, P):
        q = P.copy(); q[:, 0] = np.abs(q[:, 0]); k = 0
        for b, r in (("lowerarm01.L", .07), ("upperarm01.L", .09), ("lowerleg01.L", .09), ("upperleg01.L", .12)): k = k + gauss(q, s.J(b), r)
        return np.clip(k + .5 * gauss(P, np.array([0, 0, s.waist]), (.2, .3, .07)), 0, 1)

    def dress(s, mat, hem=.40, neck=(.035, .0), vneck=0., sleeve=1.0, flare=.0, belt=None):
        """neck=(drop below the throat, extra width); vneck = depth of a V at the front"""
        T = s.T; hip = s.crotch + .03; nz, ny = s.neckz, s.J("neck01")[1]
        def f(P):
            r = np.abs(P[:, 0]); front = P[:, 1] < ny
            line = nz + .012 - neck[0] * front + .10 * np.maximum(0, r - .055 - neck[1]) - 0. * r
            line = np.where(front & (r < .10), np.minimum(line, nz + .01 - vneck + r * (vneck / .075 if vneck else 0) + (0 if vneck else 9)), line)
            neckv = np.where(r < .115, line - P[:, 2], 1.)
            return np.minimum(np.minimum(neckv, P[:, 2] - hip), (sleeve - s._arm_t(P)) * .2)
        top = T.offset(.0035).clip(f)
        K = Surf.from_base(s.c, SKIRT).offset(.002); z = K.P[:, 2]; k = ss(s.crotch, hem, z) * flare; cx = 0
        K.P[:, 0] *= 1 + k; K.P[:, 1] = K.P[:, 1].mean() + (K.P[:, 1] - K.P[:, 1].mean()) * (1 + k)
        a = np.arctan2(K.P[:, 1] - K.P[:, 1].mean(), K.P[:, 0]); gore = .004 * np.sin(a * 9) * ss(s.crotch + .1, hem, z)   # soft gores
        K.P += K.N * gore[:, None]; K = K.clip(K.P[:, 2] - hem)
        s.ob["dress"] = top.build(s.name + ".dress", s.arm, mat, 1, .0016, {"crease": s._crease(top.P)})
        s.ob["skirt"] = K.build(s.name + ".skirt", s.arm, mat, 1, .0016, {"crease": .35 * np.ones(len(K.P))})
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
        s.ob["trousers"] = tr.build(s.name + ".trousers", s.arm, trouser or cloth, 1, .0015, {"crease": .6 * s._crease(tr.P)})
        # ---- jacket
        J = T.clip(lambda P: np.minimum(np.where(np.abs(P[:, 0]) < .3, P[:, 2] - cr - .010, 1), (.965 - s._arm_t(P)) * .2)); P = J.P; z = P[:, 2]
        tor = np.abs(P[:, 0]) < np.interp(z, [cr, nz], [.30, .17]); yc = np.interp(z, [cr, s.waist, nz], [np.median(P[(np.abs(z - v) < .03) & tor, 1]) for v in (cr + .05, s.waist, nz - .05)])
        armw = np.clip(s._arm_t(P) + 1, 0, 1); d = np.where(tor, loose + .010 * ss(s.waist + .02, cr, z), loose * .75)
        J = J.offset(d); P = J.P
        for z0 in np.linspace(cr, s.waist, 12):                                            # drape over the seat, not into it
            m = tor & (np.abs(P[:, 2] - z0) < .02)
            if m.sum() < 8: continue
            a, b = np.abs(P[m, 0]).max(), (P[m, 1].max() - P[m, 1].min()) / 2; cy = (P[m, 1].max() + P[m, 1].min()) / 2
            e = np.sqrt((P[m, 0] / a) ** 2 + ((P[m, 1] - cy) / b) ** 2); k = np.maximum(1, (.97 / np.maximum(e, .3))); k = 1 + (np.minimum(k, 1.3) - 1) * .5
            P[m, 0] *= k; P[m, 1] = cy + (P[m, 1] - cy) * k
        sh = s.J("upperarm01.L"); q = P.copy(); q[:, 0] = np.abs(q[:, 0]); P[:, 2] += .010 * gauss(q, sh + (0, 0, .05), (.05, .07, .05))   # shoulder padding
        J = Surf(P, J.F, J.W).smooth(4, .4)
        xe = lambda z: np.interp(z, [zb, zc], [.0, .082]); 
        def opening(P):
            r = np.abs(P[:, 0]); fr = P[:, 1] < ny + .015; cut = np.minimum(zb - P[:, 2], 0) ; v1 = np.where(fr & (P[:, 2] > zb), r - xe(P[:, 2]), 1.)
            v2 = np.where(fr & (P[:, 2] < zb - .16), r - .10 * ss(zb - .16, cr - .02, P[:, 2]) ** 2, 1.)
            nk = np.where(r < .12, nz + .020 + .05 * (P[:, 1] - ny) - .55 * np.maximum(0, r - .055) * 0 - P[:, 2], 1.); return np.minimum(np.minimum(v1, v2), nk)
        full = J; J = J.clip(opening)
        s.ob["jacket"] = J.build(s.name + ".jacket", s.arm, cloth, 1, .003, {"crease": s._crease(J.P)})
        # ---- shirt, collar with long points, tie
        Sh = T.offset(.004).clip(lambda P: np.minimum(np.minimum(P[:, 2] - zb + .06, nz + .020 + .25 * (P[:, 1] - ny) - P[:, 2]), .20 - np.abs(P[:, 0])))
        s.ob["shirt"] = Sh.build(s.name + ".shirt", s.arm, shirt, 1)
        Cf = T.offset(.0055).clip(lambda P: np.minimum(s._arm_t(P) - .85, 1.03 - s._arm_t(P)) * .2); s.ob["cuffs"] = Cf.build(s.name + ".cuffs", s.arm, shirt, 1, .0012)
        hd = s.skin; n = 41; th = np.linspace(-1, 1, n) * np.pi * .985; tp = nz + .024; rows = []
        def ringr(zv):
            m = np.abs(hd.P[:, 2] - zv) < .008; q = hd.P[m]; q = q[np.abs(q[:, 0]) < .1]; return np.abs(q[:, 0]).max(), q[:, 1].min(), q[:, 1].max()
        ax, yf, yb = ringr(nz + .030); cy, ay = (yf + yb) / 2, (yb - yf) / 2
        def neck_r(th, z):                                       # distance from the neck axis to the skin
            out = []
            for a, zz in zip(th, np.broadcast_to(z, th.shape)):
                hit = hd.bvh.ray_cast(Vector((0, cy, float(np.clip(zz, nz + .012, nz + .05)))), Vector((np.sin(a), np.cos(a), 0)), .2); out.append(min(hit[3], .085) if hit[0] else .06)
            k = np.array([.25, .5, .25]); o = np.array(out); return np.convolve(np.pad(o, 1, "edge"), k, "valid")
        pt = np.abs(th) / np.pi                     # 0 back .. 1 front
        for o, h, g in ((.0035, 0, 0), (.0065, .001, 0), (.0090, -.010, .10), (.0125, -.022, .5), (.0155, -.030, 1.0)):
            z = tp - .020 * pt ** 1.5 + h - g * .040 * ss(.72, .97, pt); lat = g * .016 * ss(.75, .97, pt)
            rr = neck_r(th, tp - .020 * pt ** 1.5) + o; rows.append(np.stack([np.sin(th) * rr + np.sign(th) * lat, cy + np.cos(th) * rr - .010 * g * ss(.7, 1, pt), z], -1))
        s.ob["collar"] = Sh.child(np.concatenate(rows), grid_faces(5, n)).build(s.name + ".collar", s.arm, shirt, 1, .0012)
        if tie_mat:
            kz = tp - .034; u = np.linspace(0, 1, 16)[:, None]; v = np.linspace(-1, 1, 7)[None]; w = np.interp(u, [0, .1, 1], [.012, .017, .046])
            G = np.stack([v * w, kz - .012 - u * (kz - .012 - zb + .02) + 0 * v], -1); s.ob["tie"] = project(Sh, G, .007 + .004 * (1 - np.abs(v) ** 2) + 0 * u).build(s.name + ".tie", s.arm, tie, 1, .002)
            u2 = np.linspace(0, 1, 6)[:, None]; G = np.stack([v * np.interp(u2, [0, 1], [.021, .013]), kz + .012 - u2 * .034 + 0 * v], -1)
            s.ob["knot"] = project(Sh, G, .009 + .010 * (1 - np.abs(v) ** 2.5) + 0 * u2).build(s.name + ".knot", s.arm, tie, 1, .004)
        # ---- wide lapels and jacket collar
        for sg, tag in ((1, "L"), (-1, "R")):
            u = np.linspace(0, 1, 18)[:, None]; v = np.linspace(0, 1, 7)[None]; zz = zb + u * (zc - .045 - zb); wd = lapel * (u ** .85) * np.where(u > .97, .97, 1)
            G = np.stack([sg * (xe(zz) - .002 + v * wd), zz - .012 * v * u + .0 * v], -1); L = project(full, G, .0035 + .0045 * np.clip(v * 1.6, 0, 1) + 0 * u)
            if sg < 0: L.F = [f[::-1] for f in L.F]
            s.ob["lapel" + tag] = L.build(f"{s.name}.lapel{tag}", s.arm, cloth, 1, .0012)
        th = np.linspace(-1, 1, 33) * np.pi * .80; pt = np.abs(th) / np.pi; rows = []
        for o, h, g in ((.010, .0, 0), (.014, .003, .1), (.020, -.012, .5), (.027, -.034, 1.0)):
            z = nz + .012 - .050 * ss(.25, .8, pt) + h - .012 * g * ss(.5, .8, pt); rr = neck_r(th, nz + .02) + o + .003; rows.append(np.stack([np.sin(th) * (rr + .026 * ss(.3, .8, pt)), cy + np.cos(th) * rr - .016 * ss(.45, .8, pt), z], -1))
        s.ob["jcollar"] = full.child(np.concatenate(rows), grid_faces(4, 33)).build(s.name + ".jcollar", s.arm, cloth, 1, .002)
        bt = mt.simple("LC.button", "2c1a0e", .3, coat=.4)
        for k, z in enumerate((zb - .012, zb - .105)):
            G = np.stack(np.meshgrid(np.linspace(-1, 1, 7), np.linspace(1, -1, 7)), -1); r = np.maximum(np.abs(G).max(-1), 1e-6)[..., None]; G = G * (r / np.maximum(np.linalg.norm(G, axis=-1, keepdims=True), 1e-6)) * .0105
            G = G + np.array([.012, z]); s.ob[f"btn{k}"] = project(full, G, .006).build(f"{s.name}.btn{k}", s.arm, bt, 1, .003)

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
