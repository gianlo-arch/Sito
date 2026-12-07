"""Motion capture reale (camminata e corsa, archivi CMU/SFU via DeepMimic, distribuiti con pybullet_data)
ritrasferito sui rig MPFB.

Formato DeepMimic: per frame [dt, pos radice(3), q radice, q petto, q collo, q anca dx, ginocchio dx (1),
q caviglia dx, q spalla dx, gomito dx (1), q anca sx, ginocchio sx, q caviglia sx, q spalla sx, gomito sx],
quaternioni (w, x, y, z); asse Y in alto, X avanti, Z a destra. A riposo braccia e gambe sono verticali.

Tutto viene convertito nello spazio armatura MPFB (avanti -Y, sinistra +X, alto +Z) come rotazioni
"mondo" di segmento rispetto alla posa di riposo; il ciclo è riallineato con fase 0 = appoggio del piede
sinistro, come la fase di motion.Track.
"""
import json
import math
from pathlib import Path

from mathutils import Matrix, Quaternion, Vector

ROOT = Path(__file__).resolve().parents[1]
S = 0.25  # scala dell'URDF DeepMimic
OFF = {"hip.R": (0, 0, 0.339548), "hip.L": (0, 0, -0.339548), "knee": (0, -1.686184, 0),
       "ankle": (0, -1.639480, 0)}
L_DM = (1.686184 + 1.639480) * S                     # anca -> caviglia
C3 = Matrix(((0, 0, -1), (-1, 0, 0), (0, 1, 0)))     # DeepMimic -> armatura
CQ = C3.to_quaternion()
SEG = ("pelvis", "chest", "neck", "thigh.L", "shin.L", "foot.L", "thigh.R", "shin.R", "foot.R",
       "uparm.L", "forearm.L", "uparm.R", "forearm.R")


def _q(v):
    return Quaternion((v[0], v[1], v[2], v[3])).normalized()


def _rz(a):
    return Quaternion((0, 0, 1), a)


def to_arm_v(v):
    return C3 @ Vector(v)


def to_arm_q(q):
    return CQ @ q @ CQ.inverted()


def _cr(p0, p1, p2, p3, t):
    """Catmull-Rom uniforme."""
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)


class Cycle:
    def __init__(self, name):
        d = json.loads((ROOT / "mocap" / f"humanoid3d_{name}.txt").read_text())
        rows = d["Frames"]
        dt = rows[0][0]
        n = len(rows) - 1                                 # l'ultimo frame ripete il primo
        self.period = n * dt
        p_first, p_last = Vector(rows[0][1:4]), Vector(rows[-1][1:4])
        trav = p_last - p_first
        th = math.atan2(-trav.z, trav.x)
        Ry = Quaternion((0, 1, 0), -th)                   # toglie la direzione media di marcia
        self.speed = trav.xz.length / self.period         # m/s nel ciclo originale
        segs, pos, low = [], [], []
        for k in range(n + 1):
            r = rows[k]
            p = Ry @ (Vector(r[1:4]) - p_first)
            Rr = Ry @ _q(r[4:8])
            Rc = Rr @ _q(r[8:12])
            Rn = Rc @ _q(r[12:16])
            W = {"pelvis": Rr, "chest": Rc, "neck": Rn}
            lows = {}
            for side, i_h, i_k, i_a, i_s, i_e in (("R", 16, 20, 21, 25, 29), ("L", 30, 34, 35, 39, 43)):
                Rh = Rr @ _q(r[i_h:i_h + 4])
                Rk = Rh @ _rz(r[i_k])
                Ra = Rk @ _q(r[i_a:i_a + 4])
                Rs = Rc @ _q(r[i_s:i_s + 4])
                Re = Rs @ _rz(r[i_e])
                W.update({f"thigh.{side}": Rh, f"shin.{side}": Rk, f"foot.{side}": Ra,
                          f"uparm.{side}": Rs, f"forearm.{side}": Re})
                hip = p + Rr @ (Vector(OFF[f"hip.{side}"]) * S)
                ank = hip + Rh @ (Vector(OFF["knee"]) * S) + Rk @ (Vector(OFF["ankle"]) * S)
                heel = ank + Ra @ Vector((-0.03, -0.045, 0))
                ball = ank + Ra @ Vector((0.11, -0.045, 0))
                lows[side] = min(heel.y, ball.y)
            segs.append({k_: to_arm_q(q) for k_, q in W.items()})
            pos.append(p)
            low.append(lows)
        # il clip non chiude esattamente: lo scarto fra l'ultimo frame e il primo viene distribuito
        # lungo il ciclo, così il giro è senza cuciture (niente scatto una volta per ciclo)
        self.seam = {}
        for k_ in SEG:
            d = segs[n][k_] @ segs[0][k_].inverted()
            if d.w < 0:
                d.negate()
            self.seam[k_] = round(math.degrees(d.angle), 1)
            di = d.inverted()
            for j in range(n + 1):
                segs[j][k_] = Quaternion().slerp(di, j / n) @ segs[j][k_]
        dp = pos[n] - pos[0] - Vector((trav.xz.length, 0, 0))
        for j in range(n + 1):
            pos[j] = pos[j] - dp * (j / n)
        segs, pos, low = segs[:n], pos[:n], low[:n]
        # fase 0 = inizio appoggio sinistro
        lo_l = [x["L"] for x in low]
        m = min(lo_l)
        contact = [v < m + 0.012 for v in lo_l]
        start = next(i for i in range(n) if contact[i] and not contact[i - 1])
        order = [(start + i) % n for i in range(n)]
        # posizione del bacino rispetto alla progressione uniforme (ondeggio, sussulto)
        v = self.speed
        offs = []
        for j, i in enumerate(order):
            t = j / n * self.period
            p = pos[i] - pos[order[0]]
            if i < order[0]:
                p = p + Vector((v * self.period, 0, 0))
            offs.append(Vector((p.x - v * t, p.y, p.z)))
        mean = sum(offs, Vector()) / n
        lowest = [min(low[i]["L"], low[i]["R"]) for i in order]
        base = min(lowest)
        self.n = n
        self.seg = [segs[i] for i in order]
        self.off = [to_arm_v(o - mean) for o in offs]       # in metri, spazio armatura
        self.gap = [x - base for x in lowest]               # volo sopra il suolo (corsa)
        # emisferi coerenti per l'interpolazione
        for k_ in SEG:
            for j in range(1, n):
                if self.seg[j][k_].dot(self.seg[j - 1][k_]) < 0:
                    self.seg[j][k_].negate()
        # ogni curva diventa una serie di Fourier troncata: periodica per costruzione, liscia,
        # senza il tremolio ad alta frequenza della ripresa
        import numpy as np
        K = 8 if name == "walk" else 6
        self._np = np
        self.K = K

        def fit(arr, kk=K):
            X = np.fft.rfft(np.asarray(arr, dtype=float), axis=0)[:K + 1] / n
            if kk < K:
                # meno armoniche e attenuazione di Lanczos: niente scatti ad alta frequenza, niente ondulazioni
                sig = np.array([1.0] + [math.sin(math.pi * h / (kk + 1)) / (math.pi * h / (kk + 1))
                                        for h in range(1, K + 1)])
                sig[kk + 1:] = 0.0
                X = X * sig[:, None]
            return X
        # le gambe tengono tutto (appoggi netti); braccia e busto solo le armoniche che si vedono davvero:
        # lo sprint del mocap ha braccia che "pompano" con armoniche fino a 7 Hz
        k_arm, k_trunk = (4, 5) if name == "walk" else (3, 4)
        kseg = {"uparm.L": k_arm, "uparm.R": k_arm, "forearm.L": k_arm, "forearm.R": k_arm,
                "chest": k_trunk, "neck": k_trunk, "pelvis": k_trunk}
        self.four = {k_: fit([list(self.seg[j][k_]) for j in range(n)], kseg.get(k_, K)) for k_ in SEG}
        # posa media del ciclo (armonica 0): attorno a lei si scala l'ampiezza delle braccia
        self.mean = {k_: Quaternion([float(x.real) for x in self.four[k_][0]]).normalized() for k_ in SEG}
        self.four["off"] = fit([list(o) for o in self.off])
        self.four["gap"] = fit([[g] for g in self.gap])
        self.harm = np.arange(K + 1)

    def _eval(self, X, u):
        np = self._np
        e = np.exp(2j * np.pi * self.harm * u)
        e[1:] *= 2.0
        return (X * e[:, None]).sum(axis=0).real

    def sample(self, u):
        u = u % 1.0
        out = {k_: Quaternion(self._eval(self.four[k_], u)).normalized() for k_ in SEG}
        out["off"] = Vector(self._eval(self.four["off"], u))
        out["gap"] = max(0.0, float(self._eval(self.four["gap"], u)[0]))
        return out


_CYC = {}


def cycle(name):
    if name not in _CYC:
        _CYC[name] = Cycle(name)
    return _CYC[name]


def nat(name, leg_len):
    """(velocità, cadenza in cicli/s, falcata) naturali del ciclo, scalati alla gamba del rig."""
    c = cycle(name)
    v = c.speed * leg_len / L_DM
    return v, 1.0 / c.period, v * c.period


def cadence(spd, run, leg_len):
    """Cadenza (cicli/s) e scala della falcata per la velocità: come nelle persone, cresce sia la
    cadenza che la lunghezza del passo."""
    vw, cw, sw = nat("walk", leg_len)
    vr, cr, sr = nat("run", leg_len)
    c = (1 - run) * cw * min(2.0, max(0.3, spd / vw)) ** 0.45 + run * cr * min(1.5, max(0.3, spd / vr)) ** 0.15
    c = min(1.6, max(0.55, c))
    k = (spd / c) / ((1 - run) * sw + run * sr)
    return c, min(1.3, max(0.0, k))


def scale_rot(q, k):
    """q elevato a k (k anche > 1)."""
    if k <= 1.0:
        return Quaternion().slerp(q, max(0.0, k))
    ax, ang = q.to_axis_angle()
    return Quaternion(ax, ang * k)


ARMS = ("uparm.L", "forearm.L", "uparm.R", "forearm.R")


def _amp(m, q, a):
    """q scalato di a (anche > 1) attorno a m."""
    if m.dot(q) < 0:
        m = -m
    return m @ scale_rot(m.inverted() @ q, a)


def pose(phase, run, k, arm_amp=1.0, hip=1.0, chest=1.0):
    """Posa mocap mista camminata/corsa alla fase data; falcata scalata di k (rotazioni anca); oscillazione
    delle braccia scalata di arm_amp attorno alla posa media (chi corre piano non pompa come uno sprinter)."""
    cw = cycle("walk")
    a = cw.sample(phase)
    mean = {key: cw.mean[key] for key in ARMS + ("pelvis", "chest", "neck")}
    if run > 0.0:
        cr = cycle("run")
        b = cr.sample(phase)
        for key in SEG:
            a[key] = a[key].slerp(b[key], run)
        for key in ARMS + ("pelvis", "chest", "neck"):
            m2 = cr.mean[key]
            if m2.dot(mean[key]) < 0:
                m2 = -m2
            mean[key] = mean[key].slerp(m2, run)
        a["off"] = a["off"].lerp(b["off"], run)
        a["gap"] = max(0.0, b["gap"] - 0.01) * run     # solo la corsa ha una fase di volo
    else:
        a["gap"] = 0.0
    if arm_amp != 1.0:
        for key in ARMS:
            a[key] = _amp(mean[key], a[key], max(0.0, arm_amp))
    # stile del personaggio: ondeggio del bacino e rollio delle spalle (le gambe restano del mocap)
    if hip != 1.0:
        a["pelvis"] = _amp(mean["pelvis"], a["pelvis"], hip)
    if chest != 1.0:
        a["chest"] = _amp(mean["chest"], a["chest"], chest)
        a["neck"] = _amp(mean["neck"], a["neck"], chest)
    P = a["pelvis"]
    Pi = P.inverted()
    # passi corti (girarsi sul posto, partenze): anche la flessione del ginocchio cala, altrimenti il piede
    # schizza indietro e in alto come in una falcata piena; a k=0 resta un passetto alto ~6 cm
    kb = min(1.0, 0.5 + 0.8 * k)
    for side in ("L", "R"):
        th, sh = a[f"thigh.{side}"], a[f"shin.{side}"]
        th2 = P @ scale_rot(Pi @ th, k)
        # il ginocchio segue la coscia scalata; il piede tiene l'orientamento del mocap (piatto in appoggio)
        a[f"thigh.{side}"], a[f"shin.{side}"] = th2, th2 @ scale_rot(th.inverted() @ sh, kb)
    a["off"] = a["off"] * min(1.0, k)
    return a
