#!/usr/bin/env python3
"""
MY ACHILLES' HEEL — v3: mondo raymarchato in tempo reale
=========================================================
Il mondo è uno shader GLSL (raymarch/world.frag): architetture metafisiche descritte da
funzioni di distanza, con ombre lunghe vere, nebbia, luminarie e riflettori volumetrici.
Python fa la regia: analizza la canzone, decide le inquadrature (tagli sui colpi di cassa,
carrellate nei portici, voli attraverso gli archi, orbite), anima luci/crepe/oro sul testo,
poi post-produce (bloom, aberrazione cromatica, grana) e scrive i testi parola per parola.

Lo shader gira su Chromium headless (WebGL2) pilotato da Playwright, in N processi paralleli.

    pip install numpy pillow playwright
    python3 make_video3.py song.m4a                    # video completo
    python3 make_video3.py song.m4a --stills 30,100    # anteprime
    python3 make_video3.py song.m4a --start 90 --end 110
"""
import argparse, base64, math, os, subprocess, sys, time
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import make_video as mv
from make_video import sstep, clamp, lerp, hrand, FPS, font

HERE = os.path.dirname(os.path.abspath(__file__))
SHADER = os.path.join(HERE, "raymarch", "world.frag")
CHROME = os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome")
RW, RH = 1024, 436           # risoluzione del raymarch (poi scalata a 1280x544)
OWc, CHc = 1280, 544

AUD = None


def ease(u):
    u = clamp(u)
    return u * u * (3 - 2 * u)


def v3(a, b, u):
    return tuple(lerp(x, y, u) for x, y in zip(a, b))


def norm(v):
    l = math.sqrt(sum(x * x for x in v))
    return tuple(x / l for x in v)


# =============================================================================
#  luce: tavolozze per scena
# =============================================================================
PAL = {
    "dusk": dict(sun=norm((1., .15, .55)), sunc=(1., .66, .36), amb=(.10, .15, .15), top=(.015, .11, .12),
                 hor=(.80, .42, .16), fog=(.50, .30, .16), den=.0022, night=0.),
    "day": dict(sun=norm((-.6, .42, -.45)), sunc=(1., .9, .76), amb=(.14, .19, .30), top=(.01, .06, .28),
                hor=(.55, .62, .70), fog=(.5, .56, .64), den=.0016, night=0.),
    "notte": dict(sun=norm((.4, .5, -.6)), sunc=(.22, .27, .42), amb=(.05, .05, .10), top=(.0, .0, .02),
                  hor=(.12, .05, .13), fog=(.07, .03, .09), den=.006, night=1.),
    "circo": dict(sun=norm((.3, .8, .2)), sunc=(.30, .24, .30), amb=(.06, .025, .04), top=(.01, .0, .02),
                  hor=(.16, .03, .06), fog=(.07, .015, .03), den=.005, night=1.),
    "mare": dict(sun=norm((.25, .22, 1.)), sunc=(.55, .65, .92), amb=(.04, .06, .12), top=(.0, .01, .05),
                 hor=(.12, .18, .32), fog=(.11, .16, .27), den=.0085, night=1.),
    "assolo": dict(sun=norm((.3, .7, .2)), sunc=(.45, .38, .32), amb=(.16, .1, .12), top=(.02, .0, .03),
                   hor=(.1, .02, .05), fog=(.03, .0, .02), den=.035, night=.8),
    "rosso": dict(sun=norm((.55, .08, 1.)), sunc=(1., .38, .20), amb=(.18, .06, .06), top=(.08, .01, .03),
                  hor=(.85, .25, .10), fog=(.45, .12, .07), den=.003, night=0.),
    "finale": dict(sun=norm((-.4, .5, .8)), sunc=(.30, .34, .55), amb=(.06, .05, .09), top=(.0, .0, .03),
                   hor=(.16, .08, .15), fog=(.10, .05, .10), den=.004, night=1.),
}


# =============================================================================
#  inquadrature: ogni funzione riceve u (0..1 nella ripresa), r (seme), t -> (ro, ta, roll)
# =============================================================================
def sh_intro(u, r, t):
    return v3((1, .5, -34), (-3.5, 1.9, -6), ease(u)), (4, 2.5, 60), 0.0


def sh_arcade(u, r, t):
    ro = (-5 + 2 * r, 1.7, lerp(-22, 8, u) + r * 10)
    return ro, (ro[0] + 3, 1.4, ro[2] + 12), 0.0


def sh_portico(u, r, t):
    ro = (-10.1, 1.9, lerp(-34, -6, u) + 8 * r)
    return ro, (ro[0] + .6, 1.8, ro[2] + 7), 0.0


def sh_lowglide(u, r, t):
    ro = (lerp(-4, 9, u), .35, 2 + r * 8)
    return ro, (26, 7, 115), 0.0


def sh_crane(u, r, t):
    return (6 + 3 * r, lerp(1.2, 19, ease(u)), 9), (3, 4, 26), 0.0


def sh_orbitbust(u, r, t):
    a = r * 6 + u * 1.3
    return (3 + 7 * math.cos(a), lerp(3, 6, u), 26 + 7 * math.sin(a)), (3, 5, 26), 0.0


def sh_hightop(u, r, t):
    return (2 + lerp(-7, 7, u), 42, -6), (2, 0, 28), lerp(-.2, .2, u)


def sh_shadow(u, r, t):
    ro = (8, 1.1, lerp(-12, 10, u))
    return ro, (-8, 3, 42), 0.0


def sh_p_orbit(u, r, t):
    a = r * 6.28 + u * .7
    return (46 * math.cos(a), 1.6, 46 * math.sin(a)), (0, 12, 0), 0.0


def sh_p_worm(u, r, t):
    x = lerp(-6, 6, u) + (r - .5) * 10
    return (x, 1.4, -17), (x * .8, 24, -13.5), lerp(-.15, .15, u) * (1 if r > .5 else -1)


def sh_p_fly(u, r, t):
    row = int(r * 3)
    y = 2 + row * 3.333 + .2 + 1.45
    z = 3 * (int(r * 7) - 3)
    d = 1 if r > .5 else -1
    ro = (d * lerp(-46, 46, u), y, z)
    return ro, (ro[0] + d * 6, y, z), 0.0


def sh_p_rise(u, r, t):
    return (lerp(-32, -12, u), lerp(2, 32, ease(u)), -42), (0, 12, 0), 0.0


def sh_p_top(u, r, t):
    return (r * 8 - 4, 62, -8), (0, 0, 0), r * 6 + u * .8


def sh_p_dolly(u, r, t):
    return v3((r * 20 - 10, 4, -72), (0, 4, -24), ease(u)), (0, 11, 0), 0.0


def sh_c_orbit(u, r, t):
    a = r * 6.28 + u * 1.6
    return (10 * math.cos(a), 6 + 2 * math.sin(u * 3), 10 * math.sin(a)), (0, 9.5, 0), 0.0


def sh_c_low(u, r, t):
    a = r * 6.28 + u * .5
    return (18 * math.cos(a), .5, 18 * math.sin(a)), (0, 10, 0), 0.0


def sh_c_top(u, r, t):
    return (.1, 42, .1), (0, 0, 0), r * 6 + u * 1.6


def sh_c_arch(u, r, t):
    a = int(r * 18) * 2 * math.pi / 18
    R = lerp(36, 15, ease(u))
    return (R * math.cos(a), 3, R * math.sin(a)), (0, 8.5, 0), 0.0


def sh_c_face(u, r, t):
    a = (r - .5) * 1.2 + u * .3
    R = lerp(17, 8.5, ease(u))
    return (R * math.sin(a), 9.6, R * math.cos(a)), (0, 9.6, 0), 0.0


def ship_x(t):
    return 80 - 5 * (t - 129.2)


def sh_m_glide(u, r, t):
    return (lerp(-12, 12, u) + r * 20 - 10, 1.8, -12), (ship_x(t), 7, 95), 0.0


def sh_m_skim(u, r, t):
    ro = (r * 30 - 15, .9, lerp(-24, 8, u))
    return ro, (ro[0] + 6, 2, ro[2] + 30), 0.0


def sh_m_wide(u, r, t):
    return (-34, 15, -34), (ship_x(t), 5, 95), 0.0


def sh_m_col(u, r, t):
    a = r * 6.28 + u * 1.1
    return (9 * math.cos(a), 2.2, 22 + 9 * math.sin(a)), (0, 5, 22), 0.0


def sh_m_track(u, r, t):
    sx = ship_x(t)
    return (sx + lerp(-24, 24, u), 9, 55), (sx, 9, 95), 0.0


def sh_a_fly(u, r, t):
    z = ASS_Z(t)
    ro = (.6 * math.sin(t * .7), .5 * math.cos(t * .9), z)
    ta = (.6 * math.sin(t * .7 + .5) + (r - .5) * 1.5, .5 * math.cos(t * .9 + .5) + (r - .5), z + 5)
    return ro, ta, (r - .5) * 2 + (t - 181) * (.4 if r > .5 else -.4)


def sh_mn_orbit(u, r, t):
    a = r * 6.28 + u * 1.0
    return (-1.5 + 9 * math.cos(a), lerp(4, 8, u), 12 + 9 * math.sin(a)), (-1.5, 8, 12), 0.0


def sh_mn_low(u, r, t):
    return (lerp(0, 3, u), .6, 2), (-1.5, 10, 12), 0.0


def sh_mn_push(u, r, t):
    return v3((-1.5 + (r - .5) * 4, 11, 22), (-1.5, 11.2, 15.8), ease(u)), (-1.5, 11.1, 12), 0.0


def sh_mn_two(u, r, t):
    return (lerp(-9, 11, u), 3, -4), (1.5, 6, 15), 0.0


def sh_mn_high(u, r, t):
    return (10, 26, -6), (1, 0, 16), lerp(-.1, .1, u)


def sh_f_garland(u, r, t):
    return (lerp(-4, 10, u), 6 + 2 * math.sin(u * 3), lerp(-6, 28, u)), (0, 7, 40), 0.0


def sh_f_orbit(u, r, t):
    a = r * 6.28 + u * 1.4
    return (8 * math.cos(a), 6.5, 40 + 8 * math.sin(a)), (0, 7.4, 40), 0.0


def sh_f_crane(u, r, t):
    return (r * 10 - 5, lerp(2, 26, ease(u)), -10), (0, 6, 40), 0.0


def sh_f_low(u, r, t):
    return (8, .5, lerp(-10, 0, u)), (0, 8, 60), 0.0


def sh_end(u, r, t):
    return v3((0, 4, 20), (0, 70, -30), ease(u)), v3((0, 7, 40), (0, 40, 200), ease(u)), 0.0


# assolo: posizione lungo il corridoio integrata dalla velocità (dipende dall'energia)
_ASSZ = {}


def ASS_Z(t):
    return float(np.interp(t, _ASSZ["t"], _ASSZ["z"]))


# (inizio, fine, scena, tavolozza, inquadrature, durata media, energia, cartello)
SECTIONS = [
    (0.0, 18.5, 0, "dusk", [sh_intro], 30, .3, ""),
    (18.5, 62.0, 0, "dusk", [sh_arcade, sh_portico, sh_lowglide, sh_crane, sh_orbitbust, sh_hightop, sh_shadow],
     3.4, .7, "I · LA PIAZZA"),
    (62.0, 92.0, 1, "day", [sh_p_orbit, sh_p_worm, sh_p_fly, sh_p_rise, sh_p_dolly, sh_p_top], 3.0, .8,
     "II · IL PALAZZO"),
    (92.0, 129.2, 2, "circo", [sh_c_orbit, sh_c_low, sh_c_arch, sh_c_face], 1.9, 1.2, "III · IL CIRCO"),
    (129.2, 157.0, 3, "mare", [sh_m_glide, sh_m_skim, sh_m_wide, sh_m_col, sh_m_track], 3.2, .8, "IV · IL MARE"),
    (157.0, 181.0, 1, "notte", [sh_p_fly, sh_p_orbit, sh_p_worm, sh_p_rise, sh_p_top], 1.7, 1.3, "V · LA NOTTE"),
    (181.0, 215.0, 4, "assolo", [sh_a_fly], 1.0, 1.8, "VI · L'ASSOLO"),
    (215.0, 235.0, 5, "rosso", [sh_mn_orbit, sh_mn_low, sh_mn_push, sh_mn_two, sh_mn_high], 3.0, .7,
     "VII · I MANICHINI"),
    (235.0, 246.0, 6, "finale", [sh_f_orbit, sh_f_low, sh_portico], 4.5, .5, "VIII · FINALE"),
    (246.0, 269.5, 6, "finale", [sh_f_garland, sh_f_orbit, sh_f_crane, sh_f_low, sh_arcade], 1.6, 1.3, ""),
    (269.5, 273.0, 6, "finale", [sh_f_orbit], 4, .3, ""),
    (273.0, 290.0, 6, "finale", [sh_f_garland, sh_f_orbit, sh_f_crane, sh_f_low, sh_arcade, sh_portico], 1.1, 1.8, ""),
    (290.0, 400.0, 6, "finale", [sh_end], 30, .3, ""),
]
SHOTS = []


def plan(duration):
    kicks = AUD.kick_frames / FPS
    shots, k = [], 0
    for si, (a, b, sc, pal, fns, L, en, lab) in enumerate(SECTIONS):
        if a >= duration:
            break
        b = min(b, duration)
        t = a
        while t < b - .3:
            target = t + L * (.7 + .6 * hrand(si, k, 5))
            cand = kicks[(kicks > target - .45) & (kicks < target + .45)]
            nt = float(cand[np.argmin(abs(cand - target))]) if len(cand) else target
            if nt > b - .7:
                nt = b
            fn = fns[(k + int(hrand(si, 3) * 7)) % len(fns)]
            shots.append(dict(t0=t, t1=nt, sec=si, fn=fn, r=hrand(si, k, 9), en=en))
            t = nt
            k += 1
    # velocità dell'assolo
    ts = np.arange(181, 216, 1 / FPS)
    sp = np.array([8 + 22 * AUD.at(AUD.rms, x) + 10 * AUD.at(AUD.kick, x) for x in ts])
    _ASSZ["t"] = ts
    _ASSZ["z"] = np.concatenate([[0], np.cumsum(sp[:-1] / FPS)])
    return shots


def shot_index(t):
    lo, hi = 0, len(SHOTS) - 1
    while lo < hi:
        m = (lo + hi + 1) // 2
        if SHOTS[m]["t0"] <= t:
            lo = m
        else:
            hi = m - 1
    return lo


def soft_gold(t):
    v = 0.0
    for a in (99.97, 164.76, 242.55, 258.03):
        v = max(v, sstep(a, a + 3, t) * (1 - sstep(a + 9, a + 12, t)))
    return v


def uniforms(sh, t):
    si = sh["sec"]
    a, b, sc, palname, fns, L, en, lab = SECTIONS[si]
    p = dict(PAL[palname])
    if si == 0:  # alba: il sole sorge dietro l'orizzonte
        k = sstep(0, 16, t)
        p["sun"] = norm((1., lerp(-.03, .15, k), .55))
        p["sunc"] = tuple(c * lerp(.15, 1, k) for c in p["sunc"])
        p["hor"] = tuple(c * lerp(.25, 1, k) for c in p["hor"])
        p["top"] = tuple(c * lerp(.3, 1, k) for c in p["top"])
        p["amb"] = tuple(c * lerp(.3, 1, k) for c in p["amb"])
    d = max(.3, sh["t1"] - sh["t0"])
    u = clamp((t - sh["t0"]) / d)
    ro, ta, roll = sh["fn"](u, sh["r"], t)
    kick = AUD.at(AUD.kick, t)
    rms = AUD.at(AUD.rms, t)
    pulse = AUD.at(AUD.pulse, t)
    # camera a mano + pugno di zoom sui colpi
    amp = (.03 + .10 * rms) * en
    ro = (ro[0] + amp * math.sin(t * 6.1), ro[1] + amp * math.sin(t * 7.3 + 1), ro[2] + amp * math.sin(t * 5.3 + 2))
    roll += .015 * en * math.sin(t * 2.3) + .02 * kick * en * (1 if hrand(int(t * 2)) > .5 else -1)
    fov = 1.55 * (1 + .09 * kick * min(en, 1.5))
    lights = 0.0
    spots = 0.0
    if sc == 2:
        lights, spots = 1.0, 1.0
    elif si == 5:
        lights, spots = 1.0, 1.0
    elif sc == 6:
        lights = lerp(.6, 1., sstep(245, 247, t))
        spots = sstep(245, 247, t) * (1 - sstep(269, 270, t)) + sstep(272.5, 273.5, t)
    crack = 0.0
    if sc == 5:
        crack = clamp((t - 215) / 15)
    elif sc == 6:
        crack = sstep(250, 266, t) * .8 + sstep(273, 280, t) * .2
    ft, fs = [-1.0] * 4, [0.0] * 4
    if sc == 6 and t > 246:
        kf = AUD.kick_frames / FPS
        rec = kf[(kf <= t) & (kf > t - 2.6) & (kf > 246)][-4:]
        for i, kt in enumerate(rec):
            ft[i] = float(t - kt); fs[i] = float(kt * 7.13 % 97)
    return dict(
        uRes=[RW, RH], uTime=t, uLocal=t - a, uScene=sc, uRo=list(ro), uTa=list(ta), uRoll=roll, uFov=fov,
        uKick=kick, uPulse=pulse, uRms=rms, uBass=AUD.at(AUD.bass, t), uBeat=float(AUD.at(AUD.count, t)),
        uNight=p["night"], uCrack=crack, uGold=soft_gold(t) if sc in (2, 6) else 0.0,
        uBend=sstep(80.9, 82.5, t) * (1 - sstep(85.5, 86.8, t)) if sc == 1 else 0.0,
        uGrass=sstep(75.6, 81, t) * (1 - sstep(90, 92, t)) if sc == 1 else 0.0,
        uLights=lights, uSpots=spots, uShip=t - 129.2,
        uSunDir=list(p["sun"]), uSunCol=list(p["sunc"]), uAmb=list(p["amb"]), uSkyTop=list(p["top"]),
        uSkyHor=list(p["hor"]), uFogCol=list(p["fog"]), uFogDen=p["den"], uFT=ft, uFS=fs)


# =============================================================================
#  ponte WebGL (un Chromium headless per processo)
# =============================================================================
HTML = """<html><body style="margin:0;background:#000"><canvas id=c></canvas><script>
const c=document.getElementById('c');
const gl=c.getContext('webgl2',{preserveDrawingBuffer:true,antialias:false});
const vs=`#version 300 es
in vec2 p;void main(){gl_Position=vec4(p,0,1);}`;
let pr=null, locs={}, buf=null;
function sh(t,s){const x=gl.createShader(t);gl.shaderSource(x,s);gl.compileShader(x);
 if(!gl.getShaderParameter(x,gl.COMPILE_STATUS))throw new Error(gl.getShaderInfoLog(x));return x;}
window.setup=(fs,w,h)=>{c.width=w;c.height=h;gl.viewport(0,0,w,h);
 pr=gl.createProgram();gl.attachShader(pr,sh(gl.VERTEX_SHADER,vs));gl.attachShader(pr,sh(gl.FRAGMENT_SHADER,fs));
 gl.linkProgram(pr);if(!gl.getProgramParameter(pr,gl.LINK_STATUS))throw new Error(gl.getProgramInfoLog(pr));
 gl.useProgram(pr);const b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);
 gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),gl.STATIC_DRAW);
 gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,2,gl.FLOAT,false,0,0);
 buf=new Uint8Array(w*h*4);return gl.getParameter(gl.VERSION);};
window.frame=(u)=>{for(const k in u){const v=u[k];
  if(!(k in locs)) locs[k]=gl.getUniformLocation(pr,(Array.isArray(v)&&v.length==4)?k+'[0]':k);
  const l=locs[k]; if(l===null) continue;
  if(k==='uScene') gl.uniform1i(l,v);
  else if(Array.isArray(v)){ if(v.length==2)gl.uniform2fv(l,v); else if(v.length==3)gl.uniform3fv(l,v); else gl.uniform1fv(l,v);}
  else gl.uniform1f(l,v);}
 gl.drawArrays(gl.TRIANGLES,0,3);
 gl.readPixels(0,0,c.width,c.height,gl.RGBA,gl.UNSIGNED_BYTE,buf);
 let s='';const ch=0x8000;for(let i=0;i<buf.length;i+=ch)s+=String.fromCharCode.apply(null,buf.subarray(i,i+ch));
 return btoa(s);};
</script></body></html>"""

_GL = {}


def gl_init():
    from playwright.sync_api import sync_playwright
    pw = sync_playwright().start()
    br = pw.chromium.launch(executable_path=CHROME, args=[
        "--headless=new", "--no-sandbox", "--use-gl=angle", "--use-angle=swiftshader",
        "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
    pg = br.new_page()
    pg.set_content(HTML)
    pg.evaluate("([fs,w,h])=>setup(fs,w,h)", [open(SHADER).read(), RW, RH])
    _GL.update(pw=pw, br=br, pg=pg)


def gl_render(u):
    if "pg" not in _GL:
        gl_init()
    s = _GL["pg"].evaluate("u=>frame(u)", u)
    a = np.frombuffer(base64.b64decode(s), np.uint8).reshape(RH, RW, 4)[::-1, :, :3]
    return a.astype(np.float32)


# =============================================================================
#  post-produzione
# =============================================================================
def bloom(a, strength):
    im = mv.to_img(a)
    small = im.resize((RW // 4, RH // 4), Image.BILINEAR)
    sa = np.asarray(small, np.float32)
    br = np.clip(sa - 150, 0, 255) * 1.6
    b1 = np.asarray(mv.to_img(br).filter(ImageFilter.GaussianBlur(5)), np.float32)
    b2 = np.asarray(mv.to_img(br).filter(ImageFilter.GaussianBlur(18)), np.float32)
    b = np.asarray(mv.to_img(b1 * .6 + b2 * .8).resize((RW, RH), Image.BILINEAR), np.float32)
    return a + b * strength


def chroma(a, px):
    if px < 1:
        return a
    o = a.copy()
    o[..., 0] = np.roll(a[..., 0], px, axis=1)
    o[..., 2] = np.roll(a[..., 2], -px, axis=1)
    return o


def luma_dissolve(prev, nxt, u):
    lum = nxt.mean(-1, keepdims=True) / 255.0
    m = np.clip((lum - (1.25 - u * 1.6)) / .25, 0, 1)
    m = np.maximum(m, u ** 3)
    return prev * (1 - m) + nxt * m


# =============================================================================
#  tipografia cinetica
# =============================================================================
def word_times(a, b, words):
    span = max(.4, (b - a) * .72)
    L = [len(w) + 2 for w in words]
    tot = float(sum(L))
    acc, out = 0.0, []
    for l in L:
        out.append(a + span * acc / tot)
        acc += l
    return out


def draw_lyrics(frame, t, cues):
    S = mv.SCALE
    d = ImageDraw.Draw(frame)
    OW, OH, BAR, CH = mv.OW, mv.OH, mv.BAR, mv.CH
    for ci, (a, b, s) in enumerate(cues):
        nxt = cues[ci + 1][0] if ci + 1 < len(cues) else 1e9
        end = min(b + .35, nxt)
        if not (a <= t <= end):
            continue
        fout = 1 - sstep(end - .3, end, t)
        words = s.split()
        wt = word_times(a, b, words)
        if s.strip().upper() == "NAME":
            f = font("Italiana-Regular.ttf", 150 * S)
            al = sstep(a, a + .12, t) * fout
            sc = 1 + .15 * (1 - sstep(a, a + .4, t))
            ff = font("Italiana-Regular.ttf", 150 * S * sc)
            mv.draw_text_center(d, "N A M E", ff, OW / 2, BAR + CH / 2, (255, 236, 200, int(255 * al)))
            continue
        chorus = "Achilles" in s and len(s) < 22
        if chorus:  # titolo gigante in campo
            f = font("Italiana-Regular.ttf", 84 * S)
            txt = s.upper().replace(",", "").replace(".", "").replace("’", "'")
            sp = (26 + 26 * (1 - sstep(a, a + 1.2, t))) * S
            widths = [d.textlength(ch, font=f) for ch in txt]
            total = sum(widths) + sp * (len(txt) - 1)
            x = OW / 2 - total / 2
            y = BAR + CH * .5
            for i, (ch, w_) in enumerate(zip(txt, widths)):
                lt = a + i * .035
                al = sstep(lt, lt + .25, t) * fout
                dy = (1 - sstep(lt, lt + .35, t)) * 30 * S
                if al > 0:
                    d.text((x + 3, y + dy + 3), ch, font=f, fill=(0, 0, 0, int(140 * al)), anchor="lm")
                    d.text((x, y + dy), ch, font=f, fill=(246, 206, 120, int(255 * al)), anchor="lm")
                x += w_ + sp
            continue
        f = font("CormorantGaramond-Italic.ttf", 38 * S, 500)
        while d.textlength(s, font=f) > OW - 120 * S and f.size > 18:
            f = font("CormorantGaramond-Italic.ttf", f.size - 2, 500)
        gap = d.textlength(" ", font=f)
        ws = [d.textlength(w, font=f) for w in words]
        total = sum(ws) + gap * (len(words) - 1)
        x = OW / 2 - total / 2
        y = OH - BAR / 2
        gold = "Achilles" in s or "gold" in s
        for w, w_, t0 in zip(words, ws, wt):
            al = sstep(t0, t0 + .22, t) * fout
            dy = (1 - sstep(t0, t0 + .3, t)) * 12 * S
            if al > 0:
                col = (240, 200, 110) if gold else (246, 236, 214)
                d.text((x + 2, y + dy + 2), w, font=f, fill=(0, 0, 0, int(150 * al)), anchor="lm")
                d.text((x, y + dy), w, font=f, fill=col + (int(255 * al),), anchor="lm")
            x += w_ + gap


def draw_labels(frame, t):
    S = mv.SCALE
    d = ImageDraw.Draw(frame)
    for (a, b, sc, pal, fns, L, en, lab) in SECTIONS:
        if lab and a <= t < a + 4:
            al = sstep(a + .2, a + 1, t) * (1 - sstep(a + 3, a + 4, t))
            f = font("Italiana-Regular.ttf", 18 * S)
            x = 42 * S
            for ch in lab:
                d.text((x, mv.BAR / 2), ch, font=f, fill=(226, 200, 150, int(230 * al)), anchor="lm")
                x += d.textlength(ch, font=f) + 4 * S


def draw_title(frame, t):
    S = mv.SCALE
    d = ImageDraw.Draw(frame)
    OW, BAR, CH = mv.OW, mv.BAR, mv.CH
    cy = BAR + CH * .42
    if 3 < t < 17:
        txt = "MY ACHILLES' HEEL"
        f = font("Italiana-Regular.ttf", 84 * S)
        fade = 1 - sstep(13.5, 16.5, t)
        sp = (18 + 40 * (1 - sstep(3, 12, t))) * S
        widths = [d.textlength(ch, font=f) for ch in txt]
        total = sum(widths) + sp * (len(txt) - 1)
        x = OW / 2 - total / 2
        for i, (ch, w_) in enumerate(zip(txt, widths)):
            lt = 3.5 + i * .22
            al = sstep(lt, lt + 1.2, t) * fade
            if al > 0:
                d.text((x + 3, cy + 3), ch, font=f, fill=(0, 0, 0, int(120 * al)), anchor="lm")
                d.text((x, cy), ch, font=f, fill=(248, 236, 210, int(255 * al)), anchor="lm")
            x += w_ + sp
        b = sstep(8, 10, t) * fade
        f2 = font("CormorantGaramond-Italic.ttf", 30 * S, 400)
        mv.draw_text_center(d, "un sogno metafisico", f2, OW / 2, cy + 70 * S, (232, 212, 172, int(255 * b)))
        w = 260 * S * sstep(7, 10, t) * fade
        d.line([(OW / 2 - w, cy + 44 * S), (OW / 2 + w, cy + 44 * S)], fill=(200, 46, 38, int(255 * fade)),
               width=max(1, int(2 * S)))
    end0 = mv.DURATION - 4.0
    if t > end0:
        a = sstep(end0, end0 + 1.5, t)
        f = font("CormorantGaramond-Italic.ttf", 130 * S, 500)
        mv.draw_text_center(d, "Fine", f, OW / 2, BAR + CH / 2, (248, 236, 210, int(255 * a)))


# =============================================================================
#  frame
# =============================================================================
def render_frame(fi):
    t = fi / FPS
    i = shot_index(t)
    sh = SHOTS[i]
    a = gl_render(uniforms(sh, t))
    # dissolvenza "luminosa" ai cambi di mondo; taglio netto dentro la stessa scena
    if i > 0:
        prev = SHOTS[i - 1]
        if SECTIONS[prev["sec"]][2] != SECTIONS[sh["sec"]][2] and t - sh["t0"] < .9:
            pa = gl_render(uniforms(prev, t))
            a = luma_dissolve(pa, a, ease((t - sh["t0"]) / .9))
        elif sh["en"] > 1.1 and t - sh["t0"] < .1:
            a = a + 90 * (1 - (t - sh["t0"]) / .1)
    kick = AUD.at(AUD.kick, t)
    a = bloom(a, .32 + .45 * kick * sh["en"])
    if t < 17:  # velatura scura dietro il titolo
        y = np.arange(RH)[:, None, None] / RH
        a *= 1 - .45 * np.exp(-((y - .42) / .16) ** 2) * sstep(3, 5, t) * (1 - sstep(13.5, 16.5, t))
    a = chroma(a, int(round(4 * kick * min(sh["en"], 1.6))))
    for a_, b_, s_ in mv.CUES:
        if s_.strip().upper() == "NAME" and a_ <= t <= b_ + .5:
            a = a * .35 + np.array([90, 8, 12], np.float32)
    if t < 2.5:
        a *= sstep(.2, 2.5, t)
    if t > mv.DURATION - 5:
        a *= 1 - sstep(mv.DURATION - 5, mv.DURATION - 3, t)
    if (RW, RH) != (OWc, CHc):
        a = np.asarray(mv.to_img(a).resize((OWc, CHc), Image.BICUBIC), np.float32)
    a = mv.grade(a, fi)
    content = mv.to_img(a)
    if mv.SCALE != 1.0:
        content = content.resize((mv.OW, mv.CH), Image.BICUBIC)
    frame = Image.new("RGBA", (mv.OW, mv.OH), (0, 0, 0, 255))
    frame.paste(content.convert("RGBA"), (0, mv.BAR))
    draw_title(frame, t)
    draw_labels(frame, t)
    draw_lyrics(frame, t, mv.CUES)
    return np.asarray(frame.convert("RGB")).tobytes()


def main():
    global AUD, SHOTS
    ap = argparse.ArgumentParser()
    ap.add_argument("audio")
    ap.add_argument("-o", "--out", default=os.path.join(HERE, "my_achilles_heel_v3.mp4"))
    ap.add_argument("--srt", default=None)
    ap.add_argument("--hd", action="store_true")
    ap.add_argument("--stills", default=None)
    ap.add_argument("--start", type=float, default=0)
    ap.add_argument("--end", type=float, default=None)
    ap.add_argument("--workers", type=int, default=os.cpu_count())
    args = ap.parse_args()
    if args.hd:
        mv.SCALE = 1.5; mv.OW, mv.OH, mv.CH = 1920, 1080, 816; mv.BAR = (mv.OH - mv.CH) // 2
    mv.DURATION = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                        "csv=p=0", args.audio], capture_output=True, text=True).stdout.strip())
    n = int(mv.DURATION * FPS)
    AUD = mv.AUD = mv.Audio(args.audio, n)
    mv.CUES = mv.load_lyrics(args.audio, args.srt)
    SHOTS = plan(mv.DURATION)
    print(len(SHOTS), "inquadrature")
    srt_out = os.path.splitext(args.out)[0] + ".srt"
    mv.write_srt(mv.CUES, srt_out)
    if args.stills:
        os.makedirs(os.path.join(HERE, "stills3"), exist_ok=True)
        for s in args.stills.split(","):
            t0 = time.time()
            buf = render_frame(int(float(s) * FPS))
            Image.frombytes("RGB", (mv.OW, mv.OH), buf).save(os.path.join(HERE, "stills3", f"s_{float(s):06.1f}.png"))
            print(s, f"{time.time() - t0:.2f}s")
        return
    f0 = int(args.start * FPS); f1 = min(n, int((args.end or mv.DURATION) * FPS))
    tmp = os.path.splitext(args.out)[0] + "_tmp.mp4"
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s",
                            f"{mv.OW}x{mv.OH}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium",
                            "-crf", "22", "-pix_fmt", "yuv420p", "-tune", "film", tmp], stdin=subprocess.PIPE)
    t_start = time.time()
    with Pool(args.workers) as pool:
        for i, buf in enumerate(pool.imap(render_frame, range(f0, f1), chunksize=6)):
            enc.stdin.write(buf)
            if i % 240 == 0:
                el = time.time() - t_start
                print(f"  {(f0 + i) / FPS:6.1f}s  ETA {el / (i + 1) * (f1 - f0 - i) / 60:5.1f} min", flush=True)
    enc.stdin.close(); enc.wait()
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", tmp, "-ss", str(args.start), "-t", str((f1 - f0) / FPS),
                    "-i", args.audio, "-i", srt_out, "-map", "0:v", "-map", "1:a:0", "-map", "2:s", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "256k", "-c:s", "mov_text", "-movflags", "+faststart", args.out], check=True)
    os.remove(tmp)
    print("fatto:", args.out)


if __name__ == "__main__":
    main()
