"""È FINITA. The script, its times, and who paints what. python corto.py list | sheet OUT.jpg [z] SHOT[:t] ... | frames I N | join"""
import json, bisect, time
from quadri import *
from quadri import _FOG
N_, T_, A_ = "NINA", "TEO", "VOCE"; VOCI = Path(__file__).resolve().parents[1] / "voci"; OUT = Path(__file__).resolve().parents[1] / "frames" / "corto"
W0, N1, T1 = (1., 1024, 429), (1.72, 1442, 342), (1.72, 606, 342); N2, T2 = (2.75, 1590, 400), (2.75, 458, 400); AS = (2.0, 1024, 330); SP = (1.9, 562, 296); BA, BB = (5.6, OA[0] - KF * 178 + 6, OA[1] + KF * 672), (5.6, OB[0] + KF * 178 - 6, OB[1] + KF * 672); EA, EB = (5.0, OA[0] - KF * 235, OA[1] + KF * 395), (5.0, OB[0] + KF * 235, OB[1] + KF * 395)
SHOTS = []
def s(kind, *lines, lead=.35, tail=.35, dur=None, **k): SHOTS.append(dict(kind=kind, lines=[dict(who=l[0], it=l[1], gap=l[2] if len(l) > 2 else .28) for l in lines], lead=lead, tail=tail, fix=dur, **k))
def B(cam, *lines, **k): s("BAGNO", *lines, cam=cam, **k)
# 1 --------------------------------------------------------------- the Alps
s("ALPI", (N_, "È andata via?"), (T_, "Chi?", .35), (N_, "Ecco. Comincia sempre così.", .45), lead=3.2, tail=1.3)
s("CARTA", (T_, "Così come?"), (N_, "Io ti faccio una domanda e tu me ne dai indietro una usata.", .4), lead=.9, tail=.5)
B(T1, (T_, "Se mi dici chi, ti rispondo.")); B(N1, (N_, "L'acqua calda."), tail=.5); B(T1, (T_, "È andata via."), lead=.6); B(N1, (N_, "Bastavano due battute. Ne abbiamo fatte otto."), tail=.5, b=dict(gy=[(0, 0), (1.4, 0), (1.7, -7)])); s("GOCCIA", dur=1.5, fall=.85)
# 2 --------------------------------------------------------------- one towel
B(W0, (T_, "Fuori ci sono quattordici gradi."), (N_, "Lo so.", .5), (T_, "E c'è un asciugamano solo.", .5), lead=.8, tail=.4)
B(AS, (N_, "E l'altro?"), (T_, "A lavare.", .4), lead=.8, tail=.7, push=.10); B(N1, (N_, "Quindi chi esce per primo è un egoista."), b=dict(brow=.6)); B(T1, (T_, "E chi resta è un santo."), a=dict(smile=.5)); B(N1, (N_, "Un santo bagnato."), tail=.6, b=dict(smile=.7))
B(W0, (T_, "Potremmo uscire insieme."), (N_, "Usciamo insieme da quattro anni.", .6), (T_, "Dalla vasca.", .8), lead=.6, tail=.6, low=.08)
s("MANO", (N_, "Guarda. Dalla seconda falange in su ho ottant'anni."), (T_, "Ti stanno bene.", .6), (N_, "Le mani?", .5), (T_, "Gli ottant'anni.", .6), lead=1., tail=.9)
B(N2, dur=2.1, b=dict(b=[(0, .1), (.8, .1), (1.2, .02)], brow=[(0, 0), (.9, .1), (1.4, .9)], gy=[(0, 6), (.8, 6), (1.1, 0)])); s("GOCCIA", dur=1.3, fall=.65)
# 3 --------------------------------------------------------------- Andrea
s("TELEFONO", (N_, "Chi è?"), (T_, "L'idraulico.", .5), (N_, "La domenica sera.", .6), lead=2.9, tail=.6)
B(T1, (T_, "È scrupoloso."), segno=1, a=dict(gx=[(0, 0), (.3, 10), (1.2, 0)])); B(N1, (N_, "Ti ha scritto: «Passo quando vuoi». Con la faccina che strizza l'occhio."), b=dict(brow=[(0, .2), (2., .3), (2.5, .9)])); B(T2, (T_, "Gli sarà entrato qualcosa nell'occhio."), tail=.8, a=dict(b=[(0, .1), (2.6, .1), (2.75, 1), (2.9, .1)]))
B(W0, (N_, "E come si chiama?"), (T_, "Andrea.", .5), (N_, "Andrea uomo o Andrea donna?", 1.1), (T_, "Andrea tubi.", .7), lead=.5, tail=.6, segno=1, low=.18)
B(N1, (N_, "E a che cosa ti serve?")); B(T1, (T_, "La vasca perde."), segno=1, tail=.7)
s("SPACCATO", (N_, "Da quando?"), (T_, "Da un mese.", .5), (N_, "Quindi adesso stiamo facendo il bagno…", .5), (T_, "…anche alla signora di sotto.", .5), (N_, "E me lo dici adesso?", .8), (T_, "Speravo che smettesse.", .5), lead=.6, tail=1.4)
# 4 --------------------------------------------------------------- under the water
B(W0, (T_, "Nina, ti devo dire una cosa."), (N_, "Un attimo, vado sotto.", .5), lead=.8, tail=2., low=.25, segno=1, giu="B")
s("SOTTO", dur=6.2)
B(N1, (N_, "Cosa?"), lead=1.1, tail=.4, su="B", cap=1); B(T1, (T_, "Cosa?"), segno=3); B(N1, (N_, "Hai mosso la bocca."), cap=1); B(T1, (T_, "Respiravo."), segno=3, a=dict(gy=[(0, 0), (.3, 9), (1., 0)])); B(N1, (N_, "Tre sillabe?"), cap=1, b=dict(brow=.8)); B(T2, (T_, "Ho detto: «Che freddo»."), segno=3, lead=.7)
B(N2, (N_, "Ah. Sono tre."), lead=2.0, cap=1, conta=1); B(W0, (T_, "Perché, cosa pensavi?"), (N_, "Niente.", .8), low=.32, segno=3, cap=1, tail=.7); s("GOCCIA", dur=1.4, fall=.7)
# 5 --------------------------------------------------------------- do not answer
s("MANOTEL", (T_, "Guarda, leggi i messaggi."), lead=.7, tail=1.6)
s("DUETEL", (T_, "C'è uno che si chiama «Non rispondere»."), (N_, "Riattacca.", .4), (T_, "Chi è?", .4), (N_, "Teo. Riattacca.", .5), lead=.9, tail=2.0)
B(W0, (T_, "Sono io?"), (N_, "È una cosa di marzo.", .7), (T_, "E cos'è successo?", .5), lead=1.5, low=.42, segno=3, cap=.6)
B(N1, (N_, "Ci siamo lasciati."), lead=.6, cap=.6, b=dict(sad=.5, gy=5)); B(EA, (T_, "Chi?"), segno=3, a=dict(gx=0)); B(EB, (N_, "Noi."), cap=.6, b=dict(sad=.6, gx=0)); B(T1, (T_, "E io c'ero?"), segno=3); B(N1, (N_, "Ti ho scritto: «È finita»."), cap=.6, b=dict(sad=.6))
s("OBLO", (T_, "Era la lavatrice."), lead=1.9, tail=1.0); B(N1, (N_, "Come, la lavatrice?"), cap=.6, b=dict(brow=.9))
B(T1, (T_, "Era partita. Mi scrivi: «È finita». Ti ho risposto: «Ci penso io»."), segno=3); B(N2, (N_, "Ho pianto tre giorni, per quel «Ci penso io»."), cap=.6, b=dict(sad=.6)); B(T2, (T_, "E io ho steso."), lead=.7, tail=1.1, segno=3)
s("MONTI", (N_, "Sono tornata a prendere le mie cose, ed erano tutte stese. I calzini a coppie."), (T_, "Erano bagnati.", .6), (N_, "Ho pensato: quest'uomo mi sta chiedendo di restare.", .7), (T_, "No, io stavo solo…", .5), (T_, "Sì.", 1.7), (N_, "Sì cosa?", .5), (T_, "Adesso che me lo spieghi, sì.", .6), lead=1.4, tail=1.2)
# 6 --------------------------------------------------------------- the dictionary
B(W0, (N_, "Quindi, quando tu dici «ci penso io»…"), (T_, "Vuol dire «ti amo».", .6), lead=.8, tail=.5, low=.52, segno=5)
B(BB, (N_, "E quando dici «come vuoi»?")); B(BA, (T_, "Vuol dire no."), segno=5); B(BB, (N_, "E quando dici no?")); B(BA, (T_, "No non lo dico mai. Dico «come vuoi»."), (T_, "E tu, quando dici «niente»?", 1.1), segno=5, tail=.3)
B(N2, (N_, "Niente vuol dire tutto."), lead=.6, tail=.5); B(T1, (T_, "Allora non ho mai capito niente."), segno=5, a=dict(gy=[(0, 0), (.8, 8)])); B(N1, (N_, "Quale niente?"), b=dict(brow=.8), tail=.6)
B(W0, (N_, "E se una volta vuoi dirmi proprio «ti amo»?"), (T_, "Aspetto che vai sott'acqua.", .7), lead=.6, tail=.8, low=.60, segno=5)
B(N2, dur=3.2, b=dict(b=[(0, .12), (1.3, .12), (1.6, .02)], brow=[(0, 0), (1.2, 0), (1.8, 1.)], gx=[(0, 0), (.4, 14), (1.2, 14), (1.5, 0)], smile=[(0, 0), (2., 0), (2.8, .9)], cry=[(0, 0), (2.2, 0), (2.3, .3)]), conta=1)
s("RUBIN", (N_, "Che freddo.", .3), (T_, "Eh, la caldaia.", .8), lead=1.0, tail=1.7)
# 7 --------------------------------------------------------------- the can-can
B(N2, dur=2.0, b=dict(b=[(0, .1), (.5, .5), (1.2, .5), (1.5, .15)], smile=[(0, 0), (1.2, .2), (1.8, 1.)], gy=[(0, 0), (.9, 0), (1.2, 12)]))
B(T1, dur=2.7, segno=5, palla=.95, low=.66, a=dict(b=[(0, .1), (1.3, .1), (1.34, 1), (1.7, 1), (1.9, .15)], gx=[(0, 0), (1.95, 0), (2.1, -6)], gy=[(0, 0), (2., 0), (2.2, 10)]))
s("GUERRA", dur=12.0); B(W0, (T_, "Ha smesso di piovere, di sotto?"), (N_, "Secondo me ha ringraziato.", .5), lead=3.0, tail=1.0, dopo=1, neve=1, segno=8)
# 8 --------------------------------------------------------------- the mirror
B(N1, (N_, "Teo. Cosa c'è scritto dietro di te?"), lead=1.0, dopo=1, b=dict(smile=[(0, .8), (.6, 0)], gx=[(0, 0), (.4, 0), (.6, -5)], gy=[(0, 0), (.4, 0), (.6, -14)], brow=[(0, 0), (.6, .5)])); B(SP, (T_, "Ah. Sì. L'ho scritto stamattina."), lead=1.3, segno=8, dopo=1)
B(EB, (N_, "Stamattina."), dopo=1, b=dict(sad=.7, gx=0)); B(SP, (T_, "Non sapevo come dirtelo."), segno=8, dopo=1, a=dict(gy=9)); B(N1, (N_, "Potevi mandarmi un messaggio."), dopo=1, b=dict(sad=.6)); B(SP, (T_, "I messaggi li capiamo a modo nostro."), segno=8, dopo=1); B(N2, (N_, "E da quando lo sai?"), lead=.6, dopo=1, b=dict(sad=.8))
B(SP, (T_, "Da ieri. Ma ce n'era ancora un dito. Me l'hai tirato in testa."), tail=2.6, segno=8, dopo=1, giu="A"); s("IRIDE", dur=2.6)
B(N1, (N_, "Compralo."), lead=.9, tail=.6, dopo=1, b=dict(smile=[(0, 0), (.6, 0), (1.2, .5)])); B(SP, (T_, "Ci penso io."), lead=1.2, tail=.6, segno=8, dopo=1, su="A", vasca=1); B(N2, dur=2.4, dopo=1, b=dict(smile=[(0, .2), (.8, .3), (1.6, 1.)], brow=[(0, 0), (.9, .9)]))
# 9 --------------------------------------------------------------- the water
B(W0, (T_, "È finita."), (T_, "La schiuma.", 1.5), (N_, "Vedi? Basta metterci il soggetto.", .6), lead=2.6, tail=.8, dopo=1, isola=1, segno=10)
s("MIGNOLI", (N_, "A cosa pensi?"), (T_, "A niente.", .7), (N_, "Anch'io ti amo.", .9), (T_, "No, davvero. A niente.", .6), lead=1.2, tail=3.6)
B(W0, (N_, "Chi è?"), (A_, "Andrea! Per la perdita!", .7), lead=.8, tail=2.2, dopo=1, isola=2, segno=10, occhi=1); B(AS, dur=1.7, dopo=1, isola=2, push=.14); B(W0, (N_, "Non rispondere."), (T_, "Dimmi.", .9), lead=.7, tail=.75, dopo=1, isola=2, segno=10); s("NERO", dur=1.6); s("FINE", dur=5.0)
# ================================================================ time
def chiave(who, it): import unicodedata, re; return who[0] + "_" + re.sub(r"[^a-z0-9]+", "-", "".join(c for c in unicodedata.normalize("NFD", it.lower()) if not unicodedata.combining(c))).strip("-")[:60]
def _times():
    J = json.loads((VOCI / "voci.json").read_text()) if (VOCI / "voci.json").exists() else {}; g = 0.; n = 0; L = []
    for i, q in enumerate(SHOTS):
        t = q["lead"]
        for l in q["lines"]:
            n += 1; l["id"] = chiave(l["who"], l["it"]); v = J.get(l["id"]); l["dur"] = v["dur"] if v else .30 + .058 * len(l["it"]); l["env"] = v and v["env"]; t += l["gap"] if l is not q["lines"][0] else 0; l["at"] = t; l["t"] = g + t; t += l["dur"]; L.append(l)
        q["n"] = int(round((q["fix"] or t + q["tail"]) * FPS)); q["dur"] = q["n"] / FPS; q["g"] = g; q["f0"] = int(round(g * FPS)); q["i"] = i; g += q["dur"]
    return L, g
LINES, TOTAL = _times(); SEEN = {}
for q in SHOTS: SEEN[q["kind"]] = SEEN.get(q["kind"], 0) + 1; q["name"] = q["kind"] + (str(SEEN[q["kind"]]) if q["kind"] in ("BAGNO", "GOCCIA") else "")
VOW = {"a": 1., "à": 1., "e": .72, "è": .8, "é": .7, "o": .66, "ò": .7, "i": .42, "ì": .45, "u": .34, "ù": .34, "m": 0., "b": 0., "p": 0., "f": .12, "v": .12}
def _mouth(l):
    if "m" not in l:
        c = [(VOW.get(ch, .26 if ch.isalpha() else .04), 1.3 if ch in "aeiouàèéìòù" else .7 if ch.isalpha() else (.4 if ch in " '’" else 1.8 if ch in ".,:?…!" else .05)) for ch in l["it"].lower().rstrip(".?!…»")]; w = np.cumsum([0] + [q[1] for q in c]); w = w / w[-1]; n = int(l["dur"] * 100) + 1; u = np.linspace(0, 1, n)
        if l["env"]: e = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(l["env"])), l["env"]); v = np.cumsum((e > .08) + 1e-4); u = (v - v[0]) / (v[-1] - v[0]); g = np.clip(e * 2.2, 0, 1) ** .6
        else: g = np.ones(n)
        k = np.clip(np.searchsorted(w, u, "right") - 1, 0, len(c) - 1); m = np.array([c[i][0] for i in k]) * g; ker = np.hanning(9); l["m"] = np.convolve(np.r_[np.zeros(4), m, np.zeros(4)], ker / ker.sum(), "valid")[:n] * 1.05
    return l["m"]
_AT = [l["t"] for l in LINES]
def bocca(who, g):
    k = bisect.bisect(_AT, g); o = 0.
    for l in LINES[max(0, k - 2):k]:
        if l["who"] == who and 0 <= g - l["t"] <= l["dur"]: m = _mouth(l); o = max(o, float(np.interp((g - l["t"]) * 100, np.arange(len(m)), m)))
    return min(1., o)
def parla(who, g): return max([0.] + [ease(g, l["t"] - .15, l["t"] + .1) * (1 - ease(g, l["t"] + l["dur"], l["t"] + l["dur"] + .35)) for l in LINES if l["who"] == who and l["t"] - .2 < g < l["t"] + l["dur"] + .4])
def kf(v, t):
    if not isinstance(v, (list, tuple)): return v
    for (a, x), (b, y) in zip(v, v[1:]):
        if t < b: return x + (y - x) * ease(t, a, b)
    return v[-1][1]
def recita(who, t, sh, over):
    """What an attentive face does: it blinks, looks, breathes, and moves with what it says."""
    g = sh["g"] + t; z = 1. if who == T_ else 2.; sp = parla(who, g); oth = parla(N_ if who == T_ else T_, g); o = {k: kf(v, t) for k, v in (over or {}).items()}; m = bocca(who, g); k = math.floor(g / 3.3 + z * .37); bl = [(j - z * .37 + .5 + .32 * math.sin(j * 12.9898 + z * 4.1)) * 3.3 for j in (k - 1, k, k + 1)]; q = math.floor(g / 1.4 + z * .3); sac = 5. * math.sin(q * 7.77 + z) * (1 - .6 * oth)
    s_ = S(g, m=m, b=lid(g, o.pop("b", .10 if who == T_ else .13), *bl), roll=1.0 * math.sin(g * .83 + z * 2) + sp * (1.5 * math.sin(g * 3.1 + z) + 1.6 * m) - 1.2 * oth * math.sin(g * 1.7) ** 2, brow=max(0., .30 * sp * math.sin(g * 2.3 + z) ** 2), gx=sac if "gx" not in o else 0, gy=1.5 * math.sin(q * 3.3), smile=0.); d = {k_: v for k_, v in o.items() if k_ in s_}; s_.update(d)
    if sh.get("conta") and who == N_ and 0 < t < 2.2: s_["m"] = max(s_["m"], .55 * max(math.exp(-((t - c) / .09) ** 2) for c in (.45, .90, 1.35)))
    return s_
# ================================================================ the bath
_ROOM = {}
def stanza(T, cam, base):
    k = (base, T.fh)
    if k not in _ROOM:
        if len(_ROOM) > 2: _ROOM.clear()
        U = Tela(T.z); U.view = V(base); room(U, 0.); _ROOM[k] = U.im.copy()
        import attrezzi; [attrezzi._STILL.pop(x) for x in list(attrezzi._STILL) if isinstance(x[0], tuple) and x[0][0] == "room"]
    z, X, Y = cam; z0, X0, Y0 = base; r = z0 / z; M = np.array([[r, 0, T.z * (1024 * (1 - r) + (X - X0) * z0)], [0, r, T.z * (429 * (1 - r) + (Y - Y0) * z0)]]); T.im[:] = cv2.warpAffine(_ROOM[k], M, (T.w, T.h), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE); T.view = V(cam)
def resti(who, T):
    """What the war has left on them."""
    L = [clump(p, r, 70 + i, 40, .8) for i, (p, r) in enumerate([((520, -170), 96), ((800, -200), 80), ((330, 905), 60)] if who == T_ else [((560, -170), 84), ((880, -120), 92), ((640, 560), 52)])]; puffs(T, *[np.concatenate(q) for q in zip(*L)])
def vista(T, t, sh, st):
    cam = sh["cam"]; z, X, Y = cam; u = t / max(sh["dur"], 1.); p = sh.get("push", .045 if z > 1 else .03); sx = math.sin(sh["i"] * 2.4) * 10 / z; c1 = (z * (1 + p * (u if sh["i"] % 3 else 1 - u)), X + sx * (u - .5), Y); base = (z * .965, X, Y); g = sh["g"] + t; stanza(T, c1, base); flat(T); lx, rx = X - 1024 / z - 60, X + 1024 / z + 60; low, dopo, iso = st["low"], sh.get("dopo"), sh.get("isola", 0)
    if lx < 560 and sh.get("segno"): n = sh["segno"]; scritta(T, "È FINITO", 326, 144, 62, n); (n >= 8) and scritta(T, "LO SHAMPOO", 246, 318, 34, 99, .13, .85)
    a, b = recita(T_, t, sh, sh.get("a")), recita(N_, t, sh, sh.get("b")); e = sh["dur"]; dy = {T_: 0., N_: 0.}; who_ = {"A": T_, "B": N_}
    if sh.get("giu"): dy[who_[sh["giu"]]] = 520 * ease(t, e - 1.75, e - .75) ** 1.3
    if sh.get("su"): dy[who_[sh["su"]]] = 520 * (1 - ease(t, .1, .75)) ** 1.3
    if sh.get("occhi"): k = ease(t, e - 1.8, e - 1.7) * (1 - ease(t, e - .75, e - .65)); [s_.update(gx=s_["gx"] * (1 - k) + 0 * k, gy=s_["gy"] * (1 - k) - 16 * k, b=max(0, s_["b"] - .08 * k)) for s_ in (a, b)]
    bo = lambda s_, w: s_.update(br=s_["br"] * 1.4)
    if lx < 470:
        T.place(1.); T.im *= (1 - .26 * T.mask(oval((300, 420 + dy[T_]), 150, 200), soft=44.))[..., None]
        with T.win(0, 90, 500, 800):
            o = (OA[0], OA[1] + dy[T_]); teo(T, KF, o, a); T.place(KF, o, True, side_warp(a)); dopo and resti(T_, T)
            if sh.get("vasca"): puffs(T, *clump((640, -230), 250, 3, 150, .5))
            if sh.get("palla") and t > sh["palla"] + TF: q = t - sh["palla"] - TF; puffs(T, *clump((160, 505 + min(16, 10 * q)), 118 * (.8 + .2 * ease(q, 0, .1)), 9, 60, .85))
    T.place(1.)
    if rx > W - 480:
        T.im *= (1 - .22 * T.mask(oval((1750, 420 + dy[N_]), 150, 200), soft=44.))[..., None]
        with T.win(W - 500, 90, W, 800):
            o = (OB[0], OB[1] + dy[N_]); nina(T, KF, o, b); T.place(KF, o, False, side_warp(b)); dopo and resti(N_, T); c = sh.get("cap", 0); c and puffs(T, *clump((640, -225), 210 * c, 3, 120, .5))
    T.place(1.); lx < 1450 and rx > 600 and ginocchia(T, t); flat(T)
    v = 1 - low; mid = 122 if not iso else 34; tiny = 0. if iso != 1 else 1 - ease(t, 1.3, 2.3); f0 = peaks((230, 40, 420), (560, 120, 120), (1024, 300 * v, 120), (890, 215 * v, 80), (1165, 245 * v, 85), (1490, 110, 130), (1820, 40, 420), (1024, 122, 2400), pw=1.7)
    if iso: f0 = peaks((150, 150, 330), (1900, 150, 330), (1024, mid, 2400), (1024 - 110 + 60 * min(t, 2), 34 + 66 * tiny, 70 * (.3 + .7 * tiny)), pw=2.2)
    foam(T, lambda x: f0(x, 782), 800, -80, 2130, g, 4600 if not iso else 3000, (4, 21), 21, .42 * st["melt"], 0., .14, .55)
    if sh.get("palla"):
        q = t - sh["palla"]; p1 = A(OA[0] - KF * 160, OA[1] + KF * 505); L = []
        if 0 <= q < TF: L.append(clump(flight(FROM["B"], p1, q), 40, 9))
        for c, n, u_, vel, life in ((FROM["B"], 26, q + .02, 150, .5), (p1, 26, q - TF, 80, .6)):
            r = np.random.default_rng(3)
            if 0 < u_ < life: an, sp = r.uniform(-2.7, -.45, n) if vel > 100 else r.uniform(0, 6.28, n), r.uniform(.3, 1., n) * vel * PX; L.append((np.stack([c[0] + sp * np.cos(an) * u_ * .5, c[1] + sp * np.sin(an) * u_ + .5 * GRAV * u_ * u_], 1), r.uniform(2.5, 8, n) * (1 - .5 * u_ / life), r.uniform(.34, .5, n)))
        T.place(1.); L and puffs(T, *[np.concatenate(x) for x in zip(*L)])
    if sh.get("neve"): r = np.random.default_rng(77); n = 150; y = r.uniform(-60, 700, n) + 105 * t - 0; y = np.where(y > 690, -999, y); X_ = r.uniform(0, W, n) + 16 * np.sin(t * 1.6 + r.uniform(0, 6, n)); k = y > -100; T.place(1.); puffs(T, np.stack([X_, y], 1)[k], (r.uniform(2.5, 8, n) * np.clip(1.6 - t * .22, 0, 1))[k], r.uniform(.34, .5, n)[k])
    T.place(1.); rim(T); luce(T); vapore(T, g, .13 + (.10 if dopo else 0) + .05 * st["melt"], 660)
def bottle_war(T, tw):
    """At the end of the eighth bar she throws the shampoo."""
    t0 = 9.75; u = tw - t0; p0, p1 = FROM["B"], onto("B", A(560, -250)); T.place(1.)
    if 0 <= u < TF: bottiglia(T, tuple(flight(p0, p1, u)), .62, -80 - 620 * u)
    elif u >= TF:
        s_ = u - TF; p = A(p1[0] + 420 * s_, p1[1] - 900 * s_ + .5 * GRAV * s_ * s_)
        if p[1] < 720: bottiglia(T, tuple(p), .62, -312 + 500 * s_)
def draw(sh, t, z=1.):
    T = Tela(z); k = sh["kind"]; g = sh["g"] + t; T.view = (1., 0., 0.); st = dict(T=g, low=sh.get("low", _LOW[sh["i"]]), melt=_LOW[sh["i"]])
    if k == "BAGNO": vista(T, t, sh, st)
    elif k == "ALPI": k_ = min(t, 9.) ; ALPI(T, t); vapore(T, g, .16, 740, "f0e2bc")
    elif k == "CARTA": T.place(1.); CARTA(T, t); T.view = (1., 0., 0.); vapore(T, g, .13, 1400)
    elif k in ("GOCCIA", "RUBIN"):
        U = Tela(.34 * z); q = dict(sh, cam=W0, kind="BAGNO"); vista(U, t, q, st); rubinetto(T, t, sh.get("fall", sh["dur"] - .95), U.im, 0.); luce(T, .5); vapore(T, g, .10, 900)
    elif k == "GUERRA":
        tw = t
        if 6 <= t < 9: CARTA(T, t, t); T.view = (1., 0., 0.); vapore(T, g, .13, 1400)
        else:
            who = "NINA" if 3 <= t < 4.5 else "TEO" if 4.5 <= t < 6 else "VUOTO"; p = min(1, t / 10.5); bagno(T, t, laugh("A", t), laugh("B", t), who, .28 + .14 * p, .66 + .34 * p, stuck("A", t), stuck("B", t), air(t)); bottle_war(T, t); luce(T); vapore(T, g, .16, 660)
    elif k == "SPACCATO": st["down"] = sh["lines"][2]["at"] + sh["lines"][2]["dur"] - 1.3; SPACCATO(T, t, sh, st)
    elif k == "SOTTO": m = max([0.] + [w * math.exp(-((t - c) / d) ** 2) for c, w, d in ((1.7, .55, .20), (2.5, 1., .24), (3.3, .8, .24))]); st["a"] = S(g, m=m, b=lid(g, .08, sh["g"] + .7), roll=-6 + 1.5 * math.sin(t * .9), brow=.6, sad=.2); st["pop"] = 4.15; SOTTO(T, t, sh, st)
    elif k == "MONTI": st["a"] = recita(T_, t, sh, None); st["b"] = recita(N_, t, sh, dict(cry=[(0, 0), (sh["lines"][3]["at"] + .6, 0), (sh["lines"][3]["at"] + 2.4, 1.)], sad=.4)); MONTI(T, t, sh, st)
    elif k == "NERO": T.im[:] = 0; return T.im
    elif k == "FINE":
        y, x = T.yx(); T.im[:] = ramp(np.clip(.56 + .05 * T.n(120, 90, 5) + .03 * T.n(20, 14, 6) - .16 * ((x - 1024) / 1300) ** 2, 0, 1), [(0., "14201e"), (.5, "7d8f83"), (1., "dfe0c8")]); T.place(1.); T.lay(hexc("2c2a26"), T.mask(oval((1024, 460), 330, 250), soft=90.) * .25); scritta(T, "È FINITA", 1024, 440, 210, 1 + (t - .5) / .26, .105, .9); vapore(T, g, .22, 900); T.im *= ease(t, 0, .35) * (1 - ease(t, sh["dur"] - .7, sh["dur"] - .05))
    else: globals()[k](T, t, sh, st)
    T.view = (1., 0., 0.); T.x0 = T.y0 = 0; return varnish(T, 1.)
_LOW = []
for q in SHOTS: _LOW.append(q["low"] if "low" in q else (0. if not _LOW else _LOW[-1]) if not q.get("dopo") else 1.)
BYF = [q["f0"] for q in SHOTS]; FRAMES = int(round(TOTAL * FPS))
def at(f): q = SHOTS[bisect.bisect(BYF, f) - 1]; return q, (f - q["f0"]) / FPS
def png(a):
    q, t, z = a
    try: return (np.clip(draw(q, t, z)[..., ::-1], 0, 1) * 255 + .5).astype(np.uint8)
    except Exception as e: import traceback; print(q["name"], t, traceback.format_exc()[-700:], flush=True); return np.zeros((int(H * z), int(W * z), 3), np.uint8)
if __name__ == "__main__":
    c = sys.argv[1]; cv2.setNumThreads(1)
    if c == "list": print("\n".join(f'{q["name"]:10s} {q["g"]:7.2f} {q["dur"]:5.2f}  ' + " / ".join(f'{l["id"]} {l["who"][0]}: {l["it"]}' for l in q["lines"]) for q in SHOTS)); print(TOTAL, FRAMES, len(LINES))
    if c == "sheet":
        import multiprocessing as mp; z = float(sys.argv[3]); J = []
        for a in sys.argv[4:]: n, _, t = a.partition(":"); q = next(x for x in SHOTS if x["name"] == n); J.append((q, float(t) if t else q["dur"] * .6, z))
        with mp.get_context("fork").Pool(4) as p: I = p.map(png, J, 1)
        nc = 1 if len(I) == 1 else 2; I += [np.zeros_like(I[0])] * (-len(I) % nc); cv2.imwrite(sys.argv[2], np.vstack([np.hstack(I[i:i + nc]) for i in range(0, len(I), nc)]), [1, 90])
    if c == "paint":                                                                # paint I N [shot ...]: one of N painters; a shot at a time, frame by frame, never twice
        import gc, resource, hashlib; I, N = int(sys.argv[2]), int(sys.argv[3]); want = sys.argv[4:]; k = -1; done = set(Path(OUT.parent / "fatti.txt").read_text().split("\n"))        # only what is missing is shared out
        for q in SHOTS:
            if want and q["name"] not in want: continue
            d = OUT / f'{q["i"]:02d}_{q["name"]}'; d.mkdir(parents=True, exist_ok=True)
            for j in range(q["n"]):
                f = d / f"{j:04d}.jpg"
                if str(f) in done: continue
                k += 1
                if k // 6 % N != I or f.exists(): continue
                im = png((q, j / FPS, 1.)); tmp = d / f".{j:04d}.{I}.jpg"; cv2.imwrite(str(tmp), im, [1, 95]); tmp.rename(f)
            _FOG.clear(); _ROOM.clear(); import attrezzi; attrezzi._STILL.clear(); gc.collect(); print(q["name"], time.strftime("%H:%M:%S"), resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024, "MB", flush=True)
    if c == "bozza":                                                                # a small, quick version on twos, to judge the whole
        import gc; I, N, z = int(sys.argv[2]), int(sys.argv[3]), .5; d = OUT.parent / "bozza"; d.mkdir(exist_ok=True); import attrezzi
        for q in SHOTS:
            for f in range(q["f0"] + q["f0"] % 2, q["f0"] + q["n"], 2):
                p = d / f"{f // 2:05d}.jpg"
                if f // 2 // 6 % N == I and not p.exists(): cv2.imwrite(str(p), png((q, (f - q["f0"]) / FPS, z)), [1, 90])
            _FOG.clear(); _ROOM.clear(); attrezzi._STILL.clear(); gc.collect()
    if c == "srt":
        h = lambda t: "%02d:%02d:%02d,%03d" % (t // 3600, t // 60 % 60, t % 60, t * 1000 % 1000); Path(sys.argv[2]).write_text("\n".join(f'{i}\n{h(l["t"])} --> {h(min(l["t"] + l["dur"] + .45, LINES[i]["t"] - .04 if i < len(LINES) else 1e9))}\n{l["it"]}\n' for i, l in enumerate(LINES, 1)))

    if c == "fila":                                                                 # every frame, in order; stops if one is missing
        for q in SHOTS:
            for j in range(q["n"]): f = OUT / f'{q["i"]:02d}_{q["name"]}' / f"{j:04d}.jpg"; assert f.exists(), f; print(f)
