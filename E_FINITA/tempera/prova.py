"""Ten silent seconds. python prova.py sheet OUT.jpg SHOT:t ... | frames I N | join OUT.mp4"""
import os, subprocess
from bagno import *
FPS = 24; CUT = [("ALPI", 78), ("CARTA", 66), ("VUOTO", 96)]; REEL = Path(__file__).resolve().parents[1] / "frames" / "prova"
AT = {}; _n = 0
for _s, _k in CUT: AT[_s] = (_n, _k); _n += _k
def talk(t, *W_):
    """No voices yet: a mouth that opens on syllables between a and b."""
    return max([0.] + [.75 * abs(math.sin((t - a) * 13.5)) ** .8 * min(1, (t - a) * 9, (b - t) * 9) for a, b in W_ if a < t < b])
def ALPI(T, t):
    """Snow at dawn. Then a summit fizzes."""
    k = 1 + .035 * t; T.view = (k, 0., -14 * t); sky(T, t, 560, 5.); fall = ease(t, 1.7, 2.7)
    for P_, b, sz, sd, n in ((((180, 250, 260), (620, 330, 210), (1050, 240, 260), (1500, 360, 230), (1920, 270, 240)), 640, (3, 10), 3, 5200), (((-40, 260, 300), (400, 210, 190), (900, 300 - 120 * fall, 150 + 40 * fall), (1300, 190, 200), (2060, 330, 300)), 740, (4, 17), 5, 5200)): f = peaks(*P_); foam(T, lambda x, f=f, b=b: f(x, b), 748, -160, 2210, t, n, sz, sd, 0., .012, .10, 1.)
    y, x = T.yx(); m = T.mask([(-200, 742), (2250, 742), (2250, 1000), (-200, 1000)], False, 3.); T.lay(ramp(np.clip(.46 + .05 * T.n(90, 3, 4) - .28 * (y - 742) / 140 + .03 * np.sin(y * .5 + 3 * t), 0, 1), STEEL), m); u = 30 * ease(t, 2.3, 3.0)
    for cx, sg in ((700, -1), (1236, 1)):
        c = cx + sg * u; T.im *= (1 - .30 * T.mask(oval((c, 806), 150, 26), soft=9.))[..., None]; h_ = 92 if sg < 0 else 0; V = T.new(.60); T.blob(V, (c - 40, 706 - h_), (60, 60), .28); T.blob(V, (c + 60, 790), (70, 80), -.26); T.paint(V, FLESH, T.mask([(c - 150, 804), (c - 124, 740 - h_ * .4), (c - 74, 668 - h_ * .9), (c - 10, 636 - h_), (c + 48, 654 - h_ * .9), (c + 92, 726 - h_ * .5), (c + 136, 804), (c, 814)], soft=.8), .02); T.line([(c - 150, 804), (c - 124, 740 - h_ * .4), (c - 74, 668 - h_ * .9), (c - 10, 636 - h_), (c + 48, 654 - h_ * .9), (c + 92, 726 - h_ * .5), (c + 136, 804)], 4, BROWN, .9, (.05, .05)); foam(T, lambda x, c=c, h_=h_: 640 - h_ + .0042 * (x - c + 8) ** 2, 668 - h_, c - 66, c + 50, t, 46, (6, 17), 31 + sg, .0, .16, .3); [T.line(oval((c, 806), 136 + 26 * j + 16 * ((t * .8) % 1), 13 + 5 * j), 2.2, hexc("d6dcc0"), .34 - .1 * j, (.2, .2)) for j in range(3)]
    foam(T, lambda x: 832 + 14 * np.sin(x * .011 + 1) + 0 * x, 960, -160, 2210, t, 520, (10, 34), 8, 0., .01, .3)
def CARTA(T, t):
    """King and queen of the same card."""
    def fixed():
        T.im[:] = hexc("2a2119"); flat(T); r = np.random.default_rng(1)
        for i in range(-1, 24):
            for j in range(-1, 11): c = (i * 92 + 12, j * 92 - 20); d = (i + j) % 2; T.paint(float(np.clip((.74 if d else .34) + r.normal(0, .035), 0, 1)), STONE if d else TILE, T.mask([(c[0] - 45, c[1]), (c[0], c[1] - 45), (c[0] + 45, c[1]), (c[0], c[1] + 45)] if 0 else [(c[0], c[1]), (c[0] + 89, c[1]), (c[0] + 89, c[1] + 89), (c[0], c[1] + 89)], False, .7), .03)
        E_ = lambda g: [(330 - g, 429), (350 - g, 240 - g * .6), (480 - g * .5, 128 - g), (1024, 108 - g), (1568 + g * .5, 128 - g), (1698 + g, 240 - g * .6), (1718 + g, 429), (1698 + g, 618 + g * .6), (1568 + g * .5, 730 + g), (1024, 750 + g), (480 - g * .5, 730 + g), (350 - g, 618 + g * .6)]
        shadow(T, [(p[0] + 34, p[1] + 46) for p in E_(44)], .55, 12); V = T.new(.80); q = E_(22); T.tint(V, q + q[:1], .16, 14, 14, (0, 0), 160); q = E_(2); T.tint(V, q + q[:1], -.3, 16, 16, (0, 0), 160); T.paint(V, ENAMEL, T.mask(E_(44), soft=.8), .012); [T.line(E_(g) + E_(g)[:1], w_, hexc("3b3a2c"), .8, (0, 0), 200) for g, w_ in ((44, 4), (0, 3))]
        y, x = T.yx(); T.lay(ramp(np.clip(.34 + .05 * T.n(60, 30, 4), 0, 1), STEEL), T.mask(E_(-3), soft=.8)); T._in = E_
        T.paint(.62, SILVER, T.mask([(1002, 74), (1046, 74), (1040, 168), (1008, 168)], soft=.7)); T.line([(1016, 80), (1014, 160)], 6, hexc("fffbe8"), .8, (.1, .1)); T.line([(1002, 74), (1008, 168), (1040, 168), (1046, 74)], 3, DARK, .8, (0, 0), raw=True); [T.paint(.55, SILVER, T.mask(oval((x_, 84), 19, 15))) for x_ in (944, 1104)]
    back(T, "carta", fixed); inside = T.mask([(334, 429), (354, 244), (482, 132), (1024, 112), (1566, 132), (1694, 244), (1714, 429), (1694, 614), (1566, 726), (1024, 746), (482, 726), (354, 614)], soft=.8); keep = T.im.copy(); sp = 3 * ease(t, .5, 1.1)
    for sg, H, rmp in ((1, "teo", CURLS), (-1, "nina", AUBURN)):
        W_ = lambda p, sg=sg: (p * sg); T.place(1., (1024, 429), False, W_); br = 2 * math.sin(t * 1.9 + sg)
        V = T.new(.66); T.blob(V, (-470, -90), (90, 60), .16); T.blob(V, (-470, 100), (90, 60), -.10); P_ = [(-640, -40), (-590, -150), (-500, -196 - br), (-420, -170), (-400, -60), (-404, 60), (-420, 170), (-500, 196 + br), (-590, 150), (-640, 40)]; T.paint(V, FLESH, T.mask(P_, soft=.8), .02); T.line(P_ + P_[:1], 4, BROWN, .9, (0, 0), 90)
        for e in (-1, 1): kx = 172 + 26 * e * sg; V = T.new(.62); T.blob(V, (kx - 20, e * 92 - 14 * sg), (44, 26), .24); q = oval((kx, e * 92 + sp * e), 84, 38); T.paint(V, FLESH, T.mask(q, soft=.8), .02); T.line(q + q[:1], 3.6, BROWN, .9, (0, 0), 50)
    flat(T); T.im[:] = keep * (1 - inside[..., None]) + T.im * inside[..., None]; g = T.im.copy()
    foam(T, lambda x: 120 + 0 * x, 742, 330, 1716, t, 1500, (14, 46), 12, .0, .012, .26); r = np.random.default_rng(5); hole = T.new(0.)
    for c, rx, ry in (((536, 429), 128, 206), ((1512, 429), 128, 206), ((1222, 521), 80, 36), ((1170, 337), 80, 36), ((826, 337), 80, 36), ((878, 521), 80, 36)): hole = np.maximum(hole, T.mask(oval(c, rx, ry), soft=7.))
    hole = np.clip(hole + .25 * T.n(9, 9, 6) * (hole > .02) * (hole < .98), 0, 1); T.im[:] = T.im * (1 - hole[..., None]) + g * hole[..., None]; T.im[:] = keep * (1 - inside[..., None]) + T.im * inside[..., None]
    for sg, rmp in ((1, CURLS), (-1, AUBURN)):
        lk = (5 if sg > 0 else -6) * math.sin(t * 1.3 + sg); T.place(1., (1024, 429), False, lambda p, sg=sg, lk=lk: rot(lk, (-560, 0))(p) * sg); shadow(T, oval((-548, 14 * sg), 104, 96), .35, 6); T.paint(.70, FLESH, T.mask([(-478, -26), (-438, -8), (-436, 8), (-478, 26)], soft=.6), .02); T.line([(-478, -26), (-438, -8), (-436, 8), (-478, 26)], 3.4, BROWN, .9, (0, 0)); [(T.paint(.6, FLESH, T.mask(oval((-556, e * 92), 20, 12)), .02), T.line(oval((-556, e * 92), 20, 12), 3, BROWN, .8, (0, 0), 24)) for e in (-1, 1)]
        h_ = oval((-560, 0), 98, 86); T.paint(.24, rmp, T.mask(h_, soft=.7)); r = np.random.default_rng(7)
        if sg > 0:
            for i in range(120): a, d = r.uniform(0, 6.28), 88 * math.sqrt(r.random()); c = (-560 + d * 1.08 * math.cos(a), d * .96 * math.sin(a)); R_ = r.uniform(12, 20); T.paint(.16, rmp, T.mask(oval(c, R_, R_), soft=.6) * .9); a0 = r.uniform(0, 6.28); [T.line([(c[0] + R_ * (.95 - .2 * j) * math.cos(a0 + v), c[1] + R_ * (.95 - .2 * j) * math.sin(a0 + v)) for v in np.linspace(0, 4.4, 8)], 2.2, ramp(np.array(np.clip(.42 + .5 * max(0, -math.sin(a0 + 2.2)) + r.normal(0, .06), 0, 1)), rmp), .9, (.2, .4), raw=True) for j in range(4)]
        else:
            for i in range(420): a = r.uniform(0, 6.28); d = 92 * r.uniform(.55, 1.); p0 = np.array([-560 + d * 1.06 * math.cos(a), d * .93 * math.sin(a)]); p1 = np.array([-604., 0.]); u0, u1 = sorted(r.uniform(0, .95, 2)); m_ = (p0 + p1) / 2 + np.array([-(p1 - p0)[1], (p1 - p0)[0]]) * .16; T.line([p0 + (p1 - p0) * u0 + (m_ - (p0 + p1) / 2) * 4 * u0 * (1 - u0), p0 + (p1 - p0) * (u0 + u1) / 2 + (m_ - (p0 + p1) / 2) * (u0 + u1) * (2 - u0 - u1), p0 + (p1 - p0) * u1 + (m_ - (p0 + p1) / 2) * 4 * u1 * (1 - u1)], r.uniform(1.6, 3.4), ramp(np.array(np.clip(.36 + .44 * abs(math.sin(a * 5)) + r.normal(0, .08), 0, 1)), rmp), .85, (.2, .3), 8)
            T.line([(-690, -58), (-520, 54)], 13, hexc("7a4d10"), 1., (0, 0), raw=True); T.line([(-690, -58), (-520, 54)], 9, hexc("e0a92e"), 1., (0, 0), raw=True); q = oval((-606, 0), 40, 36); T.paint(.34, rmp, T.mask(q, soft=.6)); [T.line([(-606 + (38 - 5 * j) * math.cos(v), (34 - 5 * j) * math.sin(v)) for v in np.linspace(j, j + 4.8, 14)], 3, ramp(np.array(.40 + .12 * (j % 3)), rmp), .9, (.2, .3), raw=True) for j in range(7)]; T.line(q + q[:1], 3, DARK, .8, (0, 0), 40)
        T.line(h_ + h_[:1], 3.4, DARK, .85, (0, 0), 60)
    flat(T)
def VUOTO(T, t, melt=.0):
    """Two profiles, and between them the Alps."""
    room(T, t); a = S(t, m=talk(t, (.2, 1.5), (2.55, 3.75)), b=lid(t, .10, 1.4, 3.3), gx=0, roll=1.5 * math.sin(t * .8) - 1, brow=.5 * ease(t, 2.3, 2.6)); b = S(t + .7, m=talk(t, (1.75, 2.15)), b=lid(t, .16, 1.1, 2.4, 3.7), roll=-1 + 2.5 * ease(t, 1.2, 1.6) + 1.2 * math.sin(t * 2.2) * .3, brow=.7 * ease(t, 3.3, 3.6), gy=5 * ease(t, .5, .8) * (1 - ease(t, 1.1, 1.3)))
    teo(T, .47, (650, 96), a); nina(T, .455, (1410, 104), b); flat(T); f = peaks((300, 150, 330), (770, 380, 120), (1010, 290, 120), (1262, 420, 125), (1730, 150, 330), (1024, 110, 1400)); foam(T, lambda x: f(x, 780), 800, -60, 2110, t, 3000, (6, 30), 21, melt, .012, .2, .8); rim(T)
def draw(sid, t, z=1.): T = Tela(z); globals()[sid](T, t); T.view = (1., 0., 0.); T.x0 = T.y0 = 0; return varnish(T, 1.)
def still(a): s, t, z = a; return (np.clip(draw(s, t, z)[..., ::-1], 0, 1) * 255 + .5).astype(np.uint8)
if __name__ == "__main__":
    c = sys.argv[1]; cv2.setNumThreads(1)
    if c == "sheet":
        import multiprocessing as mp; J = [(q.split(":")[0], float(q.split(":")[1]), .5) for q in sys.argv[3:]]
        with mp.get_context("fork").Pool(4) as p: I = p.map(still, J, 1)
        cv2.imwrite(sys.argv[2], np.vstack(I), [1, 90])
    if c == "volti":
        T = Tela(1.); VUOTO(T, float(sys.argv[3])); I = (np.clip(varnish(T, 1.)[..., ::-1], 0, 1) * 255).astype(np.uint8); cv2.imwrite(sys.argv[2], np.hstack([I[0:800, 60:700], I[0:800, 1370:2010]]), [1, 92])
    if c == "frames":
        REEL.mkdir(parents=True, exist_ok=True)
        for s, n in CUT:
            for k in range(int(sys.argv[2]), n, int(sys.argv[3])):
                p = REEL / f"{AT[s][0] + k:04d}.jpg"
                if not p.exists(): cv2.imwrite(str(p), still((s, k / FPS, 1.)), [1, 97])
    if c == "join": subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", "24", "-i", str(REEL / "%04d.jpg"), "-vf", f"subtitles={Path(__file__).parent}/prova.srt:force_style='Fontname=GFS Didot,Fontsize=17,Outline=1,Shadow=0,MarginV=10',scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p", "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-movflags", "+faststart", sys.argv[2]], check=True)
