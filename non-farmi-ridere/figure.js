// Ombre e persone, disegnate con curve. Unita': metri, y verso l'alto.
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
  } else {                                                                                         // cappello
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

// LEI: l'abito e' mezza fetta di limone; con apre = 1 diventa la ruota intera
export function ombraLei(g, o) {
  const { x, s = 1, y = 0, t = 0, ride = 0, e = 0, bocca = 0, sorriso = 0, apre = 0, giro = 0, luci = [], R = 4.6, calcio = 0, verso = 1, piega = 0, incl = 0, soloAbito = 0, ang = 0, piedi = 0, passoLargo = 1 } = o;
  const hem = 3.7 + 0.34 * e, A = mix(PI, TAU, apre), N = 12, w = TAU / N, Rr = R * (1 + 0.03 * e);
  g.save(); g.translate(x, y); g.rotate(ang); g.scale(s * verso, s); g.transform(1, 0, piega, 1, 0, 0);
  g.fillStyle = g.strokeStyle = '#000';
  if (soloAbito < 1) {
    g.globalAlpha = 1 - soloAbito;
    const k = 0.5 + 0.18 * sin(t * 2), fx = 0.62 * passoLargo + calcio * 2.3, fy = piedi + calcio * 1.55;
    gamba(g, -0.55, hem + 0.3, -0.62 * passoLargo, piedi + 0.30, 0.10 + 0.25 * e, 0.27, 0.10); scarpa(g, -0.60 * passoLargo, piedi, 0, 0.86, 1);
    gamba(g, 0.55, hem + 0.3, fx, fy + 0.30, -0.12 - 0.35 * calcio - 0.25 * e, 0.27, 0.10); scarpa(g, fx + 0.02, fy, calcio * 0.75, 0.86, 1);
    g.beginPath(); curva(g, [[-1.05, hem + Rr - 0.30, 1], [-0.60, hem + Rr + 0.10], [-0.49, hem + Rr + 0.42], [-0.47, hem + Rr + 0.62, 1], [0.185, hem + Rr + 0.62, 1], [0.215, hem + Rr + 0.40], [0.36, hem + Rr + 0.10], [0.95, hem + Rr - 0.30, 1]]); g.fill();
    g.save(); g.translate(0, hem + Rr + 0.38); g.scale(1.95, 1.95); testa(g, true, { bocca, sorriso, ride, t, incl: incl - 0.34 * ride - 0.10 * e }); g.restore();
    g.globalAlpha = 1;
  }
  g.save(); g.translate(0, hem);
  const orlo = a => 0.13 * sin(a * 9 + t * 6) * (1 - apre);                               // l'orlo ondeggia
  g.beginPath(); g.arc(0, 0, Rr, PI / 2 - A / 2, PI / 2 + A / 2);
  if (apre < 0.98) { for (let i = 0; i <= 24; i++) { const q = -1 + i / 12; if (apre < 0.02) g.lineTo(q * Rr, -0.10 - orlo(q)); } if (apre >= 0.02) g.lineTo(0, 0); }
  g.closePath(); g.fill();
  const tot = luci.length ? max(...luci) : 0;
  if (tot > 0.01) {                                                                         // albedo: anello chiaro
    g.globalAlpha = min(1, tot); g.strokeStyle = '#ffe9a6'; g.lineWidth = Rr * 0.050; g.beginPath(); g.arc(0, 0, Rr * 0.915, PI / 2 - A / 2 + 0.02, PI / 2 + A / 2 - 0.02); g.stroke(); g.globalAlpha = 1;
  }
  g.lineJoin = 'round';
  for (let i = 0; i < N; i++) {
    let a = (i + 0.5) * w - PI + giro * w; a = ((a + PI) % TAU + TAU) % TAU - PI;
    if (apre < 0.98 && abs(a) > A / 2 - w * 0.32) continue;
    const L = luci[i % (luci.length || 1)] || 0; if (L < 0.01) continue;
    g.save(); g.rotate(-a); g.globalAlpha = min(1, L);
    const r0 = Rr * 0.13, r1 = Rr * 0.80, h = w / 2 - 0.045, gr = g.createLinearGradient(0, r0, 0, r1);
    gr.addColorStop(0, '#ffd84a'); gr.addColorStop(0.6, '#ffbe12'); gr.addColorStop(1, '#ffa800');
    g.fillStyle = g.strokeStyle = gr; g.lineWidth = Rr * 0.05;
    g.beginPath(); g.moveTo(0, r0); g.lineTo(-sin(h) * r1, cos(h) * r1); g.quadraticCurveTo(0, r1 * 1.045, sin(h) * r1, cos(h) * r1); g.closePath(); g.fill(); g.stroke();
    g.strokeStyle = 'rgba(255,240,170,.75)'; g.lineWidth = Rr * 0.012;                      // polpa
    for (let q = -1; q <= 1; q++) { g.beginPath(); g.moveTo(q * h * r1 * 0.30, r1 * 0.45); g.lineTo(q * h * r1 * 0.55, r1 * 0.86); g.stroke(); }
    g.restore();
  }
  g.restore(); g.restore();
}

// LUI: il cappotto e' una casa, con le finestre accese
export function ombraLui(g, o) {
  const { x, s = 1, y = 0, t = 0, ride = 0, e = 0, bocca = 0, sorriso = 0, finestre = [], passo = 0, verso = -1, piega = 0, incl = 0, salto = 0, ang = 0 } = o;
  const hem = 2.7 + 0.30 * e, top = hem + 7.9, wt = 3.15 * (1 + 0.02 * e), wb = 2.55;
  g.save(); g.translate(x, y); g.rotate(ang); g.scale(s * verso, s); g.transform(1, 0, piega, 1, 0, 0); g.fillStyle = '#000';
  const a = sin(passo * PI) * 1.15, b = -a, la = max(0, cos(passo * PI)) * 0.55 * (passo ? 1 : 0), lb = max(0, -cos(passo * PI)) * 0.55 * (passo ? 1 : 0);
  gamba(g, -0.85, hem + 0.3, -0.85 + a, 0.25 + la, 0.12, 0.62, 0.42); scarpa(g, -0.85 + a, la, 0, 1.15, 0);
  gamba(g, 0.85, hem + 0.3, 0.85 + b, 0.25 + lb, 0.12, 0.62, 0.42); scarpa(g, 0.85 + b, lb, 0, 1.15, 0);
  const on = 0.10 * sin(t * 5) * (0.4 + e);
  g.beginPath(); curva(g, [[-wb, hem + on, 1], [-wt * 0.97, top - 1.5], [-wt, top - 0.42], [-wt * 0.86, top], [-0.9, top + 0.16], [0, top + 0.20], [0.9, top + 0.16], [wt * 0.86, top], [wt, top - 0.42], [wt * 0.97, top - 1.5], [wb, hem - on, 1], [0, hem - 0.06]]); g.fill();
  g.beginPath(); curva(g, [[-0.85, top - 0.1, 1], [-0.52, top + 0.62, 1], [0.55, top + 0.50, 1], [0.95, top - 0.1, 1]]); g.fill();   // bavero alzato
  g.save(); g.translate(0.02, top + 0.22); g.scale(1.95, 1.95); testa(g, false, { bocca, sorriso, ride, t, incl: incl - 0.32 * ride - 0.10 * e, salto }); g.restore();
  for (let r = 0; r < 4; r++) for (let c = 0; c < 3; c++) {
    const L = finestre[r * 3 + c] || 0; if (L < 0.01) continue;
    const cx = (c - 1) * 1.66 * mix(0.94, 1.06, r / 3), cy = hem + 0.78 + r * 1.72, hw = 0.40;
    g.globalAlpha = min(1, L); g.fillStyle = '#ffe0a0'; g.beginPath(); g.moveTo(cx - hw, cy); g.lineTo(cx - hw, cy + 0.72); g.arc(cx, cy + 0.72, hw, PI, 0, true); g.lineTo(cx + hw, cy); g.closePath(); g.fill();
    g.fillStyle = '#000'; g.fillRect(cx - 0.03, cy, 0.06, 1.1); g.fillRect(cx - hw, cy + 0.60, hw * 2, 0.055); g.globalAlpha = 1;
  }
  g.restore();
}

// Le persone vere: piccole, serie, di spalle
export function persona(g, lei, o) {
  const { x, y = 0, h = 1.72, passo = 0, verso = 1, t = 0, piega = 0, luce = 1, gira = 0 } = o, k = h / 1.72;
  g.save(); g.translate(x, y); g.scale(k * verso, k); g.transform(1, 0, piega, 1, 0, 0);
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
    S('#2a1512'); g.beginPath(); g.ellipse(0.012 * gira, 1.575, 0.088, 0.112, 0, 0, TAU); g.fill(); g.beginPath(); g.ellipse(-0.02 * gira, 1.685, 0.060, 0.050, 0, 0, TAU); g.fill();
    S('#5a2d20'); g.beginPath(); g.ellipse(-0.035, 1.60, 0.022, 0.065, 0.25, 0, TAU); g.fill();
  } else {
    S('#d9cdb4'); gamba(g, -0.085, 0.88, -0.095 + a, 0.05 + u, 0.0, 0.085, 0.060); S('#a99f92'); gamba(g, 0.085, 0.88, 0.095 - a, 0.05, 0.0, 0.085, 0.060);
    S('#3a2018'); for (const q of [-0.095 + a, 0.095 - a]) { g.beginPath(); g.ellipse(q, 0.03, 0.058, 0.040, 0, 0, TAU); g.fill(); }
    S('#efe3ca'); g.beginPath(); curva(g, [[-0.225, 1.42], [-0.245, 1.25], [-0.185, 1.05], [-0.205, 0.79, 1], [0, 0.775], [0.205, 0.79, 1], [0.185, 1.05], [0.245, 1.25], [0.225, 1.42], [0.07, 1.50], [-0.07, 1.50]]); g.fill();
    S('#b9ad9c'); g.beginPath(); curva(g, [[0.02, 1.49], [0.03, 1.10], [0.02, 0.78, 1], [0.205, 0.79, 1], [0.185, 1.05], [0.245, 1.25], [0.225, 1.42], [0.07, 1.50]]); g.fill();
    S('#efe3ca'); g.beginPath(); curva(g, [[-0.215, 1.43], [-0.275, 1.30], [-0.285 - a * 0.3, 1.05], [-0.265 - a * 0.5, 0.82], [-0.215 - a * 0.5, 0.82], [-0.215, 1.05], [-0.185, 1.28]]); g.fill();
    S('#b9ad9c'); g.beginPath(); curva(g, [[0.215, 1.43], [0.275, 1.30], [0.285 + a * 0.3, 1.05], [0.265 + a * 0.5, 0.82], [0.215 + a * 0.5, 0.82], [0.215, 1.05], [0.185, 1.28]]); g.fill();
    S(ombra); g.beginPath(); g.ellipse(-0.24 - a * 0.5, 0.79, 0.030, 0.042, 0, 0, TAU); g.ellipse(0.24 + a * 0.5, 0.79, 0.030, 0.042, 0, 0, TAU); g.fill();
    S('#8d5537'); g.beginPath(); g.ellipse(0, 1.55, 0.060, 0.085, 0, 0, TAU); g.fill(); S('#20130f'); g.beginPath(); g.ellipse(0, 1.625, 0.086, 0.080, 0, 0, TAU); g.fill();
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
export function bocca(chi, o, punto = [0.80, 1.16]) {                       // dove nasce la risata, in coordinate del muro
  const lei = chi === 'lei', { x, y = 0, s = 1, e = 0, incl = 0, ride = 0, R = 4.6, ang = 0 } = o, v = o.verso ?? (lei ? 1 : -1);
  const base = lei ? 3.7 + 0.34 * e + R * (1 + 0.03 * e) + 0.38 : 10.6 + 0.30 * e + 0.22, a = -(incl - 0.33 * ride - 0.10 * e), p = rot(punto, [0, 0], a), q = rot([p[0] * v * s, (base + p[1]) * s], [0, 0], ang);
  return [x + q[0], y + q[1]];
}
