"""S06, the title: one ray of sun, five plates, one faint."""
from scene1 import *
_DRY = {}                                                                             # plates already laid: colour, and how much of it is polished
BASE, TX, TH, FALL = 618., 1373.5, 430., 2.08                                          # the line everything stands on; the cypress: where, how tall, when it is touched by the light
def _tree(x, by, h, deg=0.):
    """The cypress as a tile; tipped, it never sinks below the line it stands on."""
    u = np.linspace(0, 1, 60); r = h * .092 * np.sin(np.pi * u ** .62) ** .9; q = np.vstack([np.c_[r, -u * h], np.c_[-r, -u * h][::-1]]); a = math.radians(deg); q = q @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]]); d = -q[:, 1].max(); return q + [x, by + d], d
def _row(s, x0, x1, size, gaps):
    """Capitals justified between x0 and x1; gaps = extra air after a letter. Returns (letter, centre) one by one."""
    from PIL import ImageFont
    f = ImageFont.truetype(DIDOT, 200); w = [f.getlength(c) * size / 200 if c != "|" else 84. for c in s]; g = np.array([gaps.get(i, 1.) for i in range(len(s) - 1)] + [0.]); k = (x1 - x0 - sum(w)) / g.sum(); x = x0; out = []
    for c, a, b in zip(s, w, g): out.append((c, x + a / 2)); x += a + b * k
    return out
def _write(T, row, base, size): m = T.new(); [np.maximum(m, letters(T, c, x, base - .335 * size, size), out=m) for c, x in row if c != "|"]; return m
def _plate(T, i, red, grn, lin):
    gl = T.new(.16)
    def let(m, col, g=1.): nonlocal gl; inlay(T, m, col); gl = gl * (1 - m) + g * m
    if i == 0: gesso(T); let(letters(T, "L", 572, 442, 1050), red()); let(letters(T, "E", 1470, 442, 1050), red())
    elif i == 1: T.im[:] = grn(); gl[:] = .8; let(_write(T, _row("CONDO", 104, 1944, 500, {}), 428, 500), lin()); let(_write(T, _row("GLIANZE", 104, 1944, 385, {}), 764, 385), lin())
    elif i == 2:
        T.im[:] = red(); gl[:] = .8; x0, x1, n = 124., 1180., 9; let(poly(T, [(-20, BASE), (W + 20, BASE), (W + 20, H + 20), (-20, H + 20)]), lin()); p = 46.; w = (x1 - x0 - p) / n; m = poly(T, [(x0, 372), (x1, 372), (x1, BASE + 2), (x0, BASE + 2)])
        for j in range(n): a = x0 + p + j * w; m = m * (1 - poly(T, [(a, 440), (a + w - p, 440), (a + w - p, BASE), (a, BASE)]))
        let(m, lin())
    else:
        gesso(T); let(_write(T, _row("LE CONDOGL|ANZE", 124, 1924, 176, {1: .5, 2: .5, 9: 1.0, 10: 1.0}), BASE, 176), red()); let(poly(T, [(124, BASE + 26), (1924, BASE + 26), (1924, BASE + 33), (124, BASE + 33)]), red())
        for a, b, c, d in ((40, 36, 2008, 46), (40, 812, 2008, 822), (40, 36, 50, 822), (1998, 36, 2008, 822)): let(poly(T, [(a, b), (c, b), (c, d), (a, d)]), grn())
    return T.im.copy(), gl
@shot("S06", vig=.6)
def S06(T, t, f):
    """One bar of sun crosses all the plates without caring for the cuts. When it reaches the cypress that is the I of the title, the cypress does what the lady in the car is paid for: it faints."""
    c = [.5, 1.0, 1.5, 2.458]; i = sum(t >= q - .001 for q in c); flat(T); p = 2 if i == 4 else i; k = (p, T.im.shape)
    red, grn, lin = lambda: marble(T, *PORPHYRY, 84), lambda: marble(T, *SERPENT, 88), lambda: ramp(.79 + .02 * T.n(3, 3, 82), LINEN)
    if k not in _DRY: _DRY[k] = _plate(T, p, red, grn, lin)
    T.im[:] = _DRY[k][0]; gl = _DRY[k][1]
    if i >= 2:
        q = max(0., t - FALL); deg = min(97., .232 * (math.exp(q * 12) - 1)) if t < 2.59 else key(t, (2.583, 97), (2.625, 92.5), (2.667, 96.5), (2.708, 97)); up = _tree(TX, BASE + 2, TH)[0]; Q, dy = _tree(TX, BASE + 2, TH, deg)
        if deg > .05:                                                                 # the seat it leaves empty, and the shadow of a stone that has come loose
            m = poly(T, up); s = poly(T, up + [7, 9], 5.); T.im *= (1 - m * (.40 + .34 * (1 - s)))[..., None]; e = min(1., deg / 12); T.im *= (1 - .42 * e * poly(T, Q + [10 * e, 8 * e], 6.))[..., None]
        L = still(T, "S06tree", lambda U: inlay(U, poly(U, up), marble(U, *SERPENT, 88) * (1.12 - .42 * sm(-16, 26, U.yx()[1] - TX))[..., None])); put(T, L, turn((TX, BASE + 2), deg, 1., (0, dy))); gl = np.maximum(gl, poly(T, Q))
    y, x = T.yx(); u = x + (y - 429) * .32 - (150 + 560 * t); g = (sm(-190, -150, u) * sm(150, 110, u) * (.22 + .85 * gl))[..., None] * hexc("fff0cc"); T.im[:] = T.im * (1 + g * (1 - .92 * T.im))
