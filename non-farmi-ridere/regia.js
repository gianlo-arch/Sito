// Regia: che cosa succede a ogni istante della canzone.
import { BATTITI as B } from './battiti.js';
import { bocca as doveRide } from './figure.js';
const { PI, sin, cos, abs, exp, floor, min, max } = Math, P0 = 0.4644;
export const DURATA = 67.38;
export const mix = (a, b, k) => a + (b - a) * k, cl = (x, a = 0, b = 1) => min(b, max(a, x));
export const ss = (a, b, x) => { x = cl((x - a) / (b - a)); return x * x * (3 - 2 * x); };
export const molla = (u, f = 2.2, d = 5) => u <= 0 ? 0 : 1 - exp(-d * u) * cos(2 * PI * f * u);
export function battito(t) {
  if (t <= B[0]) return (t - B[0]) / P0; const n = B.length - 1; if (t >= B[n]) return n + (t - B[n]) / P0;
  let a = 0, b = n; while (b - a > 1) { const m = (a + b) >> 1; B[m] <= t ? a = m : b = m; } return a + (t - B[a]) / (B[a + 1] - B[a]);
}
const colpo = (t, k = 5) => exp(-(((battito(t) % 1) + 1) % 1) * k);
const risata = t => { const b = battito(t) * 2; return abs(sin(PI * b)) ** 0.8 * (floor(b) % 2 === 0 ? 1 : 0.62); };
const hex = h => [1, 3, 5].map(i => (parseInt(h.slice(i, i + 2), 16) / 255) ** 2.2);
const T = (wall, shade, skyT, skyH, sun, gD, gL, bloom, night = 0) => ({ wall: hex(wall), shade: hex(shade), skyT: hex(skyT), skyH: hex(skyH), sun: hex(sun), gD: hex(gD), gL: hex(gL), bloom: hex(bloom), night });
export const LUCE = {
  mezzogiorno: T('#f47a4e', '#2243b4', '#6fb3ab', '#f8e9bd', '#fffaf0', '#15245f', '#7d97de', '#ffd23a'),
  alba:        T('#f8a184', '#4457bd', '#8fc0dd', '#ffdcb6', '#fff0dc', '#26377c', '#a3b2e6', '#ffc75a'),
  tramonto:    T('#e25a62', '#3b2084', '#5d4aa6', '#f9a674', '#ffe2c4', '#1c1650', '#7a62b8', '#ff9f3a'),
  notte:       T('#4a6bd0', '#0d1650', '#0c164c', '#31519f', '#dfe8ff', '#080e33', '#34549c', '#cdd9ff', 1),
  prato:       T('#ee8fa2', '#14685f', '#a7cfa0', '#fbeec4', '#fffaf0', '#0f4a45', '#7fc09a', '#fff0b0'),
  inverno:     T('#cfd8ea', '#37508f', '#a5b6d2', '#eef0ee', '#ffffff', '#44598c', '#d5def0', '#ffffff'),
  viola:       T('#a65a9e', '#1f1a5e', '#2d2668', '#c77a94', '#f3d8ea', '#120f3a', '#54479a', '#e9b64a', 0.25),
};
const luceMix = (a, b, k) => { const o = {}; for (const i in a) o[i] = Array.isArray(a[i]) ? a[i].map((v, j) => mix(v, b[i][j], k)) : mix(a[i], b[i], k); return o; };
export const TAGLI = [0, 2.41, 4.27, 5.67, 7.99, 11.70, 14.49, 15.88, 17.74, 21.46, 25.17, 28.89, 35.18, 40.75, 47.71, 54.21];
// inquadratura: centro e altezza del quadro sul muro, posizione della camera
const Q = (cx, cy, H, camx = cx, camy = -2.8, D = 46, roll = 0) => ({ cx, cy, H, camx, camy, D, roll });
const Qmix = (a, b, k) => { const o = {}; for (const i in a) o[i] = mix(a[i], b[i], k); return o; };
const pieno = n => Array(n).fill(1), vuoto = n => Array(n).fill(0);
const accendi = (n, q, w = 0.6) => Array.from({ length: n }, (_, i) => ss(i, i + w, q));
const ORD = [5, 6, 4, 7, 3, 8, 2, 9, 1, 10, 0, 11];                       // spicchi dal centro verso l'esterno
const accendiL = q => { const a = vuoto(12); ORD.forEach((k, i) => a[k] = ss(i, i + 0.6, q)); return a; };

// Le pennellate traslocano da un quadro all'altro: quanto prima e quanto dopo il battito, con che forza, da quale punto
const passo = (n, prima, dopo, forza, da) => ({ n, taglio: TAGLI[n], prima, dopo, forza, da });
export const PASSI = Object.fromEntries([passo(1, .35, .45, .55, [-2.4, 3]), passo(2, .35, .45, .6, [-5.2, 11]), passo(3, .35, .45, .6, [0, 12.5]), passo(4, .02, 1.05, 1.25, [-2.4, 9]), passo(5, .45, .60, .8, [-2.4, 7]),
  passo(6, .35, .45, .8, [0, 0]), passo(7, .30, .40, .8, [0, 12.4]), passo(8, .40, .75, .9, [-4.8, 10.5]), passo(9, .40, .60, .8, [-2, 12]), passo(10, .35, .50, .7, [-6, 6]), passo(11, .40, .55, .8, [-2.4, 3]),
  passo(12, .45, .65, .8, [0, 50]), passo(14, .60, .80, .5, [-4.6, 5]), passo(15, .30, .90, .45, [-5, 10])].map(p => [p.n, p]));
export function passaggio(t) { for (const n in PASSI) { const p = PASSI[n], k = (t - p.taglio + p.prima) / (p.prima + p.dopo); if (k > 0 && k < 1) return { ...p, k }; } return null; }
export function quadroA(t) { let n = 0; while (n + 1 < TAGLI.length && t >= TAGLI[n + 1]) n++; const p = PASSI[n + 1]; return n; }
// la sua ombra, com'e' nel momento in cui se ne va
export const SAGOMA = { w: [-3.5, -1, 16, 16], o: { x: 1.7, t: 0, sorriso: -0.8, incl: 0.02 } };

export function scena(t, n = quadroA(t)) {
  const t0 = TAGLI[n], t1 = TAGLI[n + 1] ?? DURATA, k = cl((t - t0) / (t1 - t0)), b = battito(t) - Math.round(battito(t0)), u = t - t0, e = risata(t), p = colpo(t);
  const trema = (a) => a * (sin(t * 47) + 0.7 * sin(t * 31 + 1));
  const S = { n, t, luce: LUCE.mezzogiorno, L: [-0.42, 0.36, 0.83], pen: 1, vento: 1, rep: 0, fade: 1, luna: [0, 0, 1, 0], ombre: [], gente: [], tondi: [], tondiAng: 0, alto: 0, libero: 0, risate: [], per: P0 / 2, sole: [0, 0, 1], trema: 0,
    st: [1, 0.30, 1], cop: [1, 1, 1, 1], arr: [0, 0, 0, 0], via: [0, 0, 0, 0] };   // st: misura del pennello, vortici, disordine. cop: quanta tela coprono cielo, muro, ombre, campo
  const lei = (o = {}) => S.ombre.push(['lei', { x: -6.3, t, ...o }]), lui = (o = {}) => S.ombre.push(['lui', { x: 1.7, t, ...o }]);
  const pLei = (o = {}) => S.gente.push(['lei', { x: -3.7, h: 2.15, t, verso: 1, ...o }]), pLui = (o = {}) => S.gente.push(['lui', { x: -0.8, h: 2.3, t, ...o }]);
  const teso = { bocca: 0, sorriso: -0.5 + 0.8 * p }, ridono = { ride: 1, e, bocca: 0.55 + 0.45 * e, sorriso: 1 };
  const largo = Q(-2.6, 7.4, 27);
  switch (n) {
    case 0: {                                                              // due persone serie, due ombre che si trattengono
      const s = mix(0.20, 0.46, ss(0, 1, k)) + 0.02 * p; S.luce = luceMix(LUCE.alba, LUCE.mezzogiorno, k * 0.6);
      lei({ x: -4.2, s, ...teso }); lui({ x: -0.2, s, ...teso }); pLei(); pLui(); S.arr = [0.10, 1.65, 1, 0]; S.st = [1.15, 0.25, 1]; S.q = Qmix(Q(-2.4, 4.6, 17, -2.4, -1.4, 46), Q(-2.4, 5.0, 17.5, -2.0, -1.6, 46), k); break;
    }
    case 1: lei({ x: -6.3, ...teso, sorriso: -0.8 + 1.5 * p, y: trema(0.012) }); S.st = [1.5, 0.45, 1]; S.trema = 0.0010 + 0.0022 * k; S.q = Q(-5.75, 11.15 - 0.1 * k, 4.9 - 0.5 * k); break;
    case 2: lui({ x: 1.7, ...teso, sorriso: -0.8 + 1.5 * p, y: trema(0.015) }); S.luce = LUCE.prato; S.st = [1.5, 0.45, 1]; S.trema = 0.0015 + 0.0025 * k; S.q = Q(1.15, 13.0 - 0.1 * k, 4.9 - 0.5 * k); break;
    case 3: {                                                              // si gonfiano a scatti
      const g = floor(b) + molla((b - floor(b)) * P0, 4, 9), s = min(0.98, 0.50 + 0.095 * g), tr = ss(0.2, 1, k);
      lei({ x: mix(-4.6, -6.2, (s - .5) * 2), s, ...teso, y: trema(0.05 * tr), piega: trema(0.010 * tr) }); lui({ x: mix(0.0, 1.7, (s - .5) * 2), s, ...teso, y: trema(0.05 * tr), piega: -trema(0.010 * tr) });
      pLei(); pLui(); S.trema = 0.0015 + 0.0075 * k * k; S.q = Qmix(Q(-2.5, 6.2, 20), Q(-2.4, 6.9, 20.5), k); break;
    }
    case 4: {                                                              // scoppia: gli spicchi si accendono uno per ottavo
      const q = b * 2; lei({ s: 1 + 0.10 * exp(-u * 7) * cos(u * 24), ...ridono, luci: accendiL(q * 0.92), calcio: 0.8 * abs(sin(PI * b / 2)) ** 3 });
      lui({ s: 1 + 0.10 * exp(-u * 7) * cos(u * 24 + 1), ...ridono, finestre: accendi(12, q * 0.85), salto: 0.5 * e }); pLei(); pLui();
      S.st = [1.2, 0.35, 1.3]; S.q = Qmix(Q(-2.4, 6.8, 19.5), Q(-2.4, 7.2, 25), ss(0.1, 1, k)); S.q.roll = 0.018 * exp(-u * 4) * sin(u * 40); break;
    }
    case 5: {                                                              // un anno, visto dal cielo: le ombre sono le lancette
      const giro = ['mezzogiorno', 'tramonto', 'notte', 'inverno', 'prato', 'alba', 'mezzogiorno'], bb = max(0, b), i = min(5, floor(bb)), f = ss(0, 0.5, bb - i), scatto = floor(bb * 2) / 2 + 0.5 * molla((bb * 2 % 1) * P0 / 2, 5, 14);
      S.luce = { ...luceMix(LUCE[giro[i]], LUCE[giro[i + 1]], f), night: 0 }; S.alto = 1; const a2 = -(0.55 + scatto * PI / 3), a1 = -(-1.15 + scatto * PI / 6 * 1.0);
      lei({ x: -0.62, y: 0, s: 0.80, ang: a1, sorriso: -0.3, luci: pieno(12).map(v => v * 0.95) }); lui({ x: 0.62, y: 0, s: 0.86, ang: a2, sorriso: -0.3, finestre: pieno(12) });
      for (let h = 0; h < 12; h++) { const w = h * PI / 6 + 0.26, X = 10.9 * sin(w), Y = 13.0 * cos(w); S.tondi.push([X - sin(a2) * 0.9, Y + cos(a2) * 0.9, 0.75]); S.gente.push(['albero', [X, Y, h % 3 ? 0.62 : 0.88]]); } S.tondiAng = a2 + PI / 2;
      pLei({ x: -0.62, y: 0 }); pLui({ x: 0.62, y: 0 }); S.via = [0, 0, 0, -1]; S.st = [1.15, 0, 0.7]; S.vento = 0.4; S.q = Qmix(Q(0, 0, 30, 0, 0), Q(0, 0, 27.5, 0, 0), k); break;
    }
    case 6: lui({ x: 1.7, ...ridono, salto: e, finestre: pieno(12) }); S.luce = LUCE.prato; S.st = [1.7, 0.5, 1.4]; S.q = Q(1.0, 12.7, 6.2 - 0.6 * k); S.q.roll = -0.05 * sin(PI * b); break;
    case 7: lei({ x: -6.3, ...ridono, luci: pieno(12) }); S.st = [1.7, 0.5, 1.4]; S.q = Q(-5.6, 10.8, 6.4 - 0.6 * k); S.q.roll = 0.05 * sin(PI * b); break;
    case 8: {                                                              // buonanotte: le ombre si abbracciano, loro no
      const j = ss(0.5, 5, b), d = 0.05 * sin(PI * battito(t) / 2) * j; S.luce = LUCE.notte; S.L = [0.30, 0.45, 0.84]; S.luna = [6.6, mix(15.5, 21.6, ss(0, 1, k)), 3.7, 1];
      lui({ x: mix(2.6, -0.62, j), sorriso: 0.8, incl: 0.10 * j, finestre: pieno(12), piega: d }); lei({ x: mix(-7.2, -4.05, j), y: 1.75 * ss(2.5, 5, b), calcio: 0.55 * ss(3, 5.5, b), sorriso: 0.9, incl: 0.02 * j, luci: pieno(12).map(v => 0.92 * v), piega: d });
      pLei(); pLui(); S.q = Qmix(Q(-1.4, 8.6, 30), Q(-1.6, 8.8, 27), ss(0, 1, k)); S.st = [1.0, 0.95, 0.6]; S.vento = 0.5; break;
    }
    case 9: {                                                              // il ballo: l'abito si apre in ruota
      const g = floor(b) + ss(0, 0.6, b - floor(b)), ap = ss(0.8, 4.2, b);
      lui({ x: 2.0 + 0.7 * sin(PI * b / 2), ...ridono, finestre: pieno(12).map((_, i) => 0.35 + 0.65 * ((i + floor(b)) % 2)), salto: 0.7 * e, piega: 0.05 * sin(PI * b / 2) });
      lei({ x: -6.0 - 0.5 * sin(PI * b / 2), y: 1.7 * ap + 0.5 * e * ap, ...ridono, luci: pieno(12), apre: ap, giro: g, calcio: 0.7 * abs(sin(PI * b / 2)) }); pLei(); pLui();
      S.q = Qmix(Q(-2.2, 7.4, 23), Q(-2.2, 8.4, 25), ss(0, 1, k)); S.st = [1.15, 0.55, 1.2]; S.q.roll = 0.03 * sin(PI * b / 2); break;
    }
    case 10: {                                                             // vicino a loro, immobili, mentre dietro tutto gira
      const g = b * 0.8; S.luce = luceMix(LUCE.mezzogiorno, LUCE.tramonto, ss(0.3, 1, k) * 0.7);
      lei({ x: -5.6, y: -0.2, ...ridono, luci: pieno(12), apre: 1, giro: g, R: 5.0 }); lui({ x: 1.6, ...ridono, finestre: pieno(12), piega: 0.05 * sin(PI * b) });
      pLei({ x: -2.95 }); pLui({ x: -1.95 }); S.q = Qmix(Q(-2.35, 3.0, 9.6, -2.35, 0.4, 24), Q(-2.45, 2.7, 7.6, -2.45, 0.5, 24), ss(0, 1, k)); break;
    }
    case 11: {                                                             // cento, sullo stesso muro
      S.rep = 1; S.st = [0.72, 0.15, 0.8]; const z = ss(0, 0.92, k), H = 15 * (112 / 15) ** z, w = 14.4, h = 16.6; S.q = Q(mix(-2.4, 0, z), mix(7.2, 58, z), H, 0, mix(-2.8, 3, z), 60 + 40 * z);
      const lu = ['mezzogiorno', 'prato', 'alba', 'tramonto']; const i = floor(cl(b / 4, 0, 3)); S.luce = luceMix(LUCE[lu[i]], LUCE[lu[min(3, i + 1)]], ss(0.75, 1, b / 4 - i));
      const X = H * 0.45 + 10, Y = H * 0.56 + 10;
      for (let r = 0; r < 9; r++) for (let c = -5; c <= 5; c++) {
        const cx = c * w - 2.4, cy = r * h; if (abs(cx - S.q.cx) > X || cy - S.q.cy > Y || cy + 15 < S.q.cy - Y) continue;
        const f = (r * 0.5 + abs(c) * 0.5), ee = risata(t - f * P0 * 0.5), g = floor(b - f) + ss(0, 0.6, (b - f) - floor(b - f)), sw = (c + r) & 1 ? -1 : 1;
        lei({ x: cx - 3.0 * sw, y: cy, s: 0.80, verso: sw, ride: 1, e: ee, bocca: 0.5 + 0.5 * ee, sorriso: 1, luci: pieno(12), apre: 0, giro: g });
        lui({ x: cx + 3.7 * sw, y: cy, s: 0.80, verso: -sw, ride: 1, e: ee, bocca: 0.5 + 0.5 * ee, sorriso: 1, finestre: pieno(12).map((_, i) => 0.25 + 0.75 * ((i + r + c + 50 + floor(b)) % 2)) });
      }
      pLei(); pLui(); break;
    }
    case 12: {                                                             // lui se ne va e si porta via la sua pittura
      const buio = Array.from({ length: 12 }, (_, i) => 1 - ss(i * 0.30, i * 0.30 + 0.4, b)), v = max(0, b - 3.2), xp = -0.8 + v * 1.05;
      S.luce = luceMix(LUCE.mezzogiorno, LUCE.tramonto, ss(0.05, 0.8, k)); S.L = [mix(-0.42, -0.62, k), 0.30, 0.76];
      lui({ ...SAGOMA.o, finestre: buio }); lei({ sorriso: mix(0.8, -1, ss(2, 6, b)), luci: pieno(12).map(q => q * mix(1, 0.75, k)), incl: 0.02 - 0.06 * ss(5, 9, b) });
      pLei({ gira: ss(4, 6, b) }); if (xp < 7.2) pLui({ x: xp, passo: v > 0 ? b : 0 }); S.via = [t0 + 3.2 * P0, 0, 1, 1]; S.q = Qmix(Q(-1.8, 7.4, 25), Q(-1.0, 7.6, 25.5), ss(0, 1, k)); break;
    }
    case 13: {                                                             // da sola: prova a ridere, sempre piu' piano, e il muro si spoglia
      let r = 0, ee = 0; for (const [c, a] of [[2, 1], [6, 0.6], [10, 0.28]]) { const q = b - c; if (q > 0 && q < 2.4) { r = a * ss(0, 0.3, q) * (1 - ss(1.4, 2.4, q)); ee = r * e; } }
      const giu = ss(1, 14, b), luci = vuoto(12); ORD.forEach((q, i) => luci[q] = (1 - ss(11 - i, 12.4 - i, b * 0.82)) * 0.75);
      S.luce = luceMix(LUCE.tramonto, LUCE.viola, ss(0, 0.9, k)); S.L = [-0.62, 0.30, 0.76];
      lui({ ...SAGOMA.o }); lei({ x: mix(-6.3, -4.6, giu), s: mix(1, 0.50, giu), ride: r, e: ee, bocca: r * (0.5 + 0.5 * e), sorriso: mix(-1, 1, r), incl: 0.02 + 0.20 * giu, luci }); pLei();
      S.via = [t0 + 0.6, 5.4, 2, 0.30]; S.st = [1.1, 0.35, 1]; S.q = Qmix(Q(-1.0, 7.6, 25.5), Q(-1.4, 8.6, 31), ss(0, 1, k)); S.vento = 0.5; break;
    }
    case 14: {                                                             // una goccia di luce
      const w = max(ss(1.5, 3.2, b) * (1 - ss(4.2, 5.4, b)), 0.6 * ss(6.4, 7.4, b) * (1 - ss(7.8, 9.2, b))); S.luce = luceMix(LUCE.viola, LUCE.notte, 0.55 * k);
      S.cop = [0, 0.20, 1, 0]; S.st = [1.2, 0.4, 1]; S.trema = 0.0035 * w; const y = trema(0.010 * w); lei({ x: -6.3, y, sorriso: mix(-1, 1, w) + trema(0.12 * w), bocca: 0.05 * w, incl: 0.10 + 0.05 * k }); S.q = Qmix(Q(-5.6, 11.0, 4.9), Q(-5.5, 10.9, 4.1), ss(0, 1, k));
      const g = b - 7.0, scivola = ss(1.0, 3.2, g), cade = max(0, g - 3.4), o = S.ombre[0][1];              // nasce dalle ciglia, scorre sul naso, cade
      if (g > 0) { const [gx, gy] = doveRide('lei', o, [mix(1.02, 1.17, scivola), mix(1.72, 1.40, scivola)]); S.goccia = [gx, gy - 0.42 * cade * cade, 0.085 * molla(g * 0.5, 1.2, 4)]; } break;
    }
    case 15: {                                                             // tutte le pennellate rimaste fanno un sole, uno spicchio a battito
      const X = -2.2, Y = 14.4, s = 2.0, su = 20.9, vivo = max(0, b - su), torna = ss(0, 1.5, vivo), g = b < 15 ? 0 : (b - 15) * 0.5, ee = torna * e, R = 4.6 * (1 + 0.012 * p * ss(14, 15, b));
      S.luce = { ...LUCE.mezzogiorno, bloom: LUCE.mezzogiorno.bloom }; S.cop = [0, 0, 1, 0.62]; S.sole = [X, Y, R * s]; S.per = P0 / 2; S.arr = [t0 + 1.95 * P0, t0 + (su - 0.4) * P0, 2, 0];
      S.libero = 1; lei({ x: X, y: Y - 3.7 * s, s, piedi: -(Y - 3.7 * s) / s, passoLargo: 1.7, ride: torna, e: 0, bocca: torna * (0.75 + 0.35 * e), sorriso: 1, incl: -0.05 - 0.10 * ee, luci: pieno(12), apre: 1, giro: g, R, calcio: 0.45 * abs(sin(PI * b / 2)) ** 3 * torna });
      pLei({ x: X - 0.1, h: 2.3 }); S.st = [1.25, 0.2, 1]; S.trema = 0.0035 * ss(16, 20.5, b) * (1 - ss(20.7, 21.2, b)); S.q = Qmix(Q(-2.2, 13.0, 37), Q(-2.2, 13.7, 39.5), ss(0.05, 0.9, k)); S.fade = 1 - ss(66.5, 67.3, t); break;
    }
  }
  if (!S.rep) for (const [w, o] of S.ombre) if (o.ride > 0.05) S.risate.push({ p: doveRide(w, o), forza: o.ride * (n === 15 ? 1.15 : 1), eta: ((battito(t) * 2 % 1) + 1) % 1 * P0 / 2 });
  return S;
}
