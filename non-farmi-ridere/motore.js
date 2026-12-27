// Motore: un solo insieme di pennellate per tutta la canzone. Cambiano posto, non vengono mai sostituite.
import { VERT, FRAG } from './scena.glsl.js';
import { QUAD, TENSOR, BLUR, STROKE_V, STROKE_F, LINO, FINISH } from './pittura.glsl.js';
import { ombraLei, ombraLui, persona, personaAlto, albero } from './figure.js';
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
  const P = { scena: prog(VERT, FRAG, 'p'), tens: prog(QUAD, TENSOR, 'p'), blur: prog(QUAD, BLUR, 'p'), lino: prog(QUAD, LINO, 'p'), tratto: prog(STROKE_V, STROKE_F, 'q'), fine: prog(QUAD, FINISH, 'p') };
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  const HF = gl.getExtension('EXT_color_buffer_float') ? gl.RGBA16F : gl.RGBA8;
  const tex = (w, h, mip, fmt = gl.RGBA8, fil = gl.LINEAR) => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); if (w) gl.texStorage2D(gl.TEXTURE_2D, mip ? 1 + Math.floor(Math.log2(Math.max(w, h))) : 1, fmt, w, h);
    for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, mip ? gl.LINEAR_MIPMAP_LINEAR : fil], [gl.TEXTURE_MAG_FILTER, fil], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v); return t; };
  const fbo = (...ts) => { const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); ts.forEach((t, i) => gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0 + i, gl.TEXTURE_2D, t, 0)); gl.drawBuffers(ts.map((_, i) => gl.COLOR_ATTACHMENT0 + i)); return f; };
  const sw = Math.round(W * 0.8), sh = Math.round(H * 0.8), gw = Math.round(W / 4), gh = Math.round(H / 4);
  const tela = () => { const c = document.createElement('canvas'); c.width = c.height = telaPx; return { c, g: c.getContext('2d'), t: tex(0, 0, 1) }; };
  const G2 = tex(gw, gh, 0, HF), f2 = fbo(G2), C = tex(W, H), Hm = tex(W, H), fP = fbo(C, Hm);
  const lati = [0, 1].map(() => { const A = tex(sw, sh, 1), G = tex(gw, gh, 0, HF); return { A, G, fA: fbo(A), fG: fbo(G), tele: [tela(), tela()] }; }), sagoma = tela();
  const bind = (i, t) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, t); };
  const S = (q, o) => { for (const k in o) { const v = o[k]; let l = q.u[k]; if (l !== undefined) { Array.isArray(v) ? gl['uniform' + v.length + 'f'](l, ...v) : gl.uniform1f(l, v); continue; } l = q.u[k + '[0]']; if (l !== undefined) gl.uniform4fv(l, v.flat()); } };
  const samp = (q, o) => { for (const k in o) if (q.u[k] !== undefined) gl.uniform1i(q.u[k], o[k]); };
  const quad = () => gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4), asp = W / H;
  const finestra = (g, w) => g.setTransform(telaPx / w[2], 0, 0, -telaPx / w[3], -w[0] * telaPx / w[2], telaPx + w[1] * telaPx / w[3]);
  const carica = (t, c) => { bind(0, t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, c); gl.generateMipmap(gl.TEXTURE_2D); };

  { // la sagoma che lui lascia sulla tela quando se ne va
    const { g, c, t } = sagoma; g.fillStyle = '#000'; g.fillRect(0, 0, telaPx, telaPx); const m = document.createElement('canvas'); m.width = m.height = telaPx; const h = m.getContext('2d'); finestra(h, SAGOMA.w); ombraLui(h, SAGOMA.o); h.setTransform(1, 0, 0, 1, 0, 0); h.globalCompositeOperation = 'source-in'; h.fillStyle = '#fff'; h.fillRect(0, 0, telaPx, telaPx); g.drawImage(m, 0, 0); carica(t, c);
  }

  // scena -> immagine da dipingere e direzione dei contorni
  function prepara(L, s, t) {
    const q = s.q, hh = q.H / 2, m = 1.12, win = [q.cx - hh * m, q.cy - hh * m, 2 * hh * m, 2 * hh * m];
    L.tele.forEach(({ c, g, t: tx }, i) => {
      g.setTransform(1, 0, 0, 1, 0, 0); if (i) g.clearRect(0, 0, telaPx, telaPx); else { g.fillStyle = '#fff'; g.fillRect(0, 0, telaPx, telaPx); } finestra(g, win);
      if (i) for (const [w, o] of s.gente) w === 'albero' ? albero(g, ...o) : s.alto ? personaAlto(g, w === 'lei', o) : persona(g, w === 'lei', o);
      else { for (const [x, y, r] of s.tondi) { g.fillStyle = '#000'; g.beginPath(); g.ellipse(x, y, r * 1.5, r * .95, Math.atan2(y, x) * 0 + s.tondiAng, 0, 7); g.fill(); }
        for (const [w, o] of s.ombre) (w === 'lei' ? ombraLei : ombraLui)(g, o);
        if (s.goccia && s.goccia[2] > .002) { const [x, y, r] = s.goccia; g.fillStyle = '#ffc414'; g.beginPath(); g.moveTo(x, y + r * 2.6); g.bezierCurveTo(x + r * .5, y + r * 1.2, x + r, y + r * .6, x + r, y); g.arc(x, y, r, 0, Math.PI, true); g.bezierCurveTo(x - r, y + r * .6, x - r * .5, y + r * 1.2, x, y + r * 2.6); g.fill(); } }
      carica(tx, c);
    });
    const c = s.luce, D = q.D, l = Math.hypot(...s.L);
    gl.disable(gl.BLEND); gl.useProgram(P.scena.p); gl.bindFramebuffer(gl.FRAMEBUFFER, L.fA); gl.viewport(0, 0, sw, sh); bind(0, L.tele[0].t); bind(1, L.tele[1].t); samp(P.scena, { uSh: 0, uPp: 1 });
    S(P.scena, { uRes: [sw, sh], uT: t, uCam: [q.camx, q.camy, D], uLook: [(q.cx - q.camx) / D, (q.cy - q.camy) / D], uFov: 2 * Math.atan(hh / D), uRoll: q.roll, uWin: win, uWall: c.wall, uShade: c.shade, uSkyT: c.skyT, uSkyH: c.skyH, uSun: c.sun, uGrassD: c.gD, uGrassL: c.gL, uBloom: c.bloom, uAlto: s.alto, uLibero: s.libero,
      uL: s.L.map(v => v / l), uPen: s.pen * Math.min(1, Math.max(.22, q.H / 26)), uWind: s.vento, uNight: c.night, uRep: s.rep, uFade: 1, uWheel: [0, 0, 1, 0], uWheelA: [1, 0], uMoon: s.luna }); quad();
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
      const N = nx * ny, ord = foto.map(b => { const ch = new Float64Array(N); for (let i = 0; i < N; i++) { const x = Math.min(sw - 1, ((i % nx) + .5) * l[0] * k / W * sw | 0), y = Math.min(sh - 1, ((i / nx | 0) + .5) * l[0] * k / H * sh | 0), o = (y * sw + x) * 4, r = b[o], g = b[o + 1], u = b[o + 2];
        const caldo = Math.floor((r - u + 255) / 34), chiaro = Math.floor((r * .3 + g * .5 + u * .2) / 26); ch[i] = (caldo * 16 + (caldo & 1 ? 15 - chiaro : chiaro)) * 1e4 + (x / sw * 3 + y / sh * 2) * 1e3; } return Uint32Array.from({ length: N }, (_, i) => i).sort((a, c) => ch[a] - ch[c]); });
      const d = new Uint32Array(N); for (let i = 0; i < N; i++) d[ord[0][i]] = ord[1][i];
      const t = tex(nx, ny, 0, gl.R32UI, gl.NEAREST); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, nx, ny, gl.RED_INTEGER, gl.UNSIGNED_INT, d); return t;
    });
  }
  const vuoto = tex(1, 1, 0, gl.R32UI, gl.NEAREST);

  function disegna(t) {
    const p = passaggio(t), K = p ? p.k : 0, n = p ? p.n : 0, piu = p ? mazzo(n) : null, a = scena(t, p ? n - 1 : quadroA(t)), b = p ? scena(t, n) : a;
    prepara(lati[0], a, t); if (p) prepara(lati[1], b, t); const L0 = lati[0], L1 = lati[p ? 1 : 0], due = [a, b], v = K < .5 ? a : b;
    gl.bindFramebuffer(gl.FRAMEBUFFER, fP); gl.viewport(0, 0, W, H); gl.useProgram(P.lino.p); bind(0, L0.G); bind(1, L1.G); samp(P.lino, { uG: 0, uGb: 1 }); S(P.lino, { uRes: [W, H], uK: K }); quad();
    gl.useProgram(P.tratto.p); gl.enable(gl.BLEND); gl.blendFuncSeparate(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    bind(0, L0.A); bind(1, L0.G); bind(2, L1.A); bind(3, L1.G); bind(4, sagoma.t); samp(P.tratto, { uA: 0, uG: 1, uB: 2, uGb: 3, uVu: 4, uPi: 5 });
    const uv = (s, [x, y]) => [(x - s.q.cx) / (s.q.H * asp) + .5, (y - s.q.cy) / s.q.H + .5], bo = [0, 1].map(i => { const r = v.risate[i]; return r ? [...uv(v, r.p), r.forza, r.eta] : [0, 0, 0, 0]; });
    const vola = p || a.arr[2] || a.via[2] || bo[0][2] || bo[1][2];
    S(P.tratto, { uRes: [W, H], uT: t, uTick: Math.floor(t * 6 + 1e-4), uK: K, uForza: p ? p.forza : 0, uPer: v.per, uOr: p ? uv(a, p.da) : [.5, .5], uWv: SAGOMA.w, uSole: v.sole, uSt: due.map(s => [...s.st, s.trema]), uQu: due.map(s => [s.q.cx, s.q.cy, s.q.H * asp, s.q.H]), uCop: due.map(s => s.cop), uArr: due.map(s => s.arr), uVia: due.map(s => s.via), uBo: bo });
    LIV.forEach(({ l: [cell, len, wid, lod, jit, lev], nx, ny }, i) => {
      gl.uniform2i(P.tratto.u.uN, nx, ny); bind(5, piu && i < 4 ? piu[i] : vuoto); S(P.tratto, { uCell: cell * k, uLen: len * k, uWid: wid * k, uLod: Math.max(0, lod + Math.log2(k)), uJit: jit, uLevel: lev, uSeed: lev * 3.7 });
      if (vola && i < 3) { S(P.tratto, { uOmbra: 1 }); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, nx * ny); }
      S(P.tratto, { uOmbra: 0 }); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, nx * ny);
    });
    gl.disable(gl.BLEND); gl.useProgram(P.fine.p); gl.bindFramebuffer(gl.FRAMEBUFFER, null); bind(0, C); bind(1, Hm); bind(2, L0.A); bind(3, L1.A); samp(P.fine, { uC: 0, uH: 1, uA: 2, uB: 3 }); S(P.fine, { uRes: [W, H], uT: t, uFade: v.fade, uK: K }); quad();
  }
  disegna.prepara = async passo => { const v = Object.keys(PASSI); for (let i = 0; i < v.length; i++) { mazzo(+v[i]); passo?.((i + 1) / v.length); await new Promise(r => setTimeout(r)); } };
  return disegna;
}
