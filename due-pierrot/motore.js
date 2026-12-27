// Il motore: disegna uno o due mondi, ne ricava la direzione del pennello, poi dipinge.
import { QUAD, CAMPO, TRATTO_V, TRATTO_F, FONDO, FINE } from './pittura.glsl.js';
import { MONDI } from './mondi.glsl.js';
import { quando, SCENE, CARTA } from './regia.js';
import { firma } from './firma.js';
import { impacca } from './pierrot.js';
const { sin, cos, tan, max, min, ceil, round, hypot, log2 } = Math;
export function crea(canvas, W, H) {
  canvas.width = W; canvas.height = H;
  const gl = canvas.getContext('webgl2', { alpha: false, antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' }); if (!gl) throw new Error('serve un browser con WebGL2');
  if (!gl.getExtension('EXT_color_buffer_float') && !gl.getExtension('EXT_color_buffer_half_float')) throw new Error('questa scheda grafica non supporta i colori in virgola mobile'); gl.getExtension('OES_texture_float_linear');
  const prog = (vs, fs, nome) => { const p = gl.createProgram(); for (const [t, s] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) { const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw new Error(nome + ' ' + gl.getShaderInfoLog(o)); gl.attachShader(p, o); }
    gl.bindAttribLocation(p, 0, nome === 'tratto' ? 'q' : 'p'); gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(nome + ' ' + gl.getProgramInfoLog(p)); const u = {}; for (let i = 0; i < gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i++) { const a = gl.getActiveUniform(p, i); u[a.name.replace('[0]', '')] = gl.getUniformLocation(p, a.name); } return { p, u }; };
  const SU = (P, o) => { for (const k in o) { const l = P.u[k], v = o[k]; if (!l) continue; if (typeof v === 'number') gl.uniform1f(l, v); else if (k[0] === 'u' && k[1] === 'J') gl.uniform3fv(l, v); else if (k === 'uF') gl.uniform4fv(l, v); else if (v.length === 9) gl.uniformMatrix3fv(l, false, v); else gl['uniform' + v.length + 'f'](l, ...v); } };
  const tex = (w, h, f, mip) => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texStorage2D(gl.TEXTURE_2D, mip ? 6 : 1, f, w, h); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, mip ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR); for (const a of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, a, gl.CLAMP_TO_EDGE); return t; };
  const fbo = (...t) => { const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); t.forEach((x, i) => gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0 + i, gl.TEXTURE_2D, x, 0)); gl.drawBuffers(t.map((_, i) => gl.COLOR_ATTACHMENT0 + i)); return f; };
  const bind = (i, t) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, t); };
  const asp = W / H, sh = 540, sw = round(sh * asp), N = 7;
  const lato = () => { const A = tex(sw, sh, gl.RGBA8, 1), B = tex(sw, sh, gl.RGBA16F), G = tex(sw, sh, gl.RGBA16F); return { A, B, G, fA: fbo(A, B), fG: fbo(G) }; }, L = [lato(), lato()];
  const C = tex(W, H, gl.RGBA8), Hm = tex(W, H, gl.RGBA8), fC = fbo(C, Hm);
  const TF = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, TF); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, null); for (const [a, b] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, a, b);
  const pq = gl.createVertexArray(); gl.bindVertexArray(pq); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  const striscia = n => { const v = gl.createVertexArray(), a = []; for (let i = 0; i <= n; i++) for (const s of [-1, 1]) a.push(-1 + 2 * i / n, s); gl.bindVertexArray(v); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(a), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0); return { v, n: a.length / 2 }; };
  const lungo = striscia(8), corto = striscia(4), P = { campo: prog(QUAD, CAMPO, 'campo'), tratto: prog(TRATTO_V, TRATTO_F, 'tratto'), fine: prog(QUAD, FINE, 'fine'), fondo: prog(QUAD, FONDO, 'fondo') }, mp = {};
  const mondo = n => mp[n] ??= prog(QUAD, MONDI[n], n), quad = () => { gl.bindVertexArray(pq); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); };
  gl.useProgram(P.campo.p); gl.uniform1i(P.campo.u.uA, 0); gl.uniform1i(P.campo.u.uB, 1); gl.useProgram(P.fondo.p); gl.uniform1i(P.fondo.u.uA0, 0); gl.uniform1i(P.fondo.u.uA1, 3); gl.useProgram(P.fine.p); gl.uniform1i(P.fine.u.uC, 0); gl.uniform1i(P.fine.u.uH, 1); gl.uniform1i(P.fine.u.uF, 2); gl.useProgram(P.tratto.p); ['uA0', 'uB0', 'uG0', 'uA1', 'uB1', 'uG1'].forEach((n, i) => gl.uniform1i(P.tratto.u[n], i));
  const sott = (a, b) => a.map((x, i) => x - b[i]), un = a => { const l = hypot(...a) || 1; return a.map(x => x / l); }, vet = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const cam = c => { const f = un(sott(c.ta, c.ro)), r0 = un(vet(f, c.su || [0, 1, 0])), u0 = vet(r0, f), a = cos(c.roll || 0), s = sin(c.roll || 0), r = r0.map((x, i) => x * a + u0[i] * s), u = u0.map((x, i) => x * a - r0[i] * s); return { ca: [...r, ...u, ...f], fo: 1 / tan((c.fov || 60) * Math.PI / 360), ro: c.ro }; };
  const ossa = (f, g, n) => { if (!f) return {}; const a = impacca(f, n), b = impacca(g, n); return { uJ: a.v, uJ1: b.v, uF: a.f }; };
  // dove stanno le figure sulla tela: li' il pittore prende il pennello piu' fine
  const riquadro = (l, c) => { let x0 = 9, y0 = 9, x1 = -9, y1 = -9; for (const x of l) if (x.f) { const a = cam(x), [r, u, f] = [0, 3, 6].map(i => a.ca.slice(i, i + 3)), pr = (d, b) => d.reduce((s, v, i) => s + v * b[i], 0); for (const p of x.f) if (p) for (const j of p.j.slice(0, 23)) { const d = sott(j, a.ro), z = pr(d, f); if (z < .05) continue; const m = .3 * p.s * a.fo / z, X = pr(d, r) / z * a.fo, Y = pr(d, u) / z * a.fo; x0 = min(x0, (X - m) / asp); x1 = max(x1, (X + m) / asp); y0 = min(y0, Y - m); y1 = max(y1, Y + m); } }
    if (x1 < -1.1 || x0 > 1.1 || y1 < -1.1 || y0 > 1.1 || x1 < x0) return null; const g = (v, S, n) => max(0, min(n, Math.floor(((v * .5 + .5 + .1) / 1.2 * S * 1.2) / c / 12) * 12)), nx = ceil(W * 1.2 / c), ny = ceil(H * 1.2 / c), a = g(x0, W, nx), b = g(y0, H, ny), e = min(nx, g(x1, W, nx) + 12), h = min(ny, g(y1, H, ny) + 12); return e > a && h > b ? [a, b, e - a, h - b] : null; };
  function vedi(l, q, t) {
    const s = SCENE[q.n], dt = 1 / 60, x = s.fa(q.u, t, q.k, q.b), y = s.fa(q.u - dt, t - dt, q.k, q.b1), a = cam(x), b = cam(y), M = mondo(s.m); gl.useProgram(M.p); gl.bindFramebuffer(gl.FRAMEBUFFER, l.fA); gl.viewport(0, 0, sw, sh); gl.disable(gl.BLEND);
    SU(M, { uRo: a.ro, uCa: a.ca, uFo: a.fo, uRo1: b.ro, uCa1: b.ca, uFo1: b.fo, uT: t, uDt: dt, uAsp: asp, uB: q.b, uP: q.p, uK: q.k, uS: x.s || [0, 0, 0, 0], ...ossa(x.f, y.f, s.nf || 2) }); quad(); bind(0, l.A); gl.generateMipmap(gl.TEXTURE_2D);
    gl.useProgram(P.campo.p); gl.bindFramebuffer(gl.FRAMEBUFFER, l.fG); bind(0, l.A); bind(1, l.B); SU(P.campo, { uPx: [1 / sw, 1 / sh] }); quad(); return x;
  }
  const k = H / 1350, LIV = [[46, 230, 74, 3.2, 0, .34], [27, 150, 40, 2.4, 1, .24], [16, 92, 20, 1.6, 2, .17], [9.5, 50, 10, .8, 3, .13], [5.6, 24, 5, 0, 4, .12], [3.5, 17, 4.4, 0, 5, .11]].map(l => ({ l, nx: ceil(W * 1.2 / (l[0] * k)), ny: ceil(H * 1.2 / (l[0] * k)) }));
  function disegna(tempo) {
    const g = quando(tempo), t = g.T, x = vedi(L[0], g.a, t), y = g.b ? vedi(L[1], g.b, t) : x, l1 = L[g.b ? 1 : 0], M0 = x.maniera || [1, 1, .3, .16], M1 = y.maniera || [1, 1, .3, .16];
    gl.bindFramebuffer(gl.FRAMEBUFFER, fC); gl.viewport(0, 0, W, H); gl.clearColor(.34, .24, .15, 1); gl.clear(gl.COLOR_BUFFER_BIT); gl.disable(gl.BLEND); gl.useProgram(P.fondo.p); bind(0, L[0].A); bind(3, l1.A); SU(P.fondo, { uRes: [W, H], uK: g.K, uOr: g.da || [.5, .5] }); quad(); gl.useProgram(P.tratto.p); gl.enable(gl.BLEND); gl.blendFuncSeparate(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    [L[0].A, L[0].B, L[0].G, l1.A, l1.B, l1.G].forEach((q, i) => bind(i, q)); SU(P.tratto, { uRes: [W, H], uT: t, uK: g.K, uKv: g.Kv, uOr: g.da || [.5, .5], uM0: M0, uM1: M1 });
    LIV.forEach(({ l: [c, len, w, lod, lev, tol], nx, ny }) => { let ist = nx * ny; if (lev === 5) { const q = riquadro([x, y], c * k); if (!q) return; gl.uniform4i(P.tratto.u.uRg, ...q); ist = q[2] * q[3]; } const s = lev < 4 ? lungo : corto; gl.uniform2i(P.tratto.u.uN, nx, ny); SU(P.tratto, { uCell: c * k, uLen: len * k, uWid: w * k, uLod: lod, uLev: lev, uTol: tol, uVita: g.K > 0 ? .26 : lev < 1 ? .62 : lev < 3 ? .50 : .40 }); gl.bindVertexArray(s.v); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, s.n, ist); });
    gl.disable(gl.BLEND); gl.useProgram(P.fine.p); gl.bindFramebuffer(gl.FRAMEBUFFER, null); bind(0, C); bind(1, Hm);
    if (g.firma > 0) { bind(2, TF); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, firma(g.firma)); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); }
    SU(P.fine, { uFi: g.firma > 0 ? 1 : 0, uFr: [.22, .085, .56, .56 * asp / 4] }); SU(P.fine, { uRes: [W, H], uFade: g.fade, uCarta: CARTA }); quad();
  }
  disegna.prepara = async passo => { const v = [...new Set(SCENE.map(s => s.m))]; for (let i = 0; i < v.length; i++) { mondo(v[i]); passo?.((i + 1) / v.length); await new Promise(r => setTimeout(r)); } };
  return disegna;
}
