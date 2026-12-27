// Motore: un solo insieme di pennellate per tutta la canzone. Cambiano posto, non vengono mai sostituite.
import { VERT, FRAG } from './scena.glsl.js';
import { QUAD, QUAD3, TENSOR, BLUR, STROKE_V, STROKE_F, LINO, PERSONE, STUDIO, FINISH } from './pittura.glsl.js';
import { creatura, persona, personaAlto, albero, mani } from './figure.js';
import { scena, quadroA, passaggio, SAGOMA, PASSI } from './regia.js';

export function crea(canvas, W, H, telaPx = 1400) {
  canvas.width = W; canvas.height = H;
  const gl = canvas.getContext('webgl2', { antialias: false, alpha: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
  if (!gl) throw new Error('Serve un browser con WebGL2');
  const prog = (v, f, at) => {
    const p = gl.createProgram();
    for (const [k, s] of [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]]) { const o = gl.createShader(k); gl.shaderSource(o, s); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(o)); gl.attachShader(p, o); }
    gl.bindAttribLocation(p, 0, at); gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
    const u = {}; for (let i = 0; i < gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i++) { const n = gl.getActiveUniform(p, i).name; u[n] = gl.getUniformLocation(p, n); } return { p, u };
  };
  const P = { scena: prog(VERT, FRAG, 'p'), tens: prog(QUAD, TENSOR, 'p'), blur: prog(QUAD, BLUR, 'p'), lino: prog(QUAD3, LINO, 'p'), gente: prog(QUAD3, PERSONE, 'p'), studio: prog(QUAD, STUDIO, 'p'), tratto: prog(STROKE_V, STROKE_F, 'q'), fine: prog(QUAD, FINISH, 'p') };
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  const HF = gl.getExtension('EXT_color_buffer_float') ? gl.RGBA16F : gl.RGBA8;
  const tex = (w, h, mip, fmt = gl.RGBA8, fil = gl.LINEAR) => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); if (w) gl.texStorage2D(gl.TEXTURE_2D, mip ? 1 + Math.floor(Math.log2(Math.max(w, h))) : 1, fmt, w, h);
    for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, mip ? gl.LINEAR_MIPMAP_LINEAR : fil], [gl.TEXTURE_MAG_FILTER, fil], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v); return t; };
  const fbo = (...ts) => { const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); ts.forEach((t, i) => gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0 + i, gl.TEXTURE_2D, t, 0)); gl.drawBuffers(ts.map((_, i) => gl.COLOR_ATTACHMENT0 + i)); return f; };
  const asp = W / H, sw = Math.round(W * 0.8), sh = Math.round(H * 0.8), gw = Math.round(W / 4), gh = Math.round(H / 4);
  const tela = () => { const c = document.createElement('canvas'); c.width = c.height = telaPx; return { c, g: c.getContext('2d'), t: tex(0, 0, 1) }; };
  const G2 = tex(gw, gh, 0, HF), f2 = fbo(G2), C = tex(W, H), Hm = tex(W, H), fP = fbo(C, Hm);
  const lati = [0, 1].map(() => { const A = tex(sw, sh, 1), G = tex(gw, gh, 0, HF); return { A, G, fA: fbo(A), fG: fbo(G), tele: [tela(), tela()] }; }), sagoma = tela();
  const bind = (i, t) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, t); };
  // rotazioni in colonne: destra/sinistra, su/giu', inclinazione
  const ruota = (ry, rx, rz = 0) => { const [a, b, c, d, e, f] = [Math.cos(ry), Math.sin(ry), Math.cos(rx), Math.sin(rx), Math.cos(rz), Math.sin(rz)], Y = [[a, 0, -b], [0, 1, 0], [b, 0, a]], X = [[1, 0, 0], [0, c, -d], [0, d, c]], Z = [[e, -f, 0], [f, e, 0], [0, 0, 1]], per = (A, B) => A.map(r => [0, 1, 2].map(j => r[0] * B[0][j] + r[1] * B[1][j] + r[2] * B[2][j])), M = per(per(Y, X), Z); return [0, 1, 2].flatMap(j => [M[0][j], M[1][j], M[2][j]]); };
  const camera = q => { const R = ruota(q.yaw || 0, q.pitch || 0), D = q.D, l = [(q.cx - q.camx) / D, (q.cy - q.camy) / D], tan = q.H / 2 / q.L; return { R, l, tan, cam: [q.camx, q.camy, D],
    vede([x, y]) { const d = [x - q.camx, y - q.camy, -D], v = [0, 1, 2].map(i => R[i * 3] * d[0] + R[i * 3 + 1] * d[1] + R[i * 3 + 2] * d[2]); if (v[2] > -.05) return [9, 9]; const a = (v[0] / -v[2] - l[0]) / tan, b = (v[1] / -v[2] - l[1]) / tan, c = Math.cos(q.roll), s = Math.sin(q.roll); return [.5 + (c * a - s * b) / asp / 2, .5 + (s * a + c * b) / 2]; } }; };
  const S = (q, o) => { for (const k in o) { const v = o[k]; let l = q.u[k]; if (l !== undefined) { Array.isArray(v) ? v.length === 9 ? gl.uniformMatrix3fv(l, false, v) : gl['uniform' + v.length + 'f'](l, ...v) : gl.uniform1f(l, v); continue; } l = q.u[k + '[0]']; if (l !== undefined) v[0].length === 9 ? gl.uniformMatrix3fv(l, false, v.flat()) : gl.uniform4fv(l, v.flat()); } };
  const samp = (q, o) => { for (const k in o) if (q.u[k] !== undefined) gl.uniform1i(q.u[k], o[k]); };
  const quad = () => gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  const finestra = (g, w) => g.setTransform(telaPx / w[2], 0, 0, -telaPx / w[3], -w[0] * telaPx / w[2], telaPx + w[1] * telaPx / w[3]);
  const carica = (t, c) => { bind(0, t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, c); gl.generateMipmap(gl.TEXTURE_2D); };

  { // la sagoma che lui lascia sulla tela quando se ne va
    const { g, c, t } = sagoma; g.fillStyle = '#000'; g.fillRect(0, 0, telaPx, telaPx); const m = document.createElement('canvas'); m.width = m.height = telaPx; const h = m.getContext('2d'); finestra(h, SAGOMA.w); creatura(h, false, SAGOMA.o); h.setTransform(1, 0, 0, 1, 0, 0); h.globalCompositeOperation = 'source-in'; h.fillStyle = '#fff'; h.fillRect(0, 0, telaPx, telaPx); g.drawImage(m, 0, 0); carica(t, c);
  }

  // scena -> immagine da dipingere e direzione dei contorni
  function prepara(L, s, t) {
    const q = s.q, hh = q.H / 2, m = 1.12, win = s.finestra || [q.cx - hh * m, q.cy - hh * m, 2 * hh * m, 2 * hh * m], cam = camera(q);
    L.tele.forEach(({ c, g, t: tx }, i) => {
      g.setTransform(1, 0, 0, 1, 0, 0); if (i) g.clearRect(0, 0, telaPx, telaPx); else { g.fillStyle = '#fff'; g.fillRect(0, 0, telaPx, telaPx); } finestra(g, win);
      if (i) for (const [w, o] of s.gente) typeof w === 'function' ? w(g) : w === 'albero' ? albero(g, ...o) : w === 'mani' ? mani(g, o) : s.alto ? personaAlto(g, w === 'lei', o) : persona(g, w === 'lei', o);
      else { for (const [x, y, r] of s.tondi) { g.fillStyle = '#000'; g.beginPath(); g.ellipse(x, y, r * 1.5, r * .95, Math.atan2(y, x) * 0 + s.tondiAng, 0, 7); g.fill(); }
        for (const [w, o] of s.ombre) typeof w === 'function' ? w(g, o) : creatura(g, w === 'lei', o); g.globalAlpha = 1;
        if (s.goccia && s.goccia[2] > .002) { const [x, y, r] = s.goccia; g.fillStyle = '#ffc414'; g.beginPath(); g.moveTo(x, y + r * 2.6); g.bezierCurveTo(x + r * .5, y + r * 1.2, x + r, y + r * .6, x + r, y); g.arc(x, y, r, 0, Math.PI, true); g.bezierCurveTo(x - r, y + r * .6, x - r * .5, y + r * 1.2, x, y + r * 2.6); g.fill(); } }
      carica(tx, c);
    });
    const c = s.luce, D = q.D, l = Math.hypot(...s.L);
    gl.disable(gl.BLEND); gl.useProgram(P.scena.p); gl.bindFramebuffer(gl.FRAMEBUFFER, L.fA); gl.viewport(0, 0, sw, sh); bind(0, L.tele[0].t); bind(1, L.tele[1].t); samp(P.scena, { uSh: 0, uPp: 1 });
    S(P.scena, { uRes: [sw, sh], uT: t, uCam: [q.camx, q.camy, D], uLook: cam.l, uR: cam.R, uFov: 2 * Math.atan(cam.tan), uRoll: q.roll, uMare: s.mare, uMuro: s.muro, uWin: win, uWall: c.wall, uShade: c.shade, uSkyT: c.skyT, uSkyH: c.skyH, uSun: c.sun, uGrassD: c.gD, uGrassL: c.gL, uBloom: c.bloom, uAlto: s.alto, uLibero: s.libero,
      uL: s.L.map(v => v / l), uPen: s.pen * Math.min(1, Math.max(.22, q.H / 26)), uWind: s.vento, uNight: c.night, uRep: s.rep, uFade: 1, uMoon: s.luna }); quad(); s.cam = cam;
    bind(0, L.A); gl.generateMipmap(gl.TEXTURE_2D);
    gl.useProgram(P.tens.p); gl.bindFramebuffer(gl.FRAMEBUFFER, L.fG); gl.viewport(0, 0, gw, gh); samp(P.tens, { uA: 0 }); S(P.tens, { uPx: [1.4 / gw, 1.4 / gh] }); quad();
    gl.useProgram(P.blur.p); samp(P.blur, { uA: 0 }); gl.bindFramebuffer(gl.FRAMEBUFFER, f2); bind(0, L.G); S(P.blur, { uD: [1.5 / gw, 0] }); quad(); gl.bindFramebuffer(gl.FRAMEBUFFER, L.fG); bind(0, G2); S(P.blur, { uD: [0, 1.5 / gh] }); quad();
  }

  // livelli di pennello, dal piu' largo al piu' fine (pixel su 1080 di base)
  const k = W / 1080, LIV = [[30, 96, 33, 4.4, .9, 0], [17, 56, 15, 3.2, .8, 1], [10, 30, 7.6, 2.2, .6, 2], [6.0, 17, 4.0, 1.3, .45, 3], [3.4, 8.5, 2.2, .4, .35, 4]].map(l => ({ l, nx: Math.ceil(W / (l[0] * k)) + 1, ny: Math.ceil(H / (l[0] * k)) + 1 }));

  // a chi va ogni pennellata: colori simili si danno il cambio
  const mazzi = {};
  function mazzo(n) {
    if (mazzi[n]) return mazzi[n];
    const p = PASSI[n], foto = [0, 1].map(i => { prepara(lati[i], scena(p.taglio + (i ? p.dopo : -p.prima) * .5, n - 1 + i), p.taglio); gl.bindFramebuffer(gl.FRAMEBUFFER, lati[i].fA); const b = new Uint8Array(sw * sh * 4); gl.readPixels(0, 0, sw, sh, gl.RGBA, gl.UNSIGNED_BYTE, b); return b; });
    return mazzi[n] = LIV.slice(0, 4).map(({ l, nx, ny }) => {
      // ogni pennellata e' un punto in cinque dimensioni (posto e colore): si scambiano le mete finche' il viaggio totale non si accorcia piu'
      const N = nx * ny, D5 = 5, pt = foto.map(b => { const v = new Float32Array(N * D5); for (let i = 0; i < N; i++) { const x = Math.min(sw - 1, ((i % nx) + .5) * l[0] * k / W * sw | 0), y = Math.min(sh - 1, ((i / nx | 0) + .5) * l[0] * k / H * sh | 0), o = (y * sw + x) * 4; v.set([x / sh, y / sh, b[o] / 255 * 1.25, b[o + 1] / 255 * 1.25, b[o + 2] / 255 * 1.25], i * D5); } return v; });
      const d = new Uint32Array(N).map((_, i) => i), [A, B] = pt; let z = 12345 + n * 77 + nx; const caso = () => (z = Math.imul(z, 1664525) + 1013904223 | 0, (z >>> 8) / 16777216);
      const scambia = (i, j) => { const p = i * D5, q = j * D5, u = d[i] * D5, v = d[j] * D5; let s = 0; for (let c = 0; c < D5; c++) s += (A[p + c] - A[q + c]) * (B[u + c] - B[v + c]); if (s < 0) { const m = d[i]; d[i] = d[j]; d[j] = m; } };
      for (let g = 0; g < 90; g++) { const R = g < 45 ? 1 : Math.pow(.90, g - 45); for (let i = 0; i < N; i++) { let j; if (R === 1) j = caso() * N | 0; else { const X = Math.round(i % nx + (caso() - .5) * nx * R), Y = Math.round((i / nx | 0) + (caso() - .5) * ny * R); if (X < 0 || Y < 0 || X >= nx || Y >= ny) continue; j = Y * nx + X; } if (j !== i) scambia(i, j); } }
      const t = tex(nx, ny, 0, gl.R32UI, gl.NEAREST); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, nx, ny, gl.RED_INTEGER, gl.UNSIGNED_INT, d); return t;
    });
  }
  const vuoto = tex(1, 1, 0, gl.R32UI, gl.NEAREST);

  // le due persone vere, davanti alla tela
  const fuori = tela(); { const { g, c, t } = fuori; c.width = 1024; c.height = 512; for (const lei of [true, false]) { g.setTransform(256, 0, 0, -256, lei ? 256 : 768, 500); persona(g, lei, { x: 0, y: 0, h: 1.72, t: 0 }); } carica(t, c); }

  function disegna(t) {
    const p = passaggio(t), K = p ? p.k : 0, n = p ? p.n : 0, piu = p ? mazzo(n) : null, a = scena(t, p ? n - 1 : quadroA(t)), b = p ? scena(t, n) : a;
    prepara(lati[0], a, t); if (p) prepara(lati[1], b, t); const L0 = lati[0], L1 = lati[p ? 1 : 0], due = [a, b], v = K < .5 ? a : b, k3 = K * K * (3 - 2 * K);
    // la vista: dove sta la camera rispetto al quadro
    const V = {}; for (const i of ['ry', 'rx', 'rz', 'x', 'y', 'd']) V[i] = a.vista[i] + (b.vista[i] - a.vista[i]) * k3 + (p ? Math.sin(Math.PI * Math.min(1, K * 1.05)) * (p.gira[i] || 0) : 0);
    const vi = { uVR: ruota(V.ry, V.rx, V.rz), uVT: [V.x, V.y, V.d, 2], uAsp: asp, uPosa: [0, 0, 0, 0] }, ferma = Math.max(0, 1 - 12 * (Math.abs(V.ry) + Math.abs(V.rx) + Math.abs(V.rz) + Math.abs(V.d - 1.95)));
    const cam = { uCR: due.map(s => s.cam.R), uCP: due.map(s => [...s.cam.cam, s.cam.tan]), uCL: due.map(s => [...s.cam.l, s.q.roll, asp]) };
    gl.bindFramebuffer(gl.FRAMEBUFFER, fP); gl.viewport(0, 0, W, H); gl.disable(gl.BLEND);
    const ge = v.fuori || [], stu = a.studio.map((x, i) => x + (b.studio[i] - x) * k3); gl.useProgram(P.studio.p); S(P.studio, { ...vi, uT: t, uStu: stu, uGe: [0, 1].map(i => ge[i] ? [ge[i].x, ge[i].z, ge[i].h, 1] : [0, 0, 0, 0]) }); quad();
    gl.useProgram(P.lino.p); bind(0, L0.G); bind(1, L1.G); bind(2, sagoma.t); samp(P.lino, { uG: 0, uGb: 1, uVu: 2, uLato: K < .5 ? 0 : 1 }); S(P.lino, { ...vi, ...cam, uRes: [W, H], uK: K, uWv: SAGOMA.w, uSag: v.via[2] > 1.5 ? 1 : 0, uBuco: v.buco }); quad();
    gl.useProgram(P.tratto.p); gl.enable(gl.BLEND); gl.blendFuncSeparate(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    bind(0, L0.A); bind(1, L0.G); bind(2, L1.A); bind(3, L1.G); bind(4, sagoma.t); samp(P.tratto, { uA: 0, uG: 1, uB: 2, uGb: 3, uVu: 4, uPi: 5 });
    const bo = [0, 1].map(i => { const r = v.risate[i]; return r ? [...v.cam.vede(r.p), r.forza, r.eta] : [0, 0, 0, 0]; }), vola = p || a.arr[2] || a.via[2] || bo[0][2] || bo[1][2];
    S(P.tratto, { ...vi, ...cam, uRes: [W, H], uT: t, uTick: Math.floor(t * 6 + 1e-4), uK: K, uForza: p ? p.forza : 0, uVolo: p ? p.volo : 0, uCaos: p ? p.caos : 1, uPer: v.per, uOr: p ? a.cam.vede(p.da).map(x => Math.min(1.5, Math.max(-.5, x))) : [.5, .5], uWv: SAGOMA.w, uSole: v.sole, uSt: due.map(s => [...s.st, s.trema]), uQu: due.map(s => [s.q.cx, s.q.cy, s.q.H * asp, s.q.H]), uCop: due.map(s => s.cop), uArr: due.map(s => s.arr), uVia: due.map(s => s.via), uBo: bo });
    LIV.forEach(({ l: [cell, len, wid, lod, jit, lev], nx, ny }, i) => {
      gl.uniform2i(P.tratto.u.uN, nx, ny); bind(5, piu && i < 4 ? piu[i] : vuoto); S(P.tratto, { uCell: cell * k, uLen: len * k, uWid: wid * k, uLod: Math.max(0, lod + Math.log2(k)), uJit: jit, uLevel: lev, uSeed: lev * 3.7 });
      if (vola && i < 3) { S(P.tratto, { uOmbra: 1 }); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, nx * ny); }
      S(P.tratto, { uOmbra: 0 }); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, nx * ny);
    });
    gl.useProgram(P.gente.p); samp(P.gente, { uA: 0 }); const liscio = (x, y, z) => { z = Math.min(1, Math.max(0, (z - x) / (y - x))); return z * z * (3 - 2 * z); };
    for (const [L, w] of [[L0, 1 - liscio(.10, .38, K)], [L1, p ? liscio(.62, .90, K) : 0]]) if (w > .01) { bind(0, L.A); S(P.gente, { ...vi, uForte: w, uFuori: 0 }); quad(); }
    for (const o of ge) { bind(0, fuori.t); S(P.gente, { ...vi, uPosa: [o.x, -.5, o.z, o.h * 1.163], uForte: 1, uFuori: 1, uParte: o.lei ? 0 : 1 }); quad(); }
    gl.disable(gl.BLEND); gl.useProgram(P.fine.p); gl.bindFramebuffer(gl.FRAMEBUFFER, null); bind(0, C); bind(1, Hm); samp(P.fine, { uC: 0, uH: 1 }); S(P.fine, { uRes: [W, H], uT: t, uFade: v.fade, uFermo: ferma }); quad();
  }
  disegna.prepara = async passo => { const v = Object.keys(PASSI); for (let i = 0; i < v.length; i++) { mazzo(+v[i]); passo?.((i + 1) / v.length); await new Promise(r => setTimeout(r)); } };
  return disegna;
}
