// I due Pierrot: uno scheletro che corre, calcolato qui, e il costume che lo segue in ritardo, scolpito in pierrot.glsl.js
const { PI, sin, cos, exp, hypot, max, min, floor, acos, sqrt } = Math, G = PI / 180, TAU = PI * 2;
export const GIUNTI = 24;
const piu = (a, b, k = 1) => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k], meno = (a, b) => piu(a, b, -1), per = (a, k) => a.map(x => x * k), dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const un = a => per(a, 1 / (hypot(...a) || 1)), vet = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], mix = (a, b, k) => a + (b - a) * k, mix3 = (a, b, k) => a.map((x, i) => mix(x, b[i], k));
export const V = { piu, meno, per, dot, un, vet, mix3 };
// angoli misurati di una corsa e di un passo, ogni decimo di ciclo, dal momento in cui il piede tocca terra
const CO = { an: [38, 31, 13, -9, -25, -14, 14, 44, 60, 54], gi: [20, 42, 38, 24, 18, 58, 104, 116, 84, 34], ca: [-6, 16, 20, 2, -28, -24, -10, -2, 0, -2] };
const PA = { an: [24, 20, 11, 2, -8, -14, -4, 14, 27, 27], gi: [4, 15, 15, 8, 6, 20, 48, 62, 40, 8], ca: [0, -4, 4, 8, 10, -10, -16, -4, 2, 2] };
const giro = (a, f) => { const x = (f - floor(f)) * 10, i = floor(x), k = x - i, g = j => a[((i + j) % 10 + 10) % 10], p0 = g(-1), p1 = g(0), p2 = g(1), p3 = g(2); return p1 + .5 * k * (p2 - p0 + k * (2 * p0 - 5 * p1 + 4 * p2 - p3 + k * (3 * (p1 - p2) + p3 - p0))); };
const CS = .53, ST = .53, PI_ = .19, BR = .31, AV = .30, COLLO = .56;
const gamba = (an, x, f, c, amp) => { const a = giro(PA.an, f) * (1 - c) + giro(CO.an, f) * c, g = giro(PA.gi, f) * (1 - c) + giro(CO.gi, f) * c, k = giro(PA.ca, f) * (1 - c) + giro(CO.ca, f) * c, t = a * amp * G, s = t - g * mix(.35, 1, amp) * G, b = s + PI / 2 + k * amp * G, gn = piu(an, [x * .012, -cos(t), sin(t)], CS), ca = piu(gn, [0, -cos(s), sin(s)], ST); return [gn, ca, piu(ca, [x * .05, -cos(b), sin(b)], PI_)]; };
// quanto sta alto il bacino: dal piede a terra, piu' il volo tra un passo e l'altro
const alt = {}; const quota = (f, c, amp, volo) => { const k = [c, amp, volo].map(x => x.toFixed(2)).join(); const T = alt[k] ??= (() => { const N = 40, h = []; for (let i = 0; i < N; i++) { const q = i / N; let m = 9; for (const o of [0, .5]) { const [, a, p] = gamba([0, 0, 0], 0, q + o, c, amp); m = min(m, a[1] - .05, p[1] - .035); } const s = (q * 2) % 1; h.push(-m + (s > .70 ? volo * sin(PI * (s - .70) / .30) : 0)); } const F = []; for (const n of [0, 2, 4]) { let a = 0, b = 0; h.forEach((x, i) => { a += x * cos(TAU * n * i / N); b += x * sin(TAU * n * i / N); }); F.push([n, a / N * (n ? 2 : 1), b / N * 2]); } return F; })(); return T.reduce((s, [n, a, b]) => s + a * cos(TAU * n * f) + b * sin(TAU * n * f), 0); };
const due = (a, m, l1, l2, polo) => { let d = meno(m, a), l = hypot(...d); const L = min(l, (l1 + l2) * .995); d = un(d); const x = (L * L + l1 * l1 - l2 * l2) / (2 * L), y = sqrt(max(0, l1 * l1 - x * x)); let p = piu(polo, d, -dot(polo, d)); p = un(p); return [piu(piu(a, d, x), p, y), piu(a, d, L)]; };
// o: pos, dir, su, s (scala), f (fase del ciclo), c (0 passo, 1 corsa), amp, volo, piega (gradi in avanti), lato (gradi di fianco), ali (braccia al vento), manoS/manoD e piedeS/piedeD (punti nel mondo), guarda (direzione nel mondo), vento (nel mondo), testa
export function posa(o) {
  const Y = un(o.su || [0, 1, 0]), Z0 = o.dir || [0, 0, 1], Z = un(piu(Z0, Y, -dot(Z0, Y))), X = vet(Y, Z), s = o.s ?? 1, pos = o.pos || [0, 0, 0], M = p => piu(piu(piu(pos, X, p[0] * s), Y, p[1] * s), Z, p[2] * s), I = p => { const q = meno(p, pos); return [dot(q, X) / s, dot(q, Y) / s, dot(q, Z) / s]; }, Id = v => [dot(v, X), dot(v, Y), dot(v, Z)];
  const c = o.c ?? 1, amp = o.amp ?? 1, volo = o.volo ?? .16, al = o.ali ?? 0;
  const corpo = f => {
    const h = o.alto ?? quota(f, c, amp, volo * amp), osc = cos(TAU * (f + .5 - .83)), l = (o.piega ?? mix(3, 15, c)) * G, la = (o.lato || 0) * G, tw = osc * mix(5, 13, c) * G * amp + (o.gira || 0) * G;
    const P = [.02 * osc, h, 0], sp = un([sin(la), cos(l) * cos(la), sin(l) * cos(la)]), pt = piu(P, sp, .36), n = piu(P, sp, COLLO), sx = [cos(tw), sin(la) * -.6, sin(-tw) * -1], S = piu(piu(n, sx, .165), sp, -.055), D = piu(piu(n, sx, -.165), sp, -.055);
    const ps = -osc * 7 * G * amp, bx = [cos(ps), 0, -sin(ps) * -1], aS = piu(P, bx, .085), aD = piu(P, bx, -.085), gS = gamba(aS, 1, f, c, amp), gD = gamba(aD, -1, f + .5, c, amp);
    const br = (a, x, q) => { const w = cos(TAU * (q - .83)), an = (mix(2, -4, c) + w * mix(20, 56, c) * amp - al * 78) * G, fl = mix(mix(16, 56 + 26 * w, c), 12 + 10 * w, al) * G, ap = mix(.16, .55, al) + (o.apre || 0), e = piu(a, un([x * ap, -cos(an), sin(an)]), BR), m = piu(e, un([x * (ap * .5 - .16 * c * (1 - al)), -cos(an + fl), sin(an + fl)]), AV); return [e, m]; };
    let bS = br(S, 1, f + .5), bD = br(D, -1, f);
    if (o.manoS) { const m = I(o.manoS), b = due(S, m, BR, AV, [.5, -.8, -.4]), k = o.kS ?? 1; bS = [mix3(bS[0], b[0], k), mix3(bS[1], b[1], k)]; } if (o.manoD) { const m = I(o.manoD), b = due(D, m, BR, AV, [-.5, -.8, -.4]), k = o.kD ?? 1; bD = [mix3(bD[0], b[0], k), mix3(bD[1], b[1], k)]; }
    if (o.piedeS) { const [g, a] = due(aS, I(o.piedeS), CS, ST, [.1, .1, 1]); gS[0] = g; gS[1] = a; gS[2] = piu(a, o.punta || [.03, -.02, .19]); } if (o.piedeD) { const [g, a] = due(aD, I(o.piedeD), CS, ST, [-.1, .1, 1]); gD[0] = g; gD[1] = a; gD[2] = piu(a, o.punta || [-.03, -.02, .19]); }
    return { P, pt, n, sp, S, D, aS, aD, gS, gD, bS, bD, X: un(sx) };
  };
  const f = o.f || 0, a = corpo(f), b = corpo(f - .10), v = o.vento ? Id(o.vento) : [0, 0, -.55 * c * amp];
  const manica = (e, m, m1) => piu(m, un(piu(piu(piu(per(un(meno(m, e)), .75), meno(m1, m), 2.2), v, .8), [0, -.75, 0])), .27);
  const g = o.guarda ? un(Id(o.guarda)) : un(piu([0, -.05, 1], a.sp, .02)), t = piu(piu(a.n, a.sp, .145), g, .035), lb = meno(b.P, a.P), orlo = piu(piu(piu(a.P, a.sp, -.20), v, .13), lb, 1.0), pn = un(piu(piu(un(piu(a.sp, g, -.28)), v, .42), meno(b.n, a.n), 2.5)), punta = piu(t, pn, .40);
  const q = [a.P, a.pt, a.n, t, a.S, a.bS[0], a.bS[1], manica(a.bS[0], a.bS[1], b.bS[1]), a.D, a.bD[0], a.bD[1], manica(a.bD[0], a.bD[1], b.bD[1]), a.aS, ...a.gS, a.aD, ...a.gD, orlo], r = q.map(M);
  r.push(piu(r[3], piu(piu(per(X, g[0]), Y, g[1]), Z, g[2])), M(punta), piu(M([0, 0, 0]), piu(piu(per(X, a.X[0]), Y, a.X[1]), Z, a.X[2])).map((x, i) => x - M([0, 0, 0])[i]));
  return { j: r, s, riso: o.riso || 0 };
}
export const impacca = (l, n) => { const v = new Float32Array(n * GIUNTI * 3), f = new Float32Array(n * 4); l.forEach((p, i) => { if (!p) return; p.j.forEach((x, k) => v.set(x, (i * GIUNTI + k) * 3)); f.set([p.s, p.chi ?? i, 1, p.riso || 0], i * 4); }); return { v, f }; };
