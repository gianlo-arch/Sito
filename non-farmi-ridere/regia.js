// Regia: che cosa succede a ogni istante della canzone.
import { BATTITI as B } from './battiti.js';
import { creatura, puntoTesta, vaso, occhio, cento, busto, corpo, testa, cappelloUccello } from './figure.js';
const TAU = Math.PI * 2, { PI, sin, cos, abs, exp, floor, min, max } = Math, P0 = 0.4644;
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
// Ogni scena comincia su un battito: qui c'e' il numero del battito
const INIZIO = [0, 5, 9, 12, 17, 25, 31, 34, 38, 46, 54, 62, 76, 88, 103, 111, 118];
export const TAGLI = INIZIO.map(i => i ? B[i] : 0);

// inquadratura frontale: centro e altezza del quadro sul muro, posizione della camera
const Q = (cx, cy, H, camx = cx, camy = -2.8, D = 46, roll = 0) => ({ cx, cy, H, camx, camy, D, roll, yaw: 0, pitch: 0, L: D, tx: cx, ty: cy });
// inquadratura in prospettiva: la camera gira intorno a un punto del muro
const P = (x, y, H, yaw = 0, pitch = 0, roll = 0, L = 24) => { const a = x - Math.sin(yaw) * Math.cos(pitch) * L, b = y - Math.sin(pitch) * L; return { cx: a, cy: b, H, camx: a, camy: b, D: Math.cos(yaw) * Math.cos(pitch) * L, roll, yaw, pitch, L, tx: x, ty: y }; };
const Qmix = (a, b, k) => { const o = {}; for (const i in a) o[i] = mix(a[i], b[i], k); return o; };
const pieno = n => Array(n).fill(1), vuoto = n => Array(n).fill(0);
const accendi = (n, q, w = 0.6) => Array.from({ length: n }, (_, i) => ss(i, i + w, q));

// Le pennellate traslocano da un quadro all'altro: quanto prima e quanto dopo il battito, forza, da dove, quanto escono dalla tela, come gira la camera
// caos: 0 = le masse di colore si sciolgono l'una nell'altra, 1 = esplosione
const CAOS = { 1: .10, 2: .10, 3: .05, 4: 1, 5: .35, 6: .12, 7: .05, 8: .10, 9: .15, 10: .10, 11: .10, 12: .45, 14: .8, 15: .10, 16: 1 };
const passo = (n, prima, dopo, forza, da, volo, gira = {}) => ({ n, taglio: TAGLI[n], prima, dopo, forza, da, volo, gira, caos: CAOS[n] });
export const PASSI = Object.fromEntries([
  passo(1, .35, .45, .5, [-2.4, 3], .5, { ry: .35 }), passo(2, .30, .45, .6, [-5.2, 10.5], .6, { ry: -.40 }), passo(3, .35, .45, .6, [1, 12.5], .5, { rz: .12 }),
  passo(4, .02, 1.05, 1.3, [0, 101], 1.9, { ry: .95, rx: -.28, d: .55 }), passo(5, .45, .60, .8, [-2.4, 7], .9, { rx: .75, d: .3 }), passo(6, .30, .45, .7, [.6, 0], .8, { rz: -.5, ry: .3 }),
  passo(7, .30, .40, .7, [0, 13], .8, { ry: -.45 }), passo(8, .45, .75, .9, [-5, 10.5], 1.0, { rx: -.5, ry: .3 }), passo(9, .40, .60, .8, [0, 9], 1.1, { ry: .7 }), passo(10, .35, .50, .7, [-6, 6], .7, { ry: -.35, d: -.3 }),
  passo(11, .40, .55, .8, [-2.4, 3], .9, { rz: .35, d: -.5 }), passo(12, .45, .65, .8, [0, 110], 1.2, { ry: -.8, d: .4 }), passo(14, .60, .80, .4, [-4.6, 5], .5), passo(15, .40, .60, .6, [-5, 10.4], .8, { d: -.6 }), passo(16, .30, .95, .5, [0, 100], .7, { rx: .3 })].map(p => [p.n, p]));
export function passaggio(t) { for (const n in PASSI) { const p = PASSI[n], k = (t - p.taglio + p.prima) / (p.prima + p.dopo); if (k > 0 && k < 1) return { ...p, k }; } return null; }
export function quadroA(t) { let n = 0; while (n + 1 < TAGLI.length && t >= TAGLI[n + 1]) n++; return n; }
// la sua ombra, com'e' nel momento in cui se ne va
export const SAGOMA = { w: [-3.5, -1, 16, 16], o: { x: 1.7, t: 0, sorriso: -0.8, incl: 0.02, luci: vuoto(12) } };
const GIALLO = [1, .795, .13], ROSA = [.95, .60, .62], VIOLA = [.42, .30, .62], CIELO = [.55, .77, .80];
const LEI_FORME = ['mezza', 'ventaglio', 'fiore', 'farfalla', 'limone', 'ruota', 'farfalla', 'orologio', 'mezza'], LUI_FORME = ['cappotto', 'orologio', 'citta', 'tastiera', 'ruota', 'citta', 'fiore', 'tastiera', 'cappotto'];
const ORD = [2, 3, 1, 4, 0, 5, 6, 7, 8, 9, 10, 11];

export function scena(t, n = quadroA(t)) {
  const t0 = TAGLI[n], t1 = TAGLI[n + 1] ?? DURATA, k = cl((t - t0) / (t1 - t0)), b = battito(t) - (n ? INIZIO[n] : 0), u = t - t0, e = risata(t), p = colpo(t), bb = max(0, b), i = floor(bb), f = bb - i;
  const trema = a => a * (sin(t * 47) + 0.7 * sin(t * 31 + 1)), scatto = (x, fr = 2.6, d = 8) => molla(x * P0, fr, d), dondola = sin(PI * battito(t) / 2);
  const S = { n, t, luce: LUCE.mezzogiorno, L: [-0.42, 0.36, 0.83], pen: 1, vento: 1, rep: 0, muro: 1, mare: 0, libero: 0, alto: 0, fade: 1, luna: [0, 0, 1, 0], ombre: [], gente: [], tondi: [], tondiAng: 0, risate: [], per: P0 / 2, sole: [0, 0, 1], trema: 0, buco: 0, fuori: null, studio: GIALLO,
    st: [1, 0.30, 1], cop: [1, 1, 1, 1], arr: [0, 0, 0, 0], via: [0, 0, 0, 0],      // st: misura del pennello, vortici, disordine. cop: quanta tela coprono cielo, muro, ombre, campo
    vista: { ry: 0, rx: 0, rz: 0.008 * dondola, x: 0, y: 0, d: 1.95 - 0.05 * p } };
  const lei = (o = {}) => S.ombre.push(['lei', { x: -6.3, t, luci: vuoto(12), ...o }]), lui = (o = {}) => S.ombre.push(['lui', { x: 1.7, t, luci: vuoto(12), ...o }]), dis = f => S.ombre.push([f, {}]);
  const pLei = (o = {}) => S.gente.push(['lei', { x: -3.7, h: 2.15, t, verso: 1, ...o }]), pLui = (o = {}) => S.gente.push(['lui', { x: -0.8, h: 2.3, t, ...o }]);
  const teso = { bocca: 0, sorriso: -0.5 + 0.8 * p }, ridono = { ride: 1, e, bocca: 0.55 + 0.45 * e, sorriso: 1 }, V = S.vista;
  switch (n) {
    case 0: {                                                              // due persone davanti a una tela vuota; la pittura arriva da dietro le nostre spalle
      const s = mix(0.20, 0.46, ss(0.2, 1, k)) + 0.02 * p, E = ss(0.05, 1, k); S.luce = luceMix(LUCE.alba, LUCE.mezzogiorno, k * 0.6);
      lei({ x: -4.2, s, ...teso }); lui({ x: -0.2, s, ...teso }); pLei(); pLui(); S.arr = [0.45, 1.15, 1, 1]; S.st = [1.15, 0.25, 1]; S.q = Qmix(Q(-2.4, 4.6, 17, -2.4, -1.4), Q(-2.4, 5.0, 17.5, -2.0, -1.6), k);
      Object.assign(V, { ry: mix(-0.52, 0, E), rx: mix(-0.05, 0, E), d: mix(4.3, 1.95, E), y: mix(0.10, 0, E) }); S.fuori = [{ lei: 1, x: -0.47, z: 0.85, h: 0.125 }, { lei: 0, x: -0.34, z: 0.85, h: 0.133 }]; break;
    }
    case 1: { const E = ss(0, 0.9, k); lei({ ...teso, sorriso: -0.8 + 1.5 * p }); S.st = [1.5, 0.45, 1]; S.trema = 0.0010 + 0.0022 * k; S.q = P(mix(-6.6, -5.95, E), 10.5, mix(8.5, 4.3, E), mix(0.95, 0.10, E), mix(-0.30, 0, E), mix(0.25, 0, E), 13); break; }
    case 2: { const E = ss(0, 0.9, k); lui({ ...teso, sorriso: -0.8 + 1.5 * p }); S.luce = LUCE.prato; S.st = [1.5, 0.45, 1]; S.trema = 0.0015 + 0.0025 * k; S.q = P(1.4, 12.6, mix(8.5, 4.8, E), mix(-0.95, -0.10, E), mix(-0.35, 0, E), mix(-0.25, 0, E), 13); break; }
    case 3: {                                                              // si trattengono: il vuoto fra i due profili e' un vaso che si stringe e trema
      const g = i + scatto(f, 3, 9); S.rep = 1; S.trema = 0.001 + 0.0075 * k * k; S.st = [1.35, 0.3, 1]; dis(c => vaso(c, { y: 100, vicino: max(0.5, 3.9 - 0.72 * g), e: p, trema: 0.16 * k * k * sin(t * 61), bocca: 0.05 * k * p }));
      S.q = Qmix(Q(0, 100.2, 21, 0, 100), Q(0, 99.6, 16.5, 0, 100), k); S.q.roll = 0.03 * k * sin(t * 40); break;
    }
    case 4: {                                                              // scoppiano: il quadro intero diventa una faccia. Poi la bocca si rovescia ed e' il suo vestito, l'occhio si apre ed e' il cappotto di lui
      const kk = b < 4 ? 0 : scatto(b - 4, 1.15, 5.2), kc = cl(kk), g = b * 0.35, occhi = 0.78, sb = b > 2.6 && b < 3.2 ? abs(cos(PI * (b - 2.6) / 0.6)) : 1, X = -2.3, giu = b < 4 ? 1 : 0;
      S.luce = luceMix(LUCE.mezzogiorno, LUCE.prato, 0); S.libero = 1; S.st = [1.2, 0.35, 1.2];
      if (b < 5.6) {
        dis(c => { c.save(); c.translate(mix(X, -6.3, kk), mix(9.6 + 0.5 * e, 3.84, kk)); c.rotate(PI * (1 - kk)); c.scale(mix(1.42, 1, kk), mix(1.42, 1, kk) * mix(0.55 + 0.55 * e, 1, kc)); corpo(c, 'mezza', 'mezza', 0); c.restore();
          const z = mix(occhi, 0.10, kc); if (kc < 0.9) { c.save(); c.translate(mix(X - 4.5, -6.2, kk), mix(14.3 + 0.5 * e, 10.2, kk)); c.scale(z, z * mix(sb, 1, kc)); c.rotate(g); corpo(c, 'ruota', 'ruota', 0); c.restore(); }
          c.save(); c.translate(mix(X + 4.5, 1.7, kk), mix(14.3 + 0.5 * e, 6.65, kk)); c.scale(mix(occhi, 1, kk), mix(occhi * sb, 1, kk)); c.rotate(-Math.round(g * 12 / TAU) * 0 - g * (1 - kc)); corpo(c, 'ruota', 'cappotto', kk); c.restore();
          if (kc < 0.7) { c.globalAlpha = 1 - kc / 0.7; c.strokeStyle = '#000'; c.lineCap = 'round'; c.lineWidth = 0.85; for (const d of [-1, 1]) { c.beginPath(); c.arc(X + d * 4.5, 14.3 + 1.0 * e, 4.55, PI / 2 - d * 0.10 - 0.62, PI / 2 - d * 0.10 + 0.62); c.stroke(); } c.globalAlpha = 1; } });
        if (kk > 0.4) { const z = min(1.1, max(0, (kk - 0.4) / 0.6)); lei({ corpoSi: 0, testaK: z, gambeK: z, sorriso: 1, bocca: 0.4 }); lui({ corpoSi: 0, testaK: z, gambeK: z, sorriso: 1, bocca: 0.4 }); }
        if (b < 4) S.risate.push({ p: [X, 8.2], forza: 1.1, eta: ((battito(t) * 2 % 1) + 1) % 1 * P0 / 2 });
      } else { lei({ ...ridono, luci: pieno(12), calcio: 0.8 * abs(sin(PI * b / 2)) ** 3 }); lui({ ...ridono, luci: pieno(12), salto: 0.5 * e }); }
      pLei({ x: -3.2 }); pLui({ x: -1.3 }); const E = ss(3.6, 5.4, b); S.q = Qmix(P(X, 9.4, 25, 0, 0, 0.05 * sin(PI * b), 34), P(-2.4, 7.4, mix(21, 24, k), mix(0, 0.38, ss(5.5, 8, b)), 0.04, 0, 34), E); V.ry = 0.10 * sin(PI * b); break;
    }
    case 5: {                                                              // un anno visto dal cielo: le ombre sono le lancette. Poi cadiamo dentro il cappello
      const gira = ['mezzogiorno', 'tramonto', 'notte', 'inverno', 'prato', 'alba', 'mezzogiorno'], j = min(5, i), ff = ss(0, 0.5, bb - j), sc = floor(bb * 2) / 2 + 0.5 * molla((bb * 2 % 1) * P0 / 2, 5, 14);
      S.luce = { ...luceMix(LUCE[gira[j]], LUCE[gira[j + 1]], ff), night: 0 }; S.alto = 1; const a2 = -(0.55 + sc * PI / 3), a1 = -(-1.15 + sc * PI / 6), giu = ss(4.0, 6.0, b), H = 31 * Math.exp(-giu * Math.log(31 / 1.0));
      lei({ x: -0.62, s: 0.80, ang: a1, sorriso: -0.3, luci: pieno(12) }); lui({ x: 0.62, s: 0.86, ang: a2, sorriso: -0.3, luci: pieno(12) });
      for (let h = 0; h < 12; h++) { const w = h * PI / 6 + 0.26, X = 10.9 * sin(w), Y = 13.0 * cos(w); S.tondi.push([X - sin(a2) * 0.9, Y + cos(a2) * 0.9, 0.75]); S.gente.push(['albero', [X, Y, h % 3 ? 0.62 : 0.88]]); } S.tondiAng = a2 + PI / 2;
      pLei({ x: -0.62, y: 0 }); pLui({ x: 0.62, y: 0 }); S.via = [0, 0, 0, -1]; S.st = [1.15, 0, 0.7]; S.vento = 0.4; const c = 1 - Math.exp(-giu * 4); S.q = Q(0.62 * c, 0, H, 0.62 * c, 0); S.q.roll = -0.10 * b - 2.6 * giu * giu; V.rx = 0.32 * (1 - ss(0, 2.5, b)); break;
    }
    case 6: {                                                              // il cappello ride, sbatte le tese e vola via
      const o = { ...ridono, luci: pieno(12), nudo: 1 }, kv = ss(1.0, 1.6, b), w = max(0, b - 1.2); lui(o); S.luce = LUCE.prato; S.st = [1.6, 0.5, 1.3];
      const [hx, hy] = puntoTesta('lui', { x: 1.7, ...o }, [0.02, 2.24]), ala = sin(b * PI * 3);
      dis(c => { c.save(); c.translate(hx - w * 2.6 - w * w * 1.2, hy + 0.9 * e * (1 - kv) + w * 1.1 + 0.35 * ala * kv); c.scale(-1.95 * (1 + 0.35 * w), 1.95 * (1 + 0.35 * w)); c.rotate(0.12 + 0.35 * e * (1 - kv) + 0.25 * kv); cappelloUccello(c, kv, ala); c.restore(); });
      S.q = P(mix(1.3, -0.6, ss(1, 3, b)), mix(12.9, 13.6, k), mix(6.4, 9.5, ss(0.8, 3, b)), mix(-0.55, 0.35, k), -0.10, 0.10 * sin(PI * b), 16); break;
    }
    case 7: {                                                              // e si posa sulla testa di lei
      const o = { ...ridono, luci: pieno(12) }, a = ss(0, 1.9, b), [hx, hy] = puntoTesta('lei', { x: -6.3, ...o }, [-0.85, 3.02]), ala = sin(b * PI * 3) * (1 - 0.75 * ss(1.8, 2.2, b)); lei(o); S.st = [1.6, 0.5, 1.3];
      dis(c => { c.save(); c.translate(mix(1.5, hx, a), mix(14.5, hy, a) + 1.6 * sin(PI * a) + 0.3 * e); c.scale(-1.75, 1.75); cappelloUccello(c, 1, ala); c.restore(); });
      S.q = P(mix(-4.6, -6.9, a), 11.2, mix(10.5, 7.0, k), mix(0.60, -0.40, ss(0, 1, k)), -0.05, -0.10 * sin(PI * b), 16); break;
    }
    case 8: {                                                              // buonanotte: la mezza fetta si rovescia ed e' una barca
      const j = ss(0.8, 4.5, b), bo = 2.9 + 0.75 * sin(PI * b / 2), an = 0.12 * sin(PI * b / 2 + 0.9), z = 1.55; S.luce = LUCE.notte; S.muro = 0; S.mare = 1; S.libero = 1; S.L = [0.30, 0.45, 0.84]; S.luna = [0.9, mix(9.0, 11.4, k), 8.8, 1]; S.st = [1.1, 0.95, 0.7]; S.studio = VIOLA;
      dis(c => { for (let q = 0; q < 22; q++) { const X = ((q * 7.31) % 26) - 13, Y = 9 + ((q * 4.77) % 13); if (Math.hypot(X - 0.9, Y - 10.5) < 9.6) continue; c.save(); c.translate(X, Y); c.scale(0.10, 0.10); c.rotate(t + q); corpo(c, 'ruota', 'ruota', 0); c.restore(); } });
      dis(c => { c.save(); c.translate(0.4, bo); c.rotate(an); creatura(c, false, { x: mix(4.2, 2.35, j), y: -2.5, s: 0.86, sorriso: 0.8, incl: 0.10 * j, luci: pieno(12), gambeK: 0, t });
        c.save(); c.translate(mix(-4.2, -1.75, j), 0); c.fillStyle = c.strokeStyle = '#000'; busto(c, 5.4); c.translate(0.02, 5.8); c.scale(1.95, 1.95); testa(c, true, { bocca: 0, sorriso: 0.9, ride: 0, t, incl: 0.04 * j }); c.restore();
        c.scale(z, z); c.rotate(PI); corpo(c, 'mezza', 'mezza', 0); c.restore(); });
      const dk = x => bo + sin(an) * (x - 0.4); pLei({ x: 5.6, y: dk(5.6), h: 1.9 }); pLui({ x: 6.7, y: dk(6.7), h: 2.0 }); const E = ss(0.05, 0.62, k); S.q = Qmix(Q(0.6, 9.4, 13.2, 0.6, -0.2), Q(0.8, 9.4, 28, 0.8, -0.4), E); S.q.roll = -0.16 * sin(PI * b / 2) * (1 - 0.4 * E); Object.assign(V, { ry: mix(-0.50, 0.42, ss(0, 1, k)), rx: 0.10 * sin(PI * b / 2 + 0.6), rz: 0.05 * sin(PI * b / 2), d: 1.95 - 0.22 * sin(PI * k) - 0.05 * p }); S.vento = 0.6; break;
    }
    case 9: {                                                              // il ballo: a ogni battito un'altra cosa
      const j = min(7, i), kk = scatto(f, 3.0, 8), salta = abs(sin(PI * b)) ** 0.7, sw = ss(3.6, 4.6, b), giri = ['mezzogiorno', 'prato', 'alba', 'tramonto', 'mezzogiorno'], q = min(3, floor(bb / 2));
      const ali = v => v === 'farfalla' ? 0.62 + 0.38 * abs(cos(t * 9)) : 1, tonde = v => ['ruota', 'fiore', 'orologio'].includes(v) ? b * 0.5236 : 0; S.libero = 1;
      S.luce = luceMix(LUCE[giri[q]], LUCE[giri[q + 1]], ss(1.75, 2, bb - q * 2)); S.st = [1.15, 0.5, 1.2];
      lui({ x: mix(2.2, -7.0, sw), y: 0.9 * salta, ...ridono, da: LUI_FORME[j], a: LUI_FORME[j + 1], k: kk, luci: pieno(12), ang: 0.09 * dondola, giro: -tonde(LUI_FORME[j + 1]), verso: sw < 0.5 ? -1 : 1, salto: 0.6 * e });
      lei({ x: mix(-6.8, 2.0, sw), y: 0.9 * salta, ...ridono, da: LEI_FORME[j], a: LEI_FORME[j + 1], k: kk, luci: pieno(12), ang: -0.09 * dondola, giro: tonde(LEI_FORME[j + 1]), sx: ali(LEI_FORME[j + 1]), verso: sw < 0.5 ? 1 : -1, calcio: 0.7 * salta });
      pLei({ x: -3.0 }); pLui({ x: -1.6 }); const ya = 0.50 * Math.cos(PI * b / 2); S.q = P(-2.3 + 1.2 * sin(PI * b / 4), 8.0, 24 - 2.0 * p, ya, 0.02, 0.05 * sin(PI * b / 2), 30); V.ry = -0.22 * Math.cos(PI * b / 2); break;
    }
    case 10: {                                                             // tutto e' un ingranaggio, finche' si prendono per mano
      const fermo = b < 3.6 ? b : b < 5.6 ? 3.6 + 0 * b : 3.6 + (b - 5.6) * 1.8, g = floor(fermo * 2) / 2 + 0.5 * molla((fermo * 2 % 1) * P0 / 2, 5, 13), m = ss(3.2, 4.4, b), w = g * TAU / 12; S.luce = luceMix(LUCE.mezzogiorno, LUCE.tramonto, ss(0.3, 1, k) * 0.8); S.st = [1.1, 0.4, 1];
      dis(c => { for (const [X, Y, s, d, v] of [[-7.4, 5.2, 1.0, 1, 'ruota'], [1.15, 3.1, 0.88, -1, 'fiore'], [-2.7, 11.0, 0.82, -1, 'orologio'], [4.6, 9.6, 0.9, 1, 'ruota'], [-10.5, 13, 0.8, -1, 'fiore']]) { c.save(); c.translate(X, Y); c.scale(s, s); c.rotate(-w * d + (d < 0 ? TAU / 24 : 0)); corpo(c, v, v, 0); c.restore(); } });
      const xa = -2.98 + 0.06 * m, xb = -1.92 - 0.06 * m; pLei({ x: xa }); pLui({ x: xb }); S.gente.push(['mani', { x1: xa, x2: xb, h: 2.2, k: m }]); const E = ss(0, 0.55, k); S.q = Qmix(P(-2.4, 4.6, 13, 0.60, 0.10, 0.08, 20), P(-2.45, 1.75, 5.2, -0.20, 0.06, 0, 20), E); if (b > 5.6) S.q = Qmix(P(-2.45, 1.75, 5.2, -0.20, 0.06, 0, 20), P(-2.4, 4.0, 13, -0.55, 0.12, -0.10, 20), ss(5.6, 8, b)); break;
    }
    case 11: {                                                             // cento: dentro il cappotto c'e' un altro muro, con loro due piu' vecchi
      const h = bb / 2, j = floor(h), v = h - j, z = j + 1 - (1 - v) ** 2.4; S.rep = 1; S.st = [0.85, 0.2, 0.9]; dis(c => cento(c, { y: 100, z, e, t })); S.gente.push([c => cento(c, { y: 100, z, e, t, persone: 1 }), {}]); S.q = Q(0, 111.25, 22.5, 0, 111); S.q.roll = 0.10 * sin(PI * h) ; V.ry = 0.14 * sin(PI * h); break;
    }
    case 12: {                                                             // la casa si sdraia, i dodici vetri si mettono in fila: e' un treno, e parte
      const ST = 1.6, ca = b < ST ? 0 : ss(ST, 3.0, b), kk = ss(2.2, 3.5, b) + 0.05 * sin(min(1, max(0, b - 3.5) / 1.5) * PI * 3) * (b > 3.5 ? 1 : 0), via = max(0, b - 5), X = 0.34 * via ** 2.25, z = 0.66, rit = p * (b > 3.6 ? 0.10 : 0);
      S.luce = luceMix(LUCE.mezzogiorno, LUCE.tramonto, ss(0.05, 0.8, k)); S.L = [mix(-0.42, -0.62, k), 0.30, 0.76]; S.libero = 1; S.via = [B[INIZIO[12]] + ST * P0, 0, 3, 0];
      lei({ sorriso: mix(0.6, -1, ss(2, 5, b)), luci: pieno(12).map(q => q * mix(1, 0.75, k)), incl: 0.02 - 0.06 * ss(5, 9, b), calcio: 0 });
      if (b < ST) lui({ ...SAGOMA.o, luci: pieno(12) });
      else dis(c => { const cx = mix(1.7, 3.6, ca) + X, cy = mix(6.65, 3.05, ca) + 1.3 * sin(PI * ca) + rit, s = mix(1, z, ca), hx = mix(1.7, cx + 4.65 * z, ca), hy = mix(10.8, cy + 2.35 * z, ca) + 0.8 * sin(PI * ca); c.fillStyle = c.strokeStyle = '#000';
        const fu = max(0, b - 3.4); if (fu > 0) { c.fillStyle = '#ffd98a'; for (let q = 0; q < 14; q++) { const na = q * 0.75, eta = fu - na; if (eta < 0) continue; const x0 = 3.6 + 0.34 * max(0, 3.4 + na - 5) ** 2.25 + 8.0 * z; c.beginPath(); c.arc(x0 - eta * 0.55 + 0.3 * sin(q * 2 + eta), 5.0 + eta * 1.55, min(1.35, 0.30 + eta * 0.25), 0, TAU); c.globalAlpha = max(0, 1 - eta / 6); c.fill(); } c.globalAlpha = 1; c.fillStyle = '#000'; c.fillRect(cx + 7.6 * z, cy + 1.2 * z, 0.85 * z, 1.5 * z); }
        c.save(); c.translate(hx, hy); c.scale(1.95 * mix(-1, 1, ss(0.3, 0.7, ca)), 1.95 * mix(1, 0.86, ca)); testa(c, false, { bocca: 0, sorriso: -0.8, ride: 0, t, incl: 0.02, salto: 0.25 * rit * 10 * 0 }); c.restore();
        c.save(); c.translate(cx, cy); c.rotate(-0.55 * sin(PI * ca)); c.scale(s, s); corpo(c, 'cappotto', 'treno', kk); c.restore();
        if (ca > 0.6) { const r = 0.21 * ss(0.6, 1, ca); for (const q of [-8, -5.4, -1.2, 1.4, 4.4, 8.0]) { c.save(); c.translate(cx + q * z, 1.02); c.scale(r, r); c.rotate(-X / 0.97); corpo(c, 'ruota', 'ruota', 0); c.restore(); } } });
      pLei({ gira: ss(4, 6, b) }); const xp = -0.8 + max(0, b - 3.6) * 1.15; if (b < 10.8) pLui({ x: xp, passo: b > 3.6 ? b : 0 });
      const A = ss(4.2, 8.2, b), C = ss(9.4, 12, b); S.q = Qmix(Qmix(P(-1.8, 7.4, 24, -0.30 * (1 - ss(0, 2, b)), 0, 0, 34), P(5.8, 5.4, 19, 0.72, 0.02, -0.05, 34), A), P(-1.0, 7.6, 25.5, 0, 0, 0, 34), C); break;
    }
    case 13: {                                                             // da sola: prova a ridere, sempre piu' piano. Il muro si spoglia, la tela e' tagliata, dietro c'e' il sole
      let r = 0, ee = 0; for (const [c, a] of [[2, 1], [6, 0.6], [10, 0.28]]) { const q = b - c; if (q > 0 && q < 2.4) { r = a * ss(0, 0.3, q) * (1 - ss(1.4, 2.4, q)); ee = r * e; } }
      const giu = ss(1, 14, b), luci = vuoto(12); ORD.slice(0, 6).forEach((q, x) => luci[q] = (1 - ss(10 - x * 1.6, 11.6 - x * 1.6, b * 0.82)) * 0.8);
      S.luce = luceMix(LUCE.tramonto, LUCE.viola, ss(0, 0.9, k)); S.L = [-0.62, 0.30, 0.76]; lei({ x: mix(-6.3, -4.6, giu), s: mix(1, 0.50, giu), ride: r, e: ee, bocca: r * (0.5 + 0.5 * e), sorriso: mix(-1, 1, r), incl: 0.02 + 0.20 * giu, luci }); pLei();
      S.via = [t0 + 0.9, 5.0, 2, 0.30]; S.buco = ss(1.5, 5, b); S.st = [1.1, 0.35, 1]; S.q = Qmix(P(-1.0, 7.6, 25.5, 0, 0, 0, 34), P(-1.2, 8.0, 25.5, 0, 0, 0, 34), ss(0, 1, k)); S.vento = 0.5;
      const E = ss(2.5, 9, b), Z = ss(10, 15, b); Object.assign(V, { ry: mix(-1.02 * E, -0.25, Z), d: mix(1.95, 2.75, E) - 0.5 * Z, rx: 0.10 * E * (1 - Z), x: 0.06 * E }); break;
    }
    case 14: {                                                             // tela quasi nuda, e lei
      const o = { sorriso: -1 + 1.2 * ss(2, 3.4, b) * (1 - ss(4, 5.2, b)) + trema(0.06), incl: 0.10 + 0.05 * k }, E = ss(0.35, 1, k), [ox, oy] = puntoTesta('lei', { x: -6.3, ...o }, [0.78, 1.80]); S.luce = luceMix(LUCE.viola, LUCE.notte, 0.45 * k); lei(o); S.cop = [0, 0.22, 1, 0]; S.st = [1.2, 0.4, 1]; S.trema = 0.0018;
      S.q = Qmix(P(-5.9, 10.5, 5.4, 0, 0, 0, 24), P(ox, oy, 1.5, 0, 0, 0, 24), E); Object.assign(V, { ry: mix(-0.25, 0, ss(0, 0.6, k)), d: mix(2.25, 1.95, ss(0, 0.6, k)) - 0.05 * p }); break;
    }
    case 15: {                                                             // l'occhio: l'iride e' un limone, nella pupilla lui che si allontana
      const apre = ss(0.2, 1.3, b) * (1 - 0.95 * (b > 2.9 && b < 3.35 ? sin(PI * (b - 2.9) / 0.45) : 0)) * (1 - ss(4.7, 5.6, b)); S.rep = 1; S.luce = luceMix(LUCE.viola, LUCE.notte, 0.3); S.st = [1.3, 0.4, 1];
      dis(c => occhio(c, { y: 100, ap: apre, giro: 0.10 * b, t: battito(t) / 2.15, lontano: ss(0.8, 4.8, b), gx: 0.5 * ss(1.5, 4, b), gy: 0.05 * sin(b), goccia: max(0, (b - 4.9) * 0.55) })); S.q = Qmix(Q(0, 101.6, 21, 0, 101), Q(0.6, 100.6, 16.5, 0.6, 100), ss(0, 1, k)); S.q.roll = -0.06 + 0.10 * k; break;
    }
    case 16: {                                                             // le pennellate rimaste fanno un sole, uno spicchio a battito. La camera esce: davanti alla tela adesso c'e' una persona sola
      const X = -2.2, Y = 14.4, s = 2.0, su = 20.6, vivo = max(0, b - su), torna = ss(0, 1.2, vivo), g = b < 15 ? 0 : (b - 15) * 0.5, ee = torna * e, E = ss(14.5, 21.5, b); S.libero = 1; S.cop = [0, 0, 1, 0.62]; S.sole = [X, Y, 4.6 * s]; S.arr = [t0 + 1.6 * P0, B[INIZIO[16] + 20], 2, 0];
      lei({ x: X, y: 0, s, su: -1.1, da: 'ruota', ride: torna, e: 0, bocca: torna * (0.75 + 0.35 * e), sorriso: 1, incl: -0.05 - 0.10 * ee, luci: pieno(12), giro: -g * TAU / 12, calcio: 0.45 * abs(sin(PI * b / 2)) ** 3 * torna });
      if (b < 15.5) pLei({ x: X - 0.1, h: 2.3 }); else S.fuori = [{ lei: 1, x: 0.00, z: 0.62, h: 0.125 }];
      S.st = [1.25, 0.2, 1]; S.trema = 0.0035 * ss(16, 20.3, b) * (1 - ss(20.4, 20.9, b)); S.q = Qmix(Q(X, 13.0, 37), Q(X, 13.7, 39.5), ss(0.05, 0.6, k)); S.fade = 1 - ss(66.7, 67.3, t);
      const Z = ss(0.6, 3.0, b) * (1 - ss(11.5, 17, b)), w = cl((b - 1.6) / 18.4) * TAU + 0.35, dx = 0.19 * sin(w), dy = 0.19 * cos(w);      // la camera insegue lo spicchio che si sta dipingendo
      Object.assign(V, { ry: mix(-2.6 * dx * Z, 0.50 - 0.16 * ss(21, 27, b), E), rx: mix(2.0 * dy * Z, -0.05, E), rz: 0.22 * sin(w) * Z, d: mix(1.95 - 0.88 * Z - 0.07 * p, 3.35, E), y: mix(-dy * Z, 0.10, E), x: mix(-dx * Z, 0.02, E) }); break;
    }
  }
  const eta = ((battito(t) * 2 % 1) + 1) % 1 * P0 / 2;
  for (const [w, o] of S.ombre) if (typeof w === 'string' && o.ride > 0.05 && o.corpoSi !== 0) S.risate.push({ p: puntoTesta(w, o), forza: o.ride * (n === 16 ? 0.7 : S.q.H < 14 ? 0.38 : 0.8), eta });
  if (S.q.yaw || S.q.pitch) { const h = S.q.H * 0.56 * (1 + 1.7 * abs(S.q.yaw) + abs(S.q.pitch)); S.finestra = [S.q.tx - h, S.q.ty - h, 2 * h, 2 * h]; }
  return S;
}
