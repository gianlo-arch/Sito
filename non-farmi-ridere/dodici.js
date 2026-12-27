// Dodici: spicchi, finestre, ore, tasti, mesi. Un solo corpo con dodici cellule che cambia forma.
const { PI, sin, cos, abs, max, min, hypot, atan2 } = Math, TAU = PI * 2, mix = (a, b, k) => a + (b - a) * k;
const NC = 144, NK = 28, R = 4.6;
const GIALLO = '#ffc21a', PANNA = '#ffe3a2', SCURO = '#000000';

function liscia(P, passi = 10) {                         // stessa curva morbida delle figure, come spezzata
  const n = P.length, at = i => P[(i + n) % n], o = [], k = 0.17;
  for (let i = 0; i < n; i++) { const a = at(i - 1), b = at(i), c = at(i + 1), d = at(i + 2), p1 = b[2] ? b : [b[0] + (c[0] - a[0]) * k, b[1] + (c[1] - a[1]) * k], p2 = c[2] ? c : [c[0] - (d[0] - b[0]) * k, c[1] - (d[1] - b[1]) * k];
    for (let j = 0; j < passi; j++) { const u = j / passi, v = 1 - u; o.push([v * v * v * b[0] + 3 * v * v * u * p1[0] + 3 * v * u * u * p2[0] + u * u * u * c[0], v * v * v * b[1] + 3 * v * v * u * p1[1] + 3 * v * u * u * p2[1] + u * u * u * c[1]]); } }
  return o;
}
export function passo(P, n, chiusa = true) {             // n punti a distanza uguale, in senso antiorario, dal punto piu' alto
  let Q = P.slice(); if (chiusa) { let a = 0; Q.forEach((p, i) => { const q = Q[(i + 1) % Q.length]; a += p[0] * q[1] - q[0] * p[1]; }); if (a < 0) Q.reverse();
    let m = 0; Q.forEach((p, i) => { if (p[1] - abs(p[0]) * 0.02 > Q[m][1] - abs(Q[m][0]) * 0.02) m = i; }); Q = [...Q.slice(m), ...Q.slice(0, m)]; Q.push(Q[0]); }
  const d = [0]; for (let i = 1; i < Q.length; i++) d.push(d[i - 1] + hypot(Q[i][0] - Q[i - 1][0], Q[i][1] - Q[i - 1][1]));
  const L = d[d.length - 1] || 1e-6, o = []; let j = 0; for (let i = 0; i < n; i++) { const t = L * i / (chiusa ? n : n - 1); while (j < d.length - 2 && d[j + 1] < t) j++; const u = (t - d[j]) / (d[j + 1] - d[j] || 1e-9); o.push([mix(Q[j][0], Q[j + 1][0], u), mix(Q[j][1], Q[j + 1][1], u)]); }
  return o;
}
const giro = (n, f) => Array.from({ length: n }, (_, i) => f(i / n * TAU)), arco = (r, a0, a1, n = 24) => Array.from({ length: n + 1 }, (_, i) => { const a = mix(a0, a1, i / n); return [sin(a) * r, cos(a) * r]; });
const cella = (P, c = GIALLO) => ({ p: passo(P, NK), c }), niente = (x = 0, y = 0.3, c = GIALLO) => ({ p: Array.from({ length: NK }, () => [x, y]), c });
const spicchio = (a, w, r0, r1, X = 0, Y = 0, c = GIALLO) => cella([[X + sin(a) * r0, Y + cos(a) * r0], ...arco(r1, a - w / 2 + 0.02, a + w / 2 - 0.02, 8).map(([x, y]) => [X + x, Y + y])], c);
const rett = (x, y, w, h, c) => cella([[x - w / 2, y], [x + w / 2, y], [x + w / 2, y + h], [x - w / 2, y + h]], c);
const arcata = (x, y, w, h, c = PANNA) => cella([[x - w / 2, y], [x + w / 2, y], ...Array.from({ length: 9 }, (_, i) => [x + cos(i / 8 * PI) * w / 2, y + h - w / 2 + sin(i / 8 * PI) * w / 2])], c);
const F = {
  ruota: () => ({ c: giro(NC, a => [sin(a) * R, cos(a) * R]), k: Array.from({ length: 12 }, (_, i) => spicchio((i + 0.5) * TAU / 12, TAU / 12 - 0.055, R * 0.15, R * 0.79)), a: arco(R * 0.915, 0, TAU, 60), an: 1 }),
  mezza: () => ({ c: [...arco(R, -PI / 2, PI / 2, 60), [R, -0.12], [R * 0.5, -0.02], [0, -0.14], [-R * 0.5, -0.02], [-R, -0.12]], k: Array.from({ length: 12 }, (_, i) => i < 6 ? spicchio(-PI / 2 + (i + 0.5) * PI / 6, PI / 6 - 0.055, R * 0.15, R * 0.79) : niente()), a: arco(R * 0.915, -PI / 2 + 0.03, PI / 2 - 0.03, 60), an: 1 }),
  cappotto: () => ({ c: liscia([[-2.55, -3.95, 1], [-3.05, 2.45], [-3.15, 3.53], [-2.71, 3.95], [-0.9, 4.11], [0, 4.15], [0.9, 4.11], [2.71, 3.95], [3.15, 3.53], [3.05, 2.45], [2.55, -3.95, 1], [0, -4.01]]), k: Array.from({ length: 12 }, (_, i) => arcata(((i % 3) - 1) * 1.66 * mix(0.94, 1.06, (i / 3 | 0) / 3), -3.17 + (i / 3 | 0) * 1.72, 0.80, 1.12)) }),
  citta: () => ({ c: [[-4.6, -3.95], [-4.6, 0.6], [-3.3, 0.6], [-3.3, 2.4], [-2.6, 3.3], [-1.9, 2.4], [-1.9, -0.4], [-1.2, -0.4], [-1.2, 4.0], [-0.15, 4.0], [-0.15, 5.0], [0.1, 5.0], [0.1, 4.0], [1.0, 4.0], [1.0, 1.2], [1.9, 1.9], [2.8, 1.2], [2.8, 2.9], [4.4, 2.9], [4.4, -3.95]], k: [[-4, -2.6], [-4, -0.8], [-2.6, -2.8], [-2.6, -0.9], [-2.6, 1.0], [-0.1, -2.9], [-0.1, -1.0], [-0.1, 0.9], [-0.1, 2.6], [1.9, -2.2], [3.6, -1.4], [3.6, 0.8]].map(([x, y]) => arcata(x, y, 0.74, 1.05)) }),
  treno: () => ({ c: liscia([[-9.4, -2.0, 1], [-9.4, 1.55], [-9.0, 1.95], [-3.4, 1.95, 1], [-3.4, 1.35, 1], [-2.6, 1.35, 1], [-2.6, 1.95, 1], [2.9, 1.95, 1], [3.1, 2.5, 1], [6.2, 2.5, 1], [6.2, 1.45, 1], [8.9, 1.30], [9.5, 0.6], [9.6, -0.8], [10.6, -2.0, 1]]), k: Array.from({ length: 12 }, (_, i) => arcata(-8.7 + i * 0.98 + (i > 5 ? 0.42 : 0) + (i > 10 ? 1.5 : 0) + (i > 9 ? 0.4 : 0), -0.75, 0.66, 1.55)) }),
  fiore: () => ({ c: giro(NC * 2, a => { const r = R * (0.80 + 0.26 * abs(cos(a * 6))); return [sin(a) * r, cos(a) * r]; }), k: Array.from({ length: 12 }, (_, i) => { const a = i * TAU / 12, X = sin(a) * R * 0.62, Y = cos(a) * R * 0.62; return cella(giro(30, q => { const u = cos(q) * 1.28, v = sin(q) * 0.52; return [X + sin(a) * u + cos(a) * v, Y + cos(a) * u - sin(a) * v]; }), i % 2 ? '#ff9f1a' : GIALLO); }) }),
  farfalla: () => ({ c: liscia([[0, 1.5], [1.0, 3.2], [3.4, 5.0], [5.6, 4.0], [5.4, 1.2], [2.6, -0.1], [4.6, -1.6], [4.0, -4.0], [1.9, -3.7], [0.35, -1.2], [0, -2.2], [-0.35, -1.2], [-1.9, -3.7], [-4.0, -4.0], [-4.6, -1.6], [-2.6, -0.1], [-5.4, 1.2], [-5.6, 4.0], [-3.4, 5.0], [-1.0, 3.2]]), k: Array.from({ length: 12 }, (_, i) => { const d = i < 6 ? 1 : -1, j = i % 6; return j < 3 ? spicchio(d * (0.62 + j * 0.42), 0.34, 1.1, 4.9 - abs(j - 1) * 0.35, d * 0.25, 0.3) : spicchio(d * (2.02 + (j - 3) * 0.38), 0.30, 0.9, 3.9 - abs(j - 4) * 0.3, d * 0.25, 0, '#ff9f1a'); }) }),
  tastiera: () => ({ c: [[-4.9, -3.0], [4.9, -3.0], [4.9, 3.0], [-4.9, 3.0]], k: [...Array.from({ length: 7 }, (_, i) => rett(-3.9 + i * 1.3, -2.6, 1.14, 5.1, PANNA)), ...[0, 1, 3, 4, 5].map(i => rett(-3.25 + i * 1.3, -0.5, 0.74, 3.05, SCURO))] }),
  limone: () => ({ c: liscia([[0, 5.3], [0.55, 4.5], [2.5, 3.2], [3.5, 0.3], [2.6, -2.9], [0.6, -4.2], [0, -4.9], [-0.6, -4.2], [-2.6, -2.9], [-3.5, 0.3], [-2.5, 3.2], [-0.55, 4.5]]), k: Array.from({ length: 12 }, (_, i) => { const a = i * 2.4, r = 0.75 * Math.sqrt(i + 0.6); return cella(giro(12, q => [sin(a) * r + cos(q) * 0.10, cos(a) * r * 1.25 + sin(q) * 0.10]), '#ffe88a'); }), corpo: '#ffc21a' }),
  orologio: () => ({ c: giro(NC, a => [sin(a) * R, cos(a) * R]), k: Array.from({ length: 12 }, (_, i) => { const a = i * TAU / 12, l = i % 3 ? 0.42 : 0.80; return cella([[-0.15, 0], [0.15, 0], [0.15, l], [-0.15, l]].map(([x, y]) => [cos(a) * x + sin(a) * (R * 0.83 - l + y), -sin(a) * x + cos(a) * (R * 0.83 - l + y)]), PANNA); }) }),
  ventaglio: () => { const N = 12; return { c: [[0, -3.2], ...arco(8.2, -1.05, 1.05, 40).map(([x, y], i) => [x, y - 3.4 + 0.16 * (i % 2)])], k: Array.from({ length: N }, (_, i) => spicchio(-1.05 + (i + 0.5) * 2.1 / N, 2.1 / N - 0.03, 2.6, 7.6, 0, -3.4, i % 2 ? GIALLO : PANNA)) }; },
};
const memo = {};
export function forma(n) {
  if (memo[n]) return memo[n]; const f = F[n](), c = passo(f.c, NC), ys = c.map(p => p[1]);
  return memo[n] = { c, k: f.k, a: f.a || arco(R * 0.9, -PI / 2, PI / 2, 60), an: f.an || 0, corpo: f.corpo || SCURO, croce: ['cappotto', 'citta', 'treno'].includes(n) ? 1 : 0, polpa: ['ruota', 'mezza'].includes(n) ? 1 : 0, alto: max(...ys), basso: min(...ys) };
}
const rgb = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)), col = (a, b, k) => { const x = rgb(a), y = rgb(b); return `rgb(${x.map((v, i) => Math.round(mix(v, y[i], k))).join()})`; };
const traccia = (g, P, Q, k, chiudi) => { g.beginPath(); P.forEach((p, i) => { const x = mix(p[0], Q[i][0], k), y = mix(p[1], Q[i][1], k); i ? g.lineTo(x, y) : g.moveTo(x, y); }); if (chiudi) g.closePath(); };

// il corpo, a meta' strada tra due forme. luci: 12 valori 0..1
export function corpo(g, da, a, k, { luci = null, tinta = SCURO } = {}) {
  const A = forma(da), B = forma(a), kk = min(1.12, max(-0.12, k)), kc = min(1, max(0, k));
  const base = c => c === SCURO && tinta[0] === '#' && tinta.length === 7 ? tinta : c; g.fillStyle = col(base(A.corpo), base(B.corpo), kc); g.lineJoin = 'round'; traccia(g, A.c, B.c, kk, true); g.fill();
  const an = mix(A.an, B.an, kc); if (an > 0.02 && (!luci || max(...luci) > 0.02)) { g.globalAlpha = an * (luci ? min(1, max(...luci)) : 1); g.strokeStyle = '#ffe9a6'; g.lineWidth = R * 0.05; traccia(g, A.a, B.a, kk, false); g.stroke(); }
  for (let i = 0; i < 12; i++) { const L = luci ? luci[i] : 1; if (L < 0.01) continue; g.globalAlpha = L; const c = col(base(A.k[i].c), base(B.k[i].c), kc); g.fillStyle = g.strokeStyle = c; g.lineWidth = 0.16; traccia(g, A.k[i].p, B.k[i].p, kk, true); g.fill(); if (mix(A.polpa, B.polpa, kc) > 0.5) g.stroke();
    const cr = mix(A.croce, B.croce, kc), po = mix(A.polpa, B.polpa, kc), q = A.k[i].p.map((p, j) => [mix(p[0], B.k[i].p[j][0], kk), mix(p[1], B.k[i].p[j][1], kk)]), xs = q.map(p => p[0]), ys = q.map(p => p[1]), x0 = min(...xs), x1 = max(...xs), y0 = min(...ys), y1 = max(...ys);
    if (cr > 0.5 && x1 - x0 > 0.2) { g.fillStyle = tinta; g.fillRect((x0 + x1) / 2 - 0.05, y0, 0.10, y1 - y0); g.fillRect(x0, y0 + (y1 - y0) * 0.52, x1 - x0, 0.10); }
    if (po > 0.5 && x1 - x0 > 0.2) { const mx = q.reduce((s, p) => s + p[0], 0) / NK, my = q.reduce((s, p) => s + p[1], 0) / NK, r = hypot(mx, my) || 1, ux = mx / r, uy = my / r; g.strokeStyle = '#fff0a0'; g.lineWidth = 0.13; g.lineCap = 'round'; g.globalAlpha = L * (po - 0.5) * 1.5; for (const d of [-0.13, 0, 0.13]) { const c = cos(d), n = sin(d), vx = ux * c - uy * n, vy = ux * n + uy * c; g.beginPath(); g.moveTo(vx * R * 0.40, vy * R * 0.40); g.lineTo(vx * R * (0.70 - abs(d) * 0.4), vy * R * (0.70 - abs(d) * 0.4)); g.stroke(); } } }
  g.globalAlpha = 1; return { alto: mix(A.alto, B.alto, kk), basso: mix(A.basso, B.basso, kk) };
}
export function lancette(g, h, m, c = PANNA) { g.strokeStyle = c; g.lineCap = 'round'; for (const [a, l, w] of [[h, 2.1, 0.42], [m, 3.1, 0.26]]) { g.lineWidth = w; g.beginPath(); g.moveTo(0, 0); g.lineTo(sin(a) * l, cos(a) * l); g.stroke(); } }

// il cappello che vola via: da cappello a uccello
const CAPPELLO = () => liscia([[-0.80, 0.0], [-0.48, 0.04, 1], [-0.44, 0.34], [-0.27, 0.50], [-0.02, 0.43], [0.24, 0.47], [0.40, 0.26], [0.46, 0.03, 1], [0.82, -0.04], [0.45, -0.07], [0, -0.05], [-0.42, -0.05]]);
const UCCELLO = () => liscia([[1.08, 0.15, 1], [0.82, 0.35], [0.52, 0.33], [0.20, 0.20], [-0.40, 0.14], [-1.30, 0.36, 1], [-1.12, 0.10], [-1.26, -0.10, 1], [-0.62, -0.14], [-0.10, -0.30], [0.45, -0.20], [0.80, 0.03]]);
const ala_ = (g, b, k, d) => { const y = 0.06, h = b * k, p = 1.35 * k; g.beginPath(); traccia(g, ...Array(2).fill(liscia([[0.36 + d, y + 0.10 * k], [0.26 + d - 0.10 * p, y + 0.85 * h], [-0.10 + d - 0.42 * p, y + 1.50 * h, 1], [-0.20 + d - 0.22 * p, y + 0.95 * h], [-0.48 + d - 0.30 * p, y + 0.90 * h, 1], [-0.36 + d - 0.08 * p, y + 0.40 * h], [-0.34 + d, y - 0.04]])), 0, true); g.fill(); };
export function cappelloUccello(g, k, ala) { k = min(1, max(0, k)); g.fillStyle = '#000'; traccia(g, passo(CAPPELLO(), 90), passo(UCCELLO(), 90), k, true); g.fill(); if (k > 0.05) { ala_(g, ala, k, 0.05); ala_(g, ala * 0.82 + 0.12, k * 0.92, 0.34); } }
