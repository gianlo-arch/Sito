"""Segni d'inchiostro (v5): effetti 2D disegnati a mano sopra i frame renderizzati, agganciati alla camera
con la traccia di tools/export_fx_track.py.

- zefiro: il soffio della tromba come nastri di china e crema che escono dalla campana e si arricciano in
  volute (il vento di Zefiro nella «Nascita di Venere»); nel tempo fermo restano sospesi; ripartono con il tempo;
- linee di velocità: tratti paralleli al moto nella corsa, lasciando libera la figura;
- linee di concentrazione: raggi d'inchiostro che stringono sul volto nei momenti di colpo o di sorpresa;
- frame d'impatto: 2-3 frame in bicromia (china e carta, invertiti nel primo) sui colpi del racconto.

I tratti cambiano a ogni 2 frame («ribollono» come i disegni fatti a mano a 12 disegni al secondo).
Solo numpy e Pillow: gira senza Blender.
"""
import json
import math
import os
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

SS = 2   # sovracampionamento dei tratti (bordi morbidi)


def _rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float32)


def _ss(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


class Track:
    def __init__(self, path):
        d = json.loads(Path(path).read_text())
        self.res = d["res"]
        self.fr = {int(k): v for k, v in d["frames"].items()}
        self._inv = {}

    def inv(self, f):
        if f not in self._inv:
            self._inv[f] = np.linalg.inv(np.array(self.fr[f]["M"], dtype=np.float64))
        return self._inv[f]

    def project(self, f, P, W, H):
        """Punti mondo (n,3) -> pixel (n,2) e profondità (n,) nella camera del frame f."""
        P = np.atleast_2d(np.asarray(P, dtype=np.float64))
        r = self.fr[f]
        pc = (self.inv(f) @ np.c_[P, np.ones(len(P))].T).T
        z = -pc[:, 2]
        k = r["lens"] / r["sw"]
        zz = np.where(z > 1e-3, z, 1e-3)
        x = (0.5 + pc[:, 0] / zz * k) * W
        y = (0.5 - pc[:, 1] / zz * k * W / H) * H
        return np.c_[x, y], z

    def ppm(self, f, z, W):
        r = self.fr[f]
        return r["lens"] / r["sw"] * W / np.maximum(z, 1e-3)

    def pt(self, f, name):
        return np.array(self.fr[f][name], dtype=np.float64)


# ------------------------------------------------------------------ tratti
def _wedge(dr, a, b, wa, wb, fill):
    """Tratto da a (largo wa) a b (largo wb)."""
    d = np.array(b) - np.array(a)
    n = np.linalg.norm(d)
    if n < 1e-6:
        return
    nx, ny = -d[1] / n, d[0] / n
    poly = [(a[0] + nx * wa / 2, a[1] + ny * wa / 2), (b[0] + nx * wb / 2, b[1] + ny * wb / 2),
            (b[0] - nx * wb / 2, b[1] - ny * wb / 2), (a[0] - nx * wa / 2, a[1] - ny * wa / 2)]
    dr.polygon(poly, fill=fill)


def _ribbon(dr, pts, widths, fill):
    """Nastro lungo una polilinea (pixel), larghezza per punto; giunti arrotondati."""
    for i in range(len(pts) - 1):
        _wedge(dr, pts[i], pts[i + 1], widths[i], widths[i + 1], fill)
    for p, w in zip(pts, widths):
        if w > 2.0:
            r = w / 2
            dr.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r), fill=fill)


def focus_lines(dr, c, W, H, u, rng, fill, n=120, r_in=(0.30, 0.5)):
    R = math.hypot(W, H)
    for _ in range(n):
        th = rng.uniform(0, 2 * math.pi)
        ri = rng.uniform(*r_in) * H
        w = rng.uniform(2.0, 11.0) * u
        tip = (c[0] + ri * math.cos(th), c[1] + ri * math.sin(th))
        far = (c[0] + R * math.cos(th), c[1] + R * math.sin(th))
        _wedge(dr, tip, far, 0.0, w, fill)


def speed_lines(dr, c, ang, W, H, u, rng, fills, n=60):
    dx, dy = math.cos(ang), math.sin(ang)
    px, py = -dy, dx
    R = math.hypot(W, H)
    for _ in range(n):
        off = rng.uniform(-R / 2, R / 2)
        along = rng.uniform(-R / 2, R / 2)
        ln = rng.uniform(0.18, 0.6) * W
        w = rng.uniform(1.5, 6.0) * u
        mx, my = W / 2 + px * off + dx * along, H / 2 + py * off + dy * along
        a = (mx - dx * ln / 2, my - dy * ln / 2)
        m = (mx, my)
        b = (mx + dx * ln / 2, my + dy * ln / 2)
        fill = fills[0] if rng.random() < 0.7 else fills[1]
        _wedge(dr[fill[0]], a, m, 0.0, w, fill[1])
        _wedge(dr[fill[0]], m, b, w, 0.0, fill[1])


# ------------------------------------------------------------------ vento di Zefiro
class Zefiro:
    def __init__(self, cfg, tr):
        self.cfg = cfg
        self.f0 = cfg["from"]
        self.fz0, self.fz1 = cfg["freeze"]
        self.end = cfg["end"]
        rng = random.Random(cfg.get("seed", 7))
        B = tr.pt(self.f0, "campana")
        tgt = tr.pt(self.f0 + 40, "uomo_petto")
        d = tgt - B
        d[2] *= 0.3
        D = np.linalg.norm(d)
        d /= D
        side = np.cross(d, [0, 0, 1.0])
        side /= np.linalg.norm(side)
        upv = np.cross(side, d)
        self.wind = d
        self.paths = []
        for i in range(cfg["strokes"]):
            L = D + rng.uniform(2.5, 6.0)
            s = np.linspace(0, L, 140)
            a, bb = rng.uniform(-1, 1), rng.uniform(-0.6, 0.9)
            A, k, ph = rng.uniform(0.15, 0.55), rng.uniform(0.25, 0.6), rng.uniform(0, 6.28)
            spread = np.minimum(0.06 + 0.13 * s, 1.5)
            ramp = np.minimum(1.0, s / 3.0)
            P = (B + np.outer(s, d) + np.outer(a * spread + A * ramp * np.sin(k * s + ph), side) +
                 np.outer(bb * spread * 0.6 + 0.6 * A * ramp * np.cos(k * s + ph), upv))
            # voluta finale: spirale che si stringe nel piano (direzione, su)
            r0, turns = rng.uniform(0.35, 0.8), rng.uniform(1.0, 1.6)
            sgn = rng.choice((-1, 1))
            th = np.linspace(0, turns * 2 * math.pi, 70)[1:]
            rr = r0 * (1 - 0.55 * th / th[-1])
            E = P[-1]
            C0 = E + sgn * upv * r0
            curl = (C0 - sgn * np.outer(np.cos(th) * rr, upv) + np.outer(np.sin(th) * rr, d))
            P = np.vstack([P, curl])
            seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
            cum = np.r_[0, np.cumsum(seg)]
            v = rng.uniform(9.0, 14.0)
            tail = rng.uniform(0.35, 0.6) * cum[-1]
            self.paths.append(dict(P=P, cum=cum, v=v, tail=tail, delay=i * 0.07 + rng.uniform(0, 0.05),
                                   wid=rng.uniform(0.02, 0.05), hold=rng.uniform(0.25, 0.6)))

    def gust_time(self, f):
        if f < self.f0 or f > self.end:
            return None
        if f < self.fz0:
            return (f - self.f0) / 24.0
        if f <= self.fz1:
            return (self.fz0 - self.f0) / 24.0
        return (self.fz0 - self.f0 + f - self.fz1 - 1) / 24.0

    def draw(self, f, tr, dr_ink, dr_cr, W, H, u):
        g = self.gust_time(f)
        if g is None:
            return
        fade = 1.0 - _ss(self.end - 60, self.end, f)
        view = -np.array(tr.fr[f]["M"])[:3, 2]
        fade *= 1.0 - 0.6 * _ss(0.9, 0.98, abs(float(view @ self.wind)))   # camera in asse col vento: niente pioggia
        for p in self.paths:
            Lt = p["cum"][-1]
            period = (Lt + p["tail"]) / p["v"]
            t = g - p["delay"]
            if t < 0:
                continue
            sh = (t % period) * p["v"]
            # l'ultimo giro si ferma sulla voluta: la scia resta a ricciolo, poi svanisce
            a, b = max(0.0, sh - p["tail"]), min(Lt, sh)
            if b - a < 0.2:
                continue
            idx = np.where((p["cum"] >= a) & (p["cum"] <= b))[0]
            if len(idx) < 3:
                continue
            P = p["P"][idx]
            xy, z = tr.project(f, P, W, H)
            ok = z > 0.4
            if ok.sum() < 3:
                continue
            uu = (p["cum"][idx] - a) / max(1e-6, b - a)
            prof = np.sin(np.pi * np.clip(uu, 0, 1)) ** 0.7 * (0.45 + 0.55 * uu)
            wpx = np.clip(p["wid"] * tr.ppm(f, z, W), 1.8 * u, 18.0 * u) * prof
            alpha = fade * _ss(1.0, 2.0, z)
            # di fronte o di spalle al vento i nastri diventano raggi che piovono: li si lascia svanire
            cam = np.array(tr.fr[f]["M"])[:3, 3]
            vd = P - cam
            vd /= np.linalg.norm(vd, axis=1, keepdims=True)
            td = np.gradient(P, axis=0)
            td /= np.maximum(1e-6, np.linalg.norm(td, axis=1, keepdims=True))
            alpha = alpha * _ss(0.3, 0.6, np.linalg.norm(np.cross(vd, td), axis=1))
            run = []
            for j in range(len(P)):
                if ok[j]:
                    run.append(j)
                if (not ok[j] or j == len(P) - 1) and len(run) >= 2:
                    pts = [tuple(xy[q]) for q in run]
                    al = float(np.mean(alpha[run]))
                    _ribbon(dr_ink, pts, [w + 3.2 * u for w in wpx[run]], int(255 * min(1.0, al * 0.95)))
                    _ribbon(dr_cr, pts, list(wpx[run]), int(255 * min(1.0, al * 0.9)))
                    run = []
                elif not ok[j]:
                    run = []


# ------------------------------------------------------------------ passaggio
class InkFX:
    def __init__(self, cfg, track_path):
        self.cfg = cfg
        self.tr = Track(track_path)
        self.ink = _rgb(cfg.get("ink", "#22150d"))
        self.cream = _rgb(cfg.get("cream", "#f4e7cb"))
        self.zef = Zefiro(cfg["zefiro"], self.tr) if cfg.get("zefiro") else None
        self.impact = {}
        for f0, n, who in cfg.get("impact", []):
            for k in range(n):
                self.impact[f0 + k] = (k, who)

    def active(self, f):
        c = self.cfg
        return (f in self.impact or any(a <= f <= b for a, b, _ in c.get("focus_lines", [])) or
                any(a <= f <= b for a, b, _ in c.get("speed_lines", [])) or
                (self.zef is not None and self.zef.gust_time(f) is not None))

    def _center(self, f, who, W, H):
        xy, z = self.tr.project(f, self.tr.pt(f, who), W, H)
        x, y = xy[0]
        if z[0] < 0.1:
            return W / 2, H / 2
        return float(np.clip(x, 0.1 * W, 0.9 * W)), float(np.clip(y, 0.1 * H, 0.9 * H))

    def apply(self, img, f):
        W, H = img.size
        Ws, Hs, u = W * SS, H * SS, W * SS / 1920.0
        base = np.asarray(img.convert("RGB"), dtype=np.float32) / 255.0
        rng = random.Random(1000 + f // 2)
        layers = {}

        def layer(name):
            if name not in layers:
                im = Image.new("L", (Ws, Hs), 0)
                layers[name] = (im, ImageDraw.Draw(im))
            return layers[name][1]

        out = base
        imp = self.impact.get(f)
        if imp:
            k, who = imp
            L = base @ np.array([0.3, 0.59, 0.11], dtype=np.float32)
            m = float(np.median(L))
            t = _ss(m - 0.07, m + 0.07, L)[..., None]
            duo = self.ink * (1 - t) + self.cream * t
            inv = self.cream * (1 - t) + self.ink * t
            out = inv if k == 0 else (duo if k == 1 else 0.5 * duo + 0.5 * base)
            c = self._center(f, who, Ws, Hs)
            focus_lines(layer("cr" if k == 0 else "ink"), c, Ws, Hs, u, rng, 255, n=150, r_in=(0.22, 0.4))
        for a, b, who in self.cfg.get("focus_lines", []):
            if a <= f <= b and not imp:
                c = self._center(f, who, Ws, Hs)
                al = 1.0 - 0.75 * _ss(a + (b - a) * 0.5, b + 1, f)
                focus_lines(layer("ink"), c, Ws, Hs, u, rng, int(235 * al))
        for a, b, who in self.cfg.get("speed_lines", []):
            if a <= f <= b and not imp:
                ff = min(max(f, a + 2), b - 2)
                P = np.stack([self.tr.pt(ff - 2, who + "_petto"), self.tr.pt(ff + 2, who + "_petto")])
                xy, z = self.tr.project(f, P, Ws, Hs)
                d = xy[1] - xy[0]
                wpx = np.linalg.norm(P[1] - P[0]) * float(self.tr.ppm(f, max(1.0, float(np.mean(z))), Ws))
                layer("ink"), layer("cr")
                if np.hypot(*d) < 0.35 * wpx:
                    # corre verso la camera (o via da essa): linee di fuga radiali, non parallele
                    c = self._center(f, who + "_petto", Ws, Hs)
                    focus_lines(layers["cr"][1], c, Ws, Hs, u * 0.6, rng, 190, n=70, r_in=(0.38, 0.6))
                else:
                    ang = math.atan2(d[1], d[0])
                    speed_lines({"ink": layers["ink"][1], "cr": layers["cr"][1]}, None, ang, Ws, Hs, u, rng,
                                (("cr", 200), ("ink", 190)))
                # la figura resta libera: maschera ellittica attorno al petto
                c = self._center(f, who + "_petto", Ws, Hs)
                yy, xx = np.mgrid[0:Hs, 0:Ws]
                rr = np.sqrt(((xx - c[0]) / (0.2 * Ws)) ** 2 + ((yy - c[1]) / (0.55 * Hs)) ** 2)
                msk = _ss(0.75, 1.25, rr)
                for nm in ("ink", "cr"):
                    arr = np.asarray(layers[nm][0], dtype=np.float32) * msk
                    im = Image.fromarray(arr.astype(np.uint8))
                    layers[nm] = (im, ImageDraw.Draw(im))
        if self.zef is not None and not (imp and imp[0] == 0):
            self.zef.draw(f, self.tr, layer("ink"), layer("cr"), Ws, Hs, u)
        for nm, col in (("ink", self.ink), ("cr", self.cream)):
            if nm in layers:
                a = np.asarray(layers[nm][0].resize((W, H), Image.LANCZOS), dtype=np.float32)[..., None] / 255.0
                out = out * (1 - a) + col * a
        return Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8))


def run(cfg, track_path, src_dir, dst_dir, frames, name="{:04d}.png", log=print):
    """Applica i segni ai frame; quelli senza effetti diventano collegamenti all'originale."""
    fx = InkFX(cfg, track_path)
    dst_dir = Path(dst_dir)
    dst_dir.mkdir(parents=True, exist_ok=True)
    n = 0
    for f in frames:
        src = Path(src_dir) / name.format(f)
        dst = dst_dir / name.format(f)
        if dst.exists() or dst.is_symlink():
            dst.unlink()
        if not src.exists():
            continue
        if fx.active(f):
            fx.apply(Image.open(os.path.realpath(src)), f).save(dst)
            n += 1
        else:
            os.symlink(os.path.realpath(src), dst)
    log(f"segni d'inchiostro: {n} frame disegnati su {len(frames)}")
    return n
