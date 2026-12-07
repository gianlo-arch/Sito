"""Recitazione v2 («Il duello»): movimento continuo e leggibile.

- Track: percorso dal blocking (anche archi intorno alla rosa) con rampe di velocità morbide,
  orientamento filtrato, fase del passo legata alla velocità reale (camminata <-> corsa, anche
  all'indietro) e ampiezza del passo calcolata dalla lunghezza della falcata: niente piedi che scivolano.
- gaze(): lo sguardo verso un punto del mondo distribuito su colonna, collo e testa.
- Spring: filtro del 2° ordine per osso (rotation vector) -> overlap, follow-through, assestamenti.
"""
import math

from mathutils import Quaternion, Vector


def ss(e0, e1, x):
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0))) if e1 != e0 else float(x >= e1)
    return t * t * (3 - 2 * t)


def bump(a, b, c, d, x):
    """0 -> 1 (a..b), 1 (b..c), 1 -> 0 (c..d)."""
    return ss(a, b, x) * (1.0 - ss(c, d, x))


def lerp(a, b, t):
    return a + (b - a) * t


def fwd(deg):
    """Flessione sagittale: + = in avanti (il modello a riposo guarda -Y)."""
    return Quaternion((1, 0, 0), math.radians(-deg))


def yaw(deg):
    return Quaternion((0, 0, 1), math.radians(deg))


def roll(deg):
    return Quaternion((0, 1, 0), math.radians(deg))


def wrap(a):
    return (a + 180.0) % 360.0 - 180.0


def dir_of(face):
    r = math.radians(face)
    return Vector((-math.sin(r), math.cos(r)))


def face_of(v):
    return math.degrees(math.atan2(-v.x, v.y))


def _hash(i, seed):
    x = math.sin(i * 127.1 + seed * 311.7) * 43758.5453
    return 2.0 * (x - math.floor(x)) - 1.0


def noise(t, seed, octaves=3):
    """Rumore coerente 1D in [-1, 1] (Catmull-Rom su valori casuali: velocità continua, mai ferma
    sui nodi), somma di ottave. Il movimento vivo non è mai un seno regolare."""
    s, amp, fr, norm = 0.0, 1.0, 1.0, 0.0
    for o in range(octaves):
        x = t * fr
        i = math.floor(x)
        u = x - i
        p = [_hash(i + d, seed + 17 * o) for d in (-1, 0, 1, 2)]
        u2, u3 = u * u, u * u * u
        v = 0.5 * ((2 * p[1]) + (-p[0] + p[2]) * u + (2 * p[0] - 5 * p[1] + 4 * p[2] - p[3]) * u2 +
                   (-p[0] + 3 * p[1] - 3 * p[2] + p[3]) * u3)
        s += amp * v
        norm += amp
        amp *= 0.5
        fr *= 2.13
    return max(-1.0, min(1.0, 1.25 * s / norm))


def _profile(n, acc):
    """Posizione normalizzata 0..1 su n+1 frame con velocità a rampe smoothstep (accelerazione continua)."""
    if n <= 0:
        return [1.0]
    r = min(0.45, acc / n)
    vel = [ss(0, r, i / n) * ss(0, r, 1 - i / n) + 1e-6 for i in range(n + 1)]
    cum, acc_v = [0.0], 0.0
    for i in range(1, n + 1):
        acc_v += (vel[i - 1] + vel[i]) / 2
        cum.append(acc_v)
    return [c / cum[-1] for c in cum]


class Spring:
    """Molla del 2° ordine su un vettore (critico se zeta=1, rimbalzo se < 1)."""

    def __init__(self, hz, zeta):
        self.om = 2 * math.pi * hz
        self.z = zeta
        self.x = None
        self.v = None

    def reset(self, target):
        self.x = target.copy() if hasattr(target, "copy") else float(target)
        self.v = self.x * 0.0

    def step(self, target, dt, sub=3):
        if self.x is None:
            self.reset(target)
            return self.x.copy() if hasattr(self.x, "copy") else self.x
        h = dt / sub
        for _ in range(sub):
            a = (target - self.x) * (self.om * self.om) - self.v * (2 * self.z * self.om)
            self.v += a * h
            self.x += self.v * h
        return self.x.copy() if hasattr(self.x, "copy") else self.x


def qvec(q):
    if q.w < 0:
        q = Quaternion((-q.w, -q.x, -q.y, -q.z))
    axis, ang = q.to_axis_angle()
    return Vector(axis) * ang


def vecq(v):
    a = v.length
    return Quaternion(v.normalized(), a) if a > 1e-7 else Quaternion()


# frequenza (Hz) e smorzamento per famiglia di ossa; gambe e radice senza filtro (piedi a terra)
SPRINGS = [
    ("spine", 3.4, 0.72), ("neck", 2.8, 0.7), ("head", 2.5, 0.66), ("clavicle", 3.6, 0.75),
    ("shoulder", 3.6, 0.75), ("upperarm", 4.2, 0.62), ("lowerarm", 3.4, 0.56), ("wrist", 3.0, 0.55),
    ("finger", 5.0, 0.8), ("thumb", 5.0, 0.8), ("metacarpal", 5.0, 0.8),
]


def spring_for(bone):
    for pre, hz, z in SPRINGS:
        if bone.startswith(pre):
            return hz, z
    return None


class Track:
    """Traiettoria a terra per frame: posizione, orientamento, velocità, fase e peso del passo."""

    def __init__(self, blocking, center, radius, fps, f_end, leg_len, freeze=None):
        self.fps = fps
        self.f_end = f_end
        center = Vector((center[0], center[1]))
        raw_p, raw_face, kind = {}, {}, {}
        for b in blocking:
            f0, f1 = b["frames"]
            n = f1 - f0
            fc = b.get("facing")
            if "arc" in b:
                prof = _profile(n, 0.8 * fps)
                for i, f in enumerate(range(f0, f1 + 1)):
                    th = math.radians(lerp(b["arc"][0], b["arc"][1], prof[i]))
                    raw_p[f] = Vector((center.x + radius * math.cos(th), center.y + radius * math.sin(th)))
                    raw_face[f] = None
                    kind[f] = "arc"
            elif "from" in b:
                acc = (0.4 if "corsa" in b["action"] else 0.7) * fps
                prof = _profile(n, acc)
                a, c = Vector(b["from"]), Vector(b["to"])
                for i, f in enumerate(range(f0, f1 + 1)):
                    raw_p[f] = a.lerp(c, prof[i])
                    raw_face[f] = fc if isinstance(fc, (int, float)) else None
                    kind[f] = "move"
            else:
                for f in range(f0, f1 + 1):
                    raw_p[f] = Vector(b["at"])
                    if isinstance(fc, list):
                        u = ss(f0, f1, f)
                        raw_face[f] = fc[0] + wrap(fc[1] - fc[0]) * u if abs(wrap(fc[1] - fc[0])) < 179 \
                            else lerp(fc[0], fc[1], u)
                    else:
                        raw_face[f] = fc
                    kind[f] = "at"
        self.p = raw_p
        self.cut = {f for f in range(2, f_end + 1) if (raw_p[f] - raw_p[f - 1]).length > 0.5}
        # velocità (differenze centrali, mai attraverso uno stacco)
        self.vel = {}
        for f in range(1, f_end + 1):
            a = f - 1 if f > 1 and f not in self.cut else f
            c = f + 1 if f < f_end and (f + 1) not in self.cut else f
            self.vel[f] = (raw_p[c] - raw_p[a]) * (fps / max(1, c - a))
        # orientamento grezzo
        face_t, last = {}, 0.0
        for f in range(1, f_end + 1):
            v = self.vel[f]
            spd = v.length
            if kind[f] == "arc":
                fc = face_of(center - raw_p[f])
                if spd > 0.08:
                    fc += max(-75.0, min(75.0, wrap(face_of(v) - fc)))
            elif raw_face[f] is not None:
                fc = raw_face[f]
            elif kind[f] == "move" and spd > 0.12:
                fc = face_of(v)
            else:
                fc = last
            # srotolato rispetto al precedente
            fc = last + wrap(fc - last)
            face_t[f] = fc
            last = fc
        # filtro sull'orientamento: due molle in cascata (accelerazione continua, niente colpo iniziale)
        # e velocità angolare limitata come in una persona che si gira camminando (~170°/s), reset sugli stacchi
        self.face = {}
        vmax, om, sub = 170.0, 2 * math.pi * 2.1, 4
        h = 1.0 / fps / sub
        x1 = v1 = x2 = v2 = 0.0
        for f in range(1, f_end + 1):
            if f == 1 or f in self.cut:
                x1 = x2 = face_t[f]
                v1 = v2 = 0.0
            for _ in range(sub):
                v1 += ((face_t[f] - x1) * om * om - 2 * om * v1) * h
                v1 = max(-vmax, min(vmax, v1))
                x1 += v1 * h
                v2 += ((x1 - x2) * om * om - 2 * om * v2) * h
                x2 += v2 * h
            self.face[f] = x2
        # passo: fase, peso camminata, peso corsa, ampiezza
        self.leg = leg_len
        self.phase, self.w, self.run, self.amp = {}, {}, {}, {}
        from lib import mocap as MC
        self.legyaw_raw = {}
        ph = 0.0
        sw, sr = Spring(3.5, 1.0), Spring(1.6, 1.0)
        for f in range(1, f_end + 1):
            frozen = freeze and freeze[0] <= f <= freeze[1]
            v = self.vel[f]
            spd = v.length
            # indietro solo se lo vuole la messa in scena (fronte desiderato opposto al moto), non perché
            # in quel momento il corpo è ancora girato: chi si volta e parte cammina in avanti
            back = spd > 0.05 and v.dot(dir_of(face_t[f])) < -0.25 * spd
            if f in self.cut:
                sw.reset(0.0)
                sr.reset(0.0)
            # chi si gira sul posto fa piccoli passi, non ruota come su un piatto
            omega = abs(self.face[min(f + 1, f_end)] - self.face[max(f - 1, 1)]) * fps / 2
            turn = 0.0 if (f in self.cut or (f + 1) in self.cut) else 0.75 * ss(30.0, 110.0, omega)
            w = sw.step(max(ss(0.02, 0.15, spd), turn), 1.0 / fps)
            r = sr.step(ss(1.6, 2.3, spd), 1.0 / fps)
            cps, _ = MC.cadence(spd, max(0.0, min(1.0, r)), leg_len)
            cps = max(cps, 1.05 * turn / 0.75)   # girarsi sul posto: passetti rapidi, il piede non viene trascinato
            if not frozen:
                # la fase avanza alla cadenza vera: falcata = velocità / cadenza (piedi fermi in appoggio)
                ph += (-1.0 if back else 1.0) * cps / fps * min(1.0, 4.0 * max(0.0, w))
            # gambe orientate sulla direzione di marcia (avanti o indietro), busto sul fronte
            if spd > 0.05:
                d = wrap(face_of(v) - self.face[f])
                if back:
                    d = wrap(d - 180.0)
                self.legyaw_raw[f] = max(-65.0, min(65.0, d)) * ss(0.05, 0.3, spd)
            else:
                self.legyaw_raw[f] = 0.0
            step = spd / (2 * cps)
            self.amp[f] = math.degrees(math.asin(min(0.62, step / (2 * leg_len)))) if spd > 0.02 else 0.0
            self.phase[f], self.w[f], self.run[f] = ph, max(0.0, min(1.0, w)), max(0.0, min(1.0, r))
        sy = Spring(2.6, 1.0)
        self.legyaw = {}
        for f in range(1, f_end + 1):
            if f == 1 or f in self.cut:
                sy.reset(self.legyaw_raw[f])
            self.legyaw[f] = sy.step(self.legyaw_raw[f], 1.0 / fps)

    def pos3(self, f, z=0.0):
        p = self.p[min(max(f, 1), self.f_end)]
        return Vector((p.x, p.y, z))

    def accel(self, f):
        """Accelerazione lungo il fronte (m/s²), per il follow-through del busto."""
        if f <= 2 or f >= self.f_end - 1:
            return 0.0
        d = dir_of(self.face[f])
        return (self.vel[f + 2] - self.vel[f - 2]).dot(d) * self.fps / 4


def gaze_angles(head_pos, face, target):
    """(yaw relativo al busto, pitch verso il basso) per guardare target."""
    d = target - head_pos
    yw = wrap(face_of(d.xy) - face)
    yw = max(-105.0, min(105.0, yw))
    pitch = -math.degrees(math.atan2(d.z, max(0.05, d.xy.length)))
    return yw, max(-35.0, min(40.0, pitch))


GAZE_SHARE = (("spine05", 0.08, 0.0), ("spine03", 0.12, 0.05), ("spine01", 0.15, 0.1),
              ("neck01", 0.25, 0.35), ("head", 0.40, 0.5))


def arm_dirs(side, preset):
    """preset: ((x_out, y, z), (x_out, y, z)) -> direzioni in spazio armatura per il lato."""
    sx = 1.0 if side == "L" else -1.0
    (ua, ub, uc), (la, lb, lc) = preset
    return Vector((ua * sx, ub, uc)).normalized(), Vector((la * sx, lb, lc)).normalized()


def blend_arm(side, layers):
    """layers: [(preset, peso)] applicati in ordine (gli ultimi vincono)."""
    up, lo = None, None
    for preset, w in layers:
        if w <= 0:
            continue
        u, l_ = arm_dirs(side, preset)
        if up is None:
            up, lo = u, l_
        else:
            up = up.lerp(u, min(1.0, w)).normalized()
            lo = lo.lerp(l_, min(1.0, w)).normalized()
    return up, lo


ARM = {
    "rilassato": ((0.13, -0.02, -1.0), (0.06, -0.22, -0.97)),
    "tasca": ((0.20, -0.08, -1.0), (-0.22, -0.55, -0.80)),
    "pronto": ((0.38, 0.04, -0.95), (-0.12, -0.45, -0.88)),
    "avanti": ((0.06, -1.0, -0.10), (0.0, -1.0, 0.03)),
    "avanti_alto": ((0.0, -0.95, 0.30), (0.0, -0.9, 0.42)),
    "raggiungi": ((0.08, -0.62, -0.78), (0.0, -0.95, -0.30)),
    "al_petto": ((0.16, -0.35, -0.92), (-0.55, -0.80, 0.25)),
    "scudo": ((0.28, -0.74, 0.18), (-0.78, -0.30, 0.55)),
    "chiude": ((0.10, -0.75, -0.30), (-0.62, -0.75, 0.08)),
    "mano_nella_mano": ((0.04, -0.45, -0.89), (-0.06, -0.85, -0.52)),
    "balaustra_avanti": ((0.20, -0.45, -0.88), (0.02, -0.85, -0.50)),
    "balaustra_dietro": ((0.25, 0.28, -1.0), (0.12, 0.30, -1.0)),
    "muro": ((0.60, 0.10, -0.80), (0.72, 0.0, -0.70)),
    "spinta": ((0.22, -0.85, -0.25), (0.10, -0.45, 0.88)),
    "ginocchia": ((0.20, -0.55, -0.83), (0.0, -0.30, -0.95)),
    "tromba": ((0.45, -0.80, 0.15), (-0.55, -0.45, 0.75)),
    "tromba_bassa": ((0.12, -0.06, -1.0), (0.04, -0.42, -0.90)),
}


def gait_arms(phase, w, run, amp_walk=14.0, amp_run=36.0):
    """Pendolo delle braccia in controfase alle gambe (camminata) / pompata a gomito piegato (corsa)."""
    out = {}
    for side, sgn in (("L", -1.0), ("R", 1.0)):
        a = sgn * math.cos(2 * math.pi * (phase + 0.06 * run)) * lerp(amp_walk, amp_run, run) * w
        bend = lerp(16.0, 82.0, run) + 6.0 * w
        ar, br = math.radians(a), math.radians(a + bend)
        out[side] = ((0.12 + 0.05 * run, -math.sin(ar), -math.cos(ar)),
                     (0.05 - 0.25 * run, -math.sin(br), -math.cos(br)))
    return out
