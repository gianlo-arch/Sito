"""The third cut. Same story, played to the end: a man nobody was looking at is given the widow's place.
New set-ups, each with one idea in the frame: a town band, God's eye, a girl lying between two faces, a queue that moves out of habit."""
from staging import *
import staging as sg, automobile

# --------------------------------------------------------------------- helpers
BEAT = 1.024 / .75                                                        # two steps of the cortege: the bass drum falls on the left foot
DOWN = 49.75                                                              # the first left foot
PLACE.update(CLARINETTO=(-7.55, -.62), TAMBURO=(-6.15, -.58), TROMBONE=(-7.35, .62), TUBA=(-5.35, .55))
BAND = ("CLARINETTO", "TAMBURO", "TROMBONE", "TUBA")
WP = np.array([BX + 1.72, PY, 0.])                                       # the widow's place, at the head of the coffin
def gripped(S, d, n0):
    """Fingers and palm directions for a fist that holds a stick pointing along d, palm roughly towards n0."""
    d = nz(np.asarray(d, float)); n = np.asarray(n0, float); n = nz(n - d * (n @ d)); f = np.cross(n, d); return dict(f=-f if S == "L" else f, n=n)
class grouped:
    """Everything built inside is hung on one empty, so that a whole piece of the square can be placed where the lens needs it."""
    def __init__(s, T): s.T = T
    def __enter__(s): s.old = set(bpy.data.objects); return s
    def __exit__(s, *a):
        e = bpy.data.objects.new("grouped", None); bpy.context.scene.collection.objects.link(e)
        for o in set(bpy.data.objects) - s.old - {e}:
            if o.parent is None and o.type not in ("CAMERA", "LIGHT"): o.parent = e
        e.matrix_world = Matrix(s.T.tolist()); s.e = e
def turned(centre, to, yaw):
    """Rotate about a point of the square and move that point somewhere else."""
    R = rz(yaw); return mat(R, np.asarray(to, float) - R @ np.asarray(centre, float))
def static_coffin(yaw=90.):
    c, b = props.coffin("bara"), props.bier("carro")
    for o, z in ((c, .622), (b, 0.)): o.location = (BX, PY, z); o.rotation_euler = (0, 0, math.radians(yaw))
def crowd(st, who, dens=.3, lod=1, sub=1):
    """who = {name: pose(rig) -> f(t)}"""
    if QUICK: who = {k: v for k, v in who.items() if k in QUICK.split(",")}
    surfaces.LOD, gr.DENSITY = lod, dens; out = {}
    for i, (k, mk) in enumerate(who.items()):
        A = make(k, sub)
        if k in ("OCCHIALI",): cast.wear_glasses(A.h, cast.black_glasses(k + ".gl"))
        A.play(mk(A.rig), speech=False, blink=tuple(np.random.default_rng(i + 40).uniform(st.t0, st.t1, 2))); A.bake(st.fr); out[k] = A
    surfaces.LOD, gr.DENSITY = 0, 1.; return out
def folded(r, pos, yaw, look, seed, z=.98):
    return lambda t: aim(r, clasp(r, stand(r, pos(t) if callable(pos) else pos, yaw(t) if callable(yaw) else yaw, t, seed), z=z), look, t, .85, seed=seed)

# --------------------------------------------------------------------- the town band
def lips(rig): return np.array([0, 0, 0.]) + rig.h.eyec + [0, -.024, -.066]
def drum_swing(t, halt=1e9):
    """1 = the mallet is up, 0 = it is on the skin."""
    u = ((min(t, halt) - DOWN) / BEAT) % 1.; return ease(u, .10, .62) * (1 - ease(u, .86, 1.0))
def bandsman(st, key, seed, halt=57.0, gaze=None, extra=None, sub=1):
    """A player, his instrument and the hands that belong on it. `halt`: the moment at which the music has seen Lidia."""
    A = make(key, sub); r = A.rig; props.band_cap(A.h); base = marcher(A, key, seed, (lambda t: gaze(key, t)) if gaze else None, "free", phase=0.)
    if key == "TAMBURO":
        D = props.bass_drum(); M0 = mat(rx(-6), np.array([0, float(r.h.eyec[1]) - .305, r.H["spine03"][2] - .13])); bone = "spine03"; mz = props.mallet(); lift = extra or (lambda t: drum_swing(t, halt))
        strap = automobile.tube("cinghia", [M0[:3, 3] + v for v in ([-.12, .06, .33], [-.13, .15, .43], [-.11, .27, .47], [.0, .36, .46], [.11, .27, .47], [.13, .15, .43], [.12, .06, .33])], .011, mt.leather("BAND.strap", "2a170d", .5), 8)
        def pose(t):
            P = base(t); B = bone_mat(r, P, bone); w = lambda v: B[:3, :3] @ np.asarray(v, float); H = lambda v: at(B, M0[:3, 3] + v); k = lift(t); tip = lerp([.196, -.02, .02], [.46, -.10, .30], k); fist = lerp([.36, .15, .13], [.40, .11, .20], k); d = tip - fist
            P.hand["L"] = dict(p=H(fist) + w([.03, .07, .0]), pole=w(lerp([.35, 1.2, -1.7], [.9, .5, -.5], k) if extra else [.9, .5, -.5]), **gripped("L", w(d), w([-.35, -.45, -.8]))); P.fingers["L"] = "fist"; P.hand["R"] = dict(p=H([-.20, -.03, .36]), f=w(nz([.35, -.92, -.18])), n=w([0, -.2, -1.]), pole=w([-.9, .5, -.5])); P.fingers["R"] = "relax"
            return reach(r, P, "L", lambda s_: at(bone_mat(r, P, "wrist.L", s_), hand_frame(r, "L", .035, .022)[:3, 3]), H(fist), 3)
        A.play(pose, speech=False, blink=(st.t0 + .5,)); A.bake(st.fr); A.hold(D, st.fr, bone, M0); A.hold(strap, st.fr, bone, np.eye(4)); A.hold(mz, st.fr, "wrist.L", hand_frame(r, "L", .035, .022, 0, rz(-90)))
    else:
        L = lips(r); ob, off, hands, pitch = {"TUBA": (props.tuba, [0, -.178, -.300], dict(L=([.13, -.03, -.05], [-.55, -.55, .55], [-.75, .5, -.2]), R=([.055, -.07, .125], [.35, -.90, -.10], [.35, .1, -.93])), 0), "TROMBONE": (props.trombone, [0, 0, 0], dict(L=([.03, -.155, -.05], [-.35, -.35, .85], [-.85, .15, -.3]), R=([-.022, -.27, -.045], [.35, -.55, .65], [.85, .1, .3])), 9), "CLARINETTO": (props.clarinet, [0, .012, 0], dict(L=([.045, .015, -.20], [-.55, -.75, .25], [-.6, .55, .2]), R=([-.045, .015, -.36], [.55, -.75, .25], [.6, .55, .2])), -38)}[key]
        I = ob(); M0 = mat(rx(pitch), L) @ mat(np.eye(3), off)
        def pose(t):
            P = base(t); B = bone_mat(r, P, "head") @ M0; w = lambda v: B[:3, :3] @ np.asarray(v, float)
            for S in "LR":
                p, f, n = hands[S]; f = nz(np.asarray(f, float)); n = np.asarray(n, float); n = nz(n - f * (n @ f)); P.hand[S] = dict(p=at(B, p) - w(f) * .085 - w(n) * .02, f=w(f), n=w(n), pole=rz(P.yaw) @ np.array([.75 if S == "L" else -.75, .1, -1.])); P.fingers[S] = "grip"
            return P
        blow = lambda t: 1 - ease(t, halt, halt + .12); A.play(pose, speech=False, expr={"mouth-pursing": lambda t: .35 * blow(t), "eyebrows-*-up": lambda t: .5 * (1 - blow(t)), fa.O: lambda t: .10 * (1 - blow(t))}, blink=(st.t0 + 1.1,)); A.bake(st.fr); A.hold(I, st.fr, "head", M0)
    return A
def band(st, halt=57.0, gaze=None, lod=1, dens=.3, who=BAND, **k):
    if QUICK: who = [w for w in who if w in QUICK.split(",")]
    surfaces.LOD, gr.DENSITY = lod, dens; o = {w: bandsman(st, w, 60 + i, halt, gaze, **k.get(w, {})) for i, w in enumerate(who)}; surfaces.LOD, gr.DENSITY = 0, 1.; return o

@shot("N1")
def n1(st):
    """A frieze. The band opens the way, the dead man follows, his wife walks behind him in time with the bass drum."""
    exterior(trees=environment.TREES[:1] + environment.TREES[5:6] + environment.TREES[10:], east=False); band(st, dens=.2); cortege(st, list(k for k in PLACE if k not in BAND), lod=1, dens=.16)
    st.cam = create_architectural_composition("CAM", (-2.9, -24.5, 1.30), 0., 72, .105, 9, 0., 30.); st.static = True; st.spp = .9

def nameplate(st, name="VITTORIO"):
    """It says so on the outside: a quiet end board, and an enamel plate with a brass rim."""
    D = bpy.data.objects; w = mt.simple("LC.endboard", "4a2413", .42)
    for o in [o for o in D if o.name.startswith("bara.e")]: o.data.materials.clear(); o.data.materials.append(w)
    pl = mt.simple("LC.enamel", "e8dcc0", .45); br = mt.metal("LC.brassrim", "a88240", .4); ink = mt.simple("LC.platetext", "17100a", .7); o = []; y = 1.01 + .008; Z = .160
    for nm, w2, h2, y2, m in (("rim", .186, .060, y, br), ("plate", .178, .052, y + .003, pl)):
        me = bpy.data.meshes.new("bara." + nm); me.from_pydata([(sx * w2, yy, Z + sz * h2) for yy in (y2, y2 - .02) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [], [(3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]); me.materials.append(m); q_ = D.new("bara." + nm, me); bpy.context.scene.collection.objects.link(q_); o.append(q_)
    t = bpy.data.curves.new("bara.name", "FONT"); t.body = name; t.size = .083; t.align_x = "CENTER"; t.align_y = "CENTER"; t.extrude = .0008; t.materials.append(ink)
    t.font = bpy.data.fonts.load("/usr/share/fonts/opentype/didot/GFSDidotBold.otf", check_existing=True)
    q = D.new("bara.name", t); bpy.context.scene.collection.objects.link(q); o.append(q)
    for b in o: ph.key_object(b, st.fr, lambda t: ((bx(t), PY, .622), (0, 0, math.radians(90)))) if b.type == "MESH" else ph.key_object(b, st.fr, lambda t: ((bx(t) - y - .0052, PY, .622 + Z), (math.radians(90), 0, math.radians(-90))))

@shot("N14")
def n14(st):
    """The cortege as the ground sees it. Nobody has a face at a funeral, only shoes: all black, all in time. One pair is brown, and is not. The pall shuts on them like a door: they are the last thing left."""
    keep = dict(PLACE); y = PY; END = 56.21; xc = bx(END) - 1.06 - .80; o = lambda tp: xc - bx(48.375 + tp)                 # who reaches the lens after so many seconds
    PLACE.update(TROMBONE=(o(.92), .275), CLARINETTO=(o(1.25), -.31), TAMBURO=(o(2.45), -.36), TUBA=(o(3.15), .39), PRETE=(o(4.10), -.42), ALBERTO=(2.75, 1.72), CIGLIO=(3.0, -1.35), M1=(-.80, .72), M2=(-.80, -.72))
    exterior(trees=environment.TREES[:6], east=True); band(st, lod=0, dens=.05); keys = ["PRETE", "M1", "M2", "M3", "M4", "OCCHIALI", "ANZIANA", "CIGLIO", "CALZA"]
    cortege(st, keys, lod=1, dens=.05, phase=0.); surfaces.LOD, gr.DENSITY = 0, .05; A = make("ALBERTO"); f = marcher(A, "ALBERTO", 77, None, "free", phase=.29)
    A.play(f, speech=False); A.bake(st.fr); surfaces.LOD, gr.DENSITY = 0, 1.; nameplate(st); al = lambda t: bx(t) + PLACE["ALBERTO"][0] - .10; k = lambda t: ease(t, 51.95, 52.60)
    cam = np.array([xc, y, .085]); st.cam = create_anamorphic_camera("CAM", cam, cam + [10., .0, .27], 52, 4.0, focus=lambda t: float(lerp(lerp(.85, bx(t) - 1.02 - xc, ease(t, 48.75, 49.45)), al(t) - xc, k(t)))); PLACE.clear(); PLACE.update(keep)
    st.look = dict(exposure=-.22, contrast=1.20, sat=1.20); st.spp = 1.

def runner(L):
    """Lidia crosses the square, hits the coffin and stays there."""
    r = L.rig; t0, t1 = 55.95, 58.02; S0, S1 = np.array([-5.0, -.75]), np.array([bx(58.2) + .02, PY - .80]); d = S1 - S0; dist = float(np.linalg.norm(d)); hd = heading(d); run = lambda t: dist * (1 - (1 - np.clip((t - t0) / (t1 - t0), 0, 1)) ** 1.22); G = Gaze((0, np.array([BX, PY, 1.2])), (58.1, np.array([-6., 4.6, 1.35])))
    def running(t):
        P = Pose(); b, c = walk_pose(r, P, t, (S0, hd, run), speed=2.6, step=.72, lift=.13, bounce=2.2, sway=1.3); P.spine = (P.spine[0] + 9, P.spine[1], P.spine[2]); R = rz(P.yaw); a = b["arm"]; k = ease(t, 57.0, 57.8); up = lambda s_: np.asarray(P.pos) + R @ np.array([s_ * (.30 + .10 * k), -.30 - .20 * k + .10 * s_ * a * (1 - k), 1.12 + .16 * k + .05 * a * s_ * (1 - k)])
        P.hand = dict(L=dict(p=up(1), f=R @ nz([-.1, -.8, .55]), n=R @ nz([-.3, -.5, -.8]), pole=(.8, .4, -1)), R=dict(p=up(-1), f=R @ nz([.1, -.8, .55]), n=R @ nz([.3, -.5, -.8]), pole=(-.8, .4, -1))); P.fingers = dict(L="splay", R="splay"); P.breath = .5; return P
    def lp(t):
        k = ease(t, 57.72, 58.30); P = running(t) if k <= 0 else lidia_at_coffin(r, t) if k >= 1 else mixP(footW(r, running(t)), footW(r, lidia_at_coffin(r, t)), k); return aim(r, P, G, t, .82, roll=-10 * k, seed=3)
    head = lambda t: np.r_[lerp(S0, S1, run(t) / dist), 1.45]; return lp, head
sg.ONES["N3"] = lambda t: 1 if t < 58.4 else 2
@shot("N3")
def n3(st):
    """Seen from above a funeral is an arrow. Something small and very fast is about to hit it."""
    exterior(trees=[], east=False); L = make("LIDIA", sway_=True); lp, head = runner(L); look = lambda k, t: lerp(spot(k, t) + [-6, 0, 1.2], head(t), ease(t, 56.75 + .05 * (sum(map(ord, k)) % 5), 57.25)); cortege(st, [k for k in PLACE if k not in BAND], lod=1, dens=.3, gaze=look); band(st, 57.0, look)
    L.play(lp, speech=False); L.bake(st.fr); sway(L.h, .012, lambda t: (0, .055 * (1 - ease(t, 57.6, 58.1)), .012 * math.sin(t * 19)), st.fr, 2.2)
    c = np.array([-2.35, 4.35, 0.]); st.cam = create_anamorphic_camera("CAM", c + [0, -.02, 24.], c, 62, 8., focus=23.); st.static = True; st.look = dict(exposure=-.18, contrast=1.2, sat=1.1); st.spp = .9

def drummer_shot(st, halt, lift, face):
    exterior(trees=environment.TREES[:5], east=True); look = lambda k, t: np.array([BX - .1, PY - 1.0, 1.1 if st.id == "N2" else .3]); band(st, halt, look, lod=0, dens=.6, who=("TUBA", "TAMBURO"), TAMBURO=dict(extra=lift, sub=2)); surfaces.LOD = 1; cortege(st, ["PRETE"], lod=1, dens=.3, gaze=look, coffin=False)
    A = bpy.data.objects; p = spot("TAMBURO"); st.cam = create_anamorphic_camera("CAM", p + [.80, -3.05, 1.36], p + [-.22, -.10, 1.262], 57, 3.2, focus=p + [.05, -.12, 1.5]); st.static = True; st.look = dict(exposure=-.40, contrast=1.2, sat=1.16); st.spp = 1.
@shot("N2")
def n2(st):
    """The one man in the square who was about to make a noise."""
    drummer_shot(st, 57.0, lambda t: 1. + .035 * math.sin(t * 31) * ease(t, 58.2, 59.5), None)
@shot("N13")
def n13(st):
    """He has been holding it up all this time."""
    drummer_shot(st, 57.0, lambda t: (1. - .10 * ease(t, 72.9, 73.45) + .03 * math.sin(t * 34)) * (1 - ease(t, 73.50, 73.62)) + .10 * ease(t, 73.66, 73.85), None)

# --------------------------------------------------------------------- the wall
@shot("N4")
def n4(st):
    """The wall's point of view: a man, a woman, and between them, very small, the girl who told them everything by lying on the floor."""
    A, B = make("ALBERTO"), make("BIANCA"); exterior(trees=environment.TREES[:6], east=True); hide_wall(); ra, rb = A.rig, B.rig; eA, eB = AW + [0, 0, 1.62], BW + [0, 0, 1.58]
    with grouped(turned(LG + [.55, .5, 0], [14.86, 1.2, 0], 172.)):
        static_coffin(); Q = Actor(cast.lidia(1, False)); surfaces.LOD = 1; Q.play(lambda t: lying(Q.rig, 100.), expr={"eye-*-closure": 1.}, speech=False); Q.bake(st.fr); surfaces.LOD = 0
        ring = {k: (lambda i, dx, dy, yw: lambda r: folded(r, np.array([BX + dx, PY + dy, 0]), yw, LG + [-.4, 0, .15], 20 + i))(i, dx, dy, yw) for i, (k, dx, dy, yw) in enumerate((("PRETE", -2.5, .1, 60), ("M1", -1.3, 1.05, 20), ("ANZIANA", -.45, 1.15, 8), ("CIGLIO", .35, 1.05, -8), ("M4", 1.35, .75, -30), ("F1", 2.1, -.2, -60), ("M2", -2.9, -1.6, 95)))}; crowd(st, ring, .25)
    girl = np.array([14.9, 3.2, .4]); ga = Gaze((0, FARW(AW[0]) - [0, 0, .5]), (226.9, FARW(AW[0]) - [0, 0, .1]), (228.55, eB + [0, .05, 0]), (229.55, AW + [-1.6, .35, 1.25])); gb = Gaze((0, FARW(BW[0])), (225.95, eA), (227.35, FARW(BW[0]) - [0, 0, .2]), (230.15, eA + [0, .1, -.05]), (231.9, FARW(BW[0]) - [0, 0, .1]))
    def ap(t): k = ease(t, 229.5, 230.1); P = stand(ra, AW, 180., t, 7, spine=(6 - 3 * k, 0, -13 * k)); clasp(ra, P, z=.95); P.shrug = (2, 2); return aim(ra, P, ga, t, .85, seed=8)
    bp = lambda t: aim(rb, clasp(rb, stand(rb, BW, 180., t, 5), z=.97), gb, t, .85, seed=5, micro=.6)
    A.play(ap, expr={"eyebrows-*-inner-up": lambda t: .62 + .2 * ease(t, 228.4, 228.9), "eye-*-slit": .18, "mouth-depression": .12}, blink=(226.4, 228.5, 229.7, 231.8)); B.play(bp, expr={"eyebrows-*-down": .10, "eyebrows-left-up": lambda t: .35 * ease(t, 226.0, 226.3) * (1 - ease(t, 227.4, 227.8))}, blink=(226.0, 229.9), lid=.10); A.bake(st.fr); B.bake(st.fr); cast.wear_glasses(B.h, cast.black_glasses("BIANCA.gl2", .16))
    st.cam = create_anamorphic_camera("CAM", np.array([14.95, 18.55, 1.52]), np.array([14.93, 15.9, 1.428]), 47, 9., focus=np.array([14.93, 15.75, 1.5])); wall_light(np.array([14.75, 16.0, 1.55]), 42., True); st.static = True; st.look = dict(exposure=-.45, contrast=1.24, sat=1.18); st.spp = 1.

@shot("N5")
def n5(st):
    """She could say nothing: he would suffer for the rest of his life. She takes off her glasses."""
    A, B = wall_pair(st); hide_wall(); r = B.rig; T = 235.; G0 = glasses_rest(B.h); gl = cast.black_glasses("BIANCA.gl2", .16); off = Curve((T + .55, 0), (T + .95, .03), (T + 2.15, 1.)); away = Curve((T + 2.1, 0), (T + 2.7, 1)); eA = AW + [0, 0, 1.62]; g = Gaze((0, FARW(BW[0]) - [0, 0, .1]), (T + .80, FARW(BW[0]) - [0, 0, 2.2]), (T + 2.30, eA), (T + 4.35, FARW(BW[0]) + [.1, 0, -.1]), (T + 6.35, eA))
    body = lambda t: aim(r, clasp(r, stand(r, BW, 180., t, 5), z=.97), g, t, .80, seed=5, micro=.55)
    def Gm(t): H = bone_mat(r, body(t), "head"); q = off(t); return H @ mat(rx(-30 * q), G0 + np.array([0, -.030 * math.sin(math.pi * min(1, q * 2)) - .125 * q, -.215 * q - .10 * away(t)]))
    def bp(t):
        P = body(t); c = {S: dict(P.hand[S]) for S in "LR"}; k = ease(t, T + .05, T + .65); two_hands(r, P, Gm(t), dict(L=1, R=1))
        for S in "LR": h = P.hand[S]; P.hand[S] = dict(p=lerp(c[S]["p"], h["p"], k), f=nz(lerp(c[S]["f"], h["f"], k)), n=nz(lerp(c[S]["n"], h["n"], k)), pole=h["pole"]); P.fingers[S] = blend_hand("relax", "pinch", k)
        return P
    ph.key_object(gl, st.fr, Gm); B.play(bp, expr={"eyebrows-*-inner-up": lambda t: .16 * ease(t, T + 2.2, T + 2.8), "eyebrows-right-up": lambda t: .45 * ease(t, T + 4.6, T + 4.9), "eye-*-slit": .12, fa.C: lambda t: .10 * ease(t, T + 4.0, T + 4.6) + .26 * ease(t, T + 6.2, T + 6.9)}, blink=(T + 1.35, T + 2.22, T + 4.4, T + 6.4), lid=.15); B.bake(st.fr); A.play(lambda t: aim(A.rig, clasp(A.rig, stand(A.rig, AW, 180., t, 7)), lambda t: eB_, t, .8, seed=8), speech=False) if False else None
    A.play(lambda t: aim(A.rig, clasp(A.rig, stand(A.rig, AW, 180., t, 7)), BW + [0, 0, 1.55], t, .8, seed=8), speech=False); A.bake(st.fr)
    e = at(bone_mat(r, body(T + 3), "head"), B.h.eyec); a_, b_ = e + np.array([.16, 1.50, .02]), e + np.array([.12, 1.30, .02]); st.cam = create_anamorphic_camera("CAM", a_, e + [.03, 0, -.040], 88, 2.4, focus=e + [0, .03, 0]); st.cam.loc = lambda t: lerp(a_, b_, ease(t, T + 2.2, T + 7.2)); wall_light(e, 34.); st.look = dict(exposure=-.70, contrast=1.24, sat=1.18); st.spp = 1.3

def laughing(u, _e=[]):
    """How hard he laughs (0..1), read from the recorded laugh: his shoulders follow his own voice."""
    if not _e:
        import voices3; x = voices3.laugh(); n = voices3.SR // 48; v = 20 * np.log10(np.sqrt(np.mean(x[:len(x) // n * n].reshape(-1, n) ** 2, 1)) + 1e-5); _e.append(gaussian_filter1d(np.clip((v + 38) / 28, 0, 1), 1.6))
    return float(np.interp(u * 48, np.arange(len(_e[0])), _e[0], 0, 0))
@shot("N6")
def n6(st):
    """A laugh, the first in twenty-six years that he does not have to hide. It does not know where to stop."""
    A, B = wall_pair(st); hide_wall(); r = A.rig; T = 245.; ha = lambda t: ease(t, T + .25, T + .55) * (1 - ease(t, T + 2.0, T + 2.7)); cry = lambda t: ease(t, T + 2.1, T + 3.0); sob_ = lambda t: math.sin((t - T) * 2 * math.pi * 3.1); shake = lambda t: lerp(2.2 * laughing(t - T - .40) - .9, sob_(t), ease(t, T + 1.95, T + 2.3)); eB = BW + [0, 0, 1.58]; eB = eB + [0, 1.15, 0]; g = Gaze((0, eB), (T + .45, FARW(AW[0]) + [-.3, 0, .4]), (T + 1.25, eB), (T + 2.05, FARW(AW[0]) - [0, 0, .45]), (T + 2.65, FARW(AW[0]) - [0, 0, 1.25]))
    def ap(t):
        P = stand(r, AW, 180., t, 7, spine=(5 - 5 * ha(t) + 4 * cry(t) + 1.6 * shake(t) * (ha(t) + .5 * cry(t)), 0, 0)); clasp(r, P, z=.95); s_ = 5 * ha(t) + 7 * cry(t); P.shrug = (s_ + 2.5 * shake(t) * (ha(t) + .5 * cry(t)),) * 2; P.breath = .5 + .5 * shake(t) * ha(t); return aim(r, P, g, t, .85, seed=8, micro=.6)
    A.play(ap, speech=False, expr={fa.C: lambda t: 1.0 * ha(t) + .15 * cry(t), "mouth-upward-retraction": lambda t: .35 * ha(t), fa.O: lambda t: ha(t) * (.26 + .10 * shake(t)) + cry(t) * (.10 + .05 * shake(t)), "eye-*-slit": lambda t: .7 * ha(t) + .45 * cry(t), "eyebrows-*-inner-up": lambda t: .45 + .75 * cry(t), "eyebrows-*-down": lambda t: .35 * cry(t), "mouth-depression": lambda t: .85 * cry(t), fa.LL: lambda t: .25 * cry(t), "nose-compression": lambda t: .35 * ha(t) + .3 * cry(t), "eye-*-closure": lambda t: .55 * ease(t, T + 2.5, T + 3.1)}, blink=(T + .3, T + 1.2, T + 2.1), lid=.14); A.bake(st.fr)
    B.play(lambda t: aim(B.rig, clasp(B.rig, stand(B.rig, BW, 180., t, 5)), AW + [0, 0, 1.6], t, .8, seed=5), speech=False); B.bake(st.fr); e = at(bone_mat(r, ap(T + 1.2), "head"), A.h.eyec); st.cam = create_anamorphic_camera("CAM", e + [-.20, 1.55, -.02], e + [-.045, 0, -.050], 84, 2.6, focus=e + [0, .03, 0]); wall_light(e, 34.); st.look = dict(exposure=-.62, contrast=1.24, sat=1.18); st.spp = 1.2

@shot("N7")
def n7(st):
    """Two profiles on a coin."""
    A, B = wall_pair(st); ra, rb = A.rig, B.rig; T = 250.; pa, pb = np.array([15.38, 16.02, 0]), np.array([14.56, 16.02, 0]); eA, eB = pa + [0, 0, 1.62], pb + [0, 0, 1.58]; k3 = lambda t: ease(t, T + 3.85, T + 4.55)
    def ap(t):
        P = clasp(ra, stand(ra, pa, -90., t, 7, spine=(7 - 4 * k3(t), 0, 0)), z=.95); P.breath = .5 * breath(t, .5, 1, 2); return aim(ra, P, Gaze((0, eB - [0, 0, .75]), (T + 1.9, eB), (T + 4.1, np.array([15.0, 15.7, 1.05])), (T + 4.9, eB)), t, .85, seed=8)
    def bp(t):
        P = clasp(rb, stand(rb, pb, 90., t, 5), z=.97); h = P.hand["R"]; k = k3(t); P.hand["R"] = dict(p=lerp(h["p"], np.array([15.06, 15.90, 1.17]), k), f=nz(lerp(h["f"], [.92, .10, .12], k)), n=nz(lerp(h["n"], [0, .15, -1.], k)), pole=(-.2, -.9, -.5)); return aim(rb, P, Gaze((0, eA), (T + 4.0, np.array([15.1, 15.9, 1.1])), (T + 4.8, eA)), t, .85, seed=5, micro=.5)
    A.play(ap, expr={"eyebrows-*-inner-up": .8, "mouth-depression": lambda t: .40 * (1 - ease(t, T + 3.2, T + 4.2)), fa.C: lambda t: .28 * ease(t, T + 3.6, T + 4.4), "eye-*-slit": .25}, blink=(T + .5, T + 1.95, T + 3.6), lid=.2); B.play(bp, expr={fa.C: lambda t: .10 + .16 * ease(t, T + 3.9, T + 4.5), "eyebrows-*-inner-up": .12}, blink=(T + .4, T + 4.0), lid=.14); A.bake(st.fr); B.bake(st.fr)
    st.cam = create_architectural_composition("CAM", (14.97, 12.35, 1.47), 0., 77, .0, 5.6, 0., 3.65); st.static = True; st.look = dict(exposure=-.30, contrast=1.2, sat=1.15); st.spp = 1.

# --------------------------------------------------------------------- the widow's place
def faint_again(st, lod=1, wake=1e9):
    """She is still on the ground, professionally. `wake`: she lifts her head to ask whether that will do."""
    def pose(t):
        P = lying(Q.rig, t); k = ease(t, wake, wake + .35); w = ease(t, wake + .30, wake + .55); P.spine = (2 + 30 * k, 0, -3); P.neck = (-2 + 22 * k, 0, -20 + 20 * k); P.head = (4 + 16 * k, 3, -30 + 30 * k)
        if k > 0: h = P.hand["R"]; P.hand["R"] = dict(p=lerp(h["p"], LG + [-.62, -.30, .30 + .10 * w * math.sin((t - wake) * 13)], k), f=nz(lerp(h["f"], [-.15, -.35, .92], k)), n=nz(lerp(h["n"], [.2, -1., -.2], k)), pole=lerp(h["pole"], [-.4, -1., -.3], k))
        return P
    surfaces.LOD = lod; Q = Actor(cast.lidia(1, False)); Q.play(pose, expr={"eye-*-closure": lambda t: 1. - ease(t, wake, wake + .1)}, speech=False); Q.bake(st.fr); surfaces.LOD = 0; return Q
@shot("N8")
def n8(st):
    """An altar piece. The centre has been empty since she left it, and she comes back to fill it with somebody else."""
    exterior(trees=environment.TREES, east=True); T = 260.; D_, v, us = 4.75, 1.0, 3.95; x0 = WP[0] + D_; run = lambda t: (lambda u: v * u if u < us else v * us + (D_ - v * us) * (1 - math.exp(-(u - us) * v / (D_ - v * us))))(max(0, t - T + .15)); A, B = make("ALBERTO"), make("BIANCA"); ra, rb = A.rig, B.rig; px = lambda t: x0 - run(t); lk = np.array([BX - .4, PY, 1.05])
    def ap(t):
        P = Pose(); walk_pose(ra, P, t, ((x0, PY + .02), -90, run), speed=v, phase=.0, lift=.045, sway=.7); f = ease(t, T + 4.45, T + 4.9); flat = clasp(ra, stand(ra, [px(t), PY + .02, 0], -90., t, 7, spine=(6, 0, 0)), z=.95); P = clasp(ra, P, z=.95); P = mixP(footW(ra, P), footW(ra, flat), f) if f > 0 else P; return aim(ra, P, lambda t: lk, t, .85, seed=8)
    def bp(t):
        k = ease(t, T + 4.75, T + 5.75); P = Pose(); s_ = lambda t: .95 * ease(t, T + 4.85, T + 6.2); walk_pose(rb, P, t, ((x0 + .03, PY - .50), -90, run), speed=v, phase=.0, lift=.045, sway=.8); f = ease(t, T + 4.45, T + 4.9); P = clasp(rb, P, z=1.0); st_ = clasp(rb, stand(rb, [px(t) + .03 + .25 * s_(t), PY - .50 - s_(t), 0], -90. + 8 * k, t, 5), z=.98); P = mixP(footW(rb, P), footW(rb, st_), f) if f > 0 else P
        g = 1 - ease(t, T + 4.6, T + 5.1); h = P.hand["R"]; P.hand["R"] = dict(p=lerp(h["p"], np.array([px(t) - .16, PY - .22, 1.10]), g), f=nz(lerp(h["f"], [-.45, .85, -.05], g)), n=nz(lerp(h["n"], [0, 0, -1.], g)), pole=(-.3, .6, -1)); return aim(rb, P, Gaze((0, lk + [-3, 0, .5]), (T + 4.5, np.array([WP[0], PY, 1.55])), (T + 5.5, lk)), t, .85, seed=5)
    eyes = lambda t: np.array([px(t), PY - .1, 1.55]); wing = {}
    for i, (k, dx, dy) in enumerate((("M3", 1.25, 1.35), ("ANZIANA", 1.75, 1.75), ("F1", 2.55, 1.45), ("CIGLIO", 3.10, 2.0), ("M5", 3.9, 1.5), ("F3", 4.6, 1.9), ("M4", 1.25, -1.40), ("OCCHIALI", 1.85, -1.85), ("F2", 2.65, -1.50), ("CALZA", 3.3, -2.0), ("M6", 4.0, -1.55), ("RISATA", 4.7, -2.0))): wing[k] = (lambda k, i, dx, dy: lambda r: folded(r, np.array([BX + dx, PY + dy, 0]), -90. - math.copysign(38, dy), eyes, 20 + i))(k, i, dx, dy)
    crowd(st, wing, .35); A.play(ap, speech=False, expr={"eyebrows-*-inner-up": .8, "mouth-depression": .3}, blink=(T + 1.5, T + 3.6, T + 5.1)); B.play(bp, speech=False, expr={"eyebrows-*-down": .05}, blink=(T + 2.4, T + 4.6)); A.bake(st.fr); B.bake(st.fr); static_coffin(); faint_again(st)
    st.cam = create_architectural_composition("CAM", (BX - 5.1, PY + .0, 1.66), 90., 49, .0, 6.3, 0., 6.7); st.static = True; st.look = dict(exposure=-.22, contrast=1.2, sat=1.14); st.spp = 1.

SHAKE = {1: (6, 8, 4), 2: (3, 14, 10), 3: (4, 16, 10), 4: (6, 18, 10), 5: (9, 20, 12)}; sg.HANDS["shake"] = dict(c=SHAKE, s={}); HANDS["shake"] = sg.HANDS["shake"]
import body_animation as _ba; _ba.HANDS["shake"] = HANDS["shake"]
def offer(P, S, c, yaw, k, up=0.):
    """Right hand extended, thumb up, palm to the left: k = how far."""
    R = rz(yaw); h = P.hand[S]; f, n = R @ nz([.10, -1., .02]), R @ nz([1., .10, -.06]); P.hand[S] = dict(p=lerp(h["p"], np.asarray(c) - f * .092 - n * .031 + [0, 0, up], k), f=nz(lerp(h["f"], f, k)), n=nz(lerp(h["n"], n, k)), pole=R @ np.array([-.55, .6, -1.])); P.fingers[S] = blend_hand("relax", "shake", k); return P
def widower(r, T, shakes, cry, look, yaw=90., pos=None, z=1.02, reach_=.40):
    """The man in the widow's place: a hand held out, and somebody always in it. shakes = [(t_in, t_out), ...]"""
    pos = WP if pos is None else pos; c = lambda t: pos + rz(yaw) @ np.array([-.06, -reach_, 0]) + [0, 0, z]; bob = lambda t: sum(.016 * math.sin((t - a) * 15) * ease(t, a, a + .1) * (1 - ease(t, b - .25, b)) for a, b in shakes)
    def f(t):
        s_ = math.sin(t * 13); P = stand(r, pos, yaw, t, 7, spine=(6 + 5 * cry(t) + 1.1 * s_ * cry(t), 0, 0)); clasp(r, P, z=.95); P.shrug = (3 + 5 * cry(t) + 1.6 * s_ * cry(t),) * 2; offer(P, "R", c(t), yaw, 1. if shakes[0][0] < T else ease(t, shakes[0][0] - .55, shakes[0][0]), bob(t)); return aim(r, P, look, t, .85, seed=8)
    return f, c, bob
def caller(r, c, bob, t0, t1, seed, z=1.02, yaw=-90., look=None, stay=False, start=None, nod=1., gone=(-.1, 1.2)):
    """Somebody steps up, takes the hand, says the word, moves on."""
    pos = lambda t: np.r_[c(t)[:2], 0] + rz(yaw) @ np.array([.06, .37, 0]); src = rz(yaw) @ np.array([0, .85, 0]) if start is None else start; dst = np.array([*gone, 0.])
    def f(t):
        i, o = ease(t, t0 - .75, t0 - .08), 0. if stay else ease(t, t1, t1 + .75); p = pos(t) + src * (1 - i) + dst * o; b = 6 * nod * ease(t, t0 - .1, t0 + .25) * (1 - ease(t, t1 - .3, t1 + .2)); P = clasp(r, stand(r, p, yaw, t, seed, spine=(2 + b, 0, 0)), z=.97); k = ease(t, t0 - .50, t0) * (1 - (0. if stay else ease(t, t1 - .05, t1 + .30))); offer(P, "R", c(t), yaw, k, bob(t)); return aim(r, P, look if look is not None else (lambda t: c(t) + rz(yaw) @ np.array([0, -.40, .55])), t, .85, seed=seed)
    return f

@shot("N9")
def n9(st):
    """The frieze of the procession again, and the queue forms by itself: nobody decided it, it is what one does."""
    exterior(trees=environment.TREES[:1] + environment.TREES[5:6] + environment.TREES[10:], east=False); T = 270.; static_coffin(); faint_again(st, 0, T + 1.55); A = make("ALBERTO"); r = A.rig; cry = lambda t: .4 + .4 * ease(t, T + 1., T + 2.5); fn, c, bob = widower(r, T, [(T + 1.05, T + 3.2)], cry, lambda t: WP + [1., 0, 1.45]); A.play(fn, speech=False, expr={"eyebrows-*-inner-up": .9, "mouth-depression": .5}); A.bake(st.fr)
    who = {"ANZIANA": lambda r: caller(r, c, bob, T + 1.05, T + 3.2, 21)}; file_ = ("M1", "F1", "CIGLIO", "M5", "OCCHIALI", "M3", "CALZA", "F3", "M6", "RISATA", "BIANCA")
    for i, k in enumerate(file_):
        x = WP[0] + 1.75 + .80 * i; side = (.95 if i % 2 else -.55) * (.6 + .4 * (i % 3)); t0 = T + .35 + .17 * i
        who[k] = (lambda x, side, t0, i: lambda r: folded(r, lambda t: np.array([x + .35 * (1 - ease(t, t0, t0 + 1.1)), PY + side * (1 - ease(t, t0, t0 + 1.1)), 0]), lambda t: -90. + 24 * math.copysign(1, side) * (1 - ease(t, t0 + .2, t0 + 1.2)), lambda t: WP + [0, 0, 1.5], 30 + i))(x, side, t0, i)
    crowd(st, who, .2); st.cam = create_architectural_composition("CAM", (BX + 4.0, -17.5, 1.35), 0., 65, .088, 9, 0., 23.4); st.static = True; st.look = dict(exposure=-.12, contrast=1.18, sat=1.12); st.spp = .9

@shot("N10")
def n10(st):
    """One hand that does not move, and all the others."""
    exterior(trees=environment.TREES[:3], east=False); T = 275.; A = make("ALBERTO", 2); r = A.rig; sh = [(T + .35, T + 1.35), (T + 1.72, T + 2.55), (T + 2.95, T + 4.6)]; cry = lambda t: .7; fn, c, bob = widower(r, T - 9, [(T - 8, T - 7)] + sh, cry, lambda t: WP + [1.2, 0, 1.2], z=1.06); A.play(fn, speech=False); A.bake(st.fr)
    crowd(st, {k: (lambda a, b, i: lambda r: caller(r, c, bob, a, b, 21 + i, z=1.06, stay=i == 2, gone=(.35, .95)))(a, b, i) for i, (k, (a, b)) in enumerate(zip(("ANZIANA", "M1", "CIGLIO"), sh))}, .4, 0, 2)
    q = c(T); st.cam = create_anamorphic_camera("CAM", q + [.10, -1.55, .16], q + [.015, 0, .012], 78, 3.4, focus=q + [0, -.03, 0]); st.static = True; st.look = dict(exposure=-.35, contrast=1.2, sat=1.16); st.spp = 1.

@shot("N11")
def n11(st):
    """She has queued like everybody else."""
    exterior(trees=environment.TREES[:2], east=False); T = 285.; A, B = make("ALBERTO"), make("BIANCA"); ra, rb = A.rig, B.rig; cry = lambda t: 1. - .55 * ease(t, T + 2.6, T + 3.6); eb = WP + [.86, 0, 1.56]; fn, c, bob = widower(ra, T, [(T + 1.15, T + 1.9)], cry, Gaze((0, WP + [.9, 0, .9]), (T + 1.35, eb), (T + 3.2, WP + [.8, 0, 1.1]), (T + 4.1, eb)), z=1.10, reach_=.38); base = fn; ea = WP + [0, 0, 1.60]
    def ap(t): P = base(t); k = ease(t, T + 3.0, T + 3.7); h = P.hand["L"]; P.hand["L"] = dict(p=lerp(h["p"], c(t) + [-.09, -.02, .075], k), f=nz(lerp(h["f"], [.95, -.25, -.12], k)), n=nz(lerp(h["n"], [.05, -.1, -1.], k)), pole=(.9, -.2, -1.)); P.fingers["L"] = blend_hand("relax", "flat", k); return P
    bpf = caller(rb, c, bob, T + 1.15, T + 9, 5, stay=True, look=Gaze((0, ea), (T + 3.25, c(T) + [0, 0, .05]), (T + 3.9, ea)), nod=.35)
    A.play(ap, speech=False, expr={"eyebrows-*-inner-up": .95, "mouth-depression": lambda t: .75 * (1 - .8 * ease(t, T + 3.3, T + 4.2)), fa.C: lambda t: .50 * ease(t, T + 3.3, T + 4.2), fa.O: lambda t: .06 + .05 * math.sin(t * 13) * cry(t), "eye-*-slit": .4}, blink=(T + 1.3, T + 2.6, T + 4.0), lid=.24); B.play(bpf, expr={"eyebrows-*-inner-up": .14, fa.C: lambda t: .12 * ease(t, T + 3.4, T + 4.2)}, blink=(T + .8, T + 3.2), lid=.14); A.bake(st.fr); B.bake(st.fr)
    m = WP + [.40, 0, 1.425]; st.cam = create_architectural_composition("CAM", (m[0], PY - 3.7, m[2]), 0., 74, .0, 4., 0., 3.65); st.static = True; st.look = dict(exposure=-.30, contrast=1.2, sat=1.15); st.spp = 1.

LW, BWL = np.array([19.55, 16.28, 0]), np.array([20.35, 16.30, 0])
@shot("N12")
def n12(st):
    """Two women at the end of a day's work."""
    exterior(trees=environment.TREES[:3], east=False); T = 295.; L, B = make("LIDIA", sway_=True), make("BIANCA"); rl, rb = L.rig, B.rig; away = np.array([9., 6., 1.45]); eB, eL = BWL + [0, 0, 1.60], LW + [0, 0, 1.56]; beat_ = lambda t: math.sin((t - T) * 2 * math.pi * 2.3) * (1 - ease(t, T + .75, T + .95)); hang = np.array([-.24, .0, .80])
    def lp(t):
        k = ease(t, T + .78, T + 1.30); P = stand(rl, LW, 6., t, 4, spine=(5 * (1 - k) + 1, -4, 3)); R = rz(P.yaw); w = lambda v: LW + R @ np.asarray(v, float); br_ = beat_(t); P.hand = dict(R=dict(p=lerp(w([-.17, -.25, 1.06]), w([-.20, -.21, 1.01]), k), f=R @ nz([.55, -.62, .56]), n=R @ nz([.62, .72, .30]), pole=(-.8, .5, -.6)), L=dict(p=lerp(w([.115, -.30 + .012 * br_, 1.135 + .035 * br_]), w([.225, -.04, .81]), k), f=R @ nz(lerp([-.88, -.42, .05], [.02, -.14, -1.], k)), n=R @ nz(lerp([-.15, .10, -1.], [-1., .1, 0], k)), pole=(.9, .4, -.5))); P.fingers = dict(L=blend_hand("flat", "relax", k), R="grip")
        return aim(rl, P, Gaze((0, LW + [.0, -.42, 1.02]), (T + .62, away), (T + 4.05, eB - [.1, .25, 0]), (T + 4.85, away), (T + 6.95, eB - [.1, .25, 0])), t, .82, roll=-3, seed=3)
    bp = lambda t: aim(rb, clasp(rb, stand(rb, BWL, -7., t, 5), z=.97), Gaze((0, away)), t, .82, seed=5, micro=.4)
    L.play(lp, expr={"eyebrows-left-up": lambda t: .55 * ease(t, T + 1.0, T + 1.3), "eyebrows-*-up": lambda t: .55 * ease(t, T + 6.9, T + 7.15), "eye-*-slit": lambda t: .20 * ease(t, T + .9, T + 1.2) * (1 - ease(t, T + 6.8, T + 7.0)), fa.C: .06}, blink=(T + .6, T + 2.9, T + 4.1, T + 6.98), lid=.14); B.play(bp, expr={"eyebrows-*-inner-up": .06}, blink=(), lid=.1); L.bake(st.fr); B.bake(st.fr); cast.wear_glasses(B.h, cast.black_glasses("BIANCA.gl2", .08)); sway(L.h, .012, lambda t: (.010, .012, .010), st.fr, .2)
    from surfaces import Surf
    S = "R"; cp = []                                                     # the shoe that came off, carried by its strap
    for n in ("shoe", "sole", "heel"): o = L.h.ob[n + S]; c_ = o.copy(); c_.parent = None; [c_.modifiers.remove(m) for m in list(c_.modifiers) if m.type == "ARMATURE"]; bpy.context.scene.collection.objects.link(c_); cp.append(c_); o.hide_render = True
    V = np.array([v.co[:] for v in cp[0].data.vertices]); back = np.array([(V[:, 0].min() + V[:, 0].max()) / 2, V[:, 1].max() - .02, V[:, 2].max() - .015]); e = props.group("shoe.hand", cp); L.hold(e, st.fr, "wrist.R", hand_frame(rl, "R", .058, .030, 0) @ mat(ry(90) @ rx(0), np.zeros(3)) @ mat(np.eye(3), -back))
    m = (LW + BWL) / 2; st.cam = create_architectural_composition("CAM", (m[0], 11.2, 1.30), 0., 68, .0, 8, 0., 5.0); st.static = True; st.look = dict(exposure=-.25, contrast=1.2, sat=1.16); st.spp = 1.
