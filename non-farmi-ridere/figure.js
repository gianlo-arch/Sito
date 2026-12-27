// Ombre e persone, disegnate con curve. Unita': metri, y verso l'alto.
import { corpo, forma, lancette, cappelloUccello } from './dodici.js';
const { PI, sin, cos, abs, max, min, floor } = Math, TAU = PI * 2;
const mix = (a, b, k) => a + (b - a) * k;
const rot = (p, c, a) => { const x = p[0] - c[0], y = p[1] - c[1]; return [c[0] + x * cos(a) - y * sin(a), c[1] + x * sin(a) + y * cos(a)]; };

// curva morbida per punti; il terzo valore 1 = spigolo vivo
export function curva(g, P, chiudi = true) {
  const n = P.length, at = i => P[chiudi ? (i + n) % n : max(0, min(n - 1, i))];
  g.moveTo(P[0][0], P[0][1]);
  for (let i = 0; i < (chiudi ? n : n - 1); i++) {
    const a = at(i - 1), b = at(i), c = at(i + 1), d = at(i + 2), k = 0.17;
    const t1 = b[2] ? [0, 0] : [(c[0] - a[0]) * k, (c[1] - a[1]) * k], t2 = c[2] ? [0, 0] : [(d[0] - b[0]) * k, (d[1] - b[1]) * k];
    g.bezierCurveTo(b[0] + t1[0], b[1] + t1[1], c[0] - t2[0], c[1] - t2[1], c[0], c[1]);
  }
  if (chiudi) g.closePath();
}

// profilo del volto rivolto a +x, alto circa 1. bocca 0..1 = quanto ride, sorriso -1..1
function profilo(g, lei, bocca, sorriso) {
  const perno = [-0.02, 0.36], j = -bocca * 0.27, J = (x, y, s) => [...rot([x, y], perno, j), s];
  const su = 0.012 * sorriso + 0.03 * bocca, ax = mix(0.385, 0.17, bocca), ay = mix(0.291, 0.300, bocca) + su;      // angolo della bocca
  const mento = lei ? [J(0.10, -0.06), J(0.25, 0.005), J(0.350, 0.030), J(0.415, 0.075), J(0.428, 0.130), J(0.412, 0.180), J(0.414, 0.206), J(0.452, 0.236), J(0.456, 0.264), J(0.424, 0.286, 1)]
    : [J(0.12, -0.08), J(0.28, -0.035), J(0.385, -0.010), J(0.462, 0.045), J(0.470, 0.115), J(0.430, 0.175), J(0.430, 0.200), J(0.455, 0.226), J(0.458, 0.256), J(0.425, 0.282, 1)];
  const alto = lei ? [[0.432, 0.296 + su * 0.6, 1], [0.474, 0.318 + su * 0.5], [0.468, 0.345], [0.440, 0.378], [0.450, 0.400], [0.492, 0.408], [0.540, 0.432], [0.546, 0.462], [0.505, 0.525], [0.466, 0.595], [0.440, 0.655], [0.446, 0.700], [0.468, 0.755], [0.466, 0.840]]
    : [[0.430, 0.292 + su * 0.6, 1], [0.468, 0.310 + su * 0.5], [0.462, 0.332], [0.448, 0.372], [0.462, 0.392], [0.520, 0.392], [0.590, 0.416], [0.602, 0.452], [0.570, 0.520], [0.522, 0.590], [0.462, 0.650], [0.462, 0.690], [0.500, 0.735], [0.482, 0.840]];
  const P = [[0.10, -0.55], ...mento, [ax, ay, 1], ...alto, [0.345, 0.985], [0.08, 1.075], [-0.22, 1.02], [-0.42, 0.80], [-0.42, 0.52], [-0.30, 0.28], [-0.235, 0.02], [-0.25, -0.55]];
  g.beginPath(); curva(g, P); g.fill();
}

function testa(g, lei, o) {                          // origine: base del collo
  g.save(); g.rotate(-(o.incl || 0)); g.translate(0, 0.30);
  profilo(g, lei, o.bocca, o.sorriso);
  if (lei) {
    g.beginPath(); g.ellipse(-0.47, 0.99, 0.235, 0.205, 0.5, 0, TAU); g.fill();                     // chignon
    g.beginPath(); curva(g, [[0.35, 0.93], [0.08, 1.13], [-0.30, 1.07], [-0.52, 0.76], [-0.45, 0.42], [-0.30, 0.42], [-0.16, 0.78]]); g.fill();
    g.lineCap = 'round'; g.lineWidth = 0.022;                                                       // ciglia
    const c = o.ride > 0.5 ? 0.035 : -0.030;
    for (const [dx, dy] of [[0.115, 0.0], [0.100, 0.034], [0.080, 0.060]]) { g.beginPath(); g.moveTo(0.425, 0.640); g.quadraticCurveTo(0.49, 0.630 + c, 0.425 + dx, 0.640 + c * 1.6 + dy); g.stroke(); }
    g.beginPath(); g.moveTo(-0.05, 0.34); g.lineTo(-0.05 + sin(o.t * 5) * 0.02, 0.20); g.lineWidth = 0.014; g.stroke();
    g.beginPath(); g.ellipse(-0.05 + sin(o.t * 5) * 0.03, 0.13, 0.055, 0.075, 0, 0, TAU); g.fill();   // orecchino
  } else if (!o.nudo) {                                                                            // cappello
    g.save(); g.translate(0.02, 0.86); g.rotate(-0.10 + (o.salto || 0) * 0.25); g.translate(0, (o.salto || 0) * 0.30);
    g.beginPath(); curva(g, [[-0.78, 0.01], [-0.40, 0.045], [0.35, 0.03], [0.80, -0.045], [0.45, -0.05], [-0.35, -0.03]]); g.fill();
    g.beginPath(); curva(g, [[-0.46, 0.0, 1], [-0.44, 0.34], [-0.27, 0.50], [-0.02, 0.43], [0.24, 0.47], [0.40, 0.26], [0.44, 0.0, 1]]); g.fill(); g.restore();
  }
  g.restore();
}

function gamba(g, hx, hy, fx, fy, piega, w0, w1) {
  const dx = fx - hx, dy = fy - hy, L = Math.hypot(dx, dy) || 1, nx = -dy / L, ny = dx / L, kx = (hx + fx) / 2 + nx * piega, ky = (hy + fy) / 2 + ny * piega;
  g.beginPath(); g.moveTo(hx + nx * w0, hy + ny * w0); g.quadraticCurveTo(kx + nx * w0 * 1.0, ky + ny * w0, fx + nx * w1, fy + ny * w1);
  g.lineTo(fx - nx * w1, fy - ny * w1); g.quadraticCurveTo(kx - nx * w0 * 0.8, ky - ny * w0 * 0.8, hx - nx * w0, hy - ny * w0); g.closePath(); g.fill();
}
function scarpa(g, x, y, a, s, tacco) {
  g.save(); g.translate(x, y); g.rotate(a); g.scale(s, s);
  g.beginPath(); curva(g, tacco ? [[-0.17, 0.33], [0.05, 0.34], [0.22, 0.16], [0.78, 0.0, 1], [0.24, 0.0], [0.02, 0.13], [-0.13, 0.20], [-0.17, 0.0, 1], [-0.22, 0.0, 1], [-0.25, 0.22]]
    : [[-0.24, 0.30], [0.12, 0.30], [0.36, 0.17], [0.80, 0.07], [0.84, 0.0, 1], [-0.26, 0.0, 1]]); g.fill(); g.restore();
}

// Le persone vere: piccole, serie, di spalle
export function persona(g, lei, o) {
  const { x, y = 0, h = 1.72, passo = 0, verso = 1, t = 0, piega = 0, gira = 0, eta = 0 } = o, k = h / 1.72 * (1 - 0.07 * eta), mescola = (p, q) => { const f = c => [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16)), a = f(p), b = f(q); return `rgb(${a.map((v, i) => Math.round(mix(v, b[i], eta))).join()})`; };
  g.save(); g.translate(x, y); g.scale(k * verso, k); g.transform(1, 0, piega + 0.10 * eta, 1, 0, 0);
  const S = c => { g.fillStyle = g.strokeStyle = c; }, a = passo ? sin(passo * PI) * 0.20 : 0, u = passo ? 0.05 : 0;
  const pelle = '#d99a72', ombra = '#a8613f';
  if (lei) {
    const w = 0.03 * sin(t * 2.1), w2 = 0.05 * sin(t * 1.7 + 1);
    S(pelle); gamba(g, -0.075, 0.62, -0.085 + a, 0.06, 0.012, 0.050, 0.026); S(ombra); gamba(g, 0.075, 0.62, 0.085 - a, 0.06, -0.012, 0.050, 0.026);
    S('#c8261c'); for (const q of [-0.085 + a, 0.085 - a]) { g.beginPath(); g.ellipse(q, 0.035, 0.042, 0.045, 0, 0, TAU); g.fill(); }
    S('#1f45bd'); g.beginPath(); curva(g, [[-0.125, 1.36], [-0.105, 1.14], [-0.115, 1.03], [-0.20, 0.78], [-0.285 + w, 0.50, 1], [-0.10 + w, 0.475], [0.08 + w2, 0.49], [0.30 + w2, 0.505, 1], [0.205, 0.78], [0.115, 1.03], [0.105, 1.14], [0.125, 1.36], [0.05, 1.33], [-0.05, 1.33]]); g.fill();
    S('#16318f'); g.beginPath(); curva(g, [[0.03, 1.33], [0.02, 1.03], [0.07, 0.75], [0.12 + w2, 0.485, 1], [0.30 + w2, 0.505, 1], [0.205, 0.78], [0.115, 1.03], [0.105, 1.14], [0.125, 1.36]]); g.fill();
    S('#ffd02a'); for (const [q, r, z] of [[-0.05, 1.22, 1], [0.055, 1.12, .9], [-0.075, 0.94, 1.1], [0.05, 0.90, 1.1], [-0.15, 0.76, 1.2], [-0.01, 0.72, 1.2], [0.13, 0.74, 1.1], [-0.19, 0.59, 1.2], [-0.05, 0.56, 1.2], [0.10, 0.59, 1.2], [0.225, 0.575, 1.1]]) { g.beginPath(); g.ellipse(q + w * (1.2 - r), r, 0.030 * z, 0.022 * z, q * 9, 0, TAU); g.fill(); }
    S(pelle); g.beginPath(); curva(g, [[-0.150, 1.385], [-0.185, 1.30], [-0.205, 1.08], [-0.190, 0.86], [-0.160, 0.86], [-0.162, 1.08], [-0.120, 1.30]]); g.fill();
    S(ombra); g.beginPath(); curva(g, [[0.150, 1.385], [0.185, 1.30], [0.205, 1.08], [0.190, 0.86], [0.160, 0.86], [0.162, 1.08], [0.120, 1.30]]); g.fill();
    S(pelle); g.beginPath(); curva(g, [[-0.155, 1.375], [-0.05, 1.425], [-0.040, 1.50], [0.040, 1.50], [0.05, 1.425], [0.155, 1.375], [0.09, 1.325], [-0.09, 1.325]]); g.fill();
    S(mescola('#2a1512', '#efeae2')); g.beginPath(); g.ellipse(0.012 * gira, 1.575, 0.088, 0.112, 0, 0, TAU); g.fill(); g.beginPath(); g.ellipse(-0.02 * gira, 1.685, 0.060, 0.050, 0, 0, TAU); g.fill();
    S(mescola('#5a2d20', '#ffffff')); g.beginPath(); g.ellipse(-0.035, 1.60, 0.022, 0.065, 0.25, 0, TAU); g.fill();
  } else {
    S('#d9cdb4'); gamba(g, -0.085, 0.88, -0.095 + a, 0.05 + u, 0.0, 0.085, 0.060); S('#a99f92'); gamba(g, 0.085, 0.88, 0.095 - a, 0.05, 0.0, 0.085, 0.060);
    S('#3a2018'); for (const q of [-0.095 + a, 0.095 - a]) { g.beginPath(); g.ellipse(q, 0.03, 0.058, 0.040, 0, 0, TAU); g.fill(); }
    S('#efe3ca'); g.beginPath(); curva(g, [[-0.225, 1.42], [-0.245, 1.25], [-0.185, 1.05], [-0.205, 0.79, 1], [0, 0.775], [0.205, 0.79, 1], [0.185, 1.05], [0.245, 1.25], [0.225, 1.42], [0.07, 1.50], [-0.07, 1.50]]); g.fill();
    S('#b9ad9c'); g.beginPath(); curva(g, [[0.02, 1.49], [0.03, 1.10], [0.02, 0.78, 1], [0.205, 0.79, 1], [0.185, 1.05], [0.245, 1.25], [0.225, 1.42], [0.07, 1.50]]); g.fill();
    S('#efe3ca'); g.beginPath(); curva(g, [[-0.215, 1.43], [-0.275, 1.30], [-0.285 - a * 0.3, 1.05], [-0.265 - a * 0.5, 0.82], [-0.215 - a * 0.5, 0.82], [-0.215, 1.05], [-0.185, 1.28]]); g.fill();
    S('#b9ad9c'); g.beginPath(); curva(g, [[0.215, 1.43], [0.275, 1.30], [0.285 + a * 0.3, 1.05], [0.265 + a * 0.5, 0.82], [0.215 + a * 0.5, 0.82], [0.215, 1.05], [0.185, 1.28]]); g.fill();
    S(ombra); g.beginPath(); g.ellipse(-0.24 - a * 0.5, 0.79, 0.030, 0.042, 0, 0, TAU); g.ellipse(0.24 + a * 0.5, 0.79, 0.030, 0.042, 0, 0, TAU); g.fill();
    S('#8d5537'); g.beginPath(); g.ellipse(0, 1.55, 0.060, 0.085, 0, 0, TAU); g.fill(); S(mescola('#20130f', '#f1ece4')); g.beginPath(); g.ellipse(0, 1.625, 0.086, 0.080, 0, 0, TAU); g.fill();
    if (eta > 0.3) { S('#5b2d1a'); g.lineWidth = 0.030; g.lineCap = 'round'; g.beginPath(); g.moveTo(0.36, 0.02); g.lineTo(0.36, 0.80); g.quadraticCurveTo(0.36, 0.90, 0.26, 0.86); g.stroke(); }
    S('#e3cfa0'); g.beginPath(); g.ellipse(0, 1.675, 0.170, 0.030, 0, 0, TAU); g.fill(); g.beginPath(); curva(g, [[-0.095, 1.68, 1], [-0.085, 1.775], [0, 1.80], [0.085, 1.775], [0.095, 1.68, 1]]); g.fill(); S('#7a1c22'); g.fillRect(-0.093, 1.685, 0.186, 0.022);
  }
  g.restore();
}

// Le stesse persone viste dal cielo
export function personaAlto(g, lei, o) {
  const { x, y = 0, k = 1.5, t = 0 } = o; g.save(); g.translate(x, y); g.scale(k, k);
  const C = (c, a, b, r, r2 = r, an = 0) => { g.fillStyle = c; g.beginPath(); g.ellipse(a, b, r, r2, an, 0, TAU); g.fill(); };
  if (lei) {
    C('#16318f', 0, 0, 0.50 + 0.02 * sin(t * 3)); C('#2a55d6', -0.04, 0.05, 0.43);
    for (let i = 0; i < 11; i++) C('#ffd02a', cos(i * 0.571 + 0.2) * 0.36, sin(i * 0.571 + 0.2) * 0.36, 0.055, 0.038, i);
    C('#a8613f', 0, 0.02, 0.23, 0.12); C('#2a1512', 0, 0.02, 0.125); C('#5a2d20', -0.02, -0.07, 0.07);
  } else { C('#b9ad9c', 0, 0, 0.33, 0.19); C('#f4e9d2', -0.03, 0.03, 0.31, 0.16); C('#caa96b', 0, 0, 0.25); C('#ecd9a8', -0.02, 0.02, 0.23); C('#7a1c22', 0, 0, 0.135); C('#f2e2b6', -0.01, 0.01, 0.115); }
  g.restore();
}
export function albero(g, x, y, r) {
  const C = (c, a, b, q) => { g.fillStyle = c; g.beginPath(); g.arc(x + a * r, y + b * r, q * r, 0, TAU); g.fill(); };
  C('#0e4a3c', 0, 0, 1); C('#1c7550', -0.14, 0.16, 0.76); C('#4aa35c', -0.28, 0.30, 0.42); for (let i = 0; i < 7; i++) C('#ffd21c', cos(i * 0.9 + x) * 0.58, sin(i * 0.9 + x) * 0.58, 0.15);
}
// ---- La creatura: testa e gambe restano, il corpo diventa qualunque cosa
const misure = o => { const A = forma(o.da), B = forma(o.a ?? o.da), k = min(1.1, max(-0.1, o.k ?? 0)); return [mix(A.alto, B.alto, k), mix(A.basso, B.basso, k)]; };
const base = (lei, o) => { const [alto, basso] = misure(o), y0 = (lei ? 3.7 : 2.7) + 0.3 * (o.e || 0) + (o.su || 0) - basso; return { y0, alto, basso }; };
export function creatura(g, lei, o) {
  o = { da: lei ? 'mezza' : 'cappotto', ...o }; const { x, y = 0, s = 1, ang = 0, verso = lei ? 1 : -1, a = o.da, k = 0, luci = null, ride = 0, e = 0, bocca = 0, sorriso = 0, incl = 0, t = 0, calcio = 0, passo = 0, giro = 0, testaK = 1, gambeK = 1, corpoSi = 1, piega = 0, salto = 0, nudo = 0, ore = null, sx = 1, sy = 1, tinta = '#000' } = o, { y0, alto, basso } = base(lei, o);
  g.save(); g.translate(x, y); g.rotate(ang); g.scale(s, s); g.transform(1, 0, piega, 1, 0, 0); g.fillStyle = g.strokeStyle = tinta;
  const orlo = y0 + basso + 0.35, al = lei ? 0.55 : 0.85, w = lei ? 0.27 : 0.60, w1 = lei ? 0.10 : 0.40;
  if (gambeK > 0.02) { g.save(); g.translate(0, orlo); g.scale(1, gambeK); g.translate(0, -orlo); g.scale(verso, 1); const p = passo ? sin(passo * PI) * 1.1 : 0, u1 = passo ? max(0, cos(passo * PI)) * 0.5 : 0, u2 = passo ? max(0, -cos(passo * PI)) * 0.5 : 0, fx = al + calcio * 2.3 - p, fy = calcio * 1.55 + u2;
    gamba(g, -al, orlo, -al + p, 0.28 + u1, 0.12 + 0.2 * e, w, w1); scarpa(g, -al + p, u1, 0, lei ? 0.86 : 1.15, lei); gamba(g, al, orlo, fx, fy + 0.28, -0.12 - 0.35 * calcio - 0.2 * e, w, w1); scarpa(g, fx, fy, calcio * 0.75, lei ? 0.86 : 1.15, lei); g.restore(); }
  if (testaK > 0.02) { g.save(); g.translate(0, y0 + alto - 0.1); g.scale(verso * testaK, testaK); g.beginPath();
    if (lei) curva(g, [[-1.05, -0.45, 1], [-0.60, 0.05], [-0.49, 0.42], [-0.47, 0.72, 1], [0.185, 0.72, 1], [0.215, 0.40], [0.36, 0.05], [0.95, -0.45, 1]]); else curva(g, [[-0.95, -0.25, 1], [-0.52, 0.62, 1], [0.55, 0.50, 1], [1.05, -0.25, 1]]);
    g.fill(); g.translate(0.02, lei ? 0.48 : 0.22); g.scale(1.95, 1.95); testa(g, lei, { bocca, sorriso, ride, t, incl: incl - 0.33 * ride - 0.10 * e, salto, nudo }); g.restore(); }
  if (corpoSi) { g.save(); g.translate(0, y0); g.scale(sx * (1 + 0.03 * e), sy * (1 + 0.03 * e)); g.rotate(giro); corpo(g, o.da, a, k, { luci, tinta }); if (ore) lancette(g, ...ore); g.restore(); }
  g.restore();
}
export function puntoTesta(chi, o, punto = [0.80, 1.16]) {   // un punto del volto in coordinate del muro
  const lei = chi === 'lei'; o = { da: lei ? 'mezza' : 'cappotto', ...o }; const { y0, alto } = base(lei, o), v = o.verso ?? (lei ? 1 : -1), s = o.s ?? 1;
  const p = rot(punto, [0, 0], -((o.incl || 0) - 0.33 * (o.ride || 0) - 0.10 * (o.e || 0))), q = rot([(p[0] + 0.02) * v * s, (y0 + alto - 0.1 + (lei ? 0.48 : 0.22) + p[1]) * s], [0, 0], o.ang || 0); return [o.x + q[0], (o.y || 0) + q[1]];
}
export function mani(g, { x1, x2, y = 0, h = 1.72, k = 1 }) {   // si prendono per mano
  if (k < 0.01) return; const m = (x1 + x2) / 2, u = h / 1.72; g.lineCap = 'round'; g.lineJoin = 'round';
  for (const [x, d, c, w] of [[x1, 1, '#d99a72', 0.048], [x2, -1, '#efe3ca', 0.085]]) { g.strokeStyle = c; g.lineWidth = w * u; g.beginPath(); g.moveTo(x + d * 0.17 * u, y + 1.32 * u); g.quadraticCurveTo(x + d * 0.30 * u, y + mix(1.0, 1.02, k) * u, mix(x + d * 0.22 * u, m, k), y + mix(0.84, 0.86, k) * u); g.stroke(); }
  g.fillStyle = '#a8613f'; g.beginPath(); g.arc(m, y + 0.86 * u, 0.05 * u * k, 0, TAU); g.fill();
}
// ---- Due profili che si trattengono: il vuoto in mezzo e' un vaso
export function vaso(g, { y, vicino, e = 0, trema = 0, bocca = 0 }) {
  const gr = g.createRadialGradient(0, y + 1, 0.5, 0, y + 1, 15); gr.addColorStop(0, '#ffe04a'); gr.addColorStop(0.5, '#ffc21a'); gr.addColorStop(1, '#ff9a1f'); g.fillStyle = gr; g.fillRect(-16, y - 18, 32, 36);
  for (const d of [1, -1]) { g.save(); g.translate(-d * (6.35 + vicino / 2) + trema * d, y - 9.6 + trema * 0.6); g.scale(11 * d, 11); g.fillStyle = g.strokeStyle = '#000'; testa(g, d > 0, { bocca, sorriso: -0.8 + 1.6 * e, ride: 0, t: 0, incl: 0, nudo: 1 });
    g.beginPath(); curva(g, [[-1.6, -0.6, 1], [-1.6, 0.18, 1], [-0.62, 0.10], [-0.30, 0.42, 1], [0.13, 0.30, 1], [0.16, 0.10], [0.40, -0.06], [0.52, -0.6, 1]]); g.fill(); g.restore(); }
}
// ---- L'occhio
export function occhio(g, { y, ap, giro = 0, t = 0, lontano = 0, gx = 0, gy = 0, goccia = 0, pelle = '#7d3c9e' }) {
  g.save(); g.translate(0, y); g.fillStyle = pelle; g.fillRect(-20, -20, 40, 40);
  const W = 7.4, n = 40, su = x => ap * 4.3 * max(0, 1 - (x / W) ** 2) ** 0.85 - 0.5 * (1 - ap) * (1 - (x / W) ** 2), giu = x => -(0.55 + 2.5 * ap) * max(0, 1 - (x / W) ** 2) ** 0.95 * mix(0.35, 1, ap) - 0.5 * (1 - ap) * (1 - (x / W) ** 2);
  const X = i => mix(-W, W, i / n), giro_ = () => { g.beginPath(); for (let i = 0; i <= n; i++) g.lineTo(X(i), su(X(i))); for (let i = n; i >= 0; i--) g.lineTo(X(i), min(su(X(i)), giu(X(i)))); g.closePath(); };
  g.save(); giro_(); g.fillStyle = '#ffe6a8'; g.fill(); g.clip(); g.translate(gx, 0.35 + gy); g.save(); g.scale(0.80, 0.80); g.rotate(giro); corpo(g, 'ruota', 'ruota', 0); g.restore();
  g.fillStyle = '#000'; g.beginPath(); g.arc(0, 0, 1.75, 0, TAU); g.fill();
  const h = mix(2.5, 0.35, lontano); g.fillStyle = '#ff9a3c'; g.beginPath(); g.ellipse(0, -0.85, 1.35, 0.42, 0, 0, TAU); g.fill(); persona(g, false, { x: 0.10, y: mix(-1.35, -0.72, lontano), h, passo: t * 2.15, t });
  g.fillStyle = '#ffe9b0'; g.beginPath(); g.ellipse(-0.95, 1.15, 0.42, 0.30, 0.5, 0, TAU); g.fill(); g.restore();
  g.strokeStyle = g.fillStyle = '#000'; g.lineCap = 'round'; g.lineJoin = 'round'; g.lineWidth = 0.62; g.beginPath(); for (let i = 0; i <= n; i++) g.lineTo(X(i), su(X(i))); g.stroke(); g.lineWidth = 0.20; g.beginPath(); for (let i = 0; i <= n; i++) g.lineTo(X(i), min(su(X(i)), giu(X(i)))); g.stroke();
  for (let i = 0; i < 13; i++) { const u = -0.92 + i * 0.155, px = u * W, py = su(px), a = u * 0.95, l = 2.3 - 1.0 * abs(u), sg = mix(-0.75, 1, ap); g.beginPath(); g.moveTo(px - 0.16, py); g.quadraticCurveTo(px + sin(a) * l * 0.5, py + sg * l * 0.42, px + sin(a) * l * 1.35, py + sg * cos(a) * l + 0.25 * sg); g.quadraticCurveTo(px + sin(a) * l * 0.5 + 0.2, py + sg * l * 0.36, px + 0.16, py); g.fill(); }
  g.lineWidth = 0.95; g.beginPath(); g.moveTo(-7.6, 5.9 + ap * 0.8); g.quadraticCurveTo(-1, 9.6 + ap * 0.9, 8.4, 5.6 + ap * 0.6); g.stroke();
  if (goccia > 0) { const r = 0.95 * min(1, goccia * 2.2), c = max(0, goccia - 0.45), yy = giu(3.2) - 0.5 - 26 * c * c; g.fillStyle = '#ffc414'; g.beginPath(); g.moveTo(3.2, yy + r * 2.4); g.bezierCurveTo(3.2 + r * .5, yy + r * 1.2, 3.2 + r, yy + r * .6, 3.2 + r, yy); g.arc(3.2, yy, r, 0, PI, true); g.bezierCurveTo(3.2 - r, yy + r * .6, 3.2 - r * .5, yy + r * 1.2, 3.2, yy + r * 2.4); g.fill(); }
  g.restore();
}
// ---- Cent'anni: dentro il suo cappotto c'e' un altro muro, con altre due persone, piu' vecchie
const ERE = [['#f47a4e', '#5f7fd8', '#2243b4'], ['#ee8fa2', '#3f9f80', '#14685f'], ['#ffb23e', '#8d55bd', '#5a1f7a'], ['#5f86dd', '#22348c', '#0d1650'], ['#e2556a', '#7a58c0', '#35197a'], ['#74c4b0', '#e2803f', '#9c2f2a'], ['#f3a08c', '#4a6ad0', '#26377c'], ['#ffc21a', '#2c49b8', '#1a2a80']];
const PORTA = { x: 3.1, y: 7.9, w: 4.0, h: 5.0 }, RAP = PORTA.w / 18, FX = PORTA.x / (1 - RAP), FY = PORTA.y / (1 - RAP);
export function cento(g, { y, z, e, t, persone = 0 }) {          // z = quanti quadri abbiamo attraversato
  const j0 = max(0, floor(z)), ln = Math.log(1 / RAP);
  for (let j = j0; j <= j0 + 3; j++) {
    const [muro, erba, omb] = ERE[j % ERE.length], sc = Math.exp(ln * (z - j)); g.save(); g.translate(FX, y + FY); g.scale(sc, sc); g.translate(-FX, -FY);
    if (j > j0) { const a = 9, b = 22.5; g.beginPath(); g.moveTo(-a, 0); g.lineTo(a, 0); g.lineTo(a, b - a); g.arc(0, b - a, a, 0, PI); g.closePath(); g.clip(); }
    const eta = min(1, j / 5); if (persone) { if (sc > 0.10) { persona(g, true, { x: -1.35, y: 1.35, h: 3.5, t, eta }); persona(g, false, { x: 0.35, y: 1.35, h: 3.7, t, eta }); } g.restore(); continue; }
    g.fillStyle = muro; g.fillRect(-14, -6, 28, 36); g.fillStyle = erba; g.beginPath(); g.moveTo(-14, -8); for (let i = 0; i <= 60; i++) { const x = -14 + i * 28 / 60; g.lineTo(x, 3.0 + 0.35 * sin(x * 3.1 + t * 3) + 0.25 * (i % 2)); } g.lineTo(14, -8); g.fill();
    const ee = e; creatura(g, true, { x: -4.7, y: 2.6, s: 0.86, ride: 1, e: ee, bocca: 0.5 + 0.5 * ee, sorriso: 1, tinta: omb, t, luci: null, calcio: 0.5 * ee, da: 'mezza' });
    creatura(g, false, { x: PORTA.x, y: 2.6, s: 1.15, ride: 1, e: 0, bocca: 0.5 + 0.5 * ee, sorriso: 1, tinta: omb, t, luci: Array(12).fill(0), salto: ee * 0.6 });
    g.restore();
  }
}
export function busto(g, h) { g.beginPath(); curva(g, [[-1.0, -0.4, 1], [-0.62, h * 0.35], [-0.95, h * 0.72], [-0.52, h * 0.92], [-0.46, h + 0.5, 1], [0.20, h + 0.5, 1], [0.26, h * 0.93], [0.78, h * 0.74], [0.50, h * 0.35], [1.0, -0.4, 1]]); g.fill(); }
export { corpo, testa, cappelloUccello };
