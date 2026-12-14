#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
My Achilles' Heel — videoclip v4: «Il palazzo della canzone»
=============================================================
Un lyric video in cui le parole SONO l'architettura.

* Una facciata razionalista di 10 x 5 archi = 50 archi, come i 50 versi del brano.
  Ogni verso viene "scolpito" nel suo arco nel momento in cui è cantato; alla fine
  la camera si allontana e l'intera canzone è diventata un monumento.
* Una meridiana: il sole attraversa la canzone (alba, mezzogiorno, tramonto, notte).
  Le lunghe ombre alla De Chirico tagliano gli archi; le lettere cambiano colore
  da sole quando attraversano la linea d'ombra (inchiostro sulla luce, avorio nel buio).
* Parole che fanno quello che dicono: dust si sbriciola, soft si scioglie, thunder
  trema, grass germoglia, bends si piega, heel viene trafitta da una freccia...
* Di notte gli archi si accendono come il transatlantico di Amarcord; nell'assolo la
  facciata diventa un equalizzatore e attraverso gli archi passa la nave illuminata.
* Il tallone del palazzo è l'ultimo arco in basso a destra: da "breaks" partono
  crepe d'oro (kintsugi) che attraversano il muro fino alla fine.

Solo Python + numpy + Pillow + ffmpeg. Font OFL (Google Fonts).

Uso:
    python3 make_video4.py song.m4a                    # render completo
    python3 make_video4.py song.m4a --stills 21,95,190  # fotogrammi di prova
"""
import argparse, math, os, re, subprocess, time
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import make_video as mv

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "fonts")
FPS = mv.FPS
W, H = 1280, 720

# ---------------------------------------------------------------- facciata
CW, CHC = 400.0, 440.0          # cella (un arco)
COLS, ROWS = 10, 5
ROW0 = 360.0                    # sopra: attico con l'iscrizione
AR, ACY, ABOT = 130.0, 190.0, 425.0   # raggio, centro dell'arco, base dell'apertura (coord. locali)
FAC_W = COLS * CW
BASE = ROW0 + ROWS * CHC
PODIUM = BASE + 150.0
TW, TH, TYC = 236.0, 290.0, 262.0     # riquadro del testo nell'arco
APPEAR, SLAM = 0.16, 0.3                # durata e forza dell'entrata delle parole
PUFF_MAX = 99.0                         # raggio massimo (px) della polvere dello scalpello
SHADOW_MAX = 9999.0                     # spostamento massimo (px, mezza risoluzione) delle ombre

# stato globale (impostato nel processo principale, ereditato dai worker via fork)
AUD = None
BANDS = None
CUES = []
CUE_A = None
WORDS = []
INSC = []
ALLW = []
CRACKS = []
PLAN = []
FLASHES = []
STARS = None
OFF_T = None
NAME_T = None


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def fss(a, b, x):
    return float(ss(a, b, x))


def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def lerp(a, b, t):
    return a + (b - a) * t


hrand = mv.hrand


def mixc(c1, c2, t):
    return tuple(int(round(a + (b - a) * t)) for a, b in zip(c1, c2))


# ---------------------------------------------------------------- font e sprite
FONT_FILES = {"bebas": "BebasNeue-Regular.ttf", "abril": "AbrilFatface-Regular.ttf",
              "cormo": "CormorantGaramond-Italic.ttf", "ital": "Italiana-Regular.ttf"}
_FONTS, _SPR = {}, {}


def F(key, size):
    k = (key, size)
    f = _FONTS.get(k)
    if f is None:
        f = ImageFont.truetype(os.path.join(FONTS, FONT_FILES[key]), size)
        if key == "cormo":
            try:
                f.set_variation_by_axes([560])
            except Exception:
                pass
        _FONTS[k] = f
    return f


QS = []
_q = 4
while _q < 5000:
    QS.append(_q)
    _q = max(_q + 1, int(_q * 1.07 + 0.999))
QS = np.array(QS)


def qsize(px):
    i = int(np.searchsorted(QS, px - 1e-6))
    return int(QS[min(i, len(QS) - 1)])


def sprite(text, key, q):
    k = (text, key, q)
    sp = _SPR.get(k)
    if sp is None:
        if len(_SPR) > 2500:
            _SPR.clear()
        f = F(key, q)
        x0, y0, x1, y1 = f.getbbox(text, anchor="ls")
        pad = 2
        im = Image.new("L", (max(1, x1 - x0 + 2 * pad), max(1, y1 - y0 + 2 * pad)), 0)
        ImageDraw.Draw(im).text((pad - x0, pad - y0), text, font=f, fill=255, anchor="ls")
        sp = (im, x0 - pad, y0 - pad)
        _SPR[k] = sp
    return sp


LUTS = [[int(v * k / 64) for v in range(256)] for k in range(65)]

# ---------------------------------------------------------------- colori
STYLE = {
    "auto": ((244, 234, 212), (30, 20, 18)),
    "red": ((238, 66, 50), (176, 24, 20)),
    "gold": ((248, 200, 90), (150, 96, 12)),
    "green": ((136, 200, 98), (40, 104, 40)),
    "blue": ((124, 182, 238), (28, 70, 146)),
    "steel": ((178, 188, 198), (64, 74, 86)),
    "marble": ((242, 240, 234), (112, 106, 100)),
}
HOT = (255, 240, 200)
EMBER = (196, 64, 26)
RED = (226, 40, 30)
GOLDC = (240, 190, 78)
WARM = np.array([246, 178, 104], np.float32)
GLOWC = np.array([255, 196, 118], np.float32)


def C(*v):
    return np.array(v, np.float32)


# luce: la meridiana. d = spostamento della macchia di sole dentro gli archi
STATES = {
    "black": dict(sky0=C(3, 3, 8), sky1=C(14, 12, 24), wall=C(34, 34, 46), wsh=C(20, 20, 30), inl=C(16, 14, 20),
                  ind=C(6, 5, 9), d=C(60, 50), sh=0., night=1., sun=0., sunp=C(4600, -100, 140), sunc=C(200, 200, 190)),
    "dawn": dict(sky0=C(40, 44, 92), sky1=C(240, 152, 128), wall=C(222, 176, 164), wsh=C(112, 84, 110),
                 inl=C(160, 104, 106), ind=C(36, 22, 36), d=C(150, 60), sh=.85, night=.25, sun=.7,
                 sunp=C(-700, 900, 260), sunc=C(255, 170, 120)),
    "morning": dict(sky0=C(34, 92, 108), sky1=C(228, 224, 178), wall=C(242, 224, 186), wsh=C(128, 88, 72),
                    inl=C(214, 138, 82), ind=C(34, 20, 20), d=C(124, 70), sh=1., night=0., sun=1.,
                    sunp=C(-900, -200, 210), sunc=C(255, 240, 206)),
    "noon": dict(sky0=C(16, 70, 82), sky1=C(208, 216, 168), wall=C(248, 228, 182), wsh=C(116, 72, 52),
                 inl=C(222, 146, 88), ind=C(30, 16, 16), d=C(64, 96), sh=1., night=0., sun=1.,
                 sunp=C(2000, -2700, 210), sunc=C(255, 246, 220)),
    "golden": dict(sky0=C(30, 58, 74), sky1=C(252, 188, 106), wall=C(252, 198, 124), wsh=C(112, 58, 42),
                   inl=C(194, 110, 64), ind=C(32, 14, 14), d=C(-136, 62), sh=1., night=0., sun=1.,
                   sunp=C(4900, 300, 230), sunc=C(255, 210, 130)),
    "sunset": dict(sky0=C(40, 22, 56), sky1=C(234, 94, 52), wall=C(228, 120, 82), wsh=C(84, 36, 46),
                   inl=C(156, 62, 52), ind=C(24, 8, 14), d=C(-170, 52), sh=.7, night=.4, sun=.8,
                   sunp=C(4800, 1500, 300), sunc=C(246, 100, 56)),
    "night": dict(sky0=C(6, 8, 22), sky1=C(28, 36, 70), wall=C(68, 76, 108), wsh=C(34, 36, 58), inl=C(42, 42, 64),
                  ind=C(8, 8, 16), d=C(-40, 60), sh=0., night=1., sun=0., sunp=C(4600, -100, 140),
                  sunc=C(238, 234, 216)),
}
TIMELINE = [(0, "black"), (5.0, "dawn"), (17.0, "morning"), (80.0, "morning"), (95.0, "noon"), (115.6, "noon"),
            (119.5, "golden"), (123.0, "sunset"), (127.0, "night"), (143.5, "night"), (149.0, "dawn"),
            (154.5, "morning"), (157.0, "noon"), (181.0, "noon"), (191.0, "golden"), (199.0, "sunset"),
            (207.0, "night"), (400, "night")]


def light_at(t):
    j = 0
    while j < len(TIMELINE) - 2 and t >= TIMELINE[j + 1][0]:
        j += 1
    t0, n0 = TIMELINE[j]
    t1, n1 = TIMELINE[j + 1]
    x = fss(t0, t1, t)
    A, B = STATES[n0], STATES[n1]
    return {k: A[k] + (B[k] - A[k]) * x for k in A}


def big_shadow(t):
    """l'ombra di un edificio invisibile: semipiano con bordo u = e0 + k v"""
    if t < 17:
        return -1, float(np.interp(t, [0, 17], [4200, 2400])), 0.62, 1.0
    if t < 72:
        # il bordo d'ombra cammina lungo il primo piano insieme ai versi
        return 1, float(np.interp(t, [17, 70], [380, 4300])) + 372.0, -0.62, 1.0
    if t < 100:
        return 1, float(np.interp(t, [72, 100], [3000, 7000])) + 900.0, -0.62, 1.0
    if t < 116.5:
        return 0, 0, 0, 0.0
    if t < 129:
        return 1, float(np.interp(t, [116.5, 127], [7600, 1200])), -0.62, 1.0
    if t < 145:
        return 0, 0, 0, 0.0
    if t < 181:
        return -1, float(np.interp(t, [145, 157, 181], [3600, 1800, -2600])), 0.62, 1.0
    if t < 210:
        return 1, float(np.interp(t, [181, 209], [7600, 400])), -0.62, 1.0
    return 0, 0, 0, 0.0


def section(t):
    if t < 19:
        return "intro"
    if 92.2 <= t < 115.2 or 156.3 <= t < 178.1:
        return "chorus"
    if 178.1 <= t < 215.2:
        return "solo"
    if 215.2 <= t < 234.8:
        return "bridge"
    if 234.8 <= t < 276:
        return "final"
    if t >= 276:
        return "outro"
    return "verse"


KP = {"intro": 0.02, "verse": 0.035, "chorus": 0.065, "solo": 0.055, "bridge": 0.04, "final": 0.075, "outro": 0.03}


# ---------------------------------------------------------------- audio: bande per l'equalizzatore
def spectrum_bands(path, n, nb=COLS, win_t=(178.0, 215.0)):
    sr = 22050
    hop = sr // FPS
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.float32)
    n = min(n, len(a) // hop)
    win = np.hanning(2048).astype(np.float32)
    pad = np.concatenate([np.zeros(1024, np.float32), a, np.zeros(2048, np.float32)])
    fr = np.lib.stride_tricks.sliding_window_view(pad, 2048)[::hop][:n]
    freqs = np.fft.rfftfreq(2048, 1 / sr)
    edges = np.geomspace(60, 9000, nb + 1)
    out = np.zeros((n, nb), np.float32)
    for i0 in range(0, n, 1024):
        sp = np.abs(np.fft.rfft(fr[i0:i0 + 1024] * win, axis=1))
        for b in range(nb):
            m = (freqs >= edges[b]) & (freqs < edges[b + 1])
            out[i0:i0 + 1024, b] = sp[:, m].mean(1)
    out = np.log1p(out * 30)
    f0, f1 = int(win_t[0] * FPS), min(n, int(win_t[1] * FPS))
    lo = np.percentile(out[f0:f1], 15, axis=0)
    hi = np.percentile(out[f0:f1], 97, axis=0)
    out = np.clip((out - lo) / (hi - lo + 1e-6), 0, 1)
    sm = np.zeros_like(out)
    acc = np.zeros(nb, np.float32)
    for i in range(n):
        acc = np.maximum(out[i], acc * 0.8)
        sm[i] = acc
    return sm


# =============================================================================
#  tipografia: ogni verso diventa un "manifesto" futurista scolpito in un arco
# =============================================================================
FUNC = set("""i a an the and of to in on at my your that it is was what after between like just if so too
me i'd i'm now every but under through inside them with there still even all once said made its i've we
looked tried keep think see""".split())

# parola -> (font, stile colore, effetti)
EMPH = {
    "dust": ("abril", "auto", ("dust",)), "thunder": ("abril", "auto", ("shake", "flash")),
    "god": ("abril", "gold", ("glow",)), "rumor": ("abril", "auto", ("ghost",)),
    "lands": ("bebas", "auto", ("float",)), "soft": ("abril", "auto", ("melt",)),
    "power": ("abril", "red", ()), "flinched": ("abril", "auto", ("jolt",)),
    "love": ("abril", "red", ("breathe", "glow")), "armor": ("bebas", "steel", ()),
    "forgets": ("abril", "auto", ("fade",)), "shape": ("abril", "auto", ("scatter",)),
    "immortal": ("abril", "marble", ("crack",)), "asleep": ("abril", "auto", ("fade",)),
    "wound": ("abril", "red", ("drip",)), "laugh": ("bebas", "auto", ("tremble",)),
    "cracked": ("abril", "auto", ("split",)), "grass": ("abril", "green", ("grass",)),
    "yes": ("abril", "gold", ("pop", "flash", "glow")), "breaths": ("abril", "auto", ("breathe",)),
    "sky": ("abril", "blue", ()), "bends": ("abril", "blue", ("bend",)),
    "you": ("abril", "gold", ("glow",)), "achilles": ("abril", "gold", ("glow",)),
    "heel": ("abril", "red", ("arrow",)), "heal": ("abril", "gold", ("glow",)),
    "gold": ("abril", "gold", ("glow", "sparkle")), "feel": ("abril", "red", ("tremble",)),
    "nights": ("abril", "blue", ()), "sideways": ("abril", "auto", ("crawl",)),
    "tongue": ("abril", "red", ()), "salt": ("abril", "auto", ("sparkle",)),
    "stone": ("abril", "marble", ("heavy",)), "running": ("bebas", "auto", ("run",)),
    "barefoot": ("abril", "auto", ("run",)), "wars": ("abril", "red", ("shake",)),
    "sea": ("abril", "blue", ("wave",)), "calls": ("bebas", "auto", ("echo",)),
    "remembers": ("bebas", "auto", ("echo",)), "name": ("abril", "red", ("giant",)),
    "pain": ("abril", "red", ()), "holy": ("abril", "gold", ("halo", "glow")),
    "honest": ("abril", "auto", ()), "breaks": ("abril", "auto", ("split", "kintsugi")),
    "break": ("abril", "auto", ("split", "kintsugi")), "breathes": ("abril", "auto", ("breathe",)),
    "real": ("abril", "auto", ()), "dreams": ("abril", "auto", ("ghost",)),
}
SPRITE_FX = {"melt", "wave", "bend", "dust", "split", "scatter", "run", "crawl"}
REF = 200


def arch_center(i):
    return (i % COLS) * CW + 200.0, ROW0 + (i // COLS) * CHC + 245.0


def tokens(text):
    out = []
    for r in text.replace("—", " ").replace("–", " ").split():
        disp = r.strip(",.;:!?\"“”")
        if not disp:
            continue
        key = re.sub(r"[^a-z’']", "", disp.lower()).replace("’", "'").rstrip("'")
        out.append((disp, key, r[-1] in ",.;:"))
    return out


def syl(w):
    w = re.sub(r"[^a-z]", "", w.lower())
    n = len(re.findall(r"[aeiouy]+", w))
    if w.endswith("e") and n > 1 and not w.endswith("le"):
        n -= 1
    return max(1, n)


def seg_metrics(text, key, size):
    f = F(key, REF)
    x0, y0, x1, y1 = f.getbbox(text, anchor="ls")
    k = size / REF
    return f.getlength(text) * k, x0 * k, y0 * k, x1 * k, y1 * k


_WID = [0]


def new_id():
    _WID[0] += 1
    return _WID[0]


def layout_cue(ci, a, b, text):
    items = []
    for j, (disp, key, pause) in enumerate(tokens(text)):
        if key in EMPH:
            fk, style, fx = EMPH[key]
            kind = "emph"
        elif key in FUNC:
            fk, style, fx, kind = "cormo", "auto", (), "fn"
        else:
            fk, style, fx, kind = "bebas", "auto", (), "content"
        if fk == "cormo":
            d = disp if (key == "i" or key.startswith("i'")) else disp.lower()
        elif fk == "bebas":
            d = disp.upper()
        else:
            d = {"achilles": disp, "name": "NAME", "yes": "Yes"}.get(key, disp.lower())
        items.append(dict(j=j, text=d, key=fk, style=style, fx=frozenset(fx), kind=kind, wkey=key, pause=pause))
    # righe: parole funzionali (corsivo piccolo) + parola piena
    lines, buf = [], []
    for it in items:
        if it["kind"] == "fn":
            buf.append(it)
            continue
        if len(buf) >= 3:
            lines.append(buf[:-1])
            buf = buf[-1:]
        lines.append(buf + [it])
        buf = []
    if buf:
        lines.append(buf)
    L = []
    for ln in lines:
        only_fn = all(it["kind"] == "fn" for it in ln)
        segs, x = [], 0.0
        for it in ln:
            rel = 1.0 if (only_fn or it["kind"] != "fn") else 0.46
            adv, bx0, by0, bx1, by1 = seg_metrics(it["text"], it["key"], REF * rel)
            if segs:
                x += 0.13 * REF * (1.0 if it["kind"] != "fn" or only_fn else 0.7)
            segs.append(dict(it=it, rel=rel, x=x, bx0=bx0, by0=by0, bx1=bx1, by1=by1))
            x += adv
        left = segs[0]["x"] + segs[0]["bx0"]
        right = max(sg["x"] + sg["bx1"] for sg in segs)
        inkw = right - left
        S = TW * REF / max(inkw, 1)
        if only_fn:
            cap = 58
        elif any(sg["it"]["key"] == "abril" and sg["rel"] == 1 for sg in segs):
            cap = 132
        else:
            cap = 150
        S = min(S, cap)
        top = min(sg["by0"] for sg in segs) / REF
        bot = max(sg["by1"] for sg in segs) / REF
        L.append(dict(segs=segs, S=S, top=top, bot=bot, left=left / REF, inkw=inkw / REF))
    # impilamento
    y = 0.0
    for k, l in enumerate(L):
        if k > 0:
            y += 0.10 * min(l["S"], L[k - 1]["S"]) + 3
        l["base"] = y - l["top"] * l["S"]
        y = l["base"] + l["bot"] * l["S"]
    g = min(1.0, TH / max(y, 1))
    ytop = TYC - y * g / 2
    col, row = ci % COLS, ci // COLS
    gx, gy = col * CW, ROW0 + row * CHC
    words = []
    for l in L:
        S = l["S"] * g
        base = ytop + l["base"] * g
        lt, lb = base + l["top"] * S, base + l["bot"] * S
        w = l["inkw"] * S
        if lt < ACY:
            hwid = math.sqrt(max(AR * AR - (ACY - lt) ** 2, 0)) - 8
            if w / 2 > hwid > 10:
                m = hwid / (w / 2)
                cyl = (lt + lb) / 2
                base = cyl + (base - cyl) * m
                S *= m
                w *= m
        x0 = 200 - w / 2 - l["left"] * S
        for sg in l["segs"]:
            k = S / REF
            ox, oy = gx + x0 + sg["x"] * k, gy + base
            box = (ox + sg["bx0"] * k, oy + sg["by0"] * k, ox + sg["bx1"] * k, oy + sg["by1"] * k)
            it = sg["it"]
            words.append(dict(id=new_id(), text=it["text"], key=it["key"], size=S * sg["rel"], box=box,
                              cx=(box[0] + box[2]) / 2, cy=(box[1] + box[3]) / 2, hw=box[3] - box[1],
                              style=it["style"], fx=it["fx"], kind=it["kind"], cue=ci, j=it["j"],
                              wkey=it["wkey"], pause=it["pause"]))
    # tempi: una parola per sillaba-peso
    words.sort(key=lambda w: w["j"])
    wts, prev_pause = [], False
    for w in words:
        wts.append(syl(w["text"]) + 0.35 + (0.5 if prev_pause else 0))
        prev_pause = w["pause"]
    tot = sum(wts)
    span = min(b - a, 6.5) * 0.78
    acc = 0.0
    for w, wt in zip(words, wts):
        w["t0"] = a + 0.03 + span * acc / tot
        acc += wt
    return words


def layout_inscription():
    text = "MY ACHILLES’ HEEL"
    f = F("ital", REF)
    size = 230.0
    k = size / REF
    track = 0.22 * size
    advs = [f.getlength(ch) * k for ch in text]
    total = sum(advs) + track * (len(text) - 1)
    x, y = FAC_W / 2 - total / 2, 255.0
    out, order = [], 0
    for ch, adv in zip(text, advs):
        if ch != " ":
            x0, y0, x1, y1 = f.getbbox(ch, anchor="ls")
            box = (x + x0 * k, y + y0 * k, x + x1 * k, y + y1 * k)
            out.append(dict(id=new_id(), text=ch, key="ital", size=size, box=box, cx=(box[0] + box[2]) / 2,
                            cy=(box[1] + box[3]) / 2, hw=box[3] - box[1], style="incised", fx=frozenset(),
                            kind="insc", cue=-1, j=order, wkey=ch, pause=False, t0=1.2 + order * 0.52))
            order += 1
        x += adv + track
    return out


def arch_sdf(lx, ly):
    dx = np.abs(lx - 200.0)
    dy = np.minimum(ly - ACY, 0.0)
    return np.maximum(np.sqrt(dx * dx + dy * dy) - AR, ly - ABOT)


def in_void(x, y):
    col, row = math.floor(x / CW), math.floor((y - ROW0) / CHC)
    if not (0 <= col < COLS and 0 <= row < ROWS):
        return False
    return float(arch_sdf(np.float32(x - col * CW), np.float32(y - ROW0 - row * CHC))) < 6


def gen_cracks(seeds):
    """crepe d'oro: passeggiate casuali che evitano le aperture degli archi"""
    rng = np.random.default_rng(11)
    out = []

    def walk(x, y, ang, t0, nmax, width, depth):
        pts = [(x, y)]
        for step in range(nmax):
            ok = False
            for tr in range(7):
                a2 = ang + rng.normal(0, 0.32) + (0 if tr == 0 else (tr % 2 * 2 - 1) * 0.5 * ((tr + 1) // 2))
                nx, ny = x + math.cos(a2) * 22, y + math.sin(a2) * 22
                if not (0 < nx < FAC_W and 0 < ny < PODIUM - 4):
                    continue
                if in_void(nx, ny):
                    continue
                ok = True
                break
            if not ok:
                break
            ang, x, y = a2, nx, ny
            pts.append((x, y))
            if depth < 1 and rng.random() < 0.03:
                walk(x, y, ang + rng.choice([-1, 1]) * rng.uniform(0.6, 1.2),
                     t0 + 0.04 * (len(pts) * 22 / 520.0) ** 2 * 25, int(nmax * 0.35), width * 0.6, depth + 1)
        if len(pts) > 2:
            out.append((t0, np.array(pts, np.float32), width))

    for (sx, sy, t0) in seeds:
        # dalla parola si esce verso il muro più vicino (lato dell'arco)
        for k in range(4):
            ang = k * math.pi / 2 + rng.uniform(-0.6, 0.6)
            x, y = sx, sy
            # esce dall'apertura lungo una direzione
            for _ in range(40):
                if not in_void(x, y):
                    break
                x += math.cos(ang) * 10
                y += math.sin(ang) * 10
            walk(x, y, ang, t0 + 0.15, 200, 2.6, 0)
    return out


# =============================================================================
#  camera
# =============================================================================
class Cam:
    __slots__ = ("cx", "cy", "s", "r", "c", "sn")

    def __init__(self, cx, cy, s, r=0.0):
        self.cx, self.cy, self.s, self.r = float(cx), float(cy), float(s), float(r)
        self.c, self.sn = math.cos(self.r), math.sin(self.r)

    def scr(self, x, y):
        dx = (x - self.cx) * self.s
        dy = (y - self.cy) * self.s
        return W / 2 + self.c * dx - self.sn * dy, H / 2 + self.sn * dx + self.c * dy

    def wrl(self, X, Y):
        X = X - W / 2
        Y = Y - H / 2
        return self.cx + (self.c * X + self.sn * Y) / self.s, self.cy + (-self.sn * X + self.c * Y) / self.s

    def view(self):
        xs, ys = self.wrl(np.array([0, W, 0, W], float), np.array([0, 0, H, H], float))
        return xs.min(), ys.min(), xs.max(), ys.max()


YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
XX -= W / 2 - 0.5
YY -= H / 2 - 0.5
XH, YH = XX[::2, ::2].copy(), YY[::2, ::2].copy()


# =============================================================================
#  luci degli archi (notte, equalizzatore, finale)
# =============================================================================
def current_cue(t):
    i = int(np.searchsorted(CUE_A, t + 1e-6)) - 1
    return i


def arch_lights(t, st, fi):
    n = len(CUES)
    night = float(st["night"])
    carved = (CUE_A <= t + 0.05).astype(np.float32)
    ph = np.arange(n, dtype=np.float32)
    fl = 0.82 + 0.18 * np.sin(t * 5.3 + ph * 1.7) * np.sin(t * 2.1 + ph * 0.9)
    lit = night * carved * 0.5 * fl
    col = np.tile(WARM, (n, 1))
    cur = current_cue(t)
    kick = float(AUD.kick[min(fi, AUD.n - 1)])
    if cur >= 0 and t < CUES[cur][1] + 2.5:
        lit[cur] = max(lit[cur], night * 1.05)
    if 234.5 <= t < 276.5:
        lit = np.maximum(lit, night * carved * (0.78 + 0.35 * kick))
    if t >= 276.5:
        lit = np.maximum(lit, night * carved * 0.85)
    k = fss(178.4, 180.4, t) * (1 - fss(212.6, 214.9, t))
    if k > 0:
        B = BANDS[min(fi, len(BANDS) - 1)]
        rows = np.arange(n) // COLS
        cols = np.arange(n) % COLS
        thr = 0.28 + (ROWS - 1 - rows) * 0.15
        eq = ss(thr - 0.05, thr + 0.05, B[cols]) * 1.1
        lit = lit * (1 - k) + k * eq
        z = ((ROWS - 1 - rows) / (ROWS - 1))[:, None]
        rowc = np.array([255, 178, 72], np.float32) * (1 - z) + np.array([242, 62, 46], np.float32) * z
        col = col * (1 - k) + rowc * k
    if t >= 281.0:
        lit = lit * (1 - ss(OFF_T, OFF_T + 0.12, t))
        h = n - 1
        lit[h] = 1.0 + 0.45 * kick
        col[h] = WARM + (np.array([255, 84, 52], np.float32) - WARM) * fss(283, 290, t)
    return lit.astype(np.float32), col.astype(np.float32)


def beyond_k(t):
    return (fss(143.6, 146.4, t) * (1 - fss(155.8, 156.4, t)) + fss(178.6, 181.0, t) * (1 - fss(212.8, 215.0, t))
            + fss(282.0, 287.0, t))


# =============================================================================
#  oltre gli archi: il mare di plastica felliniano e il transatlantico
# =============================================================================
def render_beyond(cam, t, st):
    hs = cam.s * 0.5
    bu = cam.cx * 0.5 + (cam.c * XH + cam.sn * YH) / hs
    bv = cam.cy * 0.5 + (-cam.sn * XH + cam.c * YH) / hs
    HZ = 900.0
    sky0, sky1 = st["sky0"], st["sky1"]
    g = np.clip((HZ - bv) / 1500.0, 0, 1)[..., None]
    sky = sky1 + (sky0 - sky1) * g
    dd = np.maximum(bv - HZ, 0)
    ph = np.log1p(dd / 18.0) * 7.0 + 0.5 * np.sin(bu * 0.0035 + t * 0.7 + dd * 0.004)
    band = 0.5 + 0.5 * np.sin(ph * 6.283 - t * 1.6)
    seadark = sky0 * 0.55 + 4
    sealight = sky1 * 0.85
    sea = seadark + (sealight - seadark) * (band ** 4 * 0.55 + 0.06)[..., None]
    night = float(st["night"])
    # astro: sole enorme all'alba sull'orizzonte, luna alta di notte
    if night > 0.6:
        su, sv, sr, sc = 1800.0, 260.0, 80.0, np.array([238, 234, 214], np.float32)
    else:
        su, sv, sr, sc = 1300.0, HZ - 70.0, 210.0, np.array([255, 150, 96], np.float32)
    glit = np.exp(-((bu - su) / (30 + dd * 0.9)) ** 2) * band ** 3 * (bv > HZ)
    sea = sea + (sc - sea) * (glit * 0.75)[..., None]
    out = np.where((bv < HZ)[..., None], sky, sea)
    dsk = np.sqrt((bu - su) ** 2 + (bv - sv) ** 2)
    disc = np.clip((sr - dsk) * hs * 2 + 0.5, 0, 1) * (bv < HZ)
    out = out + (sc - out) * disc[..., None]
    # il transatlantico (assolo e finale)
    if 176 < t < 217 or t > 279:
        L = -1700 + (t - 178) * 85 if t < 217 else 1500 + (t - 281) * 70
        x = bu - L
        hull = (x > 0) & (x < 1500 - np.maximum(HZ - 6 - bv, 0) * 1.3) & (bv > HZ - 72) & (bv < HZ + 6)
        sup = (x > 250) & (x < 1180) & (bv > HZ - 150) & (bv <= HZ - 70)
        sup2 = (x > 420) & (x < 1000) & (bv > HZ - 205) & (bv <= HZ - 148)
        fun = np.zeros_like(hull)
        for fxp in (500, 690, 880):
            fun |= (x > fxp) & (x < fxp + 64) & (bv > HZ - 330) & (bv <= HZ - 200)
        ship = hull | sup | sup2 | fun
        out = np.where(ship[..., None], np.array([7, 7, 12], np.float32), out)
        pix = 2.0 / hs
        duty = (np.mod(x, 22.0) < 7) if pix < 8 else np.full(x.shape, True)
        amp = 1.0 if pix < 8 else 0.35
        tw = 0.75 + 0.25 * np.sin(x * 0.7 + t * 3)
        lamp = np.zeros(x.shape, np.float32)
        for row_v, x0r, x1r in ((HZ - 32, 40, 1400), (HZ - 56, 60, 1380), (HZ - 100, 270, 1160),
                                (HZ - 128, 270, 1160), (HZ - 176, 440, 980)):
            lamp += (np.abs(bv - row_v) < max(4.0, pix * 0.6)) * (x > x0r) * (x < x1r) * duty * amp
        lamp *= tw
        out = out + (np.array([255, 216, 150], np.float32) - out) * np.clip(lamp, 0, 1)[..., None]
        refl = (bv > HZ + 6) & (x > 40) & (x < 1400) & duty
        rl = refl * np.exp(-(bv - HZ) / 140.0) * band ** 2 * 0.8 * amp
        out = out + (np.array([255, 200, 130], np.float32) - out) * rl[..., None]
    img = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
    return np.asarray(img, np.float32)


# =============================================================================
#  la facciata (per pixel, numpy)
# =============================================================================
def render_bg(cam, t, st, lit, litc, fi):
    s = cam.s
    u = cam.cx + (cam.c * XX + cam.sn * YY) / s
    v = cam.cy + (-cam.sn * XX + cam.c * YY) / s
    vx0, vy0, vx1, vy1 = cam.view()
    inside = vx0 > 0 and vx1 < FAC_W and vy0 > 0 and vy1 < PODIUM
    side, e0, kk, sstr = big_shadow(t)
    sstr *= float(st["sh"])
    shm = None
    if sstr > 0.001:
        pen = max(1.5 / s, 5.0)
        shm = np.clip(0.5 + side * (u - e0 - kk * v) / (math.sqrt(1 + kk * kk) * pen), 0, 1) * sstr
    wall, wsh = st["wall"], st["wsh"]
    if shm is None:
        out = np.empty((H, W, 3), np.float32)
        out[:] = wall
    else:
        out = wall + (wsh - wall) * shm[..., None]
    # cornicioni, mensole dei piani, gradini del podio
    rel = v - ROW0
    ly_all = np.mod(rel, CHC)
    rows_m = (rel >= 0) & (rel < ROWS * CHC)
    shade = 1.0 - 0.2 * (rows_m & (ly_all < 14)) + 0.05 * (rows_m & (ly_all > 425) & (ly_all < 431))
    shade = shade - 0.16 * ((v >= 0) & (v < 26)) - 0.08 * ((v >= 26) & (v < 40))
    pod = (v >= BASE) & (v < PODIUM)
    if pod.any():
        stp = np.floor((v - BASE) / 50.0)
        shade = shade - pod * (0.05 + 0.05 * stp) + pod * 0.06 * (np.mod(v - BASE, 50.0) < 6)
    out *= shade[..., None]
    # aperture degli archi
    colf = np.floor(u / CW)
    rowf = np.floor(rel / CHC)
    lx = u - colf * CW
    ly = rel - rowf * CHC
    valid = (colf >= 0) & (colf < COLS) & (rowf >= 0) & (rowf < ROWS)
    va = np.clip(0.5 - arch_sdf(lx, ly) * s, 0, 1) * valid
    sun = float(st["sun"])
    if sun > 0.01:
        d = st["d"]
        pen = max(1.0 / s, 3.0)
        pa = np.clip(0.5 - arch_sdf(lx - float(d[0]), ly - float(d[1])) / pen, 0, 1) * sun
        if shm is not None:
            pa = pa * (1 - shm)
        vc = st["ind"] + (st["inl"] - st["ind"]) * pa[..., None]
    else:
        pa = None
        vc = np.empty((H, W, 3), np.float32)
        vc[:] = st["ind"]
    depth = (0.72 + 0.28 * np.clip(ly / ABOT, 0, 1))[..., None]
    vc = vc * depth
    lm = None
    if lit.max() > 0.01:
        idx = (np.clip(rowf, 0, ROWS - 1) * COLS + np.clip(colf, 0, COLS - 1)).astype(np.int32)
        lm = np.clip(lit[idx], 0, 1.5)
        gl = litc[idx] * (0.74 + 0.36 * np.clip(ly / ABOT, 0, 1))[..., None]
        lm1 = np.minimum(lm, 1.0)[..., None]
        vc = vc + (gl - vc) * lm1 + gl * 0.35 * np.maximum(lm - 1, 0)[..., None]
    kb = beyond_k(t)
    if kb > 0.01:
        bey = render_beyond(cam, t, st)
        kk2 = kb * (1 - np.minimum(lm, 1.0)) if lm is not None else np.full((H, W), kb, np.float32)
        vc = vc + (bey - vc) * kk2[..., None]
    out = out + (vc - out) * va[..., None]
    # cielo, piazza, sole/luna, stelle
    if not inside:
        fd = np.maximum(np.maximum(-u, u - FAC_W), np.maximum(-v, v - PODIUM))
        fa = np.clip(0.5 - fd * s, 0, 1)
        g = np.clip((v + 2600) / 5300.0, 0, 1)[..., None]
        sky = st["sky0"] + (st["sky1"] - st["sky0"]) * g
        g2 = np.clip((v - PODIUM) / 700.0, 0, 1)[..., None]
        gtop = wall * 0.72 + wsh * 0.1
        grd = gtop + (wsh * 0.62 - gtop) * g2
        grd = grd * (1 - 0.35 * np.clip(1 - (v - PODIUM) / 40.0, 0, 1))[..., None]
        env = np.where((v > PODIUM)[..., None], grd, sky)
        sp = st["sunp"]
        dsun = np.sqrt((u - sp[0]) ** 2 + (v - sp[1]) ** 2)
        disc = np.clip(0.5 - (dsun - sp[2]) * s, 0, 1) * (v < PODIUM)
        halo = np.exp(-(dsun / (sp[2] * 3.2)) ** 2) * 0.22 * (v < PODIUM)
        env = env + (st["sunc"] - env) * np.maximum(disc, halo)[..., None]
        night = float(st["night"])
        if night > 0.5 and STARS is not None:
            X, Y = cam.scr(STARS[:, 0], STARS[:, 1])
            m = (X >= 0) & (X < W - 1) & (Y >= 0) & (Y < H - 1)
            X, Y = X[m].astype(int), Y[m].astype(int)
            tw = (0.5 + 0.5 * np.sin(t * 3 + STARS[m, 2] * 40)) * (night - 0.5) * 2 * 210
            env[Y, X] = np.maximum(env[Y, X], tw[:, None])
        out = env + (out - env) * fa[..., None]
    if sun > 0.01:
        lit_here = va * (pa if pa is not None else 0) + (1 - va) * (1 - (shm if shm is not None else 0))
        sunlit_h = (lit_here * sun)[::2, ::2]
    else:
        sunlit_h = None
    return out, va[::2, ::2], sunlit_h


# =============================================================================
#  parole: livelli, sprite, effetti
# =============================================================================
class Layers:
    def __init__(self):
        self.A = Image.new("L", (W, H), 0)
        self.dk = Image.new("RGB", (W, H), (0, 0, 0))
        self.lt = Image.new("RGB", (W, H), (0, 0, 0))
        self.E = Image.new("L", (W, H), 0)
        self.FX = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        self.fd = ImageDraw.Draw(self.FX, "RGBA")
        self.ed = ImageDraw.Draw(self.E)
        self.dA = ImageDraw.Draw(self.A)
        self.ddk = ImageDraw.Draw(self.dk)
        self.dlt = ImageDraw.Draw(self.lt)


def draw_sprite(Ly, img, csx, csy, f, th, cdk, clt, alpha=1.0, emit=0.0):
    if alpha <= 0.01 or f <= 0:
        return
    w, h = img.size
    c, sn = math.cos(th), math.sin(th)
    ex = f * (abs(c) * w + abs(sn) * h) / 2 + 2
    ey = f * (abs(sn) * w + abs(c) * h) / 2 + 2
    bx0, by0 = max(int(math.floor(csx - ex)), 0), max(int(math.floor(csy - ey)), 0)
    bx1, by1 = min(int(math.ceil(csx + ex)), W), min(int(math.ceil(csy + ey)), H)
    if bx1 <= bx0 or by1 <= by0:
        return
    ox, oy = bx0 - csx, by0 - csy
    data = (c / f, sn / f, (c * ox + sn * oy) / f + w / 2, -sn / f, c / f, (-sn * ox + c * oy) / f + h / 2)
    m = img.transform((bx1 - bx0, by1 - by0), Image.AFFINE, data, resample=Image.BILINEAR)
    if alpha < 0.995:
        m = m.point(LUTS[int(round(alpha * 64))])
    Ly.dk.paste(cdk, (bx0, by0), m)
    Ly.lt.paste(clt, (bx0, by0), m)
    Ly.A.paste(255, (bx0, by0), m)
    if emit > 0.01:
        Ly.E.paste(int(255 * min(emit, 1.0)), (bx0, by0), m)


_NZ, _DP = {}, {}


def word_noise(wd, w, h):
    nz = _NZ.get(wd["id"])
    if nz is None:
        rng = np.random.default_rng(1000 + wd["id"])
        lo = np.asarray(Image.fromarray((rng.random((5, 12)) * 255).astype(np.uint8)).resize((96, 32), Image.BICUBIC),
                        np.float32) / 255
        nz = 0.65 * lo + 0.35 * rng.random((32, 96)).astype(np.float32)
        _NZ[wd["id"]] = nz
    im = Image.fromarray((np.clip(nz, 0, 1) * 255).astype(np.uint8)).resize((max(w, 1), max(h, 1)), Image.BILINEAR)
    return np.asarray(im, np.float32) / 255


def dust_e(tau):
    return fss(0.9, 3.6, tau) * 1.05


def apply_sprite_fx(wd, img, q, bx0, tau, t):
    fx = wd["fx"]
    a = np.asarray(img, np.float32)
    h, w = a.shape
    hh = float(h)
    if "dust" in fx:
        e = dust_e(tau)
        if e > 0:
            nz = word_noise(wd, w, h)
            xn = np.linspace(0, 1, w, dtype=np.float32)[None, :]
            a = a * np.clip((0.7 * nz + 0.3 * (1 - xn) - e) * 10, 0, 1)
    if "melt" in fx:
        k = fss(0.4, 2.6, tau)
        if k > 0.01:
            m = int(0.6 * hh * k) + 2
            a = np.pad(a, ((m, m), (0, 0)))
            xs = np.arange(w, dtype=np.float32) / max(w, 1)
            sd = wd["id"] * 1.37
            nz = 0.5 + 0.5 * np.sin(xs * 9.1 + sd) * np.sin(xs * 17.3 + sd * 2.1)
            off = (m - 1) * (0.25 + 0.75 * nz)
            ys = np.arange(a.shape[0], dtype=np.float32)[:, None]
            rel = np.clip((ys - m) / hh, 0, 1.7)
            src = np.clip(np.rint(ys - off[None, :] * rel ** 2.2), 0, a.shape[0] - 1).astype(np.intp)
            a = np.take_along_axis(a, src, axis=0)
    if "wave" in fx or "bend" in fx:
        xs = np.arange(w, dtype=np.float32)
        if "wave" in fx:
            amp = 0.11 * hh * fss(0, .4, tau)
            off = amp * np.sin(xs / max(w, 1) * 6.283 * 1.4 - t * 3.0)
        else:
            amp = 0.42 * hh * fss(0.15, 1.3, tau)
            xn = (xs - w / 2) / max(w / 2, 1)
            off = amp * (xn ** 2) - amp * 0.5
        m = int(amp) + 2
        a = np.pad(a, ((m, m), (0, 0)))
        ys = np.arange(a.shape[0], dtype=np.float32)[:, None]
        src = np.clip(np.rint(ys - off[None, :]), 0, a.shape[0] - 1).astype(np.intp)
        a = np.take_along_axis(a, src, axis=0)
    if "crawl" in fx:
        shv = 0.45 * math.sin(tau * 1.7)
        m = int(abs(shv) * hh / 2) + 2
        a = np.pad(a, ((0, 0), (m, m)))
        ys = (np.arange(h, dtype=np.float32) - h / 2)[:, None]
        xs = np.arange(a.shape[1], dtype=np.float32)[None, :]
        src = np.clip(np.rint(xs - shv * ys), 0, a.shape[1] - 1).astype(np.intp)
        a = np.take_along_axis(a, src, axis=1)
    if "split" in fx:
        g = fss(0.15, 0.6, tau) * 0.10 * hh + fss(0.6, 3.0, tau) * 0.04 * hh
        if g > 0.6:
            ang = 1.15 + (hrand(wd["id"], 5) - .5) * 0.5
            nx, ny = -math.sin(ang), math.cos(ang)
            m = int(g) + 2
            a = np.pad(a, ((m, m), (m, m)))
            Hh, Ww = a.shape
            yy, xx = np.mgrid[0:Hh, 0:Ww]
            side = ((xx - Ww / 2) * nx + (yy - Hh / 2) * ny) > 0
            dx, dy = int(round(nx * g)), int(round(ny * g))
            a = (np.roll(np.roll(a * side, dy, 0), dx, 1) + np.roll(np.roll(a * (~side), -dy, 0), -dx, 1))
    if "scatter" in fx or "run" in fx:
        f = F(wd["key"], q)
        txt = wd["text"]
        bounds = [min(max(int(round(f.getlength(txt[:i]) - bx0)), 0), w) for i in range(len(txt) + 1)]
        bounds[-1] = w
        k = fss(0.3, 2.8, tau) if "scatter" in fx else fss(0, .3, tau)
        m = int(0.55 * hh * max(k, 0.3)) + 2
        out = np.zeros((h + 2 * m, w + 2 * m), np.float32)
        for i in range(len(txt)):
            xa, xb = bounds[i], bounds[i + 1]
            if xb <= xa:
                continue
            if "scatter" in fx:
                dx = (hrand(wd["id"], i, 1) - .5) * 1.0 * hh * k
                dy = (hrand(wd["id"], i, 2) - .5) * 0.9 * hh * k
            else:
                dx = 0.0
                dy = -abs(math.sin(t * 9 + i * 0.8)) * 0.16 * hh * k
            dx, dy = int(clamp(dx, -m, m)), int(clamp(dy, -m, m))
            sl = out[m + dy:m + dy + h, m + dx + xa:m + dx + xb]
            np.maximum(sl, a[:, xa:xb], out=sl)
        a = out
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def wp(wd, xn, yn, dxw, dyw, sc):
    x0, y0, x1, y1 = wd["box"]
    x = x0 + xn * (x1 - x0)
    y = y0 + yn * (y1 - y0)
    return wd["cx"] + (x - wd["cx"]) * sc + dxw, wd["cy"] + (y - wd["cy"]) * sc + dyw


ARROW_FLY = 0.16


def fx_extras(Ly, wd, tau, t, cam, dxw, dyw, sc, alpha):
    fx = wd["fx"]
    hw = wd["hw"] * sc
    s = cam.s
    fd = Ly.fd
    iid = wd["id"]
    # polvere dello scalpello
    if tau < 0.9 and wd["key"] != "cormo":
        for k in range(14):
            r1, r2, r3 = hrand(iid, k, 11), hrand(iid, k, 12), hrand(iid, k, 13)
            xw, yw = wp(wd, r1, 1.0, dxw, dyw, sc)
            xw += (r2 - .5) * 1.4 * hw * tau
            yw += (-0.6 - r3 * 0.7) * hw * tau + 1.6 * hw * tau * tau
            X, Y = cam.scr(xw, yw)
            rad = min(max(0.8, (0.022 + 0.02 * r3) * hw * s), PUFF_MAX)
            fd.ellipse([X - rad, Y - rad, X + rad, Y + rad], fill=(238, 222, 192, int(210 * (1 - tau / 0.9))))
    if "arrow" in fx:
        x0, y0, x1, y1 = wd["box"]
        P = (wd["cx"] + (x0 + 0.66 * (x1 - x0) - wd["cx"]) * sc + dxw, wd["cy"] + dyw)
        dx, dy = -0.951, 0.309
        e = clamp(tau / ARROW_FLY)
        pen = 0.12 * hw * fss(ARROW_FLY, ARROW_FLY + 0.05, tau)
        D = 1700.0 * (1 - e)
        tip = (P[0] + dx * (pen - D), P[1] + dy * (pen - D))
        qv = 0.0
        if tau > ARROW_FLY:
            tq = tau - ARROW_FLY
            qv = 0.12 * math.exp(-6 * tq) * math.sin(45 * tq)
        cq, sq = math.cos(qv), math.sin(qv)
        ddx, ddy = dx * cq - dy * sq, dx * sq + dy * cq
        La = 2.6 * hw
        tail = (tip[0] - ddx * La, tip[1] - ddy * La)
        px, py = -ddy, ddx
        wpx = max(1.5, 0.05 * hw * s)
        T = lambda p: cam.scr(p[0], p[1])
        hb = (tip[0] - ddx * 0.3 * hw, tip[1] - ddy * 0.3 * hw)
        fd.line([T(tail), T(hb)], fill=(196, 34, 26, 255), width=int(round(wpx)))
        fd.polygon([T(tip), T((hb[0] + px * 0.11 * hw, hb[1] + py * 0.11 * hw)),
                    T((hb[0] - px * 0.11 * hw, hb[1] - py * 0.11 * hw))], fill=(40, 18, 16, 255))
        for sgn in (1, -1):
            a1 = (tail[0] + ddx * 0.05 * hw, tail[1] + ddy * 0.05 * hw)
            a2 = (tail[0] + ddx * 0.5 * hw, tail[1] + ddy * 0.5 * hw)
            fd.polygon([T(a1), T(a2), T((a2[0] + sgn * px * 0.05 * hw, a2[1] + sgn * py * 0.05 * hw)),
                        T((a1[0] + sgn * px * 0.17 * hw, a1[1] + sgn * py * 0.17 * hw))], fill=(242, 232, 214, 255))
        if ARROW_FLY < tau < ARROW_FLY + 0.3:
            k = (tau - ARROW_FLY) / 0.3
            for j in range(10):
                an = j * 0.628 + hrand(iid, j) * 0.4
                r0, r1 = 0.15 * hw * (1 + 2 * k), 0.15 * hw * (1 + 4 * k)
                fd.line([T((P[0] + math.cos(an) * r0, P[1] + math.sin(an) * r0)),
                         T((P[0] + math.cos(an) * r1, P[1] + math.sin(an) * r1))],
                        fill=(255, 70, 50, int(255 * (1 - k))), width=max(1, int(wpx * 0.7)))
        if tau > ARROW_FLY + 0.1:
            for j, ox in enumerate((-0.05, 0.06)):
                L = 1.1 * hw * fss(ARROW_FLY + 0.1 + j * 0.4, ARROW_FLY + 3.2, tau) ** 0.7
                st0 = (P[0] + ox * hw, P[1] + 0.12 * hw)
                X0, Y0 = T(st0)
                X1, Y1 = T((st0[0], st0[1] + L))
                ww = max(1.2, 0.035 * hw * s)
                fd.line([(X0, Y0), (X1, Y1)], fill=(176, 14, 16, 240), width=int(round(ww)))
                r = ww * 1.1
                fd.ellipse([X1 - r, Y1 - r, X1 + r, Y1 + r * 1.2], fill=(176, 14, 16, 240))
    if "drip" in fx:
        for k in range(4):
            xn = 0.15 + 0.7 * hrand(iid, k, 21)
            L = hw * (0.6 + 0.9 * hrand(iid, k, 22)) * fss(0.25 + 0.3 * k, 3.5, tau) ** 0.8
            sx, sy = wp(wd, xn, 0.92, dxw, dyw, sc)
            X0, Y0 = cam.scr(sx, sy)
            X1, Y1 = cam.scr(sx, sy + L)
            ww = max(1.2, 0.05 * hw * s)
            fd.line([(X0, Y0), (X1, Y1)], fill=(172, 16, 18, 235), width=int(round(ww)))
            r = ww * 0.9
            fd.ellipse([X1 - r, Y1 - r * 0.9, X1 + r, Y1 + r * 1.2], fill=(172, 16, 18, 235))
    if "grass" in fx:
        for k in range(30):
            r1, r2, r3 = hrand(iid, k, 31), hrand(iid, k, 32), hrand(iid, k, 33)
            hgt = hw * (0.25 + 0.6 * r2) * fss(0.05 + 0.02 * k, 0.9 + 0.02 * k, tau)
            if hgt <= 0:
                continue
            lean = (r3 - .5) * 0.6 + 0.1 * math.sin(t * 2.2 + k)
            bx, by = wp(wd, (k + r1) / 30, 1.0, dxw, dyw, sc)
            half = 0.024 * hw
            pts = [cam.scr(bx - half, by), cam.scr(bx + lean * hgt, by - hgt), cam.scr(bx + half, by)]
            fd.polygon(pts, fill=(int(60 + 60 * r3), int(130 + 60 * r2), 46, 245))
    if "sparkle" in fx:
        for k in range(10):
            r1, r2, r3, r4 = (hrand(iid, k, 41), hrand(iid, k, 42), hrand(iid, k, 43), hrand(iid, k, 44))
            ph = (t * 1.3 + r3 * 7) % 1.0
            a = max(0.0, math.sin(ph * math.pi)) ** 3
            L = (0.08 + 0.12 * r4) * hw * a * s
            if L < 0.8:
                continue
            X, Y = cam.scr(*wp(wd, -0.1 + 1.2 * r1, -0.2 + 1.4 * r2, dxw, dyw, sc))
            col = (255, 250, 228, int(255 * a))
            ww = max(1, int(L * 0.14))
            fd.line([(X - L, Y), (X + L, Y)], fill=col, width=ww)
            fd.line([(X, Y - L), (X, Y + L)], fill=col, width=ww)
            Ly.ed.ellipse([X - L * 0.6, Y - L * 0.6, X + L * 0.6, Y + L * 0.6], fill=230)
    if "halo" in fx:
        k = fss(0.1, 0.6, tau)
        x0, y0, x1, y1 = wd["box"]
        X, Y = cam.scr(*wp(wd, 0.5, -0.3, dxw, dyw, sc))
        rx, ry = 0.36 * (x1 - x0) * sc * k * s, 0.13 * hw * k * s
        if rx > 1:
            ww = max(1, int(0.05 * hw * s))
            fd.ellipse([X - rx, Y - ry, X + rx, Y + ry], outline=GOLDC + (255,), width=ww)
            Ly.ed.ellipse([X - rx, Y - ry, X + rx, Y + ry], outline=230, width=ww * 2)
    if "crack" in fx and tau > 1.0:
        k = fss(1.0, 1.7, tau)
        for c in range(2):
            pts, xn, yn = [], 0.25 + 0.5 * hrand(iid, c, 51), 0.0
            for stp in range(9):
                pts.append(cam.scr(*wp(wd, xn, yn, dxw, dyw, sc)))
                xn += (hrand(iid, c, stp, 52) - .5) * 0.2
                yn += 1 / 8
            npts = max(2, int(len(pts) * k))
            fd.line(pts[:npts], fill=(40, 30, 28, 235), width=max(1, int(0.03 * hw * s)))
    if "dust" in fx and tau > 0.9:
        pts = _DP.get(iid)
        if pts is None:
            img, _, _ = sprite(wd["text"], wd["key"], 80)
            a = np.asarray(img, np.float32)
            ys, xs = np.nonzero(a > 128)
            rng = np.random.default_rng(iid)
            sel = rng.choice(len(xs), size=min(260, len(xs)), replace=False)
            xn, yn = xs[sel] / a.shape[1], ys[sel] / a.shape[0]
            nz = word_noise(wd, a.shape[1], a.shape[0])[ys[sel], xs[sel]]
            val = 0.7 * nz + 0.3 * (1 - xn)
            etab = np.array([dust_e(x) for x in np.linspace(0.9, 3.6, 120)])
            rel = np.interp(val, etab, np.linspace(0.9, 3.6, 120))
            pts = (xn, yn, rel, rng.random(len(xn)), rng.random(len(xn)))
            _DP[iid] = pts
        xn, yn, rel, ra, rb = pts
        age = tau - rel
        m = (age > 0) & (age < 2.6)
        if m.any():
            age = age[m]
            x0, y0, x1, y1 = wd["box"]
            xw = x0 + xn[m] * (x1 - x0) + dxw + (0.8 + 0.9 * ra[m]) * hw * age
            yw = y0 + yn[m] * (y1 - y0) + dyw + (-0.25 - 0.35 * rb[m]) * hw * age + 0.08 * hw * age * age
            X, Y = cam.scr(xw, yw)
            rr = min(max(0.7, 0.022 * hw * s), PUFF_MAX)
            for xx, yy, ag in zip(X, Y, age):
                fd.rectangle([xx - rr, yy - rr, xx + rr, yy + rr], fill=(214, 198, 170, int(230 * (1 - ag / 2.6))))
    if "kintsugi" in fx:
        g = fss(0.15, 0.6, tau)
        if g > 0.05:
            ang = 1.15 + (hrand(iid, 5) - .5) * 0.5
            L = 0.75 * hw * g
            cx, cy = wd["cx"] + dxw, wd["cy"] + dyw
            p0 = cam.scr(cx - math.cos(ang) * L, cy - math.sin(ang) * L)
            p1 = cam.scr(cx + math.cos(ang) * L, cy + math.sin(ang) * L)
            ww = max(1, int(round(0.035 * hw * s)))
            fd.line([p0, p1], fill=GOLDC + (255,), width=ww)
            Ly.ed.line([p0, p1], fill=255, width=ww * 3)


def bounce(x):
    x = clamp(x)
    if x < 0.6:
        return (x / 0.6) ** 2
    y = (x - 0.8) / 0.2
    return 1 - 0.12 * (1 - y * y)


def draw_word(Ly, wd, t, cam, st, fi):
    tau = t - wd["t0"]
    fx = wd["fx"]
    hw = wd["hw"]
    s = cam.s
    sc, alpha, dxw, dyw = 1.0, 1.0, 0.0, 0.0
    if wd["kind"] == "insc":
        e = fss(0, .22, tau)
        alpha, sc = e, 1 + 0.15 * (1 - e)
    elif wd["key"] == "cormo":
        e = fss(0, APPEAR * 1.9, tau)
        alpha, dxw = e, -(1 - e) ** 2 * 0.8 * hw
    else:
        e = fss(0, APPEAR, tau)
        sc, alpha = 1 + SLAM * (1 - e) ** 2, fss(0, min(.06, APPEAR * .5), tau)
    j1, j2 = hrand(fi, wd["id"], 1) - .5, hrand(fi, wd["id"], 2) - .5
    amp = 0.0
    if "shake" in fx:
        amp += 0.16 * math.exp(-2.0 * tau) + 0.02
    if "tremble" in fx:
        amp += 0.035
    if "jolt" in fx:
        amp += 0.3 * math.exp(-10 * tau)
    if "arrow" in fx and tau > ARROW_FLY:
        amp += 0.22 * math.exp(-9 * (tau - ARROW_FLY))
    dxw += j1 * amp * hw
    dyw += j2 * amp * hw
    if "breathe" in fx:
        sc *= 1 + 0.07 * math.sin(tau * 2 * math.pi / 1.9)
    if "pop" in fx:
        sc *= 1 + 0.6 * math.exp(-7 * tau) * math.cos(15 * tau)
    if "float" in fx:
        dyw -= hw * (0.2 + 0.14 * math.sin(tau * 2.3)) * fss(0, .5, tau)
    if "heavy" in fx:
        dyw -= (1 - bounce(tau / 0.5)) * 1.6 * hw
    if "fade" in fx:
        alpha *= 1 - 0.75 * fss(0.6, 3.4, tau)
    if "crawl" in fx:
        dxw += 0.4 * hw * math.sin(tau * 1.25)
    if "ghost" in fx:
        alpha *= 0.72 + 0.28 * math.sin(tau * 13) * math.sin(tau * 4.1)
    # colori
    if wd["style"] == "incised":
        cdk = clt = tuple(int(x) for x in np.clip(st["wsh"] * 0.42, 0, 255))
        hl = tuple(int(x) for x in np.clip(st["wall"] * 1.12 + 12, 0, 255))
    else:
        cdk, clt = STYLE[wd["style"]]
    cool = fss(0.04, 1.4 if wd["kind"] == "insc" else 0.85, tau)
    heat = (1 - cool) * (0.6 if wd["key"] == "cormo" else 1.0)
    cdk, clt = mixc(HOT, cdk, 1 - heat), mixc(EMBER, clt, 1 - heat)
    emit = 0.8 * heat
    if "glow" in fx:
        emit += 0.42 + 0.14 * math.sin(t * 3 + wd["id"])
    hpx = hw * s * sc
    csx, csy = cam.scr(wd["cx"] + dxw, wd["cy"] + dyw)
    if hpx < 6.5:
        if hpx < 0.6:
            return
        x0, y0, x1, y1 = wd["box"]
        a = alpha * (0.8 if wd["kind"] == "insc" else 0.55)
        if "dust" in fx:
            a *= 1 - fss(1.5, 3.4, tau)
        bw, bh = (x1 - x0) * s * sc / 2, max(0.6, hpx * 0.28)
        rect = [csx - bw, csy - bh, csx + bw, csy + bh]
        Ly.dA.rectangle(rect, fill=int(255 * a))
        Ly.ddk.rectangle(rect, fill=cdk)
        Ly.dlt.rectangle(rect, fill=clt)
        return
    px = wd["size"] * s * sc
    q = qsize(px)
    img, bx0, by0 = sprite(wd["text"], wd["key"], q)
    if fx & SPRITE_FX:
        img = apply_sprite_fx(wd, img, q, bx0, tau, t)
    f = px / q
    th = cam.r
    if wd["style"] == "incised":
        o = 3.5 * s
        draw_sprite(Ly, img, csx + o * (cam.c - cam.sn), csy + o * (cam.sn + cam.c), f, th, hl, hl, alpha * 0.9)
    if "ghost" in fx:
        for g in (-1, 1):
            ox = g * 0.3 * hw * math.sin(tau * 1.7) * s
            oy = g * 0.08 * hw * math.cos(tau * 2.3) * s
            draw_sprite(Ly, img, csx + ox, csy + oy, f, th, cdk, clt, alpha * 0.28)
    if "echo" in fx and tau > 0.25:
        ph = ((tau - 0.25) / 1.5) % 1.0
        draw_sprite(Ly, img, csx, csy, f * (1 + 0.7 * ph), th, cdk, clt, alpha * 0.4 * (1 - ph))
    draw_sprite(Ly, img, csx, csy, f, th, cdk, clt, alpha, emit * alpha)
    if hpx > 8:
        fx_extras(Ly, wd, tau, t, cam, dxw, dyw, sc, alpha)


def draw_words(Ly, cam, t, st, fi):
    vx0, vy0, vx1, vy1 = cam.view()
    for wd in ALLW:
        if t < wd["t0"]:
            continue
        x0, y0, x1, y1 = wd["box"]
        m = wd["hw"] * 1.6
        if "arrow" in wd["fx"]:
            m = wd["hw"] * 3.5
        if x1 + m < vx0 or x0 - m > vx1 or y1 + m * 1.5 < vy0 or y0 - m > vy1:
            continue
        draw_word(Ly, wd, t, cam, st, fi)


def draw_cracks(Ly, cam, t):
    if not CRACKS or t < CRACKS[0][0] - 1:
        return
    vx0, vy0, vx1, vy1 = cam.view()
    for (t0, pts, wdt) in CRACKS:
        if t < t0:
            continue
        dist = 380.0 * math.sqrt(t - t0)
        nv = dist / 22.0
        n = min(len(pts), int(nv) + 1)
        if n < 2:
            continue
        P = pts[:n].copy()
        if n < len(pts):
            fr = nv - int(nv)
            P[-1] = pts[n - 2] + (pts[n - 1] - pts[n - 2]) * fr
        if P[:, 0].max() < vx0 or P[:, 0].min() > vx1 or P[:, 1].max() < vy0 or P[:, 1].min() > vy1:
            continue
        X, Y = cam.scr(P[:, 0], P[:, 1])
        xy = list(zip(X.tolist(), Y.tolist()))
        ww = max(1, int(round(wdt * cam.s)))
        Ly.fd.line(xy, fill=(226, 168, 58, 255), width=ww, joint="curve")
        Ly.ed.line(xy, fill=110, width=max(2, ww * 2))


def draw_girl(Ly, cam, t, t0, t1, xa, xb):
    """la bambina col cerchio, omaggio a De Chirico"""
    if not (t0 <= t <= t1):
        return
    x = lerp(xa, xb, (t - t0) / (t1 - t0))
    dirn = 1 if xb > xa else -1
    y = PODIUM + 170.0
    hg = 120.0
    T = lambda px, py: cam.scr(x + dirn * px * hg, y + py * hg)
    col = (20, 15, 15, 255)
    fd = Ly.fd
    fd.polygon([T(0.1, 0.02), T(1.9, 0.18), T(1.9, 0.32), T(-0.1, 0.06)], fill=(0, 0, 0, 90))
    ph = t * 11
    for sg in (1, -1):
        fd.line([T(0.0, -0.32), T(0.13 * math.sin(ph) * sg, 0)], fill=col, width=max(1, int(0.04 * hg * cam.s)))
    fd.polygon([T(0, -0.78), T(-0.17, -0.3), T(0.17, -0.3)], fill=col)
    hx, hy = T(0.02, -0.88)
    r = 0.09 * hg * cam.s
    fd.ellipse([hx - r, hy - r, hx + r, hy + r], fill=col)
    fd.line([T(0.05, -0.65), T(0.32, -0.45), T(0.42, -0.2)], fill=col, width=max(1, int(0.03 * hg * cam.s)))
    cx, cy = T(0.42, -0.2)
    rr = 0.2 * hg * cam.s
    fd.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=col, width=max(1, int(0.025 * hg * cam.s)))


def draw_overlays(Ly, t, fi):
    # sottotitolo dell'intro
    if 11.8 < t < 17.4:
        a = fss(11.8, 12.9, t) * (1 - fss(16.6, 17.4, t))
        img, _, _ = sprite("a song in fifty arches", "cormo", 46)
        draw_sprite(Ly, img, 640, 676, 1.0, 0.0, (240, 226, 200), (40, 28, 24), a)
    # NAME: un grido a tutto schermo
    if NAME_T is not None and NAME_T <= t < NAME_T + 0.85:
        tau = t - NAME_T
        f200 = F("abril", REF)
        size = REF * 1180 / f200.getlength("NAME")
        sc = 1 + 0.35 * (1 - fss(0, .12, tau)) ** 2
        alpha = 1 - fss(0.55, 0.85, tau)
        q = qsize(size * sc)
        img, _, _ = sprite("NAME", "abril", q)
        jx = (hrand(fi, 91) - .5) * 34 * math.exp(-4 * tau)
        jy = (hrand(fi, 92) - .5) * 24 * math.exp(-4 * tau)
        draw_sprite(Ly, img, 640 + jx, 372 + jy, size * sc / q, (hrand(fi, 93) - .5) * 0.04, RED, RED, alpha,
                    0.4 * alpha)


# =============================================================================
#  regia: tenute sugli archi + frustate, ritirate, tuffi, stacchi a tempo
# =============================================================================
VARIANT = ["tight", "frame", "dutch", "frame", "medium", "tight", "dutch", "frame", "tight", "medium",
           "frame", "tight", "frame", "dutch", "frame", "medium", "dutch", "tight", "tight", "frame",
           "tight", "dutch", "tight", "medium", "tight", "frame", "dutch", "medium", "frame", "tight",
           "frame", "tight", "dutch", "tight", "frame", "tight", "frame", "medium", "tight", "frame",
           "dutch", "tight", "frame", "dutch", "tight", "frame", "tight", "dutch", "frame", "tight"]


def make_cue_hold(i):
    a = CUES[i][0]
    ax, ay = arch_center(i)
    v = VARIANT[i % len(VARIANT)]
    side = 1 if i % 2 == 0 else -1
    ws = sorted([w for w in WORDS if w["cue"] == i], key=lambda w: w["t0"])
    tw = np.array([w["t0"] for w in ws]) + 0.12
    wx = np.array([w["cx"] for w in ws])
    wy = np.array([w["cy"] for w in ws])

    def fn(t):
        p = t - a
        if v == "tight":
            ty = float(np.mean([np.interp(t - k * 0.08, tw, wy) for k in range(6)]))
            tx = float(np.mean([np.interp(t - k * 0.08, tw, wx) for k in range(6)]))
            return ax + 0.3 * (tx - ax), clamp(ty, ay - 100, ay + 105), 2.05 * math.exp(0.02 * p), \
                0.02 * math.sin(p * 0.8 + i)
        if v == "frame":
            return ax + side * 4 * p, ay + 6, 1.38 * math.exp(0.035 * p), 0.0
        if v == "medium":
            return ax + side * (210 - 12 * p), ay - 10, 1.02 * math.exp(0.03 * p), 0.0
        return ax - side * 8 * p, ay, 1.6 * math.exp(0.03 * p), side * (0.075 - 0.008 * p)
    return fn


def whip_dur(i, j):
    x0, y0 = arch_center(i)
    x1, y1 = arch_center(j)
    return clamp(0.24 + math.hypot(x1 - x0, y1 - y0) / 8000.0, 0.24, 0.75)


def intro_pan(t):
    tk = np.array([w["t0"] for w in INSC]) + 0.1
    xk = np.array([w["cx"] for w in INSC])
    cx = float(np.mean([np.interp(t - k * 0.12, tk, xk) for k in range(6)]))
    return cx, 190.0, 1.1 * math.exp(0.006 * t), 0.012 * math.sin(t * 0.5)


def wide_fn(t0, s0=0.205, cx=2000.0, cy=1360.0):
    return lambda t: (cx, cy, s0 * math.exp(0.012 * (t - t0)), 0.0)


def g1_fn(t):
    p = t - 60.6
    return 1650 + 40 * p, ROW0 + 250, 0.48 * math.exp(0.015 * p), 0.0


def outro_fn(t):
    ax, ay = arch_center(len(CUES) - 1)
    e = fss(281.5, 294.7, t) ** 1.3
    sa, sb = 0.2, 0.95
    s = math.exp(lerp(math.log(sa), math.log(sb), e))
    w = (1 / sa - 1 / s) / (1 / sa - 1 / sb)
    return lerp(2000, ax, w), lerp(1360, ay, w), s, 0.0


def solo_shots(t_start, t_end):
    kicks = [k / FPS for k in AUD.kick_frames if t_start < k / FPS < t_end - 1.2]
    cuts = [t_start]
    for k in kicks:
        if k - cuts[-1] >= 1.7:
            while k - cuts[-1] > 3.4:
                cuts.append(cuts[-1] + 2.4)
            cuts.append(k)
    while t_end - cuts[-1] > 3.4:
        cuts.append(cuts[-1] + 2.4)
    cuts.append(t_end)
    kinds = ["wide", "row", "close", "diag", "low", "close", "row", "wide", "diag", "close", "low", "row"]
    shots = []
    for j in range(len(cuts) - 1):
        t0, t1 = cuts[j], cuts[j + 1]
        kind = kinds[j % len(kinds)]
        shots.append((t0, t1, make_solo_fn(kind, j, t0, t1)))
    return shots


def make_solo_fn(kind, j, t0, t1):
    r1, r2, r3 = hrand(j, 1), hrand(j, 2), hrand(j, 3)
    sg = 1 if j % 2 == 0 else -1
    dur = max(t1 - t0, 0.1)
    if kind == "wide":
        return lambda t: (2000.0, 1360.0, 0.2 * math.exp(0.03 * (t - t0)), 0.0)
    if kind == "row":
        cy = ROW0 + int(r1 * ROWS) * CHC + 245
        return lambda t: (lerp(600, 3400, (t - t0) / dur) if sg > 0 else lerp(3400, 600, (t - t0) / dur), cy, 0.52,
                          sg * 0.05)
    if kind == "close":
        ax, ay = arch_center(int(r2 * len(CUES)))
        return lambda t: (ax + 20 * (t - t0) * sg, ay, 1.25 * math.exp(0.06 * (t - t0)), (r3 - .5) * 0.12)
    if kind == "diag":
        return lambda t: (lerp(800, 3200, (t - t0) / dur), lerp(900, 2000, (t - t0) / dur) if sg > 0 else
                          lerp(2000, 900, (t - t0) / dur), 0.33, sg * 0.2)
    cy = ROW0 + (ROWS - 1) * CHC + 300
    return lambda t: (lerp(900, 3100, (t - t0) / dur) if sg < 0 else lerp(3100, 900, (t - t0) / dur), cy, 0.62, 0.0)


def build_plan():
    holds = [[0.0, 9.6, intro_pan, "pull"], [14.2, 17.2, wide_fn(14.2), "dive"]]
    n = len(CUES)
    for i in range(n):
        a = CUES[i][0]
        fn = make_cue_hold(i)
        if i == n - 1:
            holds.append([a, 276.0, fn, "pull"])
            holds.append([280.8, 1e9, outro_fn, None])
            break
        nxt = CUES[i + 1][0]
        if i == 7 and nxt - CUES[i][1] > 3:
            holds.append([a, 58.7, fn, "pull"])
            holds.append([60.6, 63.25, g1_fn, "dive"])
        elif i == 22 and nxt - CUES[i][1] > 8:
            holds.append([a, 115.7, fn, "pull"])
            holds.append([118.7, 127.3, wide_fn(118.7), "dive"])
        elif i == 35 and nxt - CUES[i][1] > 20:
            holds.append([a, 178.5, fn, "pull"])
            shots = solo_shots(180.2, 213.2)
            for k, (t0, t1, sfn) in enumerate(shots):
                holds.append([t0, t1, sfn, "cut" if k < len(shots) - 1 else "dive"])
        else:
            dur = whip_dur(i, i + 1)
            holds.append([a, max(a + 0.3, nxt - dur), fn, "whip"])
    return holds


def ease_inout(x):
    x = clamp(x)
    return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2


def interp_cam(sa, sb, x, kind):
    ax, ay, as_, ar = sa
    bx, by, bs, br = sb
    if kind == "whip":
        e = ease_inout(x)
        dist = math.hypot(bx - ax, by - ay)
        dip = 0.5 * math.log(1 + dist / 650.0)
        ls = lerp(math.log(as_), math.log(bs), e) - dip * math.sin(math.pi * x)
        bank = 0.06 * math.sin(math.pi * x) * (1 if bx >= ax else -1) * min(1.0, dist / 800.0)
        return lerp(ax, bx, e), lerp(ay, by, e), math.exp(ls), lerp(ar, br, e) + bank
    e = ease_inout(x ** 0.75) if kind == "pull" else ease_inout(x ** 1.35)
    s = math.exp(lerp(math.log(as_), math.log(bs), e))
    if abs(1 / as_ - 1 / bs) > 1e-6:
        w = (1 / as_ - 1 / s) / (1 / as_ - 1 / bs)
    else:
        w = e
    return lerp(ax, bx, w), lerp(ay, by, w), s, lerp(ar, br, e)


def cam_raw(t):
    j = 0
    lo, hi = 0, len(PLAN) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if PLAN[mid][0] <= t:
            j = mid
            lo = mid + 1
        else:
            hi = mid - 1
    h = PLAN[j]
    if t <= h[1] or j == len(PLAN) - 1:
        return h[2](min(t, h[1]) if j < len(PLAN) - 1 else t)
    nx = PLAN[j + 1]
    x = (t - h[1]) / max(nx[0] - h[1], 1e-6)
    return interp_cam(h[2](h[1]), nx[2](nx[0]), x, h[3] or "whip")


def cam_at(t, kick, fi=None):
    cx, cy, s, r = cam_raw(t)
    sec = section(t)
    s *= 1 + KP[sec] * kick
    if sec in ("chorus", "final"):
        fj = int(t * FPS) if fi is None else fi
        cx += (hrand(fj, 7) - .5) * 6 * kick / s
        cy += (hrand(fj, 8) - .5) * 6 * kick / s
    return Cam(cx, cy, s, r)


# =============================================================================
#  composizione e "stampa"
# =============================================================================
def shift2(a, dx, dy):
    """sposta un array 2D (zero fuori)"""
    out = np.zeros_like(a)
    h, w = a.shape
    dx, dy = int(round(dx)), int(round(dy))
    if abs(dx) >= w or abs(dy) >= h:
        return out
    ys, yd = (slice(0, h - dy), slice(dy, h)) if dy >= 0 else (slice(-dy, h), slice(0, h + dy))
    xs, xd = (slice(0, w - dx), slice(dx, w)) if dx >= 0 else (slice(-dx, w), slice(0, w + dx))
    out[yd, xd] = a[ys, xs]
    return out


def composite(bg, Ly, void_h, sunlit_h, cam, st):
    lum = bg[..., 0] * 0.299 + bg[..., 1] * 0.587 + bg[..., 2] * 0.114
    Lm = ss(80.0, 150.0, lum)[..., None]
    # ombre delle parole: dentro l'arco cadono sulla parete di fondo, spostate come la macchia di sole
    if sunlit_h is not None:
        Ah = np.asarray(Ly.A.resize((W // 2, H // 2), Image.BILINEAR), np.float32) / 255
        d = st["d"]
        dx = (cam.c * float(d[0]) - cam.sn * float(d[1])) * cam.s * 0.5
        dy = (cam.sn * float(d[0]) + cam.c * float(d[1])) * cam.s * 0.5
        dx, dy = dx * 0.14, dy * 0.14
        mag = math.hypot(dx, dy)
        if mag > SHADOW_MAX:
            dx, dy = dx * SHADOW_MAX / mag, dy * SHADOW_MAX / mag
        sh = void_h * shift2(Ah, dx, dy) + (1 - void_h) * shift2(Ah, dx * 0.36, dy * 0.36)
        sh = sh * sunlit_h
        if sh.max() > 0.01:
            shf = np.asarray(Image.fromarray((np.clip(sh, 0, 1) * 255).astype(np.uint8)).filter(
                ImageFilter.GaussianBlur(1.5)).resize((W, H), Image.BILINEAR), np.float32) / 255
            bg = bg * (1 - 0.5 * shf)[..., None]
    A = np.asarray(Ly.A, np.float32)[..., None] / 255
    dk = np.asarray(Ly.dk, np.float32)
    lt = np.asarray(Ly.lt, np.float32)
    col = dk + (lt - dk) * Lm
    out = bg + (col - bg) * A
    fx = np.asarray(Ly.FX, np.float32)
    fa = fx[..., 3:4] / 255
    out = out + (fx[..., :3] - out) * fa
    E = np.asarray(Ly.E, np.float32) * (1 - 0.75 * Lm[..., 0])
    return out, E


SHUT = 0.65 / FPS
PADB = 140


def cam_affine(A, B):
    """mappa (uscita -> ingresso) da schermo al tempo di A verso schermo al tempo di B"""
    k = A.s / B.s
    ph = A.r - B.r
    a, b, d, e = k * math.cos(ph), -k * math.sin(ph), k * math.sin(ph), k * math.cos(ph)
    dx, dy = B.cx - A.cx, B.cy - A.cy
    tx = A.s * (A.c * dx - A.sn * dy)
    ty = A.s * (A.sn * dx + A.c * dy)
    Cx, Cy = W / 2, H / 2
    return (a, b, Cx - (a * Cx + b * Cy) + tx + PADB, d, e, Cy - (d * Cx + e * Cy) + ty + PADB)


def motion_blur(frame, t, kick, fi, camA):
    M = cam_affine(camA, cam_at(t - SHUT, kick, fi))
    pts = [(0, 0), (W, 0), (0, H), (W, H), (W / 2, H / 2)]
    L = max(math.hypot(M[0] * x + M[1] * y + M[2] - PADB - x, M[3] * x + M[4] * y + M[5] - PADB - y) for x, y in pts)
    if L < 2.5:
        return frame
    N = int(min(14, max(3, L / 4)))
    u8 = np.clip(frame, 0, 255).astype(np.uint8)
    img = Image.fromarray(np.pad(u8, ((PADB, PADB), (PADB, PADB), (0, 0)), mode="edge"))
    acc = frame.copy()
    for k in range(1, N):
        tk = t - SHUT * k / (N - 1)
        Mk = cam_affine(camA, cam_at(tk, kick, fi))
        acc += np.asarray(img.transform((W, H), Image.AFFINE, Mk, resample=Image.BILINEAR), np.float32)
    return acc / N


def _post_assets():
    rng = np.random.default_rng(5)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    vig = (1 - 0.34 * np.clip(r / 1.35, 0, 1) ** 2.2)[..., None]
    lo = np.asarray(Image.fromarray((rng.random((18, 32)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC),
                    np.float32) / 255
    fib = np.asarray(Image.fromarray((rng.random((H // 2, W // 2)) * 255).astype(np.uint8)).resize(
        (W, H), Image.BILINEAR), np.float32) / 255
    paper = (1 + 0.03 * (lo - 0.5) + 0.018 * (fib - 0.5))[..., None]
    grains = []
    for k in range(8):
        g = rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32)
        gi = Image.fromarray(np.clip(128 + g * 30, 0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
        grains.append(((np.asarray(gi, np.float32) - 128) / 30 * 4.0)[..., None])
    return vig * paper, grains


POST = None


def flash_at(t):
    f = 0.0
    for t0, amp in FLASHES:
        if t0 <= t < t0 + 0.5:
            f += amp * math.exp(-(t - t0) * 12)
    return min(f, 1.0)


def post(frame, t, fi, E, st):
    global POST
    if POST is None:
        POST = _post_assets()
    vigp, grains = POST
    img = Image.fromarray(np.clip(frame, 0, 255).astype(np.uint8))
    sm = np.asarray(img.resize((320, 180), Image.BILINEAR), np.float32)
    thr = 222 - 36 * float(st["night"])
    br = np.clip(sm - thr, 0, None) * 1.6
    es = np.asarray(Image.fromarray(E.astype(np.uint8)).resize((320, 180), Image.BILINEAR),
                    np.float32)[..., None] / 255 * GLOWC
    si = Image.fromarray(np.clip(br + es, 0, 255).astype(np.uint8))
    b = (np.asarray(si.filter(ImageFilter.GaussianBlur(4)), np.float32) * 0.6 +
         np.asarray(si.filter(ImageFilter.GaussianBlur(14)), np.float32) * 0.8)
    bl = np.asarray(Image.fromarray(np.clip(b, 0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), np.float32)
    gain = 0.5 + 0.25 * float(st["night"])
    frame = frame + bl * gain
    fl = flash_at(t)
    if fl > 0.01:
        frame = frame + (255 - frame) * fl * 0.55
    if NAME_T is not None and NAME_T <= t < NAME_T + 0.4:
        k = 0.38 * math.exp(-(t - NAME_T) * 7)
        frame = frame + (np.array([214, 26, 20], np.float32) - frame) * k
    kick = float(AUD.kick[min(fi, AUD.n - 1)])
    sh = int(round(kick * 3.5 * (1.4 if section(t) in ("chorus", "final") else 1.0)))
    if sh >= 1:
        frame[..., 0] = np.roll(frame[..., 0], sh, axis=1)
        frame[..., 2] = np.roll(frame[..., 2], -sh, axis=0)
    frame = frame * vigp + grains[(fi // 2) % 8]
    fade = fss(0.0, 2.2, t) * (1 - fss(292.2, 294.6, t))
    if fade < 0.999:
        frame = frame * fade
    return np.clip(frame, 0, 255).astype(np.uint8)


def render_frame(fi):
    t = fi / FPS
    kick = float(AUD.kick[min(fi, AUD.n - 1)])
    cam = cam_at(t, kick, fi)
    st = light_at(t)
    lit, litc = arch_lights(t, st, fi)
    bg, void_h, sunlit_h = render_bg(cam, t, st, lit, litc, fi)
    Ly = Layers()
    draw_cracks(Ly, cam, t)
    draw_girl(Ly, cam, t, 11.0, 19.0, 300.0, 3900.0)
    draw_girl(Ly, cam, t, 118.0, 128.5, 3800.0, 200.0)
    draw_words(Ly, cam, t, st, fi)
    draw_overlays(Ly, t, fi)
    frame, E = composite(bg, Ly, void_h, sunlit_h, cam, st)
    frame = motion_blur(frame, t, kick, fi, cam)
    return post(frame, t, fi, E, st).tobytes()


# =============================================================================
def setup(audio, srt=None):
    global AUD, BANDS, CUES, CUE_A, WORDS, INSC, ALLW, CRACKS, PLAN, FLASHES, STARS, OFF_T, NAME_T
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                audio], capture_output=True, text=True).stdout.strip())
    n = int(dur * FPS)
    AUD = mv.Audio(audio, n)
    BANDS = spectrum_bands(audio, n)
    CUES = mv.load_lyrics(audio, srt)
    global COLS_USED
    CUE_A = np.array([c[0] for c in CUES], np.float32)
    WORDS = []
    for i, (a, b, txt) in enumerate(CUES):
        WORDS += layout_cue(i, a, b, txt)
    INSC = layout_inscription()
    ALLW = INSC + WORDS
    seeds = [(w["cx"], w["cy"], w["t0"]) for w in WORDS if "kintsugi" in w["fx"]]
    CRACKS = sorted(gen_cracks(seeds), key=lambda c: c[0])
    FLASHES = [(w["t0"], 0.5) for w in WORDS if "flash" in w["fx"]]
    nm = [w for w in WORDS if w["wkey"] == "name"]
    NAME_T = nm[0]["t0"] if nm else None
    if NAME_T is not None:
        FLASHES.append((NAME_T, 0.7))
    rng = np.random.default_rng(3)
    STARS = np.stack([rng.uniform(-3000, 7000, 500), rng.uniform(-3500, 2400, 500), rng.random(500)], 1)
    nn = len(CUES)
    order = np.argsort([hrand(i, 77) for i in range(nn - 1)])
    OFF_T = np.full(nn, 1e6, np.float64)
    for r, i in enumerate(order):
        OFF_T[i] = 282.0 + r * 9.2 / max(nn - 2, 1)
    PLAN = build_plan()
    return dur


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("audio")
    ap.add_argument("-o", "--out", default=os.path.join(HERE, "my_achilles_heel_v4.mp4"))
    ap.add_argument("--srt", default=None)
    ap.add_argument("--stills", default=None)
    ap.add_argument("--start", type=float, default=0)
    ap.add_argument("--end", type=float, default=None)
    ap.add_argument("--workers", type=int, default=os.cpu_count())
    ap.add_argument("--crf", default="23")
    args = ap.parse_args()
    dur = setup(args.audio, args.srt)
    n = int(dur * FPS)
    print(len(CUES), "versi,", len(WORDS), "parole,", len(CRACKS), "crepe,", len(PLAN), "inquadrature")
    srt_out = os.path.splitext(args.out)[0] + ".srt"
    mv.write_srt(CUES, srt_out)
    if args.stills:
        os.makedirs(os.path.join(HERE, "stills4"), exist_ok=True)
        for s in args.stills.split(","):
            t0 = time.time()
            buf = render_frame(int(float(s) * FPS))
            Image.frombytes("RGB", (W, H), buf).save(os.path.join(HERE, "stills4", f"s_{float(s):06.2f}.png"))
            print(s, f"{time.time() - t0:.2f}s", flush=True)
        return
    f0 = int(args.start * FPS)
    f1 = min(n, int((args.end or dur) * FPS))
    tmp = os.path.splitext(args.out)[0] + "_tmp.mp4"
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", args.crf,
                            "-pix_fmt", "yuv420p", "-tune", "film", tmp], stdin=subprocess.PIPE)
    t_start = time.time()
    with Pool(args.workers) as pool:
        for i, buf in enumerate(pool.imap(render_frame, range(f0, f1), chunksize=4)):
            enc.stdin.write(buf)
            if i % 240 == 0:
                el = time.time() - t_start
                print(f"  {(f0 + i) / FPS:6.1f}s  ETA {el / (i + 1) * (f1 - f0 - i) / 60:5.1f} min", flush=True)
    enc.stdin.close()
    enc.wait()
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", tmp, "-ss", str(args.start), "-t", str((f1 - f0) / FPS),
                    "-i", args.audio, "-i", srt_out, "-map", "0:v", "-map", "1:a:0", "-map", "2:s", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "256k", "-c:s", "mov_text", "-movflags", "+faststart", args.out],
                   check=True)
    os.remove(tmp)
    print("fatto:", args.out)


if __name__ == "__main__":
    main()
