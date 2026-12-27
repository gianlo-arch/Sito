// La firma: una linea sola, scritta a mano libera lettera per lettera.
const L = {
  g: [1.35, 'M.9,.82C.6,1.1 .05,.95 .05,.45C.05,.0 .6,-.08 .88,.5L.97,.95L.80,-.7C.68,-1.35 .02,-1.25 .06,-.92C.12,-.55 .85,-.25 1.35,.3'],
  i: [.72, 'M0,.3L.28,.95C.18,.4 .16,.05 .38,.05C.54,.05 .64,.2 .72,.3', 'M.40,1.42L.43,1.50'],
  a: [1.36, 'M.9,.82C.6,1.1 .05,.95 .05,.45C.05,.0 .55,-.08 .85,.45L.96,.95C.84,.4 .86,.05 1.05,.05C1.18,.05 1.28,.16 1.36,.3'],
  n: [1.22, 'M0,.3C.1,.62 .2,1.02 .3,.92C.38,.8 .2,.3 .2,0C.3,.5 .6,1.02 .78,.92C.94,.8 .72,.3 .78,.1C.84,-.02 1.08,.1 1.22,.3'],
  s: [1.0, 'M0,.3C.2,.5 .4,.9 .48,1.08C.5,.7 .88,.48 .70,.14C.6,-.06 .3,-.02 .2,.12M.70,.14C.8,.08 .92,.2 1.0,.3'],
  e: [.98, 'M0,.3C.3,.38 .76,.6 .70,.86C.64,1.06 .24,1.0 .2,.5C.2,.0 .7,-.05 .98,.3'],
  t: [.86, 'M0,.3L.38,.9L.56,1.75C.4,1. .22,.05 .5,.05C.66,.05 .78,.18 .86,.3', 'M.08,1.16C.4,1.1 .8,1.22 1.12,1.2'],
};
let tela, tratti, tot;
function prepara() {
  tela = Object.assign(document.createElement('canvas'), { width: 1024, height: 256 }); tratti = []; tot = 0; let x = 0; const poi = [], k = 82, W = [...'giansenista'].reduce((a, c) => a + L[c][0], 0), x0 = (1024 - W * k) / 2;
  const via = (d, x) => { const n = d.replace(/([MLC])/g, ' $1 ').trim().split(/[\s,]+/); let y = 0; const o = n.map(v => /[MLC]/.test(v) ? (y = 0, v) : (y++ % 2 ? 150 - v * k : x0 + (x + +v + .0) * k)).join(' '); const p = document.createElementNS('http://www.w3.org/2000/svg', 'path'); p.setAttribute('d', o); const l = p.getTotalLength(); const t = { p, l, da: tot }; tot += l; tratti.push(t); };
  for (const c of 'giansenista') { const [w, d, extra] = L[c]; via(d, x); if (extra) poi.push([extra, x]); x += w; } poi.forEach(a => via(...a));
}
export function firma(quanto) {
  if (!tela) prepara(); const c = tela.getContext('2d'); c.setTransform(1, 0, 0, 1, 0, 0); c.fillStyle = '#000'; c.fillRect(0, 0, 1024, 256); c.transform(1, 0, -.18, 1, 26, 0); c.fillStyle = '#fff'; const fin = quanto * tot;
  for (const { p, l, da } of tratti) { const m = Math.min(l, fin - da); let a = p.getPointAtLength(0); for (let s = 0; s <= m; s += 1.5) { const b = p.getPointAtLength(s), an = Math.atan2(b.y - a.y, b.x - a.x), r = 6.2 + 4.2 * Math.abs(Math.sin(an + .5)) + .8 * Math.sin((da + s) * .05); c.beginPath(); c.arc(b.x, b.y, r, 0, 7); c.fill(); a = b; } }
  return tela;
}
