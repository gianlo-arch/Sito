// I mondi dove corrono i due Pierrot. Ognuno ha la sua materia, la sua scala, la sua luce e i suoi colori.
// m(p) = distanza; gM = materia; mat() = colore in luce e in ombra, direzione del pennello, dov'era il punto un attimo prima.
import { PIERROT } from './pierrot.glsl.js';
const TESTA = `#version 300 es
precision highp float; precision highp int;
in vec2 v; layout(location=0) out vec4 O0; layout(location=1) out vec4 O1;
uniform vec3 uRo,uRo1; uniform mat3 uCa,uCa1; uniform float uFo,uFo1,uT,uDt,uAsp,uB,uP,uK; uniform vec4 uS; uniform sampler2D uAt;
#define PI 3.14159265
float gM,gL; vec3 gRd; vec3 gQ,gP; vec3 sole;
uint U(uint x){ x^=x>>16; x*=0x45d9f3bu; x^=x>>16; x*=0x45d9f3bu; x^=x>>16; return x; }
float h1(float n){ return float(U(floatBitsToUint(n+3.5))&0xffffffu)/16777216.; }
float h2(vec2 p){ return float(U(floatBitsToUint(p.x+7.13)^(U(floatBitsToUint(p.y+1.7))))&0xffffffu)/16777216.; }
float vn(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y); }
float fb(vec2 p){ return .5*vn(p)+.3*vn(p*2.1+7.)+.2*vn(p*4.3+3.); }
mat2 R(float a){ float c=cos(a),s=sin(a); return mat2(c,s,-s,c); }
float smin(float a,float b,float k){ float h=max(k-abs(a-b),0.)/k; return min(a,b)-h*h*k*.25; }
float smax(float a,float b,float k){ return -smin(-a,-b,k); }
float tri(float x){ return abs(fract(x)-.5)*2.; }
float box(vec3 p,vec3 b){ vec3 q=abs(p)-b; return length(max(q,0.))+min(max(q.x,max(q.y,q.z)),0.); }
float box2(vec2 p,vec2 b){ vec2 q=abs(p)-b; return length(max(q,0.))+min(max(q.x,q.y),0.); }
float cap(vec3 p,vec3 a,vec3 b,float r1,float r2){ vec3 pa=p-a,ba=b-a; float h=clamp(dot(pa,ba)/dot(ba,ba),0.,1.); return length(pa-ba*h)-mix(r1,r2,h); }
vec3 rampa(vec3 a,vec3 b,vec3 c,float t){ return t<.5?mix(a,b,t*2.):mix(b,c,t*2.-1.); }
void set(inout float d,float e,float m){ if(e<d){ d=e; gM=m; } }
float arco(vec2 p,float w,float h){ return min(box2(p-vec2(0.,h*.5),vec2(w,h*.5)),length(p-vec2(0.,h))-w); }
float rip(float x,float c){ return x-round(x/c)*c; }
`;
const CODA = `
vec3 nor(vec3 p,float e){ vec2 k=vec2(1.,-1.); return normalize(k.xyy*m(p+k.xyy*e)+k.yyx*m(p+k.yyx*e)+k.yxy*m(p+k.yxy*e)+k.xxx*m(p+k.xxx*e)); }
#ifndef TINTA
void tinta(vec3 p,vec3 n,float mt,inout vec3 ch,inout vec3 sc){}
#endif
float ombra(vec3 p,vec3 l,float mx){ gO=1.; float t=OMB0,r=1.; for(int i=0;i<OMBN;i++){ float d=m(p+l*t); r=min(r,OMBK*d/t); t+=clamp(d,OMB0*.6,mx*.12); if(r<.02||t>mx) break; } gO=0.; return clamp(r,0.,1.); }
float occ(vec3 p,vec3 n,float s){ float a=0.,w=1.; for(int i=1;i<=4;i++){ float h=s*float(i); a+=w*max(h*PASSO-m(p+n*h),0.)/PASSO; w*=.6; } return clamp(1.-a/s*.55,0.,1.); }
vec2 prj(vec3 p,vec3 o,mat3 c,float f){ vec3 q=(p-o)*c; return q.xy/max(q.z,.02)*f; }
void main(){
  vec2 u=(v*2.-1.)*vec2(uAsp,1.); vec3 rd=normalize(uCa*vec3(u,uFo)), ro=uRo; sole=normalize(SOLE); gRd=rd; prepara();
  float t=T0,d=0.; bool ok=false; for(int i=0;i<PASSI;i++){ d=m(ro+rd*t); if(d<.0008*t+EPS){ ok=true; break; } t+=d*PASSO; if(t>LONT) break; }
  if(!ok&&t<LONT&&d<TOLL*t) ok=true;
  vec3 col,ta,pv; float fino=0.; vec3 p=ro+rd*t;
  if(ok){ float dd=m(p); float mt=gM,qh=gH; int qw=gW,qk=gK; vec3 q=gQ,ql=gL3; vec3 n=nor(p,max(.0012*t,EPS)); gM=mt; gQ=q; gW=qw; gK=qk; gH=qh; gL3=ql; gL=0.; pv=p; ta=vec3(0.); vec3 ch,sc; float lu=1.; if(mt==FIG){ matPier(p,n,ch,sc,ta,pv,fino); DOPO } else mat(p,n,rd,t,ch,sc,ta,pv,fino,lu); tinta(p,n,mt,ch,sc);
    float nl=max(dot(n,sole),0.); if(nl>0.&&lu>0.) nl*=ombra(p+n*EPS*6.,sole,OMBL); float ao=occ(p,n,AOS); nl=smoothstep(.02,mt==FIG?FLU:LUA,nl)*lu; if(mt==FIG) ao=mix(1.,ao,.5);
    col=mix(sc*mix(.55,1.,ao),ch,nl); col+=ch*sc*(1.-abs(2.*nl-1.))*.35; col=mix(col,ch,gL); gM=mt; aria(col,p,rd,t,n); }
  else { t=LONT; p=ro+rd*t; pv=p; col=cielo(rd,ta,fino); }
  VELO
  vec2 a=prj(p,ro,uCa,uFo), z=prj(pv,uRo1,uCa1,uFo1), b=prj(p+ta*t*.02,ro,uCa,uFo)-a; float lb=length(b); vec2 dr=lb>1e-5?b/lb:vec2(0.); vec2 c2=vec2(dr.x*dr.x-dr.y*dr.y,2.*dr.x*dr.y)*smoothstep(0.,.004,lb);
  O0=vec4(clamp(col,0.,1.),fino); O1=vec4(c2,clamp((a-z)*.5/uDt,-6.,6.));
}`;
const D = (o = {}) => { const d = { SOLE: 'vec3(.5,.7,.3)', T0: '.02', EPS: '.002', PASSI: '90', PASSO: '.8', LONT: '90.', OMB0: '.06', OMBN: '26', OMBK: '14.', OMBL: '24.', AOS: '.25', TOLL: '.02', VELO: '', DOPO: '', LUA: '.85', FLU: '.55', ...o }; return Object.entries(d).map(([k, v]) => `#define ${k} ${v}`).join('\n') + '\n'; };
const C = { NERO: [.070, .075, .075], PRU: [.06, .14, .20], PET: [.10, .25, .28], VEN: [.055, .13, .11], VER: [.12, .27, .21], MUS: [.29, .33, .18], OLI: [.46, .45, .23], TER: [.55, .62, .45], CEL: [.72, .77, .63], OCR: [.80, .56, .20], OCS: [.62, .40, .14], GIA: [.91, .77, .45], ACI: [.87, .80, .30], SIE: [.57, .26, .13], MAT: [.71, .34, .22], SAN: [.48, .10, .08], SAS: [.25, .055, .055], CIN: [.87, .32, .13], CAR: [.88, .67, .52], CAS: [.70, .45, .36], OSS: [.93, .88, .76], BIA: [.97, .94, .85], GRI: [.53, .59, .60], GRS: [.29, .35, .37], UMB: [.21, .14, .10], MAL: [.46, .35, .39], MAS: [.24, .17, .21], BLU: [.17, .30, .45], AZZ: [.44, .58, .64], ROS: [.90, .55, .50] };
const FIRMA = 'void mat(vec3 p,vec3 n,vec3 rd,float t,out vec3 ch,out vec3 sc,out vec3 ta,inout vec3 pv,out float fi,inout float lu){', ARIA = 'void aria(inout vec3 c,vec3 p,vec3 rd,float t,vec3 n){', CIELO = 'vec3 cielo(vec3 rd,out vec3 ta,out float fi){';
const mondo = (def, corpo, nf = 2) => TESTA + PIERROT(nf) + D(def) + corpo.replace('@MAT', FIRMA).replace('@ARIA', ARIA).replace('@CIELO', CIELO).replace(/%(\w+)%/g, (_, k) => `vec3(${C[k].map(x => x.toFixed(3)).join()})`) + CODA;

// anche in ombra le figure hanno volume: una luce debole, fissa alla camera, che scolpisce le pieghe
const PIEGHE = '{ float k_=.5+.5*dot(n,uCa*normalize(vec3(-.62,.62,-.48))); sc*=mix(.50,1.62,k_*k_*(3.-2.*k_)); }';
export const MONDI = {
// 1. Il pontile: ringhiere che corrono in fondo, acqua nera, un cielo a onde di sangue. Un secondo pontile arriva di sbieco.
pontile: mondo({ SOLE: 'vec3(-.62,.42,.50)', LONT: '240.', PASSI: '110' }, `
void prepara(){}
float molo(vec3 p){ float d=box2(vec2(p.x,p.y+.12),vec2(1.3,.11)); float z=rip(p.z,2.4),x=abs(p.x)-1.22; if(p.y<1.6&&abs(x)<1.5){ d=min(d,box(vec3(x,p.y-.5,z),vec3(.055,.62,.055))); d=min(d,box2(vec2(x,p.y-1.08),vec2(.085,.05))); d=min(d,box2(vec2(x,p.y-.60),vec2(.035,.035))); } d=min(d,box(vec3(x+.12,p.y+1.8,z),vec3(.11,1.6,.11))); return d; }
float m(vec3 p){ float d=(p.y+2.1+.24*sin(p.x*.45+uT*1.6+1.5*sin(p.z*.21))+.13*sin(p.z*.8-uT*2.4+p.x*.3))*.8; gM=1.; gQ=p; set(d,molo(p),2.); vec3 q=p-vec3(0.,0.,uS.x); q.xz=q.xz*R(.5); float a=molo(q); if(a<d){ d=a; gM=2.; gQ=q; } figure(d,p); return d; }
vec3 onde(vec3 rd,out vec3 ta){ float a=atan(rd.x,rd.z), y=rd.y*7.5+.95*sin(a*2.6+uT*.9)+.50*sin(a*5.7+rd.y*5.-uT*1.4)+.25*sin(a*11.+rd.y*9.); float k=y*.5; float i=floor(k),f=fract(k); ta=vec3(cos(a),.42*cos(a*2.6+uT*.9)+.30*cos(a*5.7+rd.y*5.-uT*1.4),-sin(a)); int n=int(mod(i,5.)); vec3 c0=n==0?%CIN%:n==1?%SAN%:n==2?%OCR%:n==3?%CIN%:%GIA%, c1=n==4?%CIN%:n==0?%SAN%:n==1?%OCR%:n==2?%CIN%:%GIA%; return mix(c0,c1,smoothstep(.55,.95,f)); }
@MAT ta=vec3(1.,0.,0.); fi=.1; if(gM<1.5){ vec3 q; vec3 r=reflect(rd,normalize(vec3(n.x*.6,1.,n.z*.6))); vec3 c=onde(r,q); float b=smoothstep(.35,.75,fb(vec2(p.x*.10,p.z*.55+uT*.5))); ch=mix(%PRU%,c*.80,b*.75); sc=mix(%PRU%*.7,c*.45,b*.5); ta=vec3(1.,0.,.25*cos(p.x*.4)); return; }
  float k=floor(gQ.z/.34), r=h1(k); bool su=n.y>.7&&gQ.y<.1; ch=su?mix(%OCR%,%CAS%,r):mix(%OCS%,%CIN%,.3); sc=su?mix(%VEN%,%SAS%,r*.6):%PRU%*.7; if(su&&fract(gQ.z/.34)<.12) ch*=.35; vec2 l=su?vec2(1.,0.):vec2(0.,1.); if(gQ.z!=p.z) l=vec2(l.x*.878-l.y*.479,l.x*.479+l.y*.878); ta=vec3(l.x,0.,l.y); if(!su&&abs(n.y)<.5&&abs(rip(gQ.z,2.4))<.07) ta=vec3(0.,1.,0.); fi=su?.30:.55; }
@ARIA c=mix(c,%SAN%,(1.-exp(-t*.006))*.8); }
@CIELO fi=0.; vec3 c=onde(rd,ta); float a=atan(rd.x,rd.z), h=.075+.045*sin(a*2.+.6)+.03*sin(a*5.); if(rd.y<h){ c=mix(%PRU%,%BLU%,smoothstep(h-.05,h,rd.y)*.7); ta=vec3(cos(a),.3*cos(a*2.+.6),-sin(a)); } return c; }
`),
// 2. I portici: il sole basso passa sotto gli archi, e in ogni striscia di luce corre l'ombra di lui
portici: mondo({ SOLE: 'vec3(.900,.205,.05)', LONT: '220.', PASSI: '110', OMBL: '60.', OMBN: '46', OMBK: '46.', AOS: '.4', LUA: '.17' }, `
void prepara(){}
float m(vec3 p){ float d=p.y; gM=1.; gQ=p; float z=rip(p.z,5.); float w=max(abs(p.x-6.7)-.55,p.y-10.5); w=max(w,-arco(vec2(z,p.y),1.75,3.3)); w=min(w,box2(vec2(p.x-6.7,p.y-10.6),vec2(.85,.18))); w=min(w,box2(vec2(p.x-6.7,p.y-5.9),vec2(.72,.12))); set(d,w,2.);
  float v=max(-13.-p.x>0.?-(-13.-p.x):p.x+13.,p.y-12.); float z2=rip(p.z,6.4); v=max(v,-max(arco(vec2(z2,p.y),2.1,4.),-(p.x+15.5))); set(d,v,3.);
  vec3 q=p-vec3(1.,0.,uS.x); float to=max(length(q.xz)-3.2-.25*step(17.,p.y),p.y-19.); to=min(to,length(q-vec3(0.,19.,0.))-2.6); set(d,to,4.); figure(d,p); return d; }
@MAT ta=vec3(0.,0.,1.); fi=.12; if(gM<1.5){ float f=fb(p.xz*vec2(.25,.12)); ch=mix(%OCR%,%GIA%,f); sc=mix(%VEN%,%PRU%,.5*f); ta=vec3(1.,0.,.12); return; }
  if(gM<2.5){ ch=mix(%OSS%,%CAR%,.4*h1(floor(p.z/5.))); sc=mix(%VEN%*1.2,%PET%,smoothstep(2.,10.,p.y)*.8); if(abs(n.x)>.5){ vec2 w=vec2(rip(p.z,2.5),p.y-8.); if(box2(w,vec2(.42,.75))<0.){ ch=%NERO%; sc=%NERO%; } ta=vec3(0.,p.y>5.9?0.:1.,p.y>5.9?1.:.0); } fi=.3; return; }
  if(gM<3.5){ ch=mix(%MAT%,%CAR%,step(5.9+.5,p.y)*.6); sc=%SAS%; if(p.x<-13.4){ ch=%NERO%; sc=%NERO%; } ta=vec3(0.,1.,0.); fi=.25; return; }
  ch=%CIN%; sc=%SAN%*.6; ta=vec3(-n.z,0.,n.x); if(p.y>17.){ ch=%OSS%; sc=%PET%; } }
@ARIA c=mix(c,%ACI%,(1.-exp(-t*.004))*.7); }
@CIELO fi=0.; ta=vec3(1.,.1,0.); return mix(%ACI%,%VER%,smoothstep(.0,.42,rd.y+.06*fb(rd.xz*4.))); }
`),
// 3. Il nastro: una strada sola con due facce. Lui corre sopra, lei sotto, i piedi contro i piedi.
nastro: mondo({ SOLE: 'uCa*vec3(-.55,.62,-.60)', FLU: '.4', LONT: '170.', PASSI: '120', PASSO: '.62', OMBL: '20.' }, `
void prepara(){}
vec4 via(vec3 p,float s){ float z=p.z; vec2 c=vec2(2.4*sin(z*.11),1.9*sin(z*.17+1.)); float a=z*.20*s+.5*sin(z*.1); vec2 q=p.xy-c; return vec4(dot(q,vec2(cos(a),sin(a))),dot(q,vec2(-sin(a),cos(a))),z,a); }
float strada(vec4 q,float w){ float d=box2(q.xy,vec2(w,.15))-.03; float x=abs(q.x)-w+.12, z=rip(q.z,4.); if(abs(q.y)<2.9){ if(q.x>0.){ d=min(d,max(length(vec2(x,z))-.075,abs(q.y)-2.3)); d=min(d,length(vec3(x,abs(q.y)-2.45,z))-.22); } } return d; }
float m(vec3 p){ vec4 q=via(p,1.); float d=strada(q,2.2); gM=1.; gQ=q.xyz; vec3 k=p-vec3(26.,9.,8.); k.xz=k.xz*R(.9); q=via(k,-1.); float e=strada(q,3.4); if(e<d){ d=e; gM=2.; gQ=q.xyz; } k=p-vec3(-20.,-17.,0.); k.xz=k.xz*R(-.5); q=via(k,.7); e=strada(q,4.2); if(e<d){ d=e; gM=3.; gQ=q.xyz; } k=p-vec3(0.,30.,60.); k.yz=k.yz*R(.7); k.xz=k.xz*R(1.2); q=via(k,.6); e=strada(q,5.); if(e<d){ d=e; gM=3.; gQ=q.xyz; } figure(d,p); return d; }
@MAT float z=gQ.z, x=gQ.x; bool co=abs(gQ.y)>.25; bool sopra=gQ.y>0.; float k=floor(z/2.), r=h1(k+gM*9.); bool bi=mod(k,2.)<.5; fi=.22; ta=vec3(cos(z*.20),sin(z*.20),0.);
  if(sopra){ ch=bi?%OSS%:%ROS%; sc=bi?%MAL%:%SAN%; } else { ch=bi?%GIA%:%OCR%; sc=bi?%PET%:%PRU%; } if(gM>1.5){ ch=mix(ch,gM<2.5?%CAS%:%TER%,.55); sc=mix(sc,%VER%,.5); ta=vec3(1.,.3,.2); }
  if(co){ ch=abs(gQ.y)>2.2?%ACI%:%UMB%*2.; sc=abs(gQ.y)>2.2?%OCR%:%VEN%; if(abs(gQ.y)>2.2) gL=.5; ta=vec3(-sin(z*.2),cos(z*.2),0.); fi=.7; } }
@ARIA c=mix(c,%VER%*1.1,1.-exp(-t*t*.00022)); }
@CIELO fi=0.; float a=atan(rd.y,rd.x), e=acos(clamp(rd.z,-1.,1.)); float s=sin(e*9.-uT*1.5+a*2.+1.4*sin(a*3.)); ta=vec3(-sin(a),cos(a),.2); vec3 c=mix(%VEN%*1.3,%VER%*1.25,smoothstep(-.6,.6,s)); c=mix(c,%TER%,smoothstep(.75,.98,s)*.5); return mix(c,%GIA%,smoothstep(.30,.05,e+.05*s)); }
`),
// 4. Il treno: vagoni rossi, vapore, un viadotto che scappa sotto. Si saltano i vuoti.
treno: mondo({ SOLE: 'vec3(-.58,.40,-.45)', LONT: '260.', PASSI: '120', OMBL: '30.', OMBK: '24.', PASSO: '.75' }, `
void prepara(){}
float m(vec3 p){ float zv=p.z+uS.x; float d=p.y+17.+.8*sin(zv*.05)*sin(p.x*.07); gM=1.; gQ=vec3(p.xy,zv); float z=rip(p.z,7.);
  float w=box(vec3(p.x,p.y+1.35,z),vec3(1.30,1.10,2.95))-.16; set(d,w,2.); set(d,box(vec3(p.x,p.y+2.95,z),vec3(1.0,.35,2.6)),3.); { vec2 q=vec2(rip(abs(z)-1.9,99.),p.y+3.05); float ru=max(length(q)-.62,abs(abs(p.x)-1.15)-.12); set(d,ru,3.); } set(d,box2(vec2(p.x,p.y+2.5),vec2(.3,.12)),3.);
  float vd=max(abs(p.x)-2.1,p.y+3.7); vd=max(vd,-arco(vec2(rip(zv,9.),p.y+17.),3.4,8.6)); vd=min(vd,box2(vec2(abs(p.x)-2.2,p.y+3.6),vec2(.18,.30))); set(d,vd,4.);
  if(p.x>-1.&&p.y>-4.){ float zs=p.z+uS.y, k=round(zs/4.4), r=h1(k); vec3 q=vec3(p.x-5.2-2.*r,p.y-1.8-1.6*h1(k+7.),zs-k*4.4); float s=length(q)-1.9-.9*r; q=vec3(p.x-8.,p.y-4.6-r,rip(zs+2.,4.4)); s=smin(s,length(q)-2.4,1.2); s+=.30*sin(p.x*1.7+uT)*sin(p.y*1.9)*sin(zs*1.6); set(d,s*.7,5.); }
  { vec3 q=vec3(p.x-46.,p.y+17.,rip(zv,70.)); float c=max(length(q.xz)-2.4+.03*q.y,q.y-30.); set(d,c,6.); q=vec3(p.x-30.,p.y+17.,rip(zv+20.,26.)); set(d,max(box(q-vec3(0.,2.5,0.),vec3(3.,2.5,4.)),-1e3),7.); }
  if(p.y>-.6) figure(d,p); return d; }
@MAT ta=vec3(0.,0.,1.); fi=.12; if(gM<1.5){ float f=fb(gQ.xz*.05); ch=mix(%OLI%,%OCR%,smoothstep(.3,.7,f)); sc=mix(%VEN%,%MUS%*.5,f); ta=vec3(.2,0.,1.); pv.z+=22.*uDt; return; }
  if(gM<2.5){ float z=rip(p.z,7.); bool su=n.y>.5; ch=su?%CAS%:%SAN%*1.35; sc=su?%SAS%:%SAS%*.7; if(!su&&abs(n.x)>.5){ vec2 w=vec2(rip(z,1.15),p.y+1.0); if(abs(z)<2.7&&box2(w,vec2(.34,.36))<0.){ ch=%ACI%; sc=%GIA%; gL=.8; } else if(abs(p.y+1.75)<.07) { ch=%OCR%; sc=%OCS%; } } fi=.30; return; }
  if(gM<3.5){ ch=%GRS%; sc=%NERO%; fi=.4; return; } if(gM<4.5){ ch=mix(%CAR%,%OCR%,.4); sc=%PRU%; ta=vec3(0.,1.,0.); pv.z+=22.*uDt; return; }
  if(gM<5.5){ ch=%BIA%; sc=mix(%CAS%,%MAL%,smoothstep(3.,-1.,p.y)); ta=cross(n,vec3(.3,.2,1.)); pv.z+=11.*uDt; return; } if(gM<6.5){ ch=%CIN%; sc=%SAS%; ta=vec3(0.,1.,0.); pv.z+=22.*uDt; return; } ch=%OSS%; sc=%PET%; pv.z+=22.*uDt; if(abs(n.x)>.5&&arco(vec2(rip(gQ.z,2.),p.y+17.),.55,1.8)<0.){ ch=sc=%NERO%; } }
@ARIA c=mix(c,%ACI%,(1.-exp(-t*.0065))*.85); }
@CIELO fi=0.; ta=vec3(0.,.06,1.); float y=rd.y+.05*sin(rd.z*5.); return mix(mix(%ACI%,%CEL%,smoothstep(0.,.25,y)),%PET%,smoothstep(.2,.75,y)); }
`),
// 5. Il bosco: tronchi neri che passano davanti come palpebre, la luna in piedi sull'acqua
bosco: mondo({ SOLE: 'vec3(-.40,.55,-.42)', LONT: '110.', PASSI: '100', PASSO: '.75', OMBL: '14.', LUA: '.55', FLU: '.4' }, `
const float S=4.6; void prepara(){}
float m(vec3 p){ float d=p.y+.18*sin(p.x*.6)*sin(p.z*.7)+.0; d=max(d,p.z-26.); gM=1.; gQ=p; set(d,p.y+1.2,4.); if(p.z<24.){ vec2 i=vec2(floor(p.x/S)+.5,floor(p.z/S)+.5); float r=h2(i),r2=h2(i+31.); vec2 c=i*S+vec2(1.0*(r-.5),.9*(r2-.5)); c+=vec2(.28*sin(p.y*.35+r*20.),.15*sin(p.y*.3+r2*20.))*min(p.y*.3,1.); float ra=.20+.26*r*r+.35*exp(-max(p.y,0.)*2.2); float e=length(p.xz-c)-ra-.02*sin(atan(p.x-c.x,p.z-c.y)*7.+p.y); vec2 f=S*.5-abs(p.xz-i*S); float bo=min(f.x,f.y)+.30; if(e<bo) set(d,e*.85,2.); else set(d,bo,2.); gQ=vec3(c.x,r,c.y); } if(p.y<3.&&p.z>-3.&&p.z<8.) figure(d,p); return d; }
vec3 lago(vec2 q,out vec3 ta){ ta=vec3(1.,.04,0.); float y=q.y; float x=q.x-uS.x; vec3 c=y>0.?mix(%AZZ%,%BLU%,smoothstep(0.,.45,y)):mix(%AZZ%*.9,%PET%,smoothstep(0.,-.14,y)); float b=sin(y*60.+3.*sin(x*4.)); if(y<0.) c=mix(c,%TER%,.35*smoothstep(.3,.9,b)); float l=length(vec2(x,y-.27)); c=mix(c,%GIA%,smoothstep(.16,.05,l)*.6); c=mix(c,%BIA%,smoothstep(.075,.066,l)); if(y<.012){ float w=.040+.018*sin(y*90.+uT*3.); c=mix(c,%GIA%,smoothstep(w,w*.6,abs(x))); } if(abs(y-.012)<.014+.012*sin(x*6.)) c=%PRU%; return c; }
@MAT ta=vec3(1.,0.,.3); fi=.12; if(gM>3.5){ vec2 q=rd.xy/max(rd.z,.05); ch=sc=lago(q,ta); lu=0.; gL=1.; return; } if(gM<1.5){ float f=fb(p.xz*.5); ch=mix(%CEL%,%AZZ%,f); sc=mix(%PET%,%BLU%,f); ta=vec3(1.,0.,.5*sin(p.x)); return; }
  ch=mix(%CAR%,%MAL%*1.2,gQ.y); sc=mix(%MAS%*1.1,%PRU%,gQ.y); ta=vec3(.1*sin(p.y),1.,0.); fi=.25; }
@ARIA c=mix(c,%AZZ%*.8,(1.-exp(-max(t-6.,0.)*.030))*(gM>3.5?0.:1.)); }
@CIELO fi=0.; return lago(rd.xy/max(rd.z,.05),ta); }
`),
// 6. Il giro: le mani nelle mani, il mondo intero che gira dietro il volto dell'altro
giro: mondo({ SOLE: 'uCa*vec3(-.60,.62,-.62)', LONT: '120.', PASSI: '90', OMBL: '14.' }, `
void prepara(){}
float m(vec3 p){ float d=p.y; gM=1.; gQ=p; float r=length(p.xz), a=atan(p.x,p.z), n=16., k=round(a/(2.*PI)*n), h=h1(k+3.); if(r>7.){ vec3 q=p; q.xz=q.xz*R(-k*2.*PI/n); q.z-=15.+2.*h; if(mod(k,2.)<.5){ float e=box(q-vec3(0.,2.6+1.8*h,0.),vec3(2.2,2.6+1.8*h,2.)); set(d,e,2.); gQ=q; } else { float e=(length(q.xz)-1.15*smoothstep(-.6,2.,q.y)*smoothstep(9.5+3.*h,1.5,q.y))*.7; e=max(e,q.y-9.5-3.*h); if(e<d) gQ=q; set(d,e,3.); } } if(r<3.5) figure(d,p); return d; }
@MAT vec3 g=normalize(vec3(p.z,0.,-p.x)); ta=g; fi=.1; if(gM<1.5){ float r=length(p.xz); float s=sin(r*2.6-uT*2.); ch=mix(%CAR%,%ROS%,smoothstep(-.5,.5,s)); sc=mix(%SAN%,%MAL%,.4); return; } float k=h1(floor(atan(p.x,p.z)*16./(2.*PI)+.5)); if(gM<2.5){ ch=k<.35?%OCR%:k<.7?%CIN%:%OSS%; sc=k<.35?%SIE%:k<.7?%SAS%:%PET%; if(abs(n.y)<.5&&arco(vec2(rip(gQ.x,1.4),gQ.y-.2),.42,1.5)<0.){ ch=sc=%VEN%; } fi=.05; return; } ch=%VER%; sc=%VEN%*.8; ta=normalize(g+vec3(0.,.8,0.)); }
@ARIA c=mix(c,%GIA%,(1.-exp(-t*.010))*.6); }
@CIELO fi=0.; float a=atan(rd.x,rd.z); ta=vec3(rd.z,.25*cos(a*3.),-rd.x); float y=rd.y*6.+.8*sin(a*3.)+.4*sin(a*7.+rd.y*5.); float f=fract(y*.5), i=floor(y*.5); vec3 c=mod(i,3.)<.5?%ACI%:mod(i,3.)<1.5?%TER%:%OCR%, e=mod(i,3.)<.5?%TER%:mod(i,3.)<1.5?%OCR%:%ACI%; return mix(c,e,smoothstep(.5,.95,f)); }
`),
// 7. Il pianeta: cosi' piccolo che la loro corsa lo fa girare
pianeta: mondo({ SOLE: 'vec3(cos(uS.y+.5)*.9,.62,.62)', LONT: '120.', PASSI: '110', OMBL: '14.', OMBK: '26.' }, `
const float R0=4.6; void prepara(){}
float m(vec3 p){ float r=length(p), d=r-R0; gM=1.; float th=atan(p.z,p.y), la=asin(clamp(p.x/max(r,.01),-1.,1.)); gQ=vec3(la*R0,r-R0,th-uS.x); if(r<R0+3.4){ float n=13., an=th-uS.x, k=round(an/(2.*PI)*n); float ce=k*2.*PI/n+uS.x; vec3 q=p; q.zy=vec2(dot(p.zy,vec2(cos(ce),-sin(ce))),dot(p.zy,vec2(sin(ce),cos(ce)))); float s=sign(q.x), h=h2(vec2(k,s)); float b=.52; q.x=abs(q.x); q.xy=vec2(q.x*cos(b)-q.y*sin(b),q.x*sin(b)+q.y*cos(b)); q.y-=R0; int t=int(floor(h*3.)); if(t==0){ float e=box(q-vec3(0.,.6,0.),vec3(.45,.75+.5*h,.62)); if(e<d) gQ=q; set(d,e,2.); } else if(t==1){ float e=max(length(q.xz)-.42*smoothstep(2.4,.2,q.y),abs(q.y-1.1)-1.3)*.7; set(d,e,3.); } else { float e=max(length(q.xz)-.30,q.y-1.9); e=min(e,max(length(q.xz)-.42,abs(q.y-1.9)-.10)); set(d,e,4.); }
   b=.98; q=p; q.zy=vec2(dot(p.zy,vec2(cos(ce),-sin(ce))),dot(p.zy,vec2(sin(ce),cos(ce)))); q.x=abs(q.x); q.xy=vec2(q.x*cos(b)-q.y*sin(b),q.x*sin(b)+q.y*cos(b)); q.y-=R0; float e=box(q-vec3(0.,.5,0.),vec3(.5,.5+.8*fract(h*7.),.5)); if(e<d) gQ=q; set(d,e,2.); }
  figure(d,p); return d; }
@MAT fi=.25; ta=normalize(cross(n,vec3(1.,0.,0.))); if(gM<1.5){ float x=abs(gQ.x); if(x<1.15){ bool bi=fract(gQ.z*6.)<.5; ch=bi?%GIA%:%OCR%; sc=bi?%SIE%:%UMB%; } else { float f=fb(vec2(gQ.x*2.,gQ.z*7.)); ch=mix(%OLI%,%TER%,f); sc=mix(%VEN%,%PRU%,f); } }
  else if(gM<2.5){ float h=h1(floor(gQ.y*0.+uB*0.)+floor(p.x)); ch=p.x>0.?%OSS%:%MAT%; sc=p.x>0.?%BLU%:%SAS%; if(abs(n.y)<.95&&arco(vec2(rip(gQ.z,.42),gQ.y-.12),.12,.42)<0.) ch=sc=%NERO%; fi=.45; } else if(gM<3.5){ ch=%VER%*1.3; sc=%VEN%*.7; } else { ch=%CIN%; sc=%SAN%*.6; fi=.4; } vec3 q=p; float w=uS.z*uDt; pv=vec3(p.x,p.y*cos(w)+p.z*sin(w),p.z*cos(w)-p.y*sin(w)); }
@ARIA }
@CIELO fi=0.; vec3 so=normalize(vec3(-cos(uS.y)*.95,.62*sin(uS.y)-.10,-1.)); float m_=dot(rd,so); float a=acos(clamp(m_,-1.,1.)); vec3 u=normalize(cross(rd,so)); ta=u; float s=sin(a*16.-uT*2.); vec3 c=mix(%PRU%,%BLU%,smoothstep(1.6,.3,a)*.8+.10*s); c=mix(c,%CIN%,smoothstep(.62,.20,a+.03*s)); c=mix(c,%ACI%,smoothstep(.27,.24,a)); return c; }
`),
// 8. Il gigante: lei corre sul petto di lui come su una collina di neve
gigante: mondo({ SOLE: 'vec3(-.70,.34,.30)', LONT: '420.', PASSI: '120', PASSO: '.80', OMBL: '60.', OMBN: '40', OMBK: '20.', AOS: '1.2', EPS: '.004' }, `
void prepara(){}
float m(vec3 p){ float d=p.y+7.; gM=1.; gQ=p; figure(d,p); return d; }
@MAT fi=.05; float f=fb(p.xz*.03); ch=mix(%SAN%,%MAT%,f); sc=mix(%SAS%,%MAS%,f); ta=vec3(1.,0.,.3*sin(p.x*.05)); }
@ARIA c=mix(c,%CAR%,(1.-exp(-t*.0045))*.8*smoothstep(-.95,-.35,rd.y)); }
@CIELO fi=0.; float a=atan(rd.x,rd.z); ta=vec3(cos(a),.15*cos(a*3.),-sin(a)); float y=rd.y+.05*sin(a*3.+uT*.5)+.03*sin(a*8.); return mix(mix(%CAR%,%CIN%,smoothstep(.05,.30,y)),%SAN%,smoothstep(.30,.85,y)); }
`),
// 9. La facciata: la strada e' in piedi, le finestre si accendono sotto i loro passi
facciata: mondo({ SOLE: 'uCa*vec3(-.55,.55,-.62)', LONT: '200.', PASSI: '120', OMBL: '14.', AOS: '.3' }, `
void prepara(){}
float m(vec3 p){ float d=1e3; gM=1.; gQ=p; float bl=round(p.x/20.), x=p.x-bl*20.; float h=bl==0.?uS.y:(20.+24.*h1(bl*3.+1.)), ar=bl==0.?0.:1.5+3.*h1(bl+9.); vec3 q=vec3(x,p.y,p.z-ar); float w=max(max(-q.z,abs(x)-9.2),p.y-h); vec2 c=vec2(rip(x-1.7,3.4),rip(p.y-1.9,3.8)); bool dentro=abs(x)<8.6&&p.y<h-1.; if(dentro){ w=max(w,-max(box2(c,vec2(.62,1.0)),q.z-.45)); } w=min(w,box(vec3(x,rip(p.y,11.4),q.z),vec3(9.4,.14,.22))); w=min(w,box(vec3(x,p.y-h,q.z-1.),vec3(9.7,.35,1.7)));
  if(dentro&&abs(q.z)<1.4){ vec3 s=vec3(abs(c.x)-.66,c.y,q.z); float an=.55; s.xz=s.xz*R(an); w=min(w,box(s-vec3(.30,0.,0.),vec3(.30,1.0,.035))); } if(w<d){ d=w; gQ=vec3(c,q.z); gM=2.+bl*.0; } gP=vec3(bl,x,h); float g=p.y+34.; set(d,g,1.); set(d,max(abs(p.x)-60.,p.z>-26.?1e3:-(p.z+26.)*-1.+0.),5.); if(p.z<1.) figure(d,p); return d; }
@MAT fi=.2; ta=vec3(0.,1.,0.); if(gM<1.5){ ch=%OCS%; sc=%VEN%*.8; float l=length(vec2(rip(p.x,9.),rip(p.z+13.,9.))); gL=smoothstep(2.4,.2,l); ch=mix(ch,%ACI%,gL); return; } if(gM>4.){ ch=%PET%; sc=%PRU%; return; }
  float bl=round(p.x/20.); bool c0=bl==0.; ch=c0?%MAT%:(mod(bl,2.)<.5?%OCR%:%CAS%); sc=c0?%SAN%*.75:%PET%*.8; if(gQ.z>.20&&abs(gQ.x)<.7){ vec2 id=vec2(round((p.x-1.7)/3.4),round((p.y-1.9)/3.8)); float acc=smoothstep(uS.x+3.5-3.*h2(id),uS.x-1.5-3.*h2(id),p.y); acc*=c0?1.:step(.55,h2(id+7.)); ch=mix(%NERO%,mix(%ACI%,%CIN%,.45*h2(id+3.)*step(.5,h2(id+5.))),acc); sc=ch; gL=1.; fi=.3; return; }
  if(gQ.z<-.05&&abs(gQ.y)<1.05&&abs(gQ.x)>.55&&abs(gQ.x)<1.7){ ch=%TER%; sc=%VEN%; fi=.5; if(fract(gQ.y*5.)<.25) ch*=.5; ta=vec3(1.,0.,.5); } }
@ARIA c=mix(c,%PRU%*1.2,1.-exp(-t*.012)); }
@CIELO fi=0.; float a=atan(rd.x,rd.y); ta=vec3(cos(a),-sin(a),0.); float s=sin(rd.z*14.+3.*sin(a*2.)+uT); return mix(%PRU%,%PET%,.5+.5*s)+%OCR%*.25*smoothstep(.2,-.3,rd.y); }
`),
// 10. L'onda nera: una massa di capelli e di notte che si arrotola sopra di loro
nera: mondo({ SOLE: 'vec3(-.35,.42,.80)', LONT: '200.', PASSI: '130', PASSO: '.55', OMBL: '30.', AOS: '.5' }, `
void prepara(){}
float fronte(float x,float y){ float H=17.+3.*sin(x*.13+1.)+1.5*sin(x*.37), k=y/H; return uS.x+2.5*sin(x*.17+uT)+1.2*sin(x*.41-uT*1.7)-7.*k*(1.-k)*2.2+13.*smoothstep(.45,1.05,k)*k; }
float m(vec3 p){ float d=p.y; gM=1.; gQ=p; float H=17.+3.*sin(p.x*.13+1.)+1.5*sin(p.x*.37); float f=p.z-fronte(p.x,p.y); float cre=.38*sin(p.x*2.1+2.*sin(p.y*.35+uT*2.)+p.y*.25)+.20*sin(p.x*4.7-p.y*.5+uT*3.); float w=smax(f+cre,p.y-H-cre*2.,3.)*.62; float sotto=length(vec2(p.z-uS.x-11.5-2.*sin(p.x*.17+uT),p.y-H*.80))-3.4-cre; w=smin(w,sotto*.7,2.5); set(d,w,2.); figure(d,p); return d; }
@MAT fi=.15; if(gM<1.5){ float v=abs(p.x+1.5*sin(p.z*.06))-3.1; float f=fb(p.xz*.3); ch=v<0.?mix(%OSS%,%GIA%,f*.6):mix(%CIN%*.9,%SIE%,f); sc=v<0.?%MAL%:%SAS%; ta=vec3(.06*cos(p.z*.06),0.,1.); return; }
  float s=sin(p.x*1.3+p.y*.3+3.*fb(p.xy*.2)); ch=mix(%BLU%,%AZZ%,smoothstep(.2,1.,s)); ch=mix(ch,%CIN%,smoothstep(.86,1.,s)*.8); ch=mix(ch,%CEL%,smoothstep(9.,17.,p.y+2.*s)*.75); sc=mix(%NERO%,%PRU%*.9,smoothstep(-.3,.8,s)); vec3 g=vec3(.35*cos(p.y*.35+uT*2.),1.,0.); ta=g-n*dot(g,n); pv.z-=uS.y*uDt; pv.y-=6.*uDt; }
@ARIA c=mix(c,%SAN%,(1.-exp(-max(t-14.,0.)*.010))*(gM<1.5?.8:.25)); }
@CIELO fi=0.; float a=atan(rd.x,-rd.z); float y=rd.y*5.+.6*sin(a*3.+uT)+.3*sin(a*8.); ta=vec3(cos(a),.3*cos(a*3.+uT),sin(a)); float f=fract(y*.6),i=mod(floor(y*.6),3.); vec3 c=i<.5?%CIN%:i<1.5?%SAN%:%MAT%, e=i<.5?%SAN%:i<1.5?%MAT%:%CIN%; return mix(c,e,smoothstep(.4,.95,f)); }
`),
// 11. Lo strappo: la terra si apre tra le loro mani
strappo: mondo({ SOLE: 'vec3(-.60,.55,.50)', LONT: '180.', PASSI: '130', PASSO: '.62', OMBL: '24.', LUA: '.6' }, `
void prepara(){}
float orlo(float z,float y){ return 1.3*sin(z*.33)+.7*(tri(z*.13)*2.-1.)+.35*(tri(z*.37+y*.09)*2.-1.)+.4*sin(y*.4+z*.2); }
float m(vec3 p){ float w=uS.x*(.65+.35*smoothstep(-26.,6.,p.z-uS.y))+.10*max(-p.y,0.)*0.; float ab=abs(p.x-orlo(p.z,p.y))-w-.35*sin(floor(p.y*.8)*2.3)*step(p.y,-.6)*min(w,1.); float d=max(p.y,-ab); gM=1.; gQ=vec3(ab,p.y,p.z); d=min(d,p.y+46.);
  vec2 c=vec2(rip(p.x-7.,24.),rip(p.z+5.,17.)); set(d,max(box(vec3(c.x,p.y-2.4,c.y),vec3(1.8,2.4,1.8)),2.5-ab),2.); figure(d,p); return d; }
@MAT fi=.15; if(gM>1.5){ ch=%OSS%; sc=%PET%; ta=vec3(0.,1.,0.); if(abs(n.y)<.5&&arco(vec2(abs(n.x)>.5?rip(p.z+5.,17.):rip(p.x-7.,24.),p.y-.2),.8,2.)<0.) ch=sc=%NERO%; return; }
  if(p.y>-.12){ float f=fb(p.xz*.22); ch=mix(%TER%,%CEL%,f); sc=mix(%VEN%,%PET%,f); ta=vec3(.4*cos(p.z*.33),0.,1.); if(gQ.x<.30){ ch=%BIA%; sc=%CAS%; } return; }
  float y=p.y+.5*sin(p.z*.5)+.4*fb(p.zy); int i=int(mod(floor(-y*.55),5.)); ch=i==0?%CIN%:i==1?%OCR%:i==2?%MAT%:i==3?%CAR%:%SAN%; sc=i==0?%SAN%:i==1?%SIE%:i==2?%SAS%:i==3?%CAS%*.7:%SAS%*.8; float g=smoothstep(-8.,-40.,p.y); ch=mix(ch,%NERO%,g); sc=mix(sc,%NERO%,g); ta=vec3(0.,.1,1.); }
@ARIA c=mix(c,%GIA%,(p.y>-1.?1.:0.)*(1.-exp(-t*.006))*.8); }
@CIELO fi=0.; float a=atan(rd.x,rd.z); ta=vec3(cos(a),.1,-sin(a)); return mix(%GIA%,%MAT%,smoothstep(0.,.5,rd.y+.06*sin(a*5.+uT))); }
`),
// 12. La caduta: un pozzo di archi senza fondo
caduta: mondo({ SOLE: 'vec3(-.50,.62,-.42)', LONT: '150.', PASSI: '120', PASSO: '.80', OMBL: '2.6', LUA: '.6', FLU: '.45' }, `
void prepara(){}
float m(vec3 p){ float r=length(p.xz), a=atan(p.x,p.z)+p.y*.045, n=12., H=5.2; float y=p.y+a*H/(2.*PI)*2.; float R0=8.2; float k=round(a/(2.*PI)*n); float da=a-k*2.*PI/n; vec2 q=vec2(da*r,rip(y,H)+H*.5); float hole=arco(vec2(q.x,q.y-.55),1.35,2.4); float muro=max(R0-r,r-R0-1.6); muro=max(muro,-hole); float d=muro; gM=1.; gQ=vec3(q,r); gP=vec3(k,floor(y/H+.5),0.); float co=max(box2(vec2(r-R0,q.y-.15),vec2(.55,.16)),-1e3); set(d,co,2.); float gr=length(vec2(q.x-0.,0.)); set(d,R0+9.-r,3.); figure(d,p); return d; }
@MAT fi=.2; float a=atan(p.x,p.z); vec3 g=vec3(p.z,0.,-p.x)/length(p.xz); if(gM>2.5){ float z=mod(gP.x+gP.y*5.,3.); float yy=fract(p.y*.09+a*.7); ch=mix(%ACI%,%GIA%,yy); sc=ch; gL=1.; ta=g; fi=.05; return; } if(gM>1.5){ ch=%OSS%; sc=%MAL%; ta=g; fi=.4; return; } float in_=smoothstep(8.3,8.6,gQ.z); ch=mix(%AZZ%,%CAR%,.55*h2(gP.xy)); sc=mix(%PRU%,%PET%,h2(gP.xy+4.)); if(in_>.5){ ch=%CIN%; sc=%SAN%*.8; } ta=vec3(0.,1.,0.); }
@ARIA c=mix(c,rd.y<0.?%NERO%:%GIA%,1.-exp(-t*t*.00045)); }
@CIELO fi=0.; ta=vec3(1.,0.,0.); return rd.y<0.?%NERO%:%GIA%; }
`),
// 13. La lacrima: il volto di lui e' una montagna, lei corre dentro la goccia che scende
lacrima: mondo({ SOLE: 'vec3(-.62,.55,.55)', LONT: '260.', PASSI: '110', PASSO: '.85', OMBL: '60.', OMBN: '34', OMBK: '14.', AOS: '1.', EPS: '.004', VELO: 'velo(ro,rd,t,col,ta,fino);', FLU: '.75' }, `
void prepara(){}
float m(vec3 p){ float d=1e3; gM=1.; gQ=p; figure(d,p); return d; }
@MAT ch=sc=%SAN%; ta=vec3(1.,0.,0.); fi=0.; }
@ARIA c=mix(c,%SAS%,(1.-exp(-max(t-26.,0.)*.02))*.8); }
@CIELO fi=0.; float a=atan(rd.y+.15,rd.x), l=length(rd.xy+vec2(0.,.15)); ta=vec3(-sin(a),cos(a),0.); float s=sin(l*16.+1.5*sin(a*3.+uT*.7)-uT*2.); return mix(%SAS%,%SAN%*1.15,smoothstep(-.6,.8,s))+%CIN%*.35*smoothstep(.85,1.,s); }
void velo(vec3 ro,vec3 rd,float t,inout vec3 col,inout vec3 ta,inout float fi){ vec3 oc=ro-uS.xyz; oc.y*=.86; vec3 r2=vec3(rd.x,rd.y*.86,rd.z); float A=dot(r2,r2),b=dot(oc,r2),c=dot(oc,oc)-uS.w*uS.w,h=b*b-A*c; if(h<0.) return; float t0=(-b-sqrt(h))/A; if(t0<0.||t0>t+uS.w*1.2) return; vec3 n=normalize(oc+r2*t0); float fr=pow(1.-abs(dot(n,normalize(rd))),1.6); float lu=smoothstep(.93,.985,dot(n,normalize(vec3(-.55,.6,.60)))), lu2=smoothstep(.80,.95,dot(n,normalize(vec3(.6,-.65,.45)))); 
  vec3 aq=mix(%AZZ%*1.05,%PET%,smoothstep(-.5,.8,n.y)); col=mix(col,aq,fi>.8?.10:.48); col=mix(col,%PRU%,fr*.92); col=mix(col,%CEL%,lu2*.55); col=mix(col,%BIA%,lu); vec3 g=cross(n,rd); if(fi<.8||fr>.4){ ta=g; fi=max(fi,.5*fr+.2); } }
`),
// 14. L'ombra: lui e' solo, la sua ombra no
ombra: mondo({ SOLE: 'vec3(.80,.235,-.30)', LONT: '260.', PASSI: '110', OMBL: '60.', OMBN: '50', OMBK: '40.', AOS: '.4', LUA: '.20', FLU: '.5' }, `
void prepara(){}
float m(vec3 p){ float d=p.y; gM=1.; gQ=p; float z=rip(p.z,6.); float w=max(-(p.x+19.),p.y-9.5); w=max(-19.-p.x<0.?p.x+19.:p.x+19.,p.y-9.5); w=max(w,-max(arco(vec2(z,p.y),2.1,3.8),-(p.x+22.))); set(d,w,2.); vec3 q=p-vec3(13.,0.,30.); q.xz=q.xz*R(.35); float b=max(box(q-vec3(0.,5.,0.),vec3(5.,5.,11.)),-arco(vec2(rip(q.z,4.4),q.y),1.45,3.2)); set(d,b,3.); q=p-vec3(-3.,0.,74.); float to=max(length(q.xz)-4.,q.y-23.); to=min(to,max(length(q.xz)-3.,q.y-29.)); to=min(to,max(length(q.xz)-5.2,abs(q.y-23.)-.4)); set(d,to,4.); 
  { int a=gW,bb=gK; float h=gH; vec3 l=gL3; float e=pier(p,0); if(e<d){ d=e; gM=FIG; } else { gW=a; gK=bb; gH=h; gL3=l; } if(gO>.5) d=min(d,pier(p,1)); } return d; }
@MAT fi=.12; if(gM<1.5){ float f=fb(p.xz*vec2(.10,.16)); ch=mix(%OCR%,%CAR%,f*.8); sc=mix(%VEN%,%PRU%,.6*f); ta=vec3(1.,0.,.25+.3*sin(p.x*.08)); return; } if(gM<2.5){ ch=%OSS%; sc=%PET%; if(p.x<-19.3) ch=sc=%NERO%; ta=vec3(0.,1.,0.); fi=.25; return; } if(gM<3.5){ ch=%MAT%; sc=%SAS%; ta=vec3(0.,1.,0.); fi=.25; return; } ch=%OSS%; sc=%SAN%*.7; ta=vec3(-n.z,0.,n.x); }
@ARIA c=mix(c,%ACI%,(1.-exp(-t*.0035))*.8); }
@CIELO fi=0.; ta=vec3(1.,.05,0.); float y=rd.y+.05*fb(rd.xz*5.); return mix(mix(%ACI%,%OCR%,smoothstep(0.,.10,y)),%VER%,smoothstep(.08,.40,y)); }
`),
// 15. I quadri: in ogni cornice un altro mondo, e lui li attraversa tutti correndo accanto a lei
quadri: mondo({ SOLE: 'vec3(-.35,.62,-.70)', LONT: '150.', PASSI: '120', PASSO: '.8', OMBL: '14.', LUA: '.7' }, `
const float P0=5.2; float gC; void prepara(){ float t=(0.-uRo.z)/(abs(gRd.z)<1e-4?1e-4:gRd.z); vec3 q=uRo+gRd*max(t,0.); gC=uRo.z>0.?uS.x:round(q.x/P0); }
float m(vec3 p){ float d=1e3; gM=1.; gQ=p; if(p.z<.6&&gO>.5) d=p.y; else if(p.z<.6){ d=p.y; vec2 c=vec2(rip(p.x,P0),p.y-2.25); float bu=box2(c,vec2(1.95,1.95)); float w=max(abs(p.z-.25)-.25,-bu); set(d,w,2.); float co=max(abs(bu-.16)-.16,abs(p.z+.08)-.16-.06*sin(clamp(bu,0.,.32)*20.)); set(d,co,3.); set(d,max(p.y-.30,abs(p.z+.05)-.10),4.); set(d,9.-p.y,2.); }
  if(p.z>.1){ float k=mod(gC,5.); float g=p.y-.0; g=k<.5?p.y+.25*sin(p.x*.7+uT*3.)*sin(p.z*.5):k<1.5?p.y-.06*p.z*sin(p.x*.3):p.y; set(d,g*.9,10.); vec3 q=vec3(rip(p.x+1.3*k,3.7),p.y,p.z-8.5); float e; if(k<.5) e=1e3; else if(k<1.5) e=max(length(q.xz)-.9*smoothstep(6.5,.4,q.y),q.y-6.5)*.7; else if(k<2.5) e=max(box(q-vec3(0.,3.,0.),vec3(1.9,3.,1.)),-arco(q.xy,.95,2.6)); else if(k<3.5) e=length(q.xz-vec2(.3*sin(q.y),0.))-.28; else e=length(q-vec3(0.,1.2,0.))-1.5; set(d,e,11.); if(p.z<.3) d=min(d,.3); } 
  figure(d,p); return d; }
@MAT fi=.12; ta=vec3(1.,0.,0.); if(gM<1.5){ float s=mod(floor(p.x/1.3)+floor(p.z/1.3),2.); ch=s<.5?%OSS%:%MAT%; sc=s<.5?%MAL%:%SAS%; ta=vec3(1.,0.,.3); return; } if(gM<2.5){ float f=fb(p.xy*.6); ch=mix(%SAN%*1.25,%MAT%*.8,f*.6); sc=mix(%SAS%,%MAS%,f); ta=vec3(.2,1.,0.); return; } if(gM<3.5){ vec2 c=vec2(rip(p.x,P0),p.y-2.25); ch=%GIA%; sc=%OCS%*.7; ta=abs(c.x)>abs(c.y)?vec3(0.,1.,0.):vec3(1.,0.,0.); fi=.6; return; } if(gM<5.){ ch=%OCS%; sc=%UMB%; return; }
  int k=int(mod(gC,5.)); bool o=gM>10.5; ta=vec3(1.,.0,.2); if(k==0){ ch=%AZZ%; sc=%BLU%; } else if(k==1){ ch=o?%VER%:%TER%; sc=o?%VEN%:%MUS%; } else if(k==2){ ch=o?%OSS%:%OCR%; sc=o?%PET%:%VEN%; } else if(k==3){ ch=o?%MAT%:%ROS%; sc=o?%SAS%:%MAL%; } else { ch=o?%CIN%:%GIA%; sc=o?%SAN%:%SIE%; } if(o) ta=vec3(0.,1.,0.); }
@ARIA if(gM>9.&&gM<20.){ int k=int(mod(gC,5.)); c=mix(c,k==0?%CIN%:k==1?%GIA%:k==2?%ACI%:k==3?%BLU%:%TER%,1.-exp(-t*.012)); } }
@CIELO int k=int(mod(gC,5.)); fi=0.; float a=atan(rd.x,rd.z); ta=vec3(cos(a),.4*cos(a*5.),-sin(a)); float y=rd.y*3.+.25*sin(a*5.+uT); vec3 x0=k==0?%ACI%:k==1?%CAR%:k==2?%ACI%:k==3?%PRU%:%CEL%, x1=k==0?%CIN%:k==1?%AZZ%:k==2?%VER%:k==3?%BLU%:%TER%; vec3 c=mix(x0,x1,smoothstep(0.,.9,y+.2*sin(y*9.))); if(k==3) c=mix(c,%BIA%,smoothstep(.10,.08,length(vec2(rd.x-.1,rd.y-.28)))); if(k==0) c=mix(c,%BIA%,smoothstep(.12,.10,length(vec2(rd.x-.15,rd.y-.12)))); return c; }
`),
// 16. Il volo: saltano da due tetti e si trovano a meta', dentro il sole
volo: mondo({ SOLE: 'vec3(-.45,.50,-.60)', LONT: '260.', PASSI: '110', OMBL: '30.', LUA: '.7' }, `
void prepara(){}
float m(vec3 p){ float d=p.y+30.; gM=1.; gQ=p; float s=sign(p.x), x=abs(p.x); float tt=box(vec3(x-10.4,p.y+15.,p.z),vec3(7.6,15.,2.6)); tt=max(tt,-max(arco(vec2(rip(x-10.4,3.),rip(p.y+.8,5.)+2.6),.8,2.2),-(2.2-abs(p.z)))); set(d,tt,2.); set(d,box(vec3(x-10.4,p.y+.35,p.z),vec3(7.9,.35,2.9)),3.);
  vec2 c=vec2(rip(p.x,17.),rip(p.z-13.,21.)), id=vec2(round(p.x/17.),round((p.z-13.)/21.)); float h=h2(id); if(p.z>4.){ float hh=-14.+12.*h; float e=h<.5?box(vec3(c.x,p.y-hh+20.,c.y),vec3(3.6,20.,3.6)):max(length(c)-2.6-.4*step(hh-1.,p.y),p.y-hh-4.); set(d,e,h<.5?4.:5.); } else d=min(d,5.-p.z); figure(d,p); return d; }
@MAT fi=.18; ta=vec3(0.,1.,0.); if(gM<1.5){ ch=%OCR%; sc=%VEN%; ta=vec3(1.,0.,0.); return; } if(gM<2.5){ ch=p.x>0.?%OSS%:%MAT%; sc=p.x>0.?%PET%:%SAS%; if(abs(n.z)<.8&&abs(p.z)<2.5&&abs(p.z)>1.5) ch*=.7; return; } if(gM<3.5){ ch=%CAR%; sc=%MAL%; ta=vec3(1.,0.,0.); return; } if(gM<4.5){ ch=%CAS%; sc=%PRU%; if(abs(n.y)<.5&&box2(vec2(rip(p.x+p.z,2.),rip(p.y,2.6)),vec2(.35,.6))<0.) ch=sc=%NERO%; return; } ch=%CIN%; sc=%SAN%*.6; ta=vec3(-n.z,0.,n.x); }
@ARIA c=mix(c,%ACI%,(1.-exp(-t*.010))*.85); }
@CIELO fi=0.; vec3 L=normalize(vec3(0.,.10+.25*uS.x,1.)); float a=acos(clamp(dot(rd,L),-1.,1.)); vec3 u=normalize(cross(rd,L)); float g=atan(u.y,u.x); ta=cross(rd,u); float ra=sin(g*17.+uT*1.5)*.5+.5; vec3 c=mix(%CIN%,%OCR%,ra); c=mix(c,%GIA%,smoothstep(.95,.28,a)*.75); c=mix(c,%PET%,smoothstep(1.0,2.0,a)); if(a<.30){ ta=u; c=mix(%BIA%,%ACI%,smoothstep(.0,.30,a)); } return c; }
`),
// 17. La ruota: stanze in cerchio come in uno zootropio, e in ognuna un istante della loro corsa
ruota: mondo({ SOLE: 'vec3(uS.z,uS.w,-.70)', DOPO: 'dopo(p,ta,pv);', LONT: '140.', PASSI: '130', PASSO: '.8', OMBL: '7.', OMBN: '16', LUA: '.6', AOS: '.3' }, `
void prepara(){}
float giro_(float i){ return mod(i,2.)<.5?uS.x:-uS.x*.8+.3; }
float m(vec3 p){ float r=length(p.xy), d=1e3; gM=1.; float H=3.5; float i=clamp(floor((r-5.)/H),0.,4.); float Rf=5.+H*(i+1.); float n=6.+4.*i; float a=atan(p.x,-p.y)-giro_(i), k=round(a/(2.*PI)*n), ce=k*2.*PI/n+giro_(i); vec2 q=vec2(p.x*cos(ce)+p.y*sin(ce),p.x*sin(ce)-p.y*cos(ce)); vec3 l=vec3(q.x,Rf-q.y,p.z); gQ=l; gP=vec3(i,mod(k,n),n); float half_=PI/n*(Rf-H*.5);
  float re=abs(r-Rf)-.14, re2=abs(r-Rf+H)-.14; float gusc=max(min(re,re2),abs(p.z)-1.7); d=gusc; gM=2.; float la=2.*PI/n*.5; vec2 e=vec2(sin(la),cos(la)); float w=abs(abs(q.x)*e.y-q.y*e.x)-.12; w=max(w,abs(p.z)-1.7); w=max(w,-arco(vec2(p.z,l.y),.95,1.7)); w=max(w,max(r-Rf,Rf-H-r)); set(d,w,3.); float fo=max(max(abs(p.z-1.75)-.12,r-Rf),Rf-H-r); set(d,fo,4.); set(d,length(p-vec3(0.,0.,1.))-3.0,5.);
  { float j=mod(k+i*2.,3.); int w0=int(j)*2; if(mod(i,2.)>.5) l.x=-l.x; float bd=max(-1.9-l.z,l.z-1.9); if(bd<1.&&r<Rf&&r>Rf-H-.1){ for(int w_=0;w_<2;w_++){ int w1=w0+w_; int A=gW,B=gK; float h=gH; vec3 L=gL3; float e1=pier(l,w1); if(e1<d){ d=e1; gM=FIG; } else { gW=A; gK=B; gH=h; gL3=L; } } } } return r>Rf+H*.5?max(d,r-5.-H*5.-.2):d; }
void gira(inout vec3 pv,float i){ float w=(mod(i,2.)<.5?1.:-.8)*uS.y*uDt, c=cos(w),s=sin(w); pv.xy=vec2(pv.x*c+pv.y*s,pv.y*c-pv.x*s); }
void dopo(vec3 p,inout vec3 ta,inout vec3 pv){ float i=gP.x,ce=gP.y*2.*PI/gP.z+giro_(i),s=mod(i,2.)>.5?-1.:1.; vec3 a=ta,b=pv-p; a.x*=s; b.x*=s; ta=vec3(a.x*cos(ce)-a.y*sin(ce),a.x*sin(ce)+a.y*cos(ce),a.z); b=vec3(b.x*cos(ce)-b.y*sin(ce),b.x*sin(ce)+b.y*cos(ce),b.z); pv=p; gira(pv,i); pv+=b; }
@MAT fi=.2; if(gM<4.5) gira(pv,gP.x); float s=h2(gP.xy*3.1+1.); vec3 rad=vec3(p.xy/length(p.xy),0.), tg=vec3(-rad.y,rad.x,0.); if(gM>4.5){ ch=%ACI%; sc=%GIA%; gL=1.; ta=cross(n,vec3(0.,0.,1.)); return; } if(gM<2.5){ ch=%OSS%; sc=%UMB%; ta=tg; fi=.45; if(abs(n.z)<.5){ ch=%CAR%; sc=%SAN%*.7; } return; } int c=int(floor(s*7.)); ch=c==0?%CIN%:c==1?%TER%:c==2?%GIA%:c==3?%AZZ%:c==4?%ROS%:c==5?%OCR%:%CEL%; sc=c==0?%SAS%:c==1?%VEN%:c==2?%SIE%:c==3?%BLU%:c==4?%SAN%:c==5?%PRU%:%PET%; ta=rad; if(gM>3.5){ if(box2(vec2(gQ.x-.0,gQ.y-2.05),vec2(.55,.62))<0.&&s>.45){ ch=%PRU%; sc=%PRU%; } } else { ch=mix(ch,%OSS%,.4); } }
@ARIA }
@CIELO fi=0.; float a=atan(rd.y,rd.x), l=length(rd.xy); ta=vec3(-sin(a),cos(a),0.); float s=sin(l*22.+a-uT*2.); return mix(%PRU%*.8,%PET%,smoothstep(-.4,.9,s)); }
`, 6),
// 18. Il bacio: due bianchi diventano uno, sotto la luna
bacio: mondo({ SOLE: 'vec3(uS.x,.38,uS.y)', LONT: '260.', PASSI: '110', OMBL: '26.', LUA: '.45', FLU: '.45' }, `
void prepara(){}
float m(vec3 p){ float ri=p.z-3.5-2.6*sin(p.x*.12+.5)-1.*sin(p.x*.31); float te=p.y-.5*smoothstep(0.,-9.,ri)+.10*sin(p.x*.6)*sin(p.z*.5); float ac=p.y+.16+.05*sin(p.z*1.1-uT*2.+sin(p.x*.4))-.0; float d=max(te,ri*.35); gM=1.; gQ=vec3(ri,0.,0.); set(d,ac*.9,2.);
  { gK=0; float e0=pier(p,0); int a=gW,b=gK; float h=gH; vec3 l=gL3; float e1=pier(p,1); float e=smin(e0,e1,uS.z); if(e0<e1){ gW=a; gK=b; gH=h; gL3=l; } if(e<d){ d=e; gM=FIG; } } return d; }
vec3 notte(vec3 rd,out vec3 ta){ float a=atan(rd.x,rd.z); float y=rd.y*4.+.35*sin(a*3.+uT*.3)+.18*sin(a*7.); ta=vec3(cos(a),.35*cos(a*3.+uT*.3),-sin(a)); float s=sin(y*5.); vec3 c=mix(%AZZ%,%BLU%,smoothstep(0.,1.6,y)); c=mix(c,%PET%,smoothstep(1.2,3.,y)); c=mix(c,%TER%,smoothstep(.55,1.,s)*.45*smoothstep(3.,.5,y)); vec2 q=vec2(rd.x/max(rd.z,.05),rd.y/max(rd.z,.05))-vec2(0.,.215); float l=rd.z>0.?length(q):9.; c=mix(c,%GIA%,smoothstep(.22,.08,l)*.7); c=mix(c,%BIA%,smoothstep(.095,.085,l)); if(l<.2) ta=vec3(-q.y,q.x,0.); if(rd.y<.03+.018*sin(a*4.)) c=%PRU%; return c; }
@MAT fi=.12; if(gM<1.5){ float f=fb(p.xz*.35); ch=mix(%CAR%,%CAS%,f); sc=mix(%MAL%*.7,%PRU%*1.3,f); ta=vec3(1.,0.,.31*cos(p.x*.12)); if(gQ.x>-.9){ ch=%OSS%; sc=%AZZ%*.8; } return; }
  vec3 q; vec3 c=notte(reflect(rd,normalize(vec3(n.x*.3,1.,n.z*.5))),q); vec2 z=p.xz-uRo.xz; float x=z.x/max(z.y,.1); float w=.045+.022*sin(p.z*2.2+uT*3.)+.012*sin(p.z*5.+p.x); ch=mix(c*.85,%BIA%,smoothstep(w,w*.5,abs(x))*step(0.,z.y)); sc=ch; gL=1.; ta=vec3(1.,0.,.1*sin(p.x)); }
@ARIA if(gM<20.) c=mix(c,%AZZ%*.7,(1.-exp(-t*.008))*.6); }
@CIELO fi=0.; return notte(rd,ta); }
void tinta(vec3 p,vec3 n,float mt,inout vec3 ch,inout vec3 sc){ if(mt==FIG&&uS.w>0.){ float l=dot(ch,vec3(.33)); vec3 b=mix(%BIA%,ch,smoothstep(.5,.2,l)); ch=mix(ch,b,uS.w); sc=mix(sc,l>.5?vec3(.27,.36,.44):sc,uS.w); } }
#define TINTA
`),
// 19. I limoni: il vestito blu e' un mare di stoffa, i limoni ci rotolano sopra
limoni: mondo({ DOPO: PIEGHE, SOLE: 'vec3(-.62,.58,mix(-.50,.55,uS.w))', LONT: '190.', PASSI: '120', PASSO: '.62', OMBL: '16.', LUA: '.7' }, `
void prepara(){}
float onde_(vec2 q){ return 1.5*sin(q.x*.16+2.*sin(q.y*.11))+1.0*sin(q.y*.21+q.x*.10)+.22*sin(q.x*.9+2.*sin(q.y*.3)); }
float m(vec3 p){ float d=(p.y-onde_(p.xz))*.62; gM=1.; gQ=p; if(p.y>12.) return d; vec2 id=floor(p.xz/11.),c=(id+.5)*11.+(vec2(h2(id),h2(id+9.))-.5)*4.5; float h=h2(id+3.); if(abs(c.x-uS.y)<3.2) c.x+=sign(c.x-uS.y+.01)*3.4; if(uS.w<.5){ if(id==vec2(0.)) c.x+=2.6; } else if(id==vec2(-1.,0.)) c.x-=1.6; else if(id==vec2(-1.,1.)) c.x-=1.3; else if(id==vec2(0.,2.)) c.x+=1.5; float R0=1.3+1.1*h; vec3 q=p-vec3(c.x,onde_(c)+R0*.72+1.5*abs(sin(uS.x*PI*.5+h*6.))*step(.45,h),c.y); float a=h*6.+uT*(h-.5)*2.; q.xz=q.xz*R(a); q.xy=q.xy*R(a*.7); float e=length(vec3(q.x*.74,q.yz))-R0; e=smin(e,length(vec3(abs(q.x)-R0*1.42,q.yz))-R0*.20,R0*.5); e+=.02*sin(q.x*9.)*sin(q.y*9.); if(e<d) gQ=q; set(d,e*.9,2.); vec2 b=5.5-abs(p.xz-(id+.5)*11.); d=min(d,min(b.x,b.y)+1.6); figure(d,p); return d; }
@MAT fi=.12; if(gM>1.5){ ch=mix(%ACI%,vec3(.98,.86,.25),.6); sc=%OCS%; ta=cross(n,vec3(.3,1.,.2)); fi=.3; return; } vec2 q=p.xz/3.6,i=floor(q); vec2 f=fract(q)-.5-(vec2(h2(i),h2(i+5.))-.5)*.3; f=f*R(h2(i+2.)*6.); float l=length(vec2(f.x*.75,f.y))-.17; ch=mix(%BLU%*1.25,%AZZ%,.35*fb(p.xz*.4)); sc=mix(%PRU%,%BLU%*.6,.4); if(l<0.){ ch=%ACI%; sc=%OCS%*.8; fi=.45; } else if(length(f-vec2(.24,.10))<.075){ ch=%TER%; sc=%VEN%; fi=.4; } ta=vec3(1.,1.5*.16*cos(p.x*.16),.5*cos(p.z*.21)); }
@ARIA c=mix(c,uS.w>.5?%AZZ%:%GIA%,(1.-exp(-t*.007))*.8); }
@CIELO fi=0.; float a=atan(rd.x,rd.z); ta=vec3(cos(a),.2*cos(a*3.),-sin(a)); float y=rd.y+.05*sin(a*4.+uT*.4); if(uS.w>.5){ vec3 c=mix(%AZZ%*1.15,%BLU%*1.2,smoothstep(0.,.6,y)); return mix(c,%BIA%,smoothstep(.55,.8,fb(vec2(a*3.,y*9.)))*.8); } return mix(mix(%GIA%,%OSS%,smoothstep(0.,.2,y)),%CAR%,smoothstep(.2,.7,y)); }
`),
// 20. Due gocce: un lago di rosso, ogni caduta un cerchio
gocce: mondo({ DOPO: PIEGHE, SOLE: 'vec3(-.45,.50,.62)', LONT: '220.', PASSI: '120', PASSO: '.62', OMBL: '14.', LUA: '.6' }, `
void prepara(){}
float cer(float r,float t){ float v=9.*t; return r<v?sin((r-v)*1.15)*exp(-(v-r)*.10)*exp(-r*.035)*smoothstep(0.,1.5,v-r):0.; }
float ac(vec2 q){ float h=0.; for(int i=0;i<3;i++){ float t=uS.x-float(i)*2.; h+=.75*cer(length(q-vec2(-6.,0.)),t)+.75*cer(length(q-vec2(6.,2.)),t-1.); } return h; }
float goccia(vec3 q,float r){ q.y-=0.; float y=q.y/r; float w=r*sqrt(max(1.-y*y,0.))*.5; vec3 a=q; a.y=y>0.?q.y*.42:q.y; return (length(vec3(a.x*(1.+max(y,0.)*.7),a.y,a.z*(1.+max(y,0.)*.7)))-r)*.55; }
float m(vec3 p){ float d=(p.y-ac(p.xz))*.62; gM=1.; gQ=p; for(int i=0;i<2;i++){ float f=fract((uS.x-float(i))*.5); vec3 c=i==0?vec3(-6.,0.,0.):vec3(6.,0.,2.); float y=26.*(1.-f*f)-1.6; set(d,goccia(p-c-vec3(0.,y,0.),1.7),2.); } figure(d,p); return d; }
@MAT fi=.12; float r1=length(p.xz-vec2(-6.,0.)),r2=length(p.xz-vec2(6.,2.)); vec2 g=r1<r2?p.xz-vec2(-6.,0.):p.xz-vec2(6.,2.); ta=vec3(-g.y,0.,g.x); float fr=pow(1.-max(dot(n,-rd),0.),2.5); ch=mix(%SAN%*1.5,%CIN%,fr); sc=mix(%SAS%,%SAN%,fr); ch=mix(ch,%CAR%,smoothstep(.93,.99,dot(reflect(rd,n),sole))); if(gM>1.5){ ch=%CIN%; sc=%SAN%; ta=vec3(0.,1.,0.); fi=.4; if(dot(n,normalize(vec3(-.5,.4,-.6)))>.86) { ch=%BIA%; sc=%CAR%; } } }
@ARIA c=mix(c,%CAR%,(1.-exp(-t*.009))*.85); }
@CIELO fi=0.; float a=atan(rd.x,rd.z); ta=vec3(cos(a),.1,-sin(a)); float s=sin(rd.y*26.+2.*sin(a*3.)+uT); return mix(mix(%CAR%,%OSS%,.5+.5*s),%MAL%,smoothstep(.15,.8,rd.y)); }
`),
// 21. I volti: solo loro, vicinissimi, e la risata che sale
volti: mondo({ DOPO: PIEGHE, SOLE: 'uCa*vec3(-.62,.55,-.55)', LONT: '60.', PASSI: '90', PASSO: '.85', OMBL: '4.', FLU: '.6' }, `
void prepara(){}
float m(vec3 p){ float d=1e3; gM=1.; gQ=p; figure(d,p); return d; }
@MAT ch=sc=%NERO%; ta=vec3(1.,0.,0.); fi=0.; }
@ARIA }
@CIELO fi=0.; vec2 q=vec2(dot(rd,uCa[0]),dot(rd,uCa[1])); float a=atan(q.y+.2,q.x-uS.z),l=length(vec2(q.x-uS.z,q.y+.2)); ta=uCa*vec3(-sin(a),cos(a),0.); float s=sin(l*(15.-6.*uS.y)-uT*(2.+5.*uS.y)+uS.y*2.2*sin(a*5.+uT)); int k=int(uS.x+.5); vec3 c0=k==0?%ACI%:k==1?%VER%:k==2?%CIN%:k==3?%BLU%:%MAL%*.7, c1=k==0?%TER%:k==1?%TER%:k==2?%GIA%:k==3?%AZZ%:%MAS%; return mix(c0,c1,smoothstep(-.7,.8,s)); }
`),
// 22. Gli anelli: ogni cerchio del tronco un anno, corrono cento anni
anelli: mondo({ DOPO: PIEGHE, SOLE: 'mix(vec3(.42,.42,-.66),vec3(-.72,.42,.20),uS.w)', LONT: '260.', PASSI: '110', OMBL: '20.', LUA: '.6' }, `
void prepara(){}
float ra(vec2 q){ float a=atan(q.y,q.x); return length(q)*(1.+.05*sin(a*3.+1.)+.03*sin(a*7.)); }
float m(vec3 p){ float r=ra(p.xz); float k=(r-uS.x)/2.2; float d=(p.y-.13*sin(k*2.*PI)-.10*smoothstep(.4,.5,abs(fract(k)-.5)))*.8; gM=1.; gQ=vec3(r,k,0.); float R0=64.; if(r>R0-3.) d=max(d,(r-R0-.6*sin(atan(p.z,p.x)*40.))*.6); set(d,p.y+20.,2.); figure(d,p); return d; }
@MAT fi=.15; float a=atan(p.z,p.x); ta=vec3(-p.z,0.,p.x); if(gM>1.5){ ch=%VER%; sc=%VEN%; return; } float i=floor(gQ.y),f=fract(gQ.y),h=h1(i); ch=mix(mix(%GIA%,%CAR%,h),%OCS%,smoothstep(.55,.97,f)); if(h>.86) ch=mix(ch,%CIN%,.75); sc=mix(%SIE%,%PET%,.5+.5*sin(i)); float cr=abs(fract(a/(2.*PI)*5.+.1*sin(gQ.x*.3))-.5); if(cr<.004+.0009*gQ.x*step(.5,h1(floor(a/(2.*PI)*5.)))) { ch*=.3; sc*=.5; } if(p.y<-1.){ ch=%SIE%; sc=%UMB%; ta=vec3(0.,1.,0.); } }
@ARIA c=mix(c,%OSS%,(1.-exp(-t*.004))*.7); }
@CIELO fi=0.; float a=atan(rd.x,rd.z); ta=vec3(cos(a),.1,-sin(a)); return mix(%OSS%,%TER%,smoothstep(0.,.5,rd.y+.05*sin(a*5.))); }
`),
// 23. La culla: la luna e' una barca nell'acqua dell'Arno
culla: mondo({ DOPO: PIEGHE, SOLE: 'vec3(-.45,.55,-.70)', LONT: '240.', PASSI: '110', OMBL: '14.', LUA: '.55' }, `
void prepara(){}
float m(vec3 p){ float d=(p.y+.18*sin(p.x*.5+uT*1.7)+.12*sin(p.z*.9-uT*2.2+p.x*.2))*.85; gM=1.; gQ=p; vec3 q=p-vec3(0.,7.,0.); q.xy=q.xy*R(-uS.x); float o=length(q.xy)-7.6, i=length(q.xy-vec2(0.,2.3))-6.6; float e=smax(max(o,-i),abs(q.z)-1.5,.5); set(d,e*.85,2.); gP=q; float z=p.z-70.; vec3 b=vec3(rip(p.x,13.),p.y,z); float k=round(p.x/13.),h=h1(k); float c=box(b-vec3(0.,5.+3.*h,0.),vec3(6.2,5.+3.*h,5.)); set(d,c,3.); figure(d,p); return d; }
vec3 notte(vec3 rd){ float a=atan(rd.x,rd.z); float s=sin(rd.y*20.+2.*sin(a*3.)+uT*.5); return mix(mix(%BLU%*1.2,%PRU%*1.4,smoothstep(0.,.6,rd.y)),%AZZ%,smoothstep(.6,1.,s)*.4); }
@MAT fi=.12; if(gM<1.5){ vec3 r=reflect(rd,normalize(vec3(n.x*.5,1.,n.z*.6))); ch=notte(r)*.85; float x=p.x-uRo.x,zz=max(p.z-uRo.z,.1),l=uRo.x+x/zz*(70.-uRo.z); float k=round(l/4.4),f=abs(l/4.4-k); float st=smoothstep(.22+.12*sin(p.z*2.+uT*4.),.05,f)*step(9.,p.z); vec3 lu=h1(k)<.4?%CIN%:h1(k)<.75?%ACI%:%CAR%; ch=mix(ch,lu,st*.85); float mo=smoothstep(7.,2.,abs(p.x+.8*sin(p.z*1.7+uT*3.)))*smoothstep(-9.,-1.,p.z)*step(p.z,2.); ch=mix(ch,%GIA%,mo*.7); sc=ch; gL=1.; ta=vec3(1.,0.,.08); return; }
  if(gM<2.5){ ch=%BIA%; sc=%OCR%; gL=.35; ta=vec3(cos(atan(gP.x,-gP.y)),sin(atan(gP.x,-gP.y)),0.); fi=.3; if(length(vec2(rip(gP.x+gP.y*.4,2.7),rip(gP.z,1.7)))<.32){ ch=%GIA%; } return; } ch=%MAT%*.6; sc=%PRU%; ta=vec3(0.,1.,0.); vec2 w=vec2(rip(p.x,4.4),p.y); if(arco(w-vec2(0.,.4),1.2,2.2)<0.){ float h=h1(round(p.x/4.4)); ch=h<.4?%CIN%:h<.75?%ACI%:%CAR%; gL=1.; } else if(box2(vec2(rip(p.x,2.2),rip(p.y-7.5,3.)),vec2(.45,.7))<0.&&p.y>5.5){ ch=h2(floor(p.xy/2.2))<.35?%GIA%:%PRU%; gL=1.; } }
@ARIA if(gM!=1.) c=mix(c,%BLU%,(1.-exp(-t*.006))*.8); }
@CIELO fi=0.; float a=atan(rd.x,rd.z); ta=vec3(cos(a),.3*cos(a*3.),-sin(a)); return notte(rd); }
`),
// 24. I tavoli: di tavolo in tavolo, coi piedi sulle tovaglie
tavoli: mondo({ DOPO: PIEGHE, SOLE: 'vec3(-.55,.60,-.50)', LONT: '120.', PASSI: '120', OMBL: '9.', AOS: '.35', LUA: '.7' }, `
void prepara(){}
float m(vec3 p){ float d=p.y+3.; gM=1.; gQ=p; float i=round(p.z/4.4), kx=round((p.x-1.5*sin(i*2.1))/8.5); vec2 c=vec2(1.5*sin(i*2.1)+8.5*kx,i*4.4); vec3 q=vec3(p.x-c.x,p.y,p.z-c.y); float r=length(q.xz),a=atan(q.z,q.x),k=clamp(-q.y/2.3,0.,1.); float w=1.62+.22*k+k*(.17*sin(a*9.)+.06*sin(a*17.)); float e=max(max(r-w,q.y),-q.y-2.3)*.75; set(d,e,2.); if(gM==2.) gQ=vec3(r,k,i+kx*7.); set(d,max(r-.12,abs(q.y+2.)-1.),4.); float h=h2(vec2(i,kx)); if(q.y<2.&&q.y>-.2){ float aa=(h>.5?0.:PI)+(h-.5)*.8; vec3 b=q-vec3(1.12*cos(aa),0.,1.12*sin(aa)); float bo=max(length(b.xz)-mix(.20,.07,smoothstep(.55,.80,b.y)),b.y-1.15); set(d,bo*.8,3.); b=q-vec3(1.15*cos(aa+2.3),0.,1.15*sin(aa+2.3)); float st=length(b.xz-vec2(.05*sin(b.y*3.),0.))-.025; st=max(st,b.y-.95); set(d,st,6.); vec3 g=b-vec3(.05,1.,0.); set(d,(length(g)-.21+.035*sin(atan(g.z,g.x)*5.+g.y*14.))*.8,5.); b=q-vec3(1.05*cos(aa+3.6),0.,1.05*sin(aa+3.6)); set(d,min(max(length(b.xz)-.09,b.y-.32),(length((b-vec3(0.,.46,0.))*vec3(1.,.55,1.))-.075)),7.); }
  vec2 bb=vec2(4.25,2.2)-abs(q.xz); d=min(d,min(bb.x,bb.y)+.35); figure(d,p); return d; }
@MAT fi=.2; ta=vec3(1.,0.,.2); if(gM<1.5){ float s=mod(floor(p.x/1.6)+floor(p.z/1.6),2.); ch=s<.5?%OCR%:%PET%; sc=s<.5?%SIE%*.8:%PRU%; return; } if(gM<2.5){ ch=%BIA%; sc=mix(%BLU%*.8,%MAL%,h1(gQ.z)); ta=gQ.y>.02?vec3(0.,1.,0.):vec3(-1.,0.,.3); fi=.35; return; } if(gM<3.5){ ch=%VER%*1.3; sc=%VEN%*.7; ta=vec3(0.,1.,0.); fi=.8; if(p.y>.9) ch=%CIN%; return; } if(gM<4.5){ ch=sc=%NERO%; return; } if(gM<5.5){ ch=vec3(.86,.12,.12); sc=%SAS%*1.3; fi=1.; ta=cross(n,vec3(0.,1.,0.)); return; } if(gM<6.5){ ch=%VER%; sc=%VEN%; ta=vec3(0.,1.,0.); fi=.8; return; } ch=p.y>.33?%ACI%:%BIA%; sc=p.y>.33?%CIN%:%CAR%; gL=1.; fi=.9; ta=vec3(0.,1.,0.); }
@ARIA c=mix(c,mix(%SAN%*1.35,%CIN%,.25),1.-exp(-t*.022)); }
@CIELO fi=0.; ta=vec3(1.,.1,0.); vec2 g=rd.xy/max(abs(rd.z),.1)*7.; float l=length(fract(g)-.5); vec3 c=mix(mix(%SAN%*1.35,%CIN%,.25),%MAS%,smoothstep(.1,.7,rd.y)); return mix(c,%GIA%,smoothstep(.16,.05,l)*step(.6,h2(floor(g)))*step(.4,rd.y+.3)); }
`),
// 25. L'orologio: fra un minuto. Corrono sul quadrante, la lancetta dietro di loro
orologio: mondo({ DOPO: PIEGHE, SOLE: 'vec3(-.60,.46,-.55)', LONT: '220.', PASSI: '120', OMBL: '30.', OMBK: '30.', AOS: '.4', LUA: '.6' }, `
void prepara(){}
float quad(vec3 q,float R0){ float r=length(q.xz); float d=max(r-R0,abs(q.y+.6)-.6); return min(d,max(abs(r-R0)-.45,abs(q.y+.35)-1.0)); }
float m(vec3 p){ float d=quad(p,16.); gM=1.; gQ=p; float r=length(p.xz),a=atan(p.x,p.z),k=round(a/(PI/6.)); vec3 q=p; q.xz=q.xz*R(-k*PI/6.); float ma=mod(k,3.)<.5?1.:0.; set(d,box(q-vec3(0.,.12,13.2),vec3(ma>.5?.55:.28,.26,ma>.5?1.5:.9))-.03,2.); 
  for(int i=0;i<2;i++){ vec3 h=p; h.xz=h.xz*R(-(i==0?uS.x:uS.y)); float L=i==0?12.4:7.6; float w=mix(.55,.10,clamp(h.z/L,0.,1.))+.5*exp(-pow((h.z-L*.70)/.9,2.)); set(d,box(vec3(h.x,h.y-(i==0?.75:.50),h.z-L*.5+1.),vec3(w,.09,L*.5+1.))*.8,3.); } set(d,max(length(p.xz)-.8,abs(p.y-.6)-.6),4.);
  vec3 o=p-vec3(24.,-16.,34.); o.yz=o.yz*R(-.9); set(d,quad(o,13.),5.); if(gM==5.) gQ=o; o=p-vec3(-30.,6.,44.); o.yz=o.yz*R(-1.2); o.xy=o.xy*R(.4); float e=quad(o,11.); if(e<d) gQ=o; set(d,e,5.); o=p-vec3(6.,-42.,10.); e=quad(o,21.); if(e<d) gQ=o; set(d,e,5.); figure(d,p); return d; }
@MAT fi=.15; float a=atan(gQ.x,gQ.z),r=length(gQ.xz); ta=vec3(gQ.z,0.,-gQ.x); if(gM<1.5||gM>4.5){ ch=mix(%BIA%,%GIA%,.35*fb(gQ.xz*.3)); sc=gM<1.5?mix(%BLU%*.8,%PET%,.4):%MAL%; float R0=gM<1.5?16.:0.; if(gM<1.5){ if(r>15.4||p.y<-.05&&abs(n.y)<.5){ ch=%OCR%; sc=%SIE%*.7; fi=.4; } else if(abs(r-14.9)<.12||(abs(r-14.4)<.45&&abs(rip(a,PI/30.))*r<.09)){ ch=%NERO%; sc=%NERO%; fi=.7; } } else { float k=abs(rip(a,PI/6.))*r; if(k<.35&&r>7.&&r<11.) ch=sc=%NERO%; if(abs(rip(a-uT*.4,2.*PI))*r<.4&&r<9.) ch=sc=%SAN%; } return; } if(gM<2.5){ ch=%GRS%; sc=%NERO%; fi=.6; return; } ch=gM<3.5?%SAN%*1.3:%OCR%; sc=gM<3.5?%SAS%:%SIE%; fi=.6; ta=p; }
@ARIA c=mix(c,%VER%,(1.-exp(-t*.006))*.8); }
@CIELO fi=0.; float a=atan(rd.x,rd.z); ta=vec3(cos(a),0.,-sin(a)); float s=sin(acos(clamp(rd.y,-1.,1.))*14.+uT); return mix(mix(%VER%,%PET%,.5+.5*s),%OCR%,smoothstep(.25,-.05,abs(rd.y))*.7); }
`),
// 26. La clessidra: corrono in salita sulla sabbia che se ne va
clessidra: mondo({ DOPO: PIEGHE, SOLE: 'vec3(-.55,.62,-.50)', LONT: '120.', PASSI: '120', PASSO: '.7', OMBL: '14.', LUA: '.8' }, `
void prepara(){}
float m(vec3 p){ float r=length(p.xz),a=atan(p.z,p.x); float y=.62*r-3.2*exp(-r*.7)+.16*sin(a*7.+r*1.4+uT*6.)*smoothstep(0.,4.,r)+.05*sin(r*7.-uT*-12.); float d=(p.y-y)*.6; gM=1.; gQ=vec3(r,a,0.); float v=17.-length((p-vec3(0.,9.,0.))*vec3(1.,.72,1.)); set(d,max(v,.02)*.9,2.); set(d,length(vec2(r-15.6,p.y-15.))-.8,3.); figure(d,p); return d; }
@MAT fi=.12; float a=gQ.y,r=length(p.xz); if(gM<1.5){ float s=sin(a*7.+r*1.4+uT*6.); ch=mix(%GIA%,%CIN%,smoothstep(.1,1.,s)*.55); sc=mix(%SIE%,%SAN%,.5+.5*s)*.8; ta=normalize(vec3(-p.x,-.62*r,-p.z)/max(r,.1)+vec3(-p.z,0.,p.x)/max(r,.1)*.8); pv-=ta*-5.*uDt*0.; pv+=ta*-6.*uDt; return; } if(gM<2.5){ float s=sin(atan(p.x,p.z)*5.+p.y*.2); ch=mix(%TER%,%CEL%,smoothstep(-.4,.9,s)); ch=mix(ch,%PET%,smoothstep(12.,24.,p.y)); sc=ch*.9; gL=.8; ta=vec3(0.,1.,0.); if(abs(rip(atan(p.x,p.z)-.6,PI*.66))<.13) ch=%BIA%; return; } ch=%OCR%; sc=%UMB%; ta=vec3(-p.z,0.,p.x); fi=.4; }
@ARIA }
@CIELO fi=0.; ta=vec3(1.,0.,0.); return %CEL%; }
`),
// 27. Il trapezio: due altalene nel cielo del circo
trapezio: mondo({ DOPO: PIEGHE, SOLE: 'uCa*vec3(-.50,.70,-.50)', LONT: '160.', PASSI: '100', OMBL: '6.', LUA: '.7' }, `
void prepara(){}
float m(vec3 p){ float d=1e3; gM=1.; gQ=p; for(int w=0;w<2;w++){ vec3 c=uJ[w*24+6]; c.z=0.; vec3 pv_=vec3(w==0?-7.4:7.4,13.,0.); if(uS.w<.5||w==0){ set(d,cap(p,c-vec3(0.,0.,.75),c+vec3(0.,0.,.75),.05,.05),2.); set(d,cap(p,c-vec3(0.,0.,.75),pv_-vec3(0.,0.,.75),.028,.028),2.); set(d,cap(p,c+vec3(0.,0.,.75),pv_+vec3(0.,0.,.75),.028,.028),2.); } } float r=length(p.xz); set(d,max(abs(p.y+16.)-.5,r-13.),3.); set(d,max(abs(r-13.)-.6,abs(p.y+15.)-1.2),4.); set(d,p.y+17.,5.); figure(d,p); return d; }
@MAT fi=.2; if(gM<2.5){ ch=%ACI%; sc=%SIE%; ta=vec3(0.,1.,0.); fi=1.; return; } if(gM<3.5){ ch=%GIA%; sc=%OCR%; ta=vec3(-p.z,0.,p.x); return; } if(gM<4.5){ bool s=fract(atan(p.x,p.z)*4.)<.5; ch=s?%CIN%:%BIA%; sc=s?%SAS%:%MAL%; return; } float r=length(p.xz),k=floor(r/1.6); float h=h2(vec2(k,floor(atan(p.x,p.z)*r/1.3))); ch=h<.3?%MAL%:h<.6?%PET%:h<.8?%CAS%:%SAN%; sc=ch*.35; ta=vec3(-p.z,0.,p.x); }
@ARIA c=mix(c,%MAS%,1.-exp(-t*.010)); }
@CIELO fi=0.; vec3 q=rd; q.y-=.0; float a=atan(rd.x,rd.z), e=acos(clamp(rd.y,-1.,1.)); float k=a/(2.*PI)*14.; bool s=fract(k)<.5; ta=cross(rd,vec3(rd.z,0.,-rd.x)); vec3 c=s?%SAN%*1.25:%OSS%; c*=mix(1.,.45,smoothstep(.6,1.7,e)); if(e<.16) c=%ACI%; return c; }
`),
// 28. I mesi: un anno a decidere, dodici porte e dodici stagioni
mesi: mondo({ DOPO: PIEGHE, SOLE: 'vec3(-.52,.55,.58)', LONT: '180.', PASSI: '120', OMBL: '18.', LUA: '.7' }, `
void prepara(){} const float Z0=5.2;
int st(float z){ return int(mod(floor(z/Z0+.5),4.)); }
float m(vec3 p){ float d=p.y-.12*vn(p.xz*1.2)*step(3.,abs(p.x)); gM=1.; gQ=p; float z=rip(p.z-Z0*.5,Z0),k=round((p.z-Z0*.5)/Z0); float hh=5.2+1.4*h1(k); float e=max(box(vec3(p.x,p.y-hh*.5,z),vec3(4.4,hh*.5,.55)),-arco(p.xy,2.1,2.6)); set(d,e,2.); if(gM==2.) gQ=vec3(k,0.,0.); vec3 q=vec3(abs(p.x)-8.5-2.*h1(k+4.*sign(p.x)),p.y,rip(p.z,Z0)); int s=st(p.z); float tr=length(q.xz)-.22; float ch_=length((q-vec3(0.,4.2,0.))*vec3(1.,.8,1.))-(s==0?.8:1.9)-.18*sin(q.x*4.)*sin(q.y*4.)*sin(q.z*4.); if(s==0){ tr=min(tr,cap(q,vec3(0.,2.,0.),vec3(1.4,5.,0.),.14,.05)); tr=min(tr,cap(q,vec3(0.,2.6,0.),vec3(-1.2,5.4,.4),.12,.04)); ch_=1e3; } tr=max(tr,q.y-4.6); set(d,tr,3.); set(d,ch_*.8,4.);
  if(s!=2){ vec3 g=p; g.y+=uT*(s==0?2.2:1.7); g.x+=.6*sin(g.y*.9+floor(p.z/1.7)); vec3 i=floor(g/1.7),f=fract(g/1.7)-.5; float h=h2(i.xy+i.z*7.3); vec3 of=(vec3(h,fract(h*7.),fract(h*13.))-.5)*.6; float fl=length((f-of)*vec3(1.,s==0?1.:.45,1.))*1.7-(h>.55?(s==0?.075:.11):-.3); set(d,min(max(fl,.0)+0.*fl,fl)*.6,5.); } figure(d,p); return d; }
@MAT fi=.15; int s=st(p.z); if(gM<1.5){ float f=fb(p.xz*.3); ch=s==0?mix(%BIA%,%AZZ%,f*.5):s==1?mix(%TER%,%ROS%,f*.6):s==2?mix(%GIA%,%OCR%,f):mix(%SIE%,%CIN%,f); sc=s==0?%BLU%:s==1?%VER%:s==2?%SIE%:%SAS%; ta=vec3(.2,0.,1.); return; } if(gM<2.5){ int k=int(mod(gQ.x,6.)); ch=k==0?%OSS%:k==1?%MAT%:k==2?%CEL%:k==3?%OCR%:k==4?%ROS%:%AZZ%; sc=k==0?%PET%:k==1?%SAS%:k==2?%VER%:k==3?%UMB%:k==4?%SAN%:%PRU%; ta=vec3(0.,1.,0.); fi=.3; return; } if(gM<3.5){ ch=%UMB%*1.6; sc=%NERO%; ta=vec3(0.,1.,0.); fi=.4; return; } if(gM<4.5){ ch=s==1?%ROS%:s==2?%VER%*1.4:%CIN%; sc=s==1?%MAL%:s==2?%VEN%:%SAN%; ta=cross(n,vec3(0.,1.,.3)); return; } ch=s==0?%BIA%:s==1?%ROS%:%CIN%; sc=s==0?%AZZ%:s==1?%MAL%:%SAN%; fi=.7; ta=vec3(1.,.4,0.); }
@ARIA int s=st(p.z); c=mix(c,s==0?%AZZ%:s==1?%CAR%:s==2?%ACI%:%MAT%,1.-exp(-t*.012)); }
@CIELO fi=0.; float a=atan(rd.x,rd.z); ta=vec3(cos(a),.1,-sin(a)); int s=int(mod(floor(uRo.z/Z0+1.2),4.)); vec3 c=s==0?%AZZ%:s==1?%CAR%:s==2?%ACI%:%MAT%, e=s==0?%BLU%:s==1?%AZZ%:s==2?%TER%:%SAN%; return mix(c,e,smoothstep(0.,.6,rd.y+.06*sin(a*5.))); }
`),
// 29. L'altalena: due corde che scendono dal cielo, e sotto il mondo intero
altalena: mondo({ DOPO: PIEGHE, SOLE: 'vec3(-.55,.60,-.50)', LONT: '320.', PASSI: '120', PASSO: '.75', OMBL: '20.', LUA: '.7' }, `
void prepara(){}
float col(vec2 q){ return 7.*sin(q.x*.045)*sin(q.y*.05+1.)+3.*sin(q.x*.11+q.y*.07); }
float m(vec3 p){ float d=(p.y+26.-col(p.xz))*.7; gM=1.; gQ=p; if(p.y<-8.){ vec2 id=floor(p.xz/14.),q=p.xz-(id+.5)*14.-(vec2(h2(id),h2(id+4.))-.5)*6.; float h=h2(id+8.),y0=col((id+.5)*14.+(vec2(h2(id),h2(id+4.))-.5)*6.)-26.; vec3 b=vec3(q.x,p.y-y0,q.y); float e=h<.4?box(b-vec3(0.,1.2,0.),vec3(1.3,1.8,1.6)):h<.8?(max(length(b.xz)-.95*smoothstep(6.5,.5,b.y),b.y-6.5)*.65):1e3; set(d,e,h<.4?2.:3.); vec2 bo=7.-abs(p.xz-(id+.5)*14.); d=min(d,min(bo.x,bo.y)+2.5); }
  vec3 q=p-vec3(0.,14.,0.); q.yz=q.yz*R(-uS.x); set(d,box(q-vec3(0.,-14.09,0.),vec3(1.05,.06,.27)),4.); set(d,max(length(vec2(abs(q.x)-.98,q.z))-.035,-q.y-14.),5.); figure(d,p); return d; }
@MAT fi=.12; if(gM<1.5){ float f=fb(p.xz*.05),k=h2(floor(p.xz/18.+.4*sin(p.zx*.1))); ch=k<.3?%GIA%:k<.55?%TER%:k<.8?%OCR%:%CIN%; sc=k<.3?%SIE%:k<.55?%VER%:k<.8?%VEN%:%SAN%; ta=vec3(1.,0.,k*2.-1.); return; } if(gM<2.5){ ch=%BIA%; sc=%BLU%; ta=vec3(0.,1.,0.); if(n.y>.5) ch=%CIN%; return; } if(gM<3.5){ ch=%VER%*1.2; sc=%VEN%; ta=vec3(0.,1.,0.); return; } if(gM<4.5){ ch=%CIN%; sc=%SAN%; ta=vec3(1.,0.,0.); fi=.8; return; } ch=%GIA%; sc=%SIE%; ta=vec3(0.,cos(uS.x),-sin(uS.x)); fi=1.; }
@ARIA c=mix(c,%CEL%,(1.-exp(-t*.0055))*.85); }
@CIELO fi=0.; float a=atan(rd.x,rd.z); ta=vec3(cos(a),.35*cos(a*4.),-sin(a)); float y=rd.y; float n_=fb(vec2(a*2.5+uT*.1,y*7.)); vec3 c=mix(%CEL%,%AZZ%,smoothstep(0.,.6,y)); return mix(c,%ROS%,smoothstep(.5,.72,n_)*.75); }
`),
// 30. E gli altri cento: una folla di loro due
cento: mondo({ DOPO: PIEGHE, SOLE: 'vec3(-.70,.36,-.42)', LONT: '110.', PASSI: '130', PASSO: '.85', OMBL: '9.', OMBK: '26.', LUA: '.5', TOLL: '.004' }, `
void prepara(){} const float CE=3.0;
float m(vec3 p){ float d=p.y; gM=1.; gQ=p; if(p.y>3.4) return min(d,p.y-2.7); vec2 id=floor(p.xz/CE); vec3 l=vec3(p.x-(id.x+.5)*CE,p.y-.9*pow(abs(sin(uS.x*PI*.5+length(id+vec2(0.,uS.y))*.55)),3.),p.z-(id.y+.5)*CE); int w=int(mod(id.x+2.*id.y+400.,4.)); float e=pier(l,w); vec2 b=CE*.5-abs(l.xz); if(e<d){ d=e; gM=FIG; } return min(d,min(b.x,b.y)+.24); }
@MAT fi=.12; float s=mod(floor(p.x/CE)+floor(p.z/CE),2.); ch=s<.5?%CIN%:%OCR%; sc=s<.5?%SAS%:%VEN%; ta=vec3(1.,0.,.15); }
@ARIA c=mix(c,%ACI%,(1.-exp(-t*.014))*.8); }
@CIELO fi=0.; float a=atan(rd.x,rd.z); ta=vec3(cos(a),.06,-sin(a)); return mix(%ACI%,%VER%,smoothstep(0.,.5,rd.y+.04*sin(a*6.))); }
`, 4),
// 31. Dirimpetto: due finestre accese, e in mezzo la strada che si allarga
dirimpetto: mondo({ DOPO: PIEGHE, SOLE: 'vec3(uS.z*.8,.45,-.62)', LONT: '220.', PASSI: '120', OMBL: '12.', LUA: '.8', FLU: '.5' }, `
void prepara(){}
float casa(vec3 q,float s){ float w=box(q-vec3(0.,4.,4.),vec3(3.4,16.,4.)); vec2 c=vec2(rip(q.x-0.,2.6),rip(q.y-1.45,4.2)); bool in_=abs(q.x)<3.; float bu=box2(c,vec2(.78,1.45)); if(in_) w=max(w,-max(bu,q.z-(abs(q.x)<1.2&&abs(q.y-1.45)<2.?2.4:.35))); w=min(w,box(vec3(q.x,rip(q.y+.12,4.2),q.z),vec3(3.6,.10,.35))); return w; }
float m(vec3 p){ float d=p.y+12.; gM=1.; gQ=p; for(int i=0;i<2;i++){ float s=i==0?-1.:1.; vec3 q=p-vec3(s*uS.x,uS.y*s,0.); q.xz=q.xz*R(-s*.62); float e=casa(q,s); if(e<d){ d=e; gM=2.+float(i); gQ=q; } } float x=rip(p.x,16.),k=round(p.x/16.); set(d,box(vec3(x,p.y,p.z-46.),vec3(7.4,5.+11.*h1(k),5.)),4.); figure(d,p); return d; }
@MAT fi=.15; ta=vec3(0.,1.,0.); if(gM<1.5){ ch=%PET%; sc=%PRU%*.7; ta=vec3(1.,0.,0.); return; } if(gM>3.5){ ch=%BLU%*.8; sc=%PRU%*.8; if(box2(vec2(rip(p.x,3.2),rip(p.y,3.6)),vec2(.5,.8))<0.&&h2(vec2(round(p.x/3.2),round(p.y/3.6)))>.80){ ch=sc=%OCR%*.8; } return; } bool a=gM<2.5; ch=a?%MAL%*.9:%MAT%*.8; sc=a?%PRU%:%SAS%; bool mia=abs(gQ.x)<1.2&&abs(gQ.y-1.45)<2.; if(gQ.z>.25){ if(mia){ ch=a?%ACI%:%CIN%*1.05; sc=ch*.8; gL=.9; ta=vec3(1.,.3,0.); } else { ch=sc=%NERO%; } fi=.3; } else if(gQ.z<-.05){ ch=%OSS%*.8; sc=%GRS%; fi=.4; } }
@ARIA c=mix(c,%PRU%,1.-exp(-t*.006)); }
@CIELO fi=0.; vec2 q=rd.xy/max(rd.z,.05)-vec2(uS.w,.62-.35*uS.w*uS.w); float l=rd.z>0.?length(q):9.; float a=atan(q.y,q.x); ta=vec3(-sin(a),cos(a),0.); float s=sin(l*20.-uT*1.2); vec3 c=mix(%PRU%*1.1,%BLU%,smoothstep(1.4,.1,l)); c=mix(c,%AZZ%,smoothstep(.3,1.,s)*.35*smoothstep(1.6,.2,l)); return mix(c,%BIA%,smoothstep(.17,.155,l)); }
`),
// 32. Le fotografie: le tue, le mie
foto: mondo({ DOPO: PIEGHE, SOLE: 'uCa*vec3(-.60,.58,-.48)', LONT: '110.', PASSI: '130', PASSO: '.7', OMBL: '10.', LUA: '.7', TOLL: '.004' }, `
void prepara(){} const float CF=5.6; float SC;
void carta(vec3 p,out vec3 l,out float h){ vec3 g=p; g.y+=uS.x; vec3 i=floor(g/CF); h=h2(i.xz+i.y*5.7); l=g-(i+.5)*CF-(vec3(h,fract(h*7.),fract(h*13.))-.5)*1.6; SC=smoothstep(1.7,4.8,length(p-l-uRo)); float a=uT*(.5+h)*uS.y+h*20.; l.xz=l.xz*R(.5*sin(a)+(h-.5)*1.4); l.yz=l.yz*R(.55*sin(a*1.3+1.)); l.xy=l.xy*R(.3*sin(a*.7)+(h-.5)); }
float m(vec3 p){ float d=p.y; gM=1.; gQ=p; vec3 l; float h; carta(p,l,h); float e=h>.22&&SC>.12?box(l,vec3(1.35,1.70,.025)*SC):1.; if(length(p.xz-uS.zw)<2.6&&p.y<3.4) e=1.; if(e<d) { gQ=l/SC; gP=vec3(h,0.,0.); } set(d,e,2.); vec3 g=p; g.y+=uS.x; vec3 b=CF*.5-abs(g-(floor(g/CF)+.5)*CF); d=min(d,min(b.x,min(b.y,b.z))+.42); figure(d,p); return d; }
float omino(vec2 q,float chi,out float nero){ nero=0.; float y=q.y,x=abs(q.x); float b=step(x,mix(.30,.12,clamp((y-.75)/.7,0.,1.)))*step(.75,y)*step(y,1.45); b=max(b,step(abs(x-.11),.075)*step(0.,y)*step(y,.8)); b=max(b,step(length(vec2(x,(y-1.48)*3.)),.24)); b=max(b,step(length(vec2(x,y-1.66)),.125)); if(chi>.5) b=max(b,step(x,(2.15-y)*.27)*step(1.72,y)); else if(length(vec2(x,y-1.70))<.13&&y>1.70) nero=1.; if(abs(x)<.035&&abs(rip(y-1.1,.2))<.035&&y>.8&&y<1.4) nero=1.; return b; }
@MAT fi=.12; if(gM<1.5){ float f=fb(p.xz*.2); ch=mix(%GIA%,%CAR%,f); sc=mix(%BLU%,%MAL%,f); ta=vec3(1.,0.,.25); return; } ta=vec3(1.,.1,0.); fi=.75; vec2 q=gQ.xy/1.42; float h=gP.x; ch=%BIA%; sc=%CAS%; if(gQ.z>0.){ ch=%CAR%; return; } if(abs(q.x)<.80&&q.y>-.80&&q.y<1.06){ int k=int(fract(h*37.)*5.); vec3 ci=k==0?%CIN%:k==1?%AZZ%:k==2?%ACI%:k==3?%VER%:%BLU%, te=k==0?%PRU%:k==1?%GIA%:k==2?%SIE%:k==3?%OCR%:%MAL%; ch=mix(te,ci,smoothstep(-.30,-.24,q.y)); if(length(q-vec2(.4,.62))<.17) ch=%GIA%; float ne,ne2; vec2 o=(q+vec2(.24,.68))*1.62; float a=omino(o,0.,ne),b=omino((q+vec2(-.20,.68))*1.62,1.,ne2); if(a>.5) ch=%BIA%; if(ne>.5) ch=%NERO%; if(b>.5) ch=%OSS%*.95; if(ne2>.5) ch=%SAN%; sc=ch*.5; fi=1.; } }
@ARIA c=mix(c,%VER%*1.5,(1.-exp(-t*.020))*.9); }
@CIELO fi=0.; float a=atan(rd.x,rd.z); ta=vec3(cos(a),.1,-sin(a)); return mix(%VER%*1.5,%PET%,smoothstep(.1,.7,rd.y+.08*sin(a*4.+uT*.3))); }
`),
// 33. Il ponte levatoio: ogni addio lo alza, ogni risata lo riabbassa
levatoio: mondo({ DOPO: PIEGHE, SOLE: 'vec3(-.50,.50,-.62)', LONT: '260.', PASSI: '120', PASSO: '.8', OMBL: '24.', LUA: '.65' }, `
void prepara(){} const float LB=11.;
float m(vec3 p){ float d=(p.y+9.+.3*sin(p.x*.4+uT*1.5)+.2*sin(p.z*.7-uT*2.))*.85; gM=1.; gQ=p; float s=p.x>0.?1.:-1.; vec3 q=vec3(abs(p.x)-LB-1.,p.y,p.z); vec2 h=q.xy; float c=cos(uS.x),n_=sin(uS.x); vec2 l=vec2(-h.x*c+h.y*n_,h.x*n_+h.y*c); float e=box(vec3(l.x-LB*.5,l.y+.25,p.z),vec3(LB*.5,.24,2.)); e=min(e,box(vec3(l.x-LB*.5,l.y+.75,abs(p.z)-1.5),vec3(LB*.5,.35,.12))); set(d,e,2.); if(gM==2.) gQ=vec3(l,s); float t=max(box(q-vec3(3.2,1.,0.),vec3(3.2,11.,3.6)),-max(arco(p.zy,1.7,2.9),-1e3)); t=min(t,box(q-vec3(3.2,12.3,0.),vec3(3.7,.4,4.1))); vec3 g=q-vec3(3.2,12.,0.); t=min(t,max(max(abs(g.x),abs(g.z))-3.6+.75*g.y,-g.y)*.7); set(d,t,3.); if(gM==3.) gQ=vec3(q.xy,p.z); vec2 a=vec2(LB*.92*c,LB*.92*n_); set(d,cap(vec3(-q.x,q.y,abs(p.z)-1.9),vec3(0.,9.,0.),vec3(a,0.),.06,.06),4.); set(d,max(max(q.y+.0,abs(p.z)-2.2),6.3-q.x)+0.*q.x,2.); figure(d,p); return d; }
@MAT fi=.15; if(gM<1.5){ vec3 r=reflect(rd,normalize(vec3(n.x*.5,1.,n.z*.5))); ch=mix(%PET%,%GIA%,smoothstep(.45,.75,fb(vec2(p.x*.12,p.z*.4+uT*.4)))*.7); sc=%PRU%; ta=vec3(1.,0.,.1); return; } if(gM<2.5){ float k=floor(gQ.x/.5); ch=mix(%OCR%,%CAS%,h1(k)); sc=mix(%SIE%*.6,%SAS%,h1(k+3.)); ta=vec3(0.,0.,1.); fi=.35; return; } if(gM<3.5){ ch=p.x<0.?%MAT%:%OSS%; sc=p.x<0.?%SAS%:%PET%; ta=vec3(0.,1.,0.); if(p.y>12.8){ ch=%PET%*1.3; sc=%PRU%; } else if(box2(vec2(p.z,p.y-8.),vec2(.5,1.))<0.||(abs(n.z)>.5&&box2(vec2(gQ.x-3.2,rip(p.y-1.,5.)),vec2(.5,.9))<0.)) ch=sc=%NERO%; return; } ch=%GRS%; sc=%NERO%; fi=.9; ta=vec3(0.,1.,0.); }
@ARIA c=mix(c,%CAR%,(1.-exp(-t*.005))*.8); }
@CIELO fi=0.; float a=atan(rd.x,rd.z); ta=vec3(cos(a),.35*cos(a*4.+uT*.4),-sin(a)); float y=rd.y*5.+.6*sin(a*4.+uT*.4)+.3*sin(a*9.); float s=sin(y*2.4); return mix(mix(%CAR%,%GIA%,smoothstep(-.5,.7,s)),%AZZ%,smoothstep(1.5,4.,y)); }
`),
// 34. I fuochi: corrono sul colmo dei tetti e il cielo scoppia a tempo
fuochi: mondo({ DOPO: PIEGHE, SOLE: 'vec3(-.40,.60,-.65)', LONT: '220.', PASSI: '110', PASSO: '.8', OMBL: '14.', LUA: '.7', FLU: '.45' }, `
void prepara(){}
float m(vec3 p){ float d=p.y+30.; gM=1.; gQ=p; float x=rip(p.x,15.),k=round(p.x/15.); float h=k==0.?0.:-7.*h1(k+2.)-1.; float z=p.z+k*7.; float zz=rip(z,19.),kz=round(z/19.); float te=(abs(x)*.62+(p.y-h))*.84; te=max(te,abs(x)-6.2); if(k!=0.) te=max(te,abs(zz)-8.6); set(d,te,2.); gP=vec3(k,kz,h); float ca=box(vec3(abs(x)-3.4,p.y-h+.6,zz-3.),vec3(.55,1.9,.55)); set(d,ca,3.); figure(d,p); return d; }
@MAT fi=.18; if(gM<1.5){ ch=%PET%; sc=%PRU%*.6; ta=vec3(1.,0.,0.); return; } vec3 lx=uS.y<.5?%CIN%:uS.y<1.5?%ACI%:%CAR%; if(gM<2.5){ float r=h2(vec2(floor(p.z/.55),floor(p.x/.8))); ch=mix(%SIE%,%MAT%,r); ch=mix(ch,lx,.45*uS.x); sc=mix(%SAS%*.8,%PRU%,.5); ta=vec3(sign(rip(p.x,15.)),-.62,0.); if(fract(p.x/.8)<.12) ch*=.6; return; } ch=mix(%CAS%,lx,.5*uS.x); sc=%PRU%*1.2; ta=vec3(0.,1.,0.); fi=.35; }
@ARIA c=mix(c,%PRU%*1.1,1.-exp(-t*.011)); }
@CIELO fi=.1; float a0=atan(rd.x,rd.z); ta=vec3(cos(a0),.1,-sin(a0)); vec3 c=mix(%BLU%*.7,%PRU%*.8,smoothstep(0.,.7,rd.y)); vec2 q=vec2(dot(rd,uCa[0]),rd.y); for(int i=0;i<5;i++){ float t=uS.z-float(i); if(t<0.) continue; float g=floor(t/5.),f=fract(t/5.)*5.; float h=h1(float(i)+g*5.+3.),h_=h1(float(i)*3.+g*7.+8.); vec2 o=vec2((h-.5)*1.1,.22+.42*h_); vec2 e=q-o; float l=length(e),a=atan(e.y,e.x),R0=.44*(1.-exp(-f*1.6)); float n=17.+floor(h*8.),ra=abs(fract(a/(2.*PI)*n)-.5)*2.; float br=smoothstep(.42,.75,ra)*smoothstep(R0,R0*.92,l)*smoothstep(R0*(.10+.25*f),R0*(.3+.25*f),l)*exp(-f*.75); vec3 co=i==0?%CIN%:i==1?%ACI%:i==2?%CAR%:i==3?%BIA%:%ROS%; if(br>.05){ c=mix(c,co,min(br*1.8,1.)); ta=uCa*vec3(e/max(l,.01),0.); fi=.6; } } return c; }
`),
// 35. La giostra: i seggiolini volano, il mondo e' una riga di colore
giostra: mondo({ DOPO: PIEGHE, SOLE: 'uCa*vec3(-.55,.62,-.52)', LONT: '200.', PASSI: '120', PASSO: '.8', OMBL: '8.', LUA: '.7' }, `
void prepara(){}
float m(vec3 p){ float d=p.y+9.; gM=1.; gQ=p; float r=length(p.xz),a=atan(p.x,p.z)-uS.x; float co=max(r-1.3-.25*sin(p.y*2.),p.y-9.); set(d,co*.8,2.); float te=max(abs(p.y-10.6+.32*r)-.18,r-7.8); te=min(te,max(abs(r-7.8)-.14,abs(p.y-7.9)-.65-.25*abs(sin(a*12.)))); set(d,te*.7,3.); gP=vec3(a,r,0.); float n=12.,k=round(a/(2.*PI)*n); vec3 q=p; q.xz=q.xz*R(-(k*2.*PI/n+uS.x)); vec3 s=vec3(0.,uS.y,uS.z); vec3 u=normalize(vec3(0.,8.,7.6)-s); set(d,cap(vec3(abs(q.x)-.42,q.yz),s,vec3(0.,8.,7.6),.03,.03),4.); vec3 g=q-s; vec2 yz=vec2(dot(g.yz,vec2(-u.z,u.y)),dot(g.yz,u.yz)); set(d,box(vec3(g.x,yz.y+.05,yz.x),vec3(.46,.05,.36)),5.); set(d,box(vec3(g.x+.44,yz.y-.30,yz.x),vec3(.05,.38,.36)),5.); figure(d,p); return d; }
@MAT fi=.2; float a=gP.x; ta=vec3(p.z,0.,-p.x); if(gM<1.5){ float r=length(p.xz); float s=sin(r*.9); ch=mix(%TER%,%GIA%,.5+.5*s); sc=%VER%; return; } if(gM<2.5){ bool s=fract(p.y*.4+atan(p.x,p.z)*.5)<.5; ch=s?%CIN%:%BIA%; sc=s?%SAS%:%BLU%; fi=.4; return; } if(gM<3.5){ bool s=fract(a/(2.*PI)*12.)<.5; ch=s?%SAN%*1.4:%OSS%; sc=s?%SAS%:%CAS%; ta=vec3(p.x,-.3,p.z); if(gP.y>7.5){ ch=%GIA%; sc=%OCS%; } fi=.4; return; } if(gM<4.5){ ch=%GIA%; sc=%UMB%; ta=vec3(0.,1.,0.); fi=1.; return; } ch=%CIN%; sc=%SAN%; fi=.8; }
@ARIA c=mix(c,%GIA%,(1.-exp(-t*.007))*.7); }
@CIELO fi=0.; float a=atan(rd.x,rd.z); ta=vec3(rd.z,0.,-rd.x); float y=rd.y; float s=vn(vec2(a*9.,y*30.)); vec3 c=y<-.02?mix(%VER%,%OCR%,s):y<.10+.05*sin(a*5.)?mix(%CIN%,%BLU%,step(.5,s)):mix(%AZZ%,%CEL%,vn(vec2(a*2.,y*16.))); return mix(c,%AZZ%,smoothstep(.5,1.,y)*.6); }
`),
// 36. Buonanotte: dietro ogni finestra loro due, e le luci che se ne vanno
notte: mondo({ DOPO: PIEGHE, SOLE: 'vec3(-.52,.60,-.60)', LONT: '220.', PASSI: '110', OMBL: '12.', LUA: '.8', FLU: '.45' }, `
void prepara(){}
float m(vec3 p){ float d=1e3; gM=1.; gQ=p; float k=round(p.x/27.),x=p.x-k*27.,H=k==0.?0.:-5.+9.*h1(k+4.),z0=2.*abs(k); vec3 q=vec3(x,p.y-H,p.z-z0); float w=max(max(-q.z,abs(x)-12.6),q.y); vec2 c=vec2(rip(x,4.2),rip(q.y+3.4,5.2)); float bu=arco(c+vec2(0.,1.5),1.15,2.0); if(q.y<-.8&&abs(x)<12.) w=max(w,-max(bu,q.z-.5)); w=min(w,box(vec3(x,q.y-.05,q.z+.55),vec3(13.,.16,.85))); w=min(w,box(vec3(x,rip(q.y+.8,5.2),q.z),vec3(12.8,.12,.28))); set(d,w,2.); if(gM==2.) gQ=vec3(c.x,c.y+1.5,q.z); gP=vec3(round(x/4.2)+k*9.,round((q.y+3.4)/5.2),k); set(d,p.y+46.,1.); figure(d,p); return d; }
float om(vec2 q,float chi,out float nero){ nero=0.; float y=q.y,x=abs(q.x); float b=step(x,mix(.30,.12,clamp((y-.75)/.7,0.,1.)))*step(.75,y)*step(y,1.45); b=max(b,step(abs(x-.11),.075)*step(0.,y)*step(y,.8)); b=max(b,step(length(vec2(x,(y-1.48)*3.)),.24)); b=max(b,step(length(vec2(x,y-1.66)),.125)); if(chi>.5) b=max(b,step(x,(2.15-y)*.27)*step(1.72,y)); else if(length(vec2(x,y-1.70))<.13&&y>1.70) nero=1.; return b; }
@MAT fi=.18; ta=vec3(0.,1.,0.); if(gM<1.5){ ch=%PET%; sc=%PRU%*.7; return; } int k=int(mod(gP.z+3.,3.)); ch=k==0?%MAT%*.8:k==1?%AZZ%*.8:%CAS%*.8; sc=k==0?%SAS%:k==1?%PRU%:%MAS%; if(gQ.z>.3){ float h=h2(gP.xy+gP.z*3.); float on=step(h,uS.x)*step(.12,h2(gP.xy+5.)); vec3 lu=h<.33?%ACI%:h<.66?%CIN%:%GIA%; float hh=fract(h*17.),n1_,n2_; vec2 q=gQ.xy-vec2(0.,-.02); float pa=.32*sin(uT*3.+h*20.); float a=om(vec2(q.x+.35+pa*.4,q.y),0.,n1_),b=om(vec2(q.x-.35+pa*.4,q.y),1.,n2_); vec3 v=mix(lu,lu*.75,smoothstep(0.,2.6,gQ.y)); if(hh>.35){ if(a>.5) v=%BIA%; if(n1_>.5) v=%NERO%; if(b>.5) v=%OSS%; } ch=mix(%NERO%*1.3,v,on); sc=ch; gL=1.; fi=.7*on+.1; return; } if(gQ.z<-.04){ ch=%OSS%*.85; sc=%GRS%; ta=vec3(1.,0.,0.); fi=.4; } }
@ARIA c=mix(c,%PRU%,1.-exp(-t*.008)); }
@CIELO fi=0.; float a=atan(rd.x,rd.z); vec2 q=vec2(a+.45,rd.y-.34); float l=length(q); ta=vec3(cos(a),.2*cos(a*5.),-sin(a)); float s=sin(rd.y*22.+2.*sin(a*4.)+uT*.6); vec3 c=mix(%BLU%*.9,%PRU%,smoothstep(0.,.6,rd.y)); c=mix(c,%AZZ%,smoothstep(.4,1.,s)*.35); return mix(c,%GIA%,smoothstep(.12,.11,l)); }
`),
// 37. La gabbia: lui corre dentro la ruota della sua promessa, lei ci corre sopra
gabbia: mondo({ DOPO: PIEGHE, SOLE: 'vec3(-.62,.46,-.52)', LONT: '240.', PASSI: '120', PASSO: '.75', OMBL: '22.', OMBK: '26.', LUA: '.6' }, `
void prepara(){}
float duna(vec2 q){ return -.02+(1.4*sin(q.x*.09+1.)*sin(q.y*.05)+.5*sin(q.x*.21+q.y*.1))*smoothstep(2.4,11.,abs(q.x)); }
float ruota(vec3 q,float rot,float Rg){ float r=length(q.yz); if(r>Rg+1.2) return r-Rg-.8; float a=atan(q.z,q.y)-rot,k=round(a/(2.*PI)*18.)*(2.*PI)/18.; float g=k+rot; vec3 c=vec3(0.,cos(g)*Rg,sin(g)*Rg); float d=max(length(q.yz-c.yz)-.075,abs(q.x)-1.6); d=min(d,length(vec2(r-Rg,abs(q.x)-1.6))-.13); float k2=round(a/(2.*PI)*3.)*(2.*PI)/3.+rot; vec2 e=vec2(cos(k2),sin(k2)); float s=dot(q.yz,e); d=min(d,max(length(vec2(length(q.yz-e*s),abs(q.x)-1.6))-.05,max(-s,s-Rg))); return d; }
float m(vec3 p){ float d=(p.y-duna(p.xz))*.7; gM=1.; gQ=p; set(d,ruota(p-vec3(0.,uS.w+.13,uS.y),uS.x,uS.w),2.); for(int i=0;i<3;i++){ vec3 c=i==0?vec3(-17.,8.,24.):i==1?vec3(21.,12.,40.):vec3(-34.,16.,62.); vec3 q=p-vec3(c.x,c.y+duna(c.xz),uS.y+c.z); float S=c.y/3.; set(d,ruota(q/S,uS.x*(i==1?-.6:.5),3.)*S,3.); } figure(d,p); return d; }
@MAT fi=.12; if(gM<1.5){ float s=sin(p.x*.8+2.*sin(p.z*.12)+p.y*2.); ch=mix(%GIA%,%OCR%,.5+.5*s); sc=mix(%BLU%,%MAL%,.5+.5*s); ta=vec3(1.6*.12*cos(p.z*.12)*-2.,0.,1.); return; } ch=gM<2.5?%SAN%*1.6:%SIE%; sc=gM<2.5?%SAS%:%MAS%; fi=.9; ta=vec3(1.,0.,0.); vec3 q=p-vec3(0.,uS.w+.13,uS.y); if(gM<2.5&&abs(abs(q.x)-1.6)<.2) ta=vec3(0.,-q.z,q.y); }
@ARIA c=mix(c,%CIN%,(1.-exp(-t*.007))*.8); }
@CIELO fi=0.; float a=atan(rd.x,rd.z); ta=vec3(cos(a),.4*cos(a*3.+uT*.3),-sin(a)); float y=rd.y*4.+.7*sin(a*3.+uT*.3); float s=sin(y*3.2); return mix(mix(%CIN%,%ACI%,smoothstep(-.4,.8,s)),%PET%,smoothstep(1.2,3.4,y)); }
`),
// 38. Gli ingranaggi: ognuno corre sulla sua ruota dentata, e le ruote si toccano
ingranaggi: mondo({ DOPO: PIEGHE, SOLE: 'vec3(-.72,.52,-.30)', LONT: '130.', PASSI: '120', PASSO: '.75', OMBL: '14.', LUA: '.65' }, `
void prepara(){}
float dente(vec3 q,float rot,float Rg,float n,float w){ float r=length(q.yz); if(r>Rg+1.4) return r-Rg-1.; float a=atan(q.z,q.y)-rot; float s=sin(a*n); float R1=Rg+.32*smoothstep(-.35,.35,s)-.16; float d=max((r-R1)*.7,abs(q.x)-w); float k=round(a/(2.*PI)*5.)*2.*PI/5.; float b=abs(r*sin(a-k)); float f=max(max(Rg*.30-r,r-Rg*.76),.55-b); d=max(d,-f); return min(d,max(r-.5,abs(q.x)-w-.35)); }
float m(vec3 p){ float d=1e3; gM=1.; gQ=p; const float P=13.; float iz=round(p.z/P),iy=min(round((p.y+6.5)/P),0.); vec3 q=vec3(p.x,p.y+6.5-iy*P,p.z-iz*P); float s=mod(iz+iy+40.,2.)<.5?1.:-1.; float e=dente(q,s*uS.x+(s<0.?PI/28.:0.),6.42,28.,1.3); if(e<d){ d=e; gM=s>0.?1.:2.; gQ=q; } vec2 bo=P*.5-abs(q.yz); d=min(d,min(bo.x+(iy>-.5?99.:0.),bo.y)+.35);
  const float P2=21.; vec3 g=p-vec3(8.5,4.,5.); float jz=round(g.z/P2),jy=round(g.y/P2); q=vec3(g.x,g.y-jy*P2,g.z-jz*P2); s=mod(jz+jy+40.,2.)<.5?1.:-1.; e=dente(q,-s*uS.x*.62+(s<0.?PI/36.:0.),10.4,36.,1.2); if(e<d){ d=e; gM=3.+mod(jz*2.+jy+40.,4.); gQ=q; } set(d,14.-p.x,9.); figure(d,p); return d; }
@MAT fi=.18; float r=length(gQ.yz); ta=vec3(0.,-gQ.z,gQ.y); if(gM>8.5){ ch=%PET%; sc=%PRU%; ta=vec3(0.,1.,0.); return; } vec3 a=gM<1.5?%CIN%:gM<2.5?%OCR%:gM<3.5?%VER%*1.2:gM<4.5?%AZZ%:gM<5.5?%MAL%:%SIE%, b=gM<1.5?%SAS%:gM<2.5?%SIE%*.7:gM<3.5?%VEN%:gM<4.5?%PRU%:gM<5.5?%MAS%:%SAS%; ch=a; sc=b; if(abs(n.x)<.5){ ch=mix(a,%OSS%,.45); ta=vec3(1.,0.,0.); fi=.3; } else if(abs(r-(gM<2.5?5.6:9.4))<.12){ ch=%BIA%; fi=.5; } }
@ARIA c=mix(c,%PET%,(1.-exp(-t*.010))*.8); }
@CIELO fi=0.; float a=atan(rd.x,rd.z); ta=vec3(cos(a),.1,-sin(a)); return mix(%GIA%,%TER%,smoothstep(0.,.7,rd.y+.06*sin(a*5.+uT*.3))); }
`),
// 39. I capelli: dentro il ricciolo rosso di lei
capelli: mondo({ DOPO: PIEGHE, SOLE: 'vec3(-.55,.55,-.60)', LONT: '150.', PASSI: '130', PASSO: '.6', OMBL: '9.', AOS: '.4', LUA: '.6' }, `
void prepara(){}
float cx(float z){ return 3.*sin(z*.09)+1.2*sin(z*.21+1.); } float cy(float z){ return 1.4*sin(z*.13); }
float m(vec3 p){ vec2 q=p.xy-vec2(cx(p.z),cy(p.z)); float x=q.x; float l=x+.8*sin(p.z*.23+uT*.8); float so=smoothstep(1.4,4.,abs(x)); float h=so*(1.3*abs(sin(l*.42))+.035*x*x*.6)+.13*abs(sin(l*3.1+.4*sin(p.z*.5)))+.05*sin(l*9.); gM=1.; gQ=vec3(l,p.z,0.); float d=(q.y-h)*.55;
  vec2 w=q-vec2(0.,3.4); float r=length(w),a=atan(w.y,w.x); const float P=9.; float z=rip(p.z-uT*1.6-a/(2.*PI)*P,P); vec2 c=vec2(r-7.2-.5*sin(a*2.+p.z*.2),z); float an=atan(c.y,c.x); float e=length(c*vec2(1.25,.8))-1.05-.10*abs(sin(an*5.+a*6.))-.04*sin(an*13.+a*9.); e*=.62; if(e<d){ d=e; gM=2.; gQ=vec3(an*3.+a*2.,a,0.); gP=vec3(-w.y/max(r,.1)*7.2,w.x/max(r,.1)*7.2,P/(2.*PI)); } figure(d,p); return d; }
@MAT fi=.22; float s=vn(vec2(gQ.x*(gM<1.5?6.:2.2),gQ.y*.35)); ch=mix(%CIN%,%ACI%,smoothstep(.55,.9,s)*.7); ch=mix(ch,%SAN%*1.6,smoothstep(.42,.12,s)); sc=mix(%SAS%,%MAS%,s); ta=gM<1.5?normalize(vec3(.27*cos(p.z*.09)+.25*cos(p.z*.21+1.)-.18*cos(p.z*.23+uT*.8),.18*cos(p.z*.13),1.)):normalize(gP); }
@ARIA c=mix(c,%PET%*.9,1.-exp(-t*.016)); }
@CIELO fi=0.; float a=atan(rd.y,rd.x); ta=vec3(-sin(a),cos(a),0.); float s=sin(a*4.+length(rd.xy)*9.-uT); return mix(%PET%,%TER%,smoothstep(-.6,.9,s)*.8); }
`),
// 40. La partitura: le cinque righe della canzone, e le note che saltano a tempo
partitura: mondo({ DOPO: PIEGHE, SOLE: 'vec3(-.60,.55,-.55)', LONT: '180.', PASSI: '130', PASSO: '.62', OMBL: '14.', LUA: '.6' }, `
void prepara(){}
float px(float z){ return 3.4*sin(z*.085)+1.*sin(z*.2); } float py(float z){ return 2.4*sin(z*.12)+1.0*sin(z*.27+1.); }
float m(vec3 p){ vec2 q=p.xy-vec2(px(p.z),py(p.z)); float L=1.9; float ri=abs(rip(q.x,L)); float y=q.y-.07*smoothstep(.14,.06,ri)*step(abs(q.x),4.4); float bz=abs(rip(p.z,13.6)); y-=.07*smoothstep(.16,.08,bz); float d=max(max(y,-q.y-.18),abs(q.x)-4.9-.25*sin(p.z*.7))*.62; gM=1.; gQ=vec3(ri,bz,q.x);
  if(q.y<9.){ float i=round(p.z/3.4); float h=h1(i*1.7+2.),k=h<.25?-2.:h<.5?-1.:h<.75?1.:2.; float zc=i*3.4; float sa=pow(abs(sin((uS.x+h*4.)*PI*.5)),.8)*1.5; vec3 g=vec3(q.x-k*L,q.y-.62-sa,p.z-zc); g.xy=g.xy*R(-.35); float e=(length(g*vec3(.80,1.15,1.))-.66)*.85; set(d,e,2.); float sd=k>0.?-1.:1.; vec3 b=vec3(q.x-k*L-sd*.70,q.y-.62-sa,p.z-zc); set(d,max(length(b.xz)-.07,abs(b.y-2.2)-2.2),2.); if(h2(vec2(i,3.))<.6){ vec3 f=b-vec3(0.,4.1,0.); f.x*=sd; float yy=-.75*f.x-.35*sin(f.x*2.2); set(d,max(max(abs(f.y-yy)-.26*(1.2-f.x*.5),abs(f.z)-.05),max(-f.x,f.x-1.7))*.6,2.); } d=min(d,1.7-abs(p.z-zc)+.5); } figure(d,p); return d; }
@MAT fi=.14; ta=vec3(.29*cos(p.z*.085)+.2*cos(p.z*.2),.29*cos(p.z*.12)+.27*cos(p.z*.27+1.),1.); if(gM>1.5){ ch=%GRS%*.8; sc=%NERO%; ta=vec3(0.,1.,.2); fi=.5; if(dot(n,normalize(vec3(-.5,.6,-.6)))>.93) ch=%AZZ%; return; } ch=mix(%OSS%,%BIA%,fb(p.xz*.5)); sc=mix(%AZZ%,%CAS%,.4+.3*sin(p.z*.4)); if(n.y>.4&&((gQ.x<.12&&abs(gQ.z)<4.4)||gQ.y<.14)){ ch=sc=%NERO%*1.3; fi=.7; } if(n.y<-.2){ ch=sc=%OCS%; } }
@ARIA c=mix(c,%SAN%*1.4,(1.-exp(-t*.010))*.85); }
@CIELO fi=0.; float a=atan(rd.x,rd.z); float y=rd.y*3.+.35*sin(a*3.+uT*.5); ta=vec3(cos(a),.35*cos(a*3.+uT*.5),-sin(a)); float s=sin(y*7.); return mix(mix(%SAN%*1.3,%CIN%,smoothstep(-.3,.7,s)),%MAS%,smoothstep(.9,2.4,y)); }
`),
// 41. I tasti: ogni passo una nota che si accende
tasti: mondo({ DOPO: PIEGHE, SOLE: 'vec3(-.66,.58,-.42)', LONT: '170.', PASSI: '130', PASSO: '.62', OMBL: '12.', LUA: '.6' }, `
void prepara(){} const float LT=1.75;
float yk(float i){ return 1.5*sin(i*.26)+.5*sin(i*.61+1.); }
float giu(float i){ float z=(i+.5)*LT; return .42*exp(-pow((z-uS.y)/1.0,2.))+.42*exp(-pow((z-uS.z)/1.0,2.))+.30*pow(max(sin(i*.9-uS.x*PI*.5),0.),6.); }
bool nero(float i){ float k=mod(i+700.,7.); return k<1.5||(k>2.5&&k<5.5); }
float m(vec3 p){ float d=1e3; gM=1.; gQ=vec3(0.); float i0=floor(p.z/LT); for(int j=-1;j<=1;j++){ float i=i0+float(j),z=p.z-(i+.5)*LT,y=yk(i)-giu(i); vec3 q=vec3(p.x-1.6,p.y-y+1.6,z); float e=box(q,vec3(5.8,1.55,LT*.5-.07))-.05; if(e<d){ d=e; gM=1.; gQ=vec3(i,giu(i),q.y); } if(nero(i)){ float yy=max(yk(i),yk(i+1.)); vec3 b=vec3(p.x-4.6,p.y-yy-.25,p.z-(i+1.)*LT); e=box(b,vec3(2.8,.55+.1*b.x*0.,.42))-.08; if(e<d){ d=e; gM=2.; gQ=vec3(i,0.,b.y); } } }
  float wy=p.y-4.*sin(p.z*.08); set(d,7.6-p.x+.25*sin(p.y*.8+p.z*.2),3.); d=min(d*.9,LT*1.2-abs(p.z-(i0+.5)*LT)+.6); figure(d,p); return d; }
@MAT fi=.16; ta=vec3(1.,0.,0.); if(gM<1.5){ float g=smoothstep(.10,.34,gQ.y); int k=int(mod(gQ.x+70.,5.)); vec3 lu=k==0?%CIN%:k==1?%ACI%:k==2?%ROS%:k==3?%AZZ%:%GIA%; ch=mix(%OSS%,lu,g); sc=mix(mix(%BLU%,%MAL%,.4),lu*.7,g); gL=g*.55; if(abs(n.y)<.5){ ch*=.75; ta=vec3(0.,1.,0.); } return; } if(gM<2.5){ ch=%PET%*1.1; sc=%NERO%; if(dot(reflect(rd,n),sole)>.8) ch=%AZZ%; fi=.3; return; } float s=sin(p.y*1.3+1.5*sin(p.z*.15)+uT*.8); ch=mix(%SAN%*1.4,%CIN%,smoothstep(.2,.9,s)*.6); sc=%SAS%; ta=vec3(0.,.15,1.); }
@ARIA c=mix(c,%MAS%,(1.-exp(-t*.010))*.85); }
@CIELO fi=0.; float a=atan(rd.x,rd.z); ta=vec3(cos(a),.1,-sin(a)); float s=sin(rd.y*18.+2.*sin(a*2.)+uT*.7); return mix(mix(%PET%,%VER%,.5+.5*s),%GIA%,smoothstep(.10,-.10,rd.y)); }
`),
// 42. La statua: lui che non ride piu', grande come una cattedrale; lei gli corre intorno
statua: mondo({ DOPO: PIEGHE, SOLE: 'vec3(-.78,.27,-.34)', LONT: '340.', PASSI: '120', PASSO: '.8', T0: '.05', OMBL: '80.', OMBN: '40', OMBK: '34.', AOS: '.5', LUA: '.6' }, `
void prepara(){}
float portico(vec3 p,float H,float P0){ float k=floor(p.z/P0); vec3 q=vec3(p.x,p.y,p.z-(k+.5)*P0); float d=box2(vec2(q.x-7.,q.y-H*.5),vec2(7.,H*.5)); float ar=q.y>H*.42?length(q.yz-vec2(H*.42,0.))-P0*.34:abs(q.z)-P0*.34; d=max(d,-max(ar,q.x-5.)); return min(d,box2(vec2(q.x-6.6,q.y-H-.25),vec2(7.2,.3))); }
float m(vec3 p){ float d=p.y; gM=1.; gQ=p; vec3 q=p; q.y-=1.1; float r=length(q.xz); set(d,max(max(r-4.6,abs(q.y)-1.1),-0.*r),2.); set(d,max(r-5.6,p.y-.55),2.); q=p; q.xz=q.xz*R(.16); set(d,portico(q-vec3(26.,0.,0.),19.,8.),3.); q=p; q.xz=q.xz*R(-1.35); set(d,portico(q-vec3(44.,0.,0.),13.,6.),4.); vec3 t=p-vec3(-46.,0.,88.); set(d,max(length(t.xz)-(t.y<24.?6.:4.),t.y-34.)*.8,5.); set(d,max(length(t.xz)-4.+(t.y-34.)*.5,33.-t.y)*.7,3.); figure(d,p); return d; }
@MAT fi=.12; ta=vec3(1.,0.,.3); if(gM<1.5){ float f=fb(p.xz*.08); ch=mix(%OCR%,%GIA%,f); sc=mix(%PET%,%PRU%,.6); vec2 g=p.xz*R(.4); if(abs(rip(g.x,9.))<.10||abs(rip(g.y,9.))<.10) ch*=.82; return; } if(gM<2.5){ ch=%CAR%; sc=%MAL%; ta=vec3(-p.z,0.,p.x); fi=.35; return; } ch=gM<3.5?%MAT%:gM<4.5?%OSS%:%CAS%; sc=gM<3.5?%SAS%:gM<4.5?%BLU%:%MAS%; ta=vec3(0.,1.,0.); }
@ARIA c=mix(c,%TER%,(1.-exp(-t*.0035))*.8); }
@CIELO fi=0.; float a=atan(rd.x,rd.z); ta=vec3(cos(a),.08,-sin(a)); float y=rd.y+.04*sin(a*4.); return mix(mix(%ACI%,%TER%,smoothstep(0.,.16,y)),%VER%,smoothstep(.14,.6,y)); }
`),
// 43. Il letto: l'addio dorme sotto la coperta, e loro ci corrono sopra
letto: mondo({ DOPO: PIEGHE, SOLE: 'uCa*vec3(-.55,.64,-.50)', LONT: '170.', PASSI: '130', PASSO: '.62', OMBL: '16.', AOS: '.45', LUA: '.65' }, `
void prepara(){} const float CQ=2.7;
float base(vec2 q){ return 1.0*sin(q.y*.16+.6*sin(q.x*.1))+.5*sin(q.x*.25+1.)+(3.4+.5*sin(uT*1.9))*exp(-pow((q.x-8.)/3.6,2.))*(.8+.2*sin(q.y*.13))+(2.6+.4*sin(uT*1.9+.7))*exp(-pow((q.x+8.5)/3.,2.))*(.8+.2*sin(q.y*.11+2.)); }
float m(vec3 p){ vec2 f=fract(p.xz/CQ)-.5; float pu=(1.-pow(abs(f.x)*2.,3.))*(1.-pow(abs(f.y)*2.,3.)); float y=base(p.xz)+.34*pu-.17; float d=(p.y-y)*.62; gM=1.; gQ=vec3(floor(p.xz/CQ),min(.5-abs(f.x),.5-abs(f.y))); float x=abs(p.x)-15.5; float z=rip(p.z,3.4); float b=min(length(vec2(x,z))-.24,length(vec2(x,p.y-9.))-.34); vec3 s=vec3(x,p.y-9.,rip(p.z-1.7,6.8)); b=min(b,length(s)-.75); set(d,b*.9,2.);
  vec3 q=p-vec3(0.,4.+base(vec2(0.,uS.x)),uS.x); q.y-=.018*q.x*q.x*0.; for(int i=0;i<2;i++){ vec3 g=q-vec3(i==0?-7.:7.,0.,0.); g.yz=g.yz*R(.5); vec3 h=abs(g)/vec3(6.6,2.6,4.6); float e=(pow(pow(h.x,3.)+pow(h.y,2.2)+pow(h.z,3.),.36)-1.)*2.0; set(d,e*.7,3.); } figure(d,p); return d; }
@MAT fi=.14; ta=vec3(1.,0.,.1); if(gM<1.5){ float h=h2(gQ.xy),k=h2(gQ.xy+9.); ch=h<.18?%CIN%:h<.36?%GIA%:h<.52?%AZZ%:h<.68?%ROS%:h<.84?%OSS%:%VER%*1.3; sc=h<.18?%SAS%:h<.36?%SIE%*.8:h<.52?%PRU%:h<.68?%MAL%*.7:h<.84?%BLU%:%VEN%; vec2 f=fract(p.xz/CQ)-.5; if(k<.25){ if(fract(f.x*4.)<.4) ch=mix(ch,%BIA%,.7); } else if(k<.5){ if(length(fract(f*4.)-.5)<.22) ch=mix(ch,%PRU%,.6); } else if(k<.62){ float a=atan(f.x,f.y),r=length(f); if(r<.17+.11*cos(a*5.)) ch=%ACI%; } if(gQ.z<.035){ ch*=.55; fi=.5; } ta=k>.5?vec3(1.,0.,.1):vec3(.1,0.,1.); return; } if(gM<2.5){ ch=%ACI%; sc=%SIE%; ta=vec3(0.,1.,0.); fi=.5; return; } ch=%BIA%; sc=%AZZ%*.8; ta=cross(n,vec3(0.,1.,.4)); }
@ARIA c=mix(c,%PRU%*1.1,1.-exp(-t*.009)); }
@CIELO fi=0.; float a=atan(rd.x,rd.z); ta=vec3(cos(a),.2*cos(a*3.),-sin(a)); float s=sin(rd.y*16.+2.*sin(a*3.)+uT*.6); vec3 c=mix(%BLU%*.9,%PRU%,smoothstep(0.,.7,rd.y)); c=mix(c,%AZZ%,smoothstep(.4,1.,s)*.4); vec2 q=vec2(a+.30,rd.y-.36); return mix(c,%GIA%,smoothstep(.15,.14,length(q))); }
`),
tende: mondo({ DOPO: PIEGHE, LUA: '.6', SOLE: 'uCa*vec3(-.50,.62,-.60)', LONT: '46.', PASSI: '100', PASSO: '.55', OMBN: '14', OMBL: '3.', AOS: '.35' }, `
const float Z=5.2; void prepara(){}
float apre(float k,float y){ float d=k*Z-uS.x; float o=smoothstep(2.6*Z,.10*Z,d)*6.4; return o*(.42+.85*smoothstep(0.,5.5,sqrt((y+.6)*(y+.6)+1.2)-1.))+.0; }
float m(vec3 p){ float k=round(p.z/Z); vec3 q=p; q.x+=.8*sin(k*2.4)+.25*sin(p.y*.6+uT*2.+k); float g=apre(k,p.y), s=sign(q.x), x=abs(q.x)-g; float stringe=1.+g*.55;
  float f=.30*sin(x*3.4*stringe+k*3.+.35*sin(p.y*.7+k))+.14*sin(x*7.7*stringe+k+.5*sin(p.y*.5)); f*=min(1.,.35+x*.6)*(.75+.35*sin(p.y*.35+k)); f+=.55*sin(p.y*.55-uT*3.2+k*1.7)*.35; float z=p.z-k*Z-f; gM=k; gQ=vec3(x,p.y,s); float d=max(abs(z)-.04,-x); d*=.72; set(d,p.y,60.); { float dd_=d; figure(dd_,p); return dd_; } }
vec3 pal(float k,bool o){ int i=int(mod(k,7.)); 
  if(!o) return i==0?vec3(.480,.100,.080):i==1?vec3(.800,.560,.200):i==2?vec3(.100,.250,.280):i==3?vec3(.880,.670,.520):i==4?vec3(.170,.300,.450):i==5?vec3(.870,.320,.130):vec3(.930,.880,.760);
  return i==0?vec3(.250,.055,.055):i==1?vec3(.456,.208,.104):i==2?vec3(.055,.130,.110):i==3?vec3(.700,.450,.360):i==4?vec3(.060,.140,.200):i==5?vec3(.264,.055,.044):vec3(.290,.350,.370); }
void mat(vec3 p,vec3 n,vec3 rd,float t,out vec3 ch,out vec3 sc,out vec3 ta,inout vec3 pv,out float fi,inout float lu){ if(gM>50.){ float w=floor(p.x/.7); ch=mix(vec3(.800,.560,.200),vec3(.620,.400,.140),h1(w)); sc=mix(vec3(.250,.055,.055),vec3(.210,.140,.100),h1(w+9.)); ta=vec3(0.,0.,1.); fi=.15; return; } ch=pal(gM,false); sc=pal(gM,true); ta=vec3(.12*sin(p.y+gM)-gQ.z*.35*exp(-gQ.x*.5),1.,0.); fi=.08; pv.x-=gQ.z*(apre(gM,p.y)-apre(gM+uS.y*uDt/Z,p.y)); }
void aria(inout vec3 c,vec3 p,vec3 rd,float t,vec3 n){ c=mix(c,vec3(.070,.075,.075),1.-exp(-max(t-9.,0.)*.035)); }
vec3 cielo(vec3 rd,out vec3 ta,out float fi){ fi=0.; ta=vec3(0.,1.,0.); return vec3(.070,.075,.075); }
`),
citta: mondo({ DOPO: PIEGHE, LUA: '.6', SOLE: 'uCa*vec3(-.50,.62,-.55)', LONT: '210.', PASSI: '120', PASSO: '.62', T0: '.1', OMBL: '6.', OMBN: '18', AOS: '.5' }, `
void prepara(){} const float RR=17.; const float CW=2.*PI*17./17.,CZ=7.6;
float fiume(vec2 g){ float u=mod(g.x-RR*(1.1*sin(g.y*.030)+g.y*.018)+PI*RR,2.*PI*RR)-PI*RR; return abs(u)-3.6; }
float m(vec3 p){ float r=length(p.xy), a=atan(p.x,-p.y); vec2 g=vec2(a*RR,p.z); float y=RR-r; float fi=fiume(g); vec2 id=floor(g/vec2(CW,CZ)), q=g-(id+.5)*vec2(CW,CZ); float h=h2(vec2(mod(id.x,17.),id.y)), H=1.4+6.2*h*h*h+1.2*h2(id.yx+3.); float d=y; gM=1.; gQ=vec3(q,h);
  if(fiume((id+.5)*vec2(CW,CZ))>1.9){ vec3 b=vec3(q.x*max(r,6.)/RR,y-H*.5,q.y); float e=box(b,vec3(CW*.5-.5,H*.5,CZ*.5-.62)); float k=fract(h*7.3); if(k<.35) e=max(e,(y-H+.1+abs(q.y)*.62)*.85); else if(k>.82) e=min(e,box(b-vec3(0.,H*.5+1.2,0.),vec3(.55,1.6,.55))); e=max(e,(-.2-fi)*.7); if(e<d){ d=e; gM=2.; gQ=vec3(q,h); } }
  vec2 bo=vec2(CW,CZ)*.5-abs(q); d=min(d,min(bo.x*max(r,6.)/RR,bo.y)+.32); { float dd_=d; figure(dd_,p); return dd_; } }
void mat(vec3 p,vec3 n,vec3 rd,float t,out vec3 ch,out vec3 sc,out vec3 ta,inout vec3 pv,out float fi,inout float lu){ float r=length(p.xy); vec3 su=vec3(-p.xy/r,0.), gi=vec3(su.y,-su.x,0.); float y=RR-r; fi=.22; float h=gQ.z; float nu=dot(n,su); vec2 g=vec2(atan(p.x,-p.y)*RR,p.z);
  if(gM<1.5){ float f=fiume(g); if(f<0.){ float o=vn(vec2(g.x*.9,g.y*.35-uT*2.)); ch=mix(vec3(.100,.250,.280),vec3(.720,.770,.630),smoothstep(.6,.8,o)); sc=mix(vec3(.060,.140,.200),vec3(.100,.250,.280),o); } else { ch=vec3(.910,.770,.450); sc=vec3(.290,.330,.180); } ta=vec3(0.,0.,1.); return; }
  int i=int(h*5.99); ch=i==0?vec3(.710,.340,.220):i==1?vec3(.930,.880,.760):i==2?vec3(.530,.590,.600):i==3?vec3(.720,.770,.630):i==4?vec3(.930,.880,.760):vec3(.880,.670,.520); sc=i==0?vec3(.250,.055,.055):i==1?vec3(.290,.350,.370):i==2?vec3(.060,.140,.200):i==3?vec3(.120,.270,.210):i==4?vec3(.290,.350,.370):vec3(.570,.260,.130);
  if(nu>.35){ ch=mix(ch,vec3(.570,.260,.130),.55); ta=gi; } else { ta=su; float lato=abs(n.z)>.6?gQ.x:gQ.y; vec2 w=vec2(fract(lato*.62+.5)-.5,mod(y,2.3)-1.05); float ar=max(abs(w.x)-.24,w.y>.35?length(vec2(w.x,(w.y-.35)*.7))-.24:-w.y-.60); if(ar<0.&&abs(lato)<2.4){ ch=vec3(.070,.075,.075); sc=vec3(.070,.075,.075); fi=.5; } } }
void aria(inout vec3 c,vec3 p,vec3 rd,float t,vec3 n){ c=mix(c,vec3(.870,.800,.300),1.-exp(-t*t*.00016)); }
vec3 cielo(vec3 rd,out vec3 ta,out float fi){ fi=0.; ta=cross(rd,vec3(0.,0.,1.)); return mix(vec3(.970,.940,.850),vec3(.870,.800,.300),smoothstep(0.,.25,length(rd.xy))); }
`),
profili: mondo({ DOPO: PIEGHE, LUA: '.6', SOLE: 'vec3(-.20,.30,.93)', LONT: '330.', PASSI: '110', PASSO: '.55', T0: '.2', OMBL: '14.', OMBN: '8', AOS: '1.2' }, `
void prepara(){} float G(float x,float c,float s){ x=(x-c)/s; return exp(-x*x); } const float ZP=62.;
// quota -> quanto sporge: collo, mento, labbra, naso, fronte, capelli
const int NP=21; const vec2 PF[21]=vec2[21](vec2(-2.,-3.4),vec2(.2,-3.0),vec2(1.0,-1.2),vec2(1.5,.75),vec2(2.2,1.25),vec2(3.05,.62),vec2(3.75,1.22),vec2(4.18,.92),vec2(4.66,1.42),vec2(5.25,1.02),vec2(5.72,1.22),vec2(6.05,2.20),vec2(6.5,2.42),vec2(7.5,1.88),vec2(8.7,1.18),vec2(9.6,1.52),vec2(11.2,1.60),vec2(12.9,1.05),vec2(14.4,-.2),vec2(15.8,-2.6),vec2(17.,-6.5));
float prof(float y){ if(y<=PF[0].x) return PF[0].y; for(int i=0;i<NP-1;i++) if(y<PF[i+1].x){ float f=(y-PF[i].x)/(PF[i+1].x-PF[i].x); float m0=i>0?(PF[i+1].y-PF[i-1].y)/(PF[i+1].x-PF[i-1].x):0., m1=i<NP-2?(PF[i+2].y-PF[i].y)/(PF[i+2].x-PF[i].x):-4.; float h=PF[i+1].x-PF[i].x,f2=f*f,f3=f2*f; return (2.*f3-3.*f2+1.)*PF[i].y+(f3-2.*f2+f)*h*m0+(3.*f2-2.*f3)*PF[i+1].y+(f3-f2)*h*m1; } return PF[NP-1].y-(y-17.)*4.; }
float m(vec3 p){ float k=max(round(p.z/ZP),0.); float z=p.z-k*ZP; float sd=p.x>0.?1.:-1.; float S=2.35*(1.+.10*sin(k*2.3+sd)); float gap=uS.x+k*1.1; float fo=smoothstep(11.,1.,abs(z)); float st=.13*sin(p.y*2.6+.7*sin(p.z*.3)+sd)*(1.-fo*.55); float pr=prof(p.y/S-(sd>0.?.0:.45*(1.-uS.w)))*S; float fa=gap+3.05*S-pr; float bo=(fa+(1.-fo)*(5.+.5*pr)+st-abs(p.x))*.62; float d=max(bo,(abs(z)-13.)*.8); gM=1.; gQ=vec3(k,fo,sd); d=max(d,-1e3);
  float neb=p.y+.2-.6*sin(p.x*.18+uT*.6)*sin(p.z*.13-uT*.8); set(d,neb,2.); { float dd_=d; figure(dd_,p); return dd_; } }
void mat(vec3 p,vec3 n,vec3 rd,float t,out vec3 ch,out vec3 sc,out vec3 ta,inout vec3 pv,out float fi,inout float lu){ if(gM>1.5){ float g=exp(-abs(p.x)*.12); ch=mix(vec3(.100,.250,.280),vec3(.910,.770,.450),g); sc=mix(vec3(.060,.140,.200),vec3(.460,.450,.230),g*(.5+.5*sin(p.z*.7-uT*3.+p.x*.3))); ta=vec3(1.,0.,0.); fi=0.; return; }
  float s=smoothstep(7.,.5,abs(p.x)-uS.x)*.75+.25*fb(vec2(p.y*.5,p.x*.12+gQ.z*4.)); ch=mix(vec3(.880,.670,.520),vec3(.800,.560,.200),s*.6); sc=gQ.z>0.?mix(vec3(.060,.140,.200),vec3(.170,.300,.450),s):mix(vec3(.210,.140,.100),vec3(.570,.260,.130),s); float co=smoothstep(.35,.0,abs(dot(n,rd)))*smoothstep(.35,.75,gQ.y); sc=mix(sc,vec3(.910,.770,.450),co*.8); { float S=2.35,y=p.y/S; float dp=(prof(y+.05)-prof(y-.05))*10.; ta=normalize(vec3(-gQ.z*dp,1.,0.)); ta=mix(normalize(vec3(.3*gQ.z,.12*sin(p.z*.3),1.)),ta,smoothstep(.15,.6,gQ.y)); } fi=.10+.35*co; }
void aria(inout vec3 c,vec3 p,vec3 rd,float t,vec3 n){ c=mix(c,vec3(.880,.670,.520),1.-exp(-max(t-34.,0.)*.0125)); }
vec3 cielo(vec3 rd,out vec3 ta,out float fi){ fi=0.; float d=length(rd.xy-vec2(0.,.10)); ta=vec3(-rd.y+.10,rd.x,0.); vec3 c=mix(vec3(.910,.770,.450),vec3(.870,.320,.130),smoothstep(.05,.6,d+.1*fb(rd.xy*5.))); return mix(c,vec3(.460,.350,.390),smoothstep(.5,1.1,d)); }
`),
setole: mondo({ DOPO: PIEGHE, LUA: '.6', SOLE: 'vec3(-.50,.50,-.66)', LONT: '170.', PASSI: '130', PASSO: '.62', T0: '.05', OMBL: '14.', OMBN: '20', AOS: '.35' }, `
void prepara(){} const float HS=15.;
vec3 tubo(float h){ int i=int(h*7.99); return i==0?vec3(.480,.100,.080):i==1?vec3(.800,.560,.200):i==2?vec3(.060,.140,.200):i==3?vec3(.880,.670,.520):i==4?vec3(.120,.270,.210):i==5?vec3(.930,.880,.760):i==6?vec3(.870,.320,.130):vec3(.460,.350,.390); }
float cumulo(vec2 q,out float hh){ vec2 c=floor(q/10.5); hh=h2(c+3.); if(hh<.22) return 0.; vec2 l=q-(c+.5)*10.5-(vec2(h2(c+9.),h2(c+17.))-.5)*3.5; float r=length(l)/(2.2+1.5*h2(c+5.)); return (2.4+2.2*hh)*exp(-r*r*1.1)*(1.+.16*sin(atan(l.y,l.x)*2.+r*5.))+.35*exp(-pow((r-1.6)/.3,2.)); }
float m(vec3 p){ float die=p.z-uS.x, in_=smoothstep(14.2,13.0,abs(p.x)); float pas=smoothstep(-1.4,2.,die)*in_; float hh; float cu=cumulo(p.xz,hh); cu*=smoothstep(1.0,3.4,abs(p.x)); float so=.42*abs(sin(p.x*2.73+.25*sin(p.z*.35)))+.26*vn(vec2(p.x*5.5,p.z*.22)); float h=mix(cu,so,pas)+(1.9+.6*sin(p.z*.9))*exp(-pow((abs(p.x)-14.)/1.15,2.))*smoothstep(-3.,1.,die)+1.9*exp(-pow((die+1.8)/1.5,2.))*in_*(.7+.5*sin(p.x*1.1+uT*3.)); float d=(p.y-h)*.6; gM=1.; gQ=vec3(pas,hh,cu);
  float bb=box(vec3(p.x,p.y-HS*.5,die-1.6),vec3(14.2,HS*.5,7.)); if(bb>1.) d=min(d,bb+.2); else { float k=clamp(1.-p.y/HS,0.,1.); vec2 b=vec2(p.x+.35*sin(p.y*.8+p.x)*k,die-6.2*k*k+.5*sin(p.x*.7+uT*9.)*k); vec2 i=clamp(round(b/1.25),vec2(-11.,-2.),vec2(11.,2.)); vec2 w=b-1.25*i-(vec2(h2(i),h2(i+50.))-.5)*.45*(1.-.0*k); float e=(length(w)-mix(.40,.16,k*k))*.62; e=max(e,1.7-length(p-uRo)); if(p.y<HS&&e<d){ d=e; gM=2.; gQ=vec3(i,k); } }
  float gh=box(vec3(p.x,p.y-HS-5.5,die),vec3(13.6,5.5,2.9))-.5+.12*sin(p.y*4.)*step(abs(p.y-HS-4.),1.6); set(d,gh,3.); float ma=(length(vec2(p.x*.36,die))-3.1+.02*(p.y-HS-11.))*.7; set(d,max(ma,HS+10.5-p.y),4.); { float dd_=d; figure(dd_,p); return dd_; } }
vec3 striscia(float x,float z){ float l=x/2.3+.5*sin(z*.06+x*.4)+.9*(vn(vec2(x*3.,z*.12))-.5); float i=floor(l); return mix(tubo(h1(i*1.7+4.)),tubo(h1(i*1.7+5.7)),smoothstep(.75,1.,fract(l)+.5*(vn(vec2(x*9.,z*.2))-.5))); }
void mat(vec3 p,vec3 n,vec3 rd,float t,out vec3 ch,out vec3 sc,out vec3 ta,inout vec3 pv,out float fi,inout float lu){ fi=.15; float v=uS.y; if(gM<1.5){ vec3 base=mix(vec3(.930,.880,.760),vec3(.720,.770,.630),fb(p.xz*.4)); vec3 a=mix(base,tubo(gQ.y*1.27-.27),smoothstep(.10,.34,gQ.z)); vec3 b=striscia(p.x,p.z); ch=mix(a,b,smoothstep(.35,.65,gQ.x)); sc=ch*vec3(.420,.380,.360)+vec3(.028,.030,.030); ta=gQ.x>.5?vec3(.06*sin(p.z*.4),0.,1.):vec3(1.,0.,.35+.5*sin(p.x*.3+p.z*.2)); if(gQ.x<.5&&gQ.z>.1) ta=cross(n,vec3(0.,1.,0.))+.001; return; }
  pv.z+=v*uDt; if(gM<2.5){ vec3 c=striscia(gQ.x*1.25,0.); float k=gQ.z; float s=h2(gQ.xy+7.); ch=mix(mix(vec3(.910,.770,.450),vec3(.620,.400,.140),s),c,smoothstep(.35,.62,k+.2*(s-.5))); sc=mix(vec3(.210,.140,.100),c*vec3(.380,.300,.280),smoothstep(.35,.62,k)); ta=vec3(0.,1.,-1.*k); fi=.4; return; }
  if(gM<3.5){ float o=.5+.5*sin(p.x*.5+p.y*.2); ch=mix(vec3(.720,.770,.630),vec3(.970,.940,.850),o); sc=mix(vec3(.060,.140,.200),vec3(.290,.350,.370),o); ta=vec3(1.,0.,0.); } else { ch=vec3(.480,.100,.080); sc=vec3(.250,.055,.055); ta=vec3(0.,1.,0.); } }
void aria(inout vec3 c,vec3 p,vec3 rd,float t,vec3 n){ c=mix(c,vec3(.720,.770,.630),1.-exp(-t*t*.00010)); }
vec3 cielo(vec3 rd,out vec3 ta,out float fi){ fi=0.; ta=vec3(1.,.4*sin(rd.x*3.),0.); return mix(vec3(.720,.770,.630),vec3(.100,.250,.280),smoothstep(0.,.8,rd.y+.3*fb(rd.xz*vec2(2.,4.)))); }
`),
papaveri: mondo({ DOPO: PIEGHE, LUA: '.6', SOLE: 'vec3(.25,.72,.64)', LONT: '120.', PASSI: '150', PASSO: '.62', OMBL: '9.', OMBN: '14', AOS: '.35', TOLL: '.0035' }, `
void prepara(){} const float CP=5.6;
float m(vec3 p){ if(p.y>15.6) return p.y-14.6; vec2 id=floor(p.xz/CP), q=p.xz-(id+.5)*CP; float a1=h2(id),a2=h2(id+31.),a3=h2(id+57.); float H=5.5+6.5*a1; vec2 of=(vec2(a2,a3)-.5)*1.5; float y=clamp(p.y/H,0.,1.05); vec2 be=vec2(.9*sin(uT*2.2+id.x*.8+id.y*.5+uP*.6),.6*cos(uT*1.7+id.x))*y*y*(.5+.5*a2); vec2 g=q-of-be; float d=p.y+.3-.5*vn(p.xz*.7); gM=1.; gQ=vec3(0.);
  float s=(length(g)-.10-.03*sin(p.y*9.))*.8; if(p.y<H) set(d,s,2.);
  vec3 f=vec3(g.x,p.y-H,g.y); f.xy=f.xy*R((a2-.5)*1.3); f.zy=f.zy*R((a3-.5)*1.1); float a=atan(f.z,f.x)+a1*6.; float R0=1.75+.5*a3; float rr=length(f.xz); float orlo=.22*sin(a*2.)+.10*sin(a*9.+a1*20.)+.05*sin(a*17.); float cop=abs(length(vec3(f.x,(f.y-R0*.95)*1.05,f.z))-R0*(1.+.10*sin(a*4.)*smoothstep(0.,R0,rr)))-.035; cop=max(cop,f.y-R0*(1.05+orlo)); if(cop<d){ d=cop; gM=3.; gQ=vec3(a,f.y/R0,h2(id+9.)); }
  float cu=length(f-vec3(0.,.42,0.))-.42; set(d,cu,4.); vec2 bo=CP*.5-abs(q); { float dd_=min(d*.85,min(bo.x,bo.y)+.75); figure(dd_,p); return dd_; } }
void mat(vec3 p,vec3 n,vec3 rd,float t,out vec3 ch,out vec3 sc,out vec3 ta,inout vec3 pv,out float fi,inout float lu){ fi=.18; if(gM<1.5){ float o=vn(p.xz*1.4); ch=mix(vec3(.460,.450,.230),vec3(.800,.560,.200),o); sc=vec3(.055,.130,.110); ta=vec3(.2,1.,.0); return; }
  if(gM<2.5){ ch=vec3(.290,.330,.180); sc=vec3(.070,.075,.075); ta=vec3(0.,1.,0.); fi=.7; return; } if(gM>3.5){ ch=vec3(.210,.140,.100); sc=vec3(.070,.075,.075); ta=vec3(1.,0.,0.); fi=.5; return; }
  float h=gQ.z; vec3 b=h<.12?vec3(.930,.880,.760):h<.30?vec3(.880,.670,.520):vec3(.870,.320,.130); float tr=max(-dot(n,sole),0.); float ve=.5+.5*sin(gQ.x*22.); ch=mix(b,vec3(.880,.670,.520),.25*ve); sc=mix(b*vec3(.520,.100,.160),mix(b,vec3(.870,.320,.130),.35),smoothstep(.1,.9,tr)*(.65+.35*ve)); float ne=smoothstep(.42,.12,gQ.y); sc=mix(sc,vec3(.070,.075,.075),ne*.85); ch=mix(ch,vec3(.210,.140,.100),ne*.7); ta=vec3(0.,1.,0.)-n*n.y+.15*vec3(-n.z,0.,n.x); }
void aria(inout vec3 c,vec3 p,vec3 rd,float t,vec3 n){ c=mix(c,vec3(.720,.770,.630),1.-exp(-t*t*.0002)); }
vec3 cielo(vec3 rd,out vec3 ta,out float fi){ fi=0.; float d=acos(clamp(dot(rd,sole),-1.,1.)); ta=cross(rd,sole); vec3 c=mix(vec3(.720,.770,.630),vec3(.120,.270,.210),smoothstep(.1,1.2,d+.35*fb(rd.xz*3.))); c=mix(c,vec3(.910,.770,.450),smoothstep(.17,.155,d)); return c; }
`),
spirale: mondo({ DOPO: PIEGHE, LUA: '.6', SOLE: 'uCa*vec3(-.50,.62,-.55)', LONT: '70.', PASSI: '110', PASSO: '.6', OMBN: '16', OMBL: '2.4', AOS: '.4' }, `
void prepara(){} const float PP=5.6,NN=22.;
float m(vec3 p){ float r=length(p.xz)*(1.+.10*sin(atan(p.z,p.x)*2.+p.y*.12)), a=atan(p.z,p.x)/(2.*PI), an=a*NN, i=floor(an), f=an-i; float d=1e3; float ra=max(2.5-r,r-7.4);
  for(int k=-1;k<=1;k++){ float yy=p.y-PP*(i+float(k))/NN; yy-=PP*round(yy/PP); float g=(k==0?0.:(k<0?f:1.-f)*2.*PI*r/NN); d=min(d,max(max(abs(yy)-.24,ra),g>0.?g:-1e3)); } gM=1.; gQ=vec3(r,a,i);
  float yc=p.y-PP*a; yc-=PP*round(yc/PP); set(d,length(vec2(r-2.6,yc-1.15))-.09,2.); set(d,8.-r,3.); { float dd_=d*.8; figure(dd_,p); return dd_; } }
vec3 fondo(float y){ float k=clamp(-(y-uRo.y)/46.,0.,1.); return k<.33?mix(vec3(.920,.560,.420),vec3(.910,.770,.450),k*3.):k<.66?mix(vec3(.910,.770,.450),vec3(.100,.250,.280),k*3.-1.):mix(vec3(.100,.250,.280),vec3(.480,.100,.080),k*3.-2.); }
void mat(vec3 p,vec3 n,vec3 rd,float t,out vec3 ch,out vec3 sc,out vec3 ta,inout vec3 pv,out float fi,inout float lu){ fi=.12; vec3 c=fondo(p.y); ch=c; sc=mix(c*vec3(.340,.400,.420),vec3(.110,.170,.300),.60); ta=normalize(vec3(-p.z,PP*length(p.xz)/40.,p.x)); if(gM<1.5&&n.y>.5&&fract(p.y*.0+gQ.z*.5)>.4) ch=mix(ch,vec3(.970,.940,.850),.5); if(gM>2.5){ ch=mix(c,vec3(.530,.590,.600),.55); sc=mix(c*.4,vec3(.060,.140,.200),.6); } if(gM>1.5&&gM<2.5){ ch=vec3(.070,.075,.075); sc=vec3(.070,.075,.075); } }
void aria(inout vec3 c,vec3 p,vec3 rd,float t,vec3 n){ c=mix(c,vec3(.480,.100,.080),1.-exp(-max(t-22.,0.)*.035)); }
vec3 cielo(vec3 rd,out vec3 ta,out float fi){ fi=0.; ta=vec3(-rd.z,0.,rd.x); return vec3(.870,.320,.130); }
`),
tesa: mondo({ DOPO: PIEGHE, LUA: '.6', SOLE: 'vec3(.80,.26,.36)', LONT: '260.', PASSI: '100', PASSO: '.62', OMBL: '60.', OMBN: '34', OMBK: '20.', AOS: '.5' }, `
void prepara(){}
vec4 disco(vec3 p,vec3 c,float R0,float g,float n,float inc){ bool b0=c.x<-1.; vec3 q=p-c; q.xy=q.xy*R(inc); float r=length(q.xz), a=atan(q.z,q.x)+g; float tw=a/(2.*PI)*n+r*.035; float pl=tri(tw); float amp=.95*smoothstep(1.,R0,r)*R0/16.; float y=q.y+.012*r*r-.4*cos(r*.4-uT*4.)*uP+(b0?0.:(1.-uS.y)*.55*r); float d=max(abs(y-(pl-.5)*2.*amp)-.10,r-R0); return vec4(d*.6,r,a,pl); }
float m(vec3 p){ float d=p.y+.35*sin(p.x*.09+.5)*sin(p.z*.07); gM=1.; gQ=p; vec4 k=disco(p,vec3(0.,11.,0.),2.+15.*uS.y,uS.x,54.,.10+.25*(1.-uS.y)); if(k.x<d){ d=k.x; gM=2.; gQ=k.yzw; } k=disco(p,vec3(-34.,27.,-38.),20.,-uS.x*1.3,40.,-.16); if(k.x<d){ d=k.x; gM=3.; gQ=k.yzw; }
  float a=cap(p,vec3(0.,0.,0.),vec3(0.,11.,0.),.16,.10); set(d,a,4.); { float dd_=d; figure(dd_,p); return dd_; } }
void mat(vec3 p,vec3 n,vec3 rd,float t,out vec3 ch,out vec3 sc,out vec3 ta,inout vec3 pv,out float fi,inout float lu){ fi=.1; ta=vec3(0.);
  if(gM<1.5){ float f=fb(p.xz*.12); ch=mix(vec3(.880,.670,.520),vec3(.910,.770,.450),f); sc=mix(vec3(.460,.350,.390),vec3(.330,.200,.250),f); ta=vec3(1.,0.,.35+.6*sin(p.x*.05)); return; }
  if(gM>3.5){ ch=vec3(.970,.940,.850); sc=vec3(.250,.055,.055); ta=vec3(0.,1.,0.); fi=1.; return; }
  bool b=gM>2.5; float giu=smoothstep(.1,-.6,n.y), f=gQ.z; float e=smoothstep(2.,17.,gQ.x); ch=b?vec3(.930,.880,.760):vec3(.880,.670,.520); sc=b?vec3(.290,.350,.370):mix(mix(vec3(.250,.055,.055),vec3(.480,.100,.080),e),mix(vec3(.710,.340,.220),vec3(.880,.670,.520),e),f*f*(.45+.55*giu));
  vec3 c=b?vec3(-34.,27.,-38.):vec3(0.,11.,0.); ta=normalize(vec3(p.x-c.x,0.,p.z-c.z)); float w=b?-1.3:1.; vec3 q=p-c; q.xz=q.xz*R(-uS.w*w*uDt); pv=c+q; }
void aria(inout vec3 c,vec3 p,vec3 rd,float t,vec3 n){ if(gM<1.5) c=mix(c,vec3(.910,.770,.450),1.-exp(-t*.007)); }
vec3 cielo(vec3 rd,out vec3 ta,out float fi){ fi=0.; ta=vec3(1.,.15,0.); float y=rd.y; return mix(vec3(.910,.770,.450),vec3(.550,.620,.450),smoothstep(0.,.55,y+.25*fb(rd.xz*vec2(2.,6.)))); }
`),
candele: mondo({ DOPO: PIEGHE, TOLL: '.004', LUA: '.6', SOLE: 'vec3(-.40,.75,.52)', LONT: '120.', PASSI: '150', PASSO: '.62', T0: '.05', OMBL: '6.', OMBN: '10', AOS: '.5' }, `
void prepara(){} const float CC=4.4;
float m(vec3 p){ if(p.y>21.) return p.y-19.8; vec2 id=floor(p.xz/CC); vec2 q=p.xz-(id+.5)*CC; float h=h2(id+2.),k=h2(id+12.); vec2 of=(vec2(h2(id+21.),h2(id+33.))-.5)*1.7; if(abs(id.x)+abs(id.y)<.5){ h=k=.5; of=vec2(0.); } if(id.x==0.) of.x=.35+.5*abs(of.x); else if(id.x==-1.) of.x=-.35-.5*abs(of.x); q-=of; float H=4.5+7.5*h*h+1.5*k, Rr=.46+.42*k; vec2 c=(id+.5)*CC; float dist=length(c-uS.yz)*(1.+.25*(k-.5)); float sp=dist-uS.x; float acc=1.-smoothstep(0.,1.2,sp); float ve=exp(-pow((sp-.2)/3.,2.))*1.0+.10*sin(uT*9.+h*40.)+.06*sin(uT*17.+k*30.); vec2 di=normalize(c-uS.yz+.01);
  float r=length(q),a=atan(q.y,q.x); float gocce=.10*sin(a*3.+h*20.)*sin(p.y*.8+k*9.)+.07*smoothstep(.55,.9,sin(a*5.+k*30.))*smoothstep(H-4.*k-1.,H-.3,p.y); float d=max(r-Rr-gocce-.22*smoothstep(2.5,0.,p.y),p.y-H-.12*sin(a*2.+h*9.))*.8; gM=1.; gQ=vec3(H-p.y,acc,h2(id+44.)); float pav=p.y-.25*sin(p.x*.7)*sin(p.z*.6); set(d,pav,2.); if(gM==2.) gQ=vec3(r,acc,0.);
  vec3 f=vec3(q.x,p.y-H-.12,q.y); set(d,cap(f,vec3(0.),vec3(0.,.42,0.),.05,.05),3.); float yy=max(f.y,0.); f.xz-=di*ve*(.10*yy*yy+.42*yy); float s=acc*(1.+.10*sin(uT*13.+k*20.)); if(s>.03){ float y=(f.y-.95*s)/s; float ry=.62*sqrt(max(y+.95,0.))*pow(clamp((2.0-y)/2.95,0.,1.),1.25); float g=max(length(f.xz)/s-ry,max(-y-.95,y-2.))*s*.5; if(g<d){ d=g; gM=4.; gQ=vec3(y,s,0.); } }
  if(sp>1e5){ vec3 w=vec3(q.x,p.y-H-.4,q.y); float y2=max(w.y,0.); w.x+=(.34*sin(y2*1.1-uT*4.+h*9.)+.2*sin(y2*2.6-uT*6.))*min(y2*.5,1.); w.z+=.3*cos(y2*.9-uT*3.+k*9.)*min(y2*.5,1.); float lun=min(sp*.9,1.8); float g=max(length(w.xz)-.07-.045*y2*smoothstep(lun,lun*.4,y2),max(-w.y,w.y-lun))*.6; if(g<d){ d=g; gM=5.; gQ=vec3(y2/lun,0.,0.); } }
  vec2 bo=CC*.5-abs(p.xz-(id+.5)*CC); { float dd_=min(d,min(bo.x,bo.y)+.55); figure(dd_,p); return dd_; } }
void mat(vec3 p,vec3 n,vec3 rd,float t,out vec3 ch,out vec3 sc,out vec3 ta,inout vec3 pv,out float fi,inout float lu){ fi=.25; ta=vec3(0.,1.,0.); if(gM>4.5){ gL=.7; ch=mix(vec3(.720,.770,.630),vec3(.290,.350,.370),gQ.x); sc=ch*.8; fi=.5; return; } if(gM>3.5){ float y=gQ.x; float bo=1.-abs(dot(n,rd)); vec3 c=mix(vec3(0.170,0.300,0.450),mix(vec3(0.970,0.940,0.850),vec3(0.870,0.800,0.300),smoothstep(.15,.75,bo)),smoothstep(-.95,-.45,y)); c=mix(c,vec3(0.870,0.320,0.130),smoothstep(.55,1.5,y+.7*bo)); gL=1.; ch=sc=c; fi=1.; return; } if(gM>2.5){ ch=sc=vec3(.070,.075,.075); fi=1.; return; }
  if(gM>1.5){ float g=exp(-gQ.x*.55)*gQ.y; ch=vec3(.46,.35,.39); sc=mix(vec3(.070,.075,.075),vec3(.570,.260,.130),g); ta=vec3(1.,0.,.3); lu=.45; return; }
  float g=exp(-max(gQ.x,0.)*.62)*gQ.y, h=gQ.z; vec3 a=h<.25?vec3(.440,.580,.640):h<.5?vec3(.880,.670,.520):h<.75?vec3(.930,.880,.760):vec3(.550,.620,.450); ch=mix(a*vec3(.86,.90,.90),vec3(.910,.770,.450),g); sc=mix(a*vec3(.34,.40,.52)+vec3(.020,.030,.050),vec3(.870,.320,.130),g); lu=.75; if(gQ.x<.25&&n.y>.5&&gQ.y>.4) ch=sc=vec3(.910,.770,.450); }
void aria(inout vec3 c,vec3 p,vec3 rd,float t,vec3 n){ if(gM<3.5||gM>4.5) c=mix(c,vec3(.10,.17,.29),1.-exp(-t*t*.00055)); }
vec3 cielo(vec3 rd,out vec3 ta,out float fi){ fi=0.; ta=vec3(1.,.5*sin(rd.x*4.),0.); return mix(vec3(.100,.250,.280),vec3(.070,.075,.075),smoothstep(-.1,.6,rd.y+.25*fb(rd.xz*4.))); }
`),
arco: mondo({ DOPO: PIEGHE, LUA: '.6', SOLE: 'vec3(-.45,.35,-.82)', LONT: '230.', PASSI: '110', PASSO: '.8', T0: '.05', OMBL: '6.', OMBN: '10', AOS: '.8' }, `
void prepara(){} const float ZP=24.;
float m(vec3 p){ float fr=length(p.xz-uRo.xz); float o=(.10*sin(p.z*1.3-uT*5.+2.*sin(p.x*.3))+.07*sin(p.x*1.7+p.z*.6+uT*3.))*min(1.,4./(fr+1.))*8.; bool ac=p.y<0.; if(ac) p.x+=o*.35*min(-p.y,2.5); p.y=abs(p.y); 
  float k=round(p.z/ZP), z=p.z-k*ZP; float sx=5.*sin(k*2.1); float x=p.x-sx; float i=round(x/16.); x-=i*16.; float cu=9.6+1.4*cos((p.x-sx)*.05); float ar=length(vec2(x,p.y))-6.4; float d=max(max(abs(z)-2.3,p.y-cu),-ar); d=min(d,max(max(abs(z)-2.6,abs(p.y-cu+.35)-.35),-1e3)); gM=1.; gQ=vec3(x,p.y,z);
  float lx=p.x-sx-8.*round((p.x-sx)/8.); float pa=cap(vec3(lx,p.y-cu,abs(z)-2.2),vec3(0.),vec3(0.,2.2,0.),.09,.07); set(d,pa,4.); vec3 l=vec3(lx,p.y-cu-2.7,abs(z)-2.2); if(ac) l.y*=.30; set(d,(length(l)-.52)*(ac?.6:1.),2.);
  float sd=p.x>0.?1.:-1.; float bz=floor(p.z/7.); vec3 b=vec3(abs(p.x)-52.,p.y,p.z-(bz+.5)*7.); float H=12.+9.*h2(vec2(bz,sd)); float e=box(b-vec3(6.,H*.5,0.),vec3(6.,H*.5,3.46)); set(d,min(e,abs(b.x-20.)),3.); if(gM==3.) gQ=vec3(b.z,p.y,bz*2.+sd); { float dd_=d; figure(dd_,p); return dd_; } }
void mat(vec3 p,vec3 n,vec3 rd,float t,out vec3 ch,out vec3 sc,out vec3 ta,inout vec3 pv,out float fi,inout float lu){ bool ac=p.y<0.; fi=.15; 
  if(gM>1.5&&gM<2.5){ gL=1.; ch=sc=vec3(.870,.800,.300); ta=ac?vec3(0.,1.,0.):vec3(1.,0.,0.); fi=1.; return; }
  if(gM>3.5){ ch=vec3(.070,.075,.075); sc=ch*.5; ta=vec3(0.,1.,0.); fi=1.; return; }
  if(gM>2.5){ float h=h1(gQ.z); ch=mix(vec3(.570,.260,.130),vec3(.620,.400,.140),h); sc=mix(vec3(.210,.140,.100),vec3(.070,.075,.075),h); vec2 w=fract(vec2(gQ.x/1.75,gQ.y/3.1))-.5; if(max(abs(w.x)-.2,abs(w.y)-.28)<0.&&h2(floor(vec2(gQ.x/1.75,gQ.y/3.1))+gQ.z)>.45) ch=sc=vec3(.910,.770,.450); ta=vec3(0.,1.,0.); fi=.3; if(ac){ ch*=.75; sc=mix(sc,vec3(.070,.075,.075),.4);} return; }
  bool intr=abs(n.z)<.6&&abs(gQ.y)<8.; float an=atan(gQ.y,gQ.x); float con=h1(floor(an*7.)+floor(p.z/ZP)*9.); float vic=smoothstep(8.6,6.4,length(gQ.xy)); 
  ch=mix(vec3(.710,.340,.220),vec3(.800,.560,.200),con*.4+.35*vic); sc=mix(vec3(.250,.055,.055),vec3(.240,.170,.210),con); if(intr){ float g=.5+.5*cos(gQ.z*1.2); ch=mix(vec3(.800,.560,.200),vec3(.910,.770,.450),con); sc=mix(vec3(.210,.140,.100),vec3(.570,.260,.130),g*(.4+.6*con)); }
  ta=intr||length(gQ.xy)<8.4?vec3(-gQ.y,gQ.x*(ac?-1.:1.),0.):vec3(1.,0.,0.); if(ac){ ch=mix(ch,vec3(.055,.130,.110),.28); sc=mix(sc,vec3(.070,.075,.075),.35); ta=mix(ta,vec3(1.,0.,0.),.35); } }
void aria(inout vec3 c,vec3 p,vec3 rd,float t,vec3 n){ if(gM<1.5||gM>2.5) c=mix(c,vec3(.550,.620,.450),1.-exp(-t*t*.000075)); }
vec3 cielo(vec3 rd,out vec3 ta,out float fi){ fi=0.; float y=abs(rd.y); bool ac=rd.y<0.; float g=rd.x*3.+1.5*fb(rd.xy*vec2(3.,14.)); vec3 c=mix(vec3(.910,.770,.450),vec3(.550,.620,.450),smoothstep(0.,.20,y+.05*sin(g))); c=mix(c,vec3(.100,.250,.280),smoothstep(.12,.62,y+.12*sin(g*1.3))); if(ac) c=mix(c,vec3(.055,.130,.110),.35+.25*sin(rd.x/max(y,.03)*2.+uT*3.)*sin(1./max(y,.03)*1.3-uT*6.)); ta=vec3(1.,.12*sin(rd.x*6.),0.); return c; }
`),
piazza: mondo({ DOPO: PIEGHE, LUA: '.6', SOLE: 'vec3(.70,.34,-.46)', LONT: '320.', PASSI: '120', PASSO: '.8', T0: '.05', OMBL: '60.', OMBN: '40', OMBK: '40.', AOS: '.6' }, `
void prepara(){}
vec4 palla(int i,out float s){ float R0=i==0?3.4:i==1?2.1:i==2?5.2:i==3?1.5:2.7; float pe=i==1||i==3?1.:2.; float f=fract((uS.x+(i==2?1.:i==4?.5:0.))/pe); float h=i==1?6.:i==3?9.:i==2?9.:i==0?uS.z:13.; s=1.-.34*exp(-f*9.)-.34*exp(-(1.-f)*14.)+.10*sin(f*PI); float x=i==0?4.:i==1?-3.5:i==2?13.:i==3?-9.:-6.; float z=i==0?3.6:i==1?1.:i==2?22.:i==3?15.:34.; return vec4(x+1.5*sin(uS.x*.7+float(i)*2.),R0*s+h*4.*f*(1.-f),uS.y*(i==2?.80:i==4?.7:1.)+z,R0); }
float portico(vec3 p,float H,float P0){ float k=floor(p.z/P0); vec3 q=vec3(p.x,p.y,p.z-(k+.5)*P0); float d=box2(vec2(q.x-7.,q.y-H*.5),vec2(7.,H*.5)); float ar=q.y>H*.40?length(q.yz-vec2(H*.40,0.))-P0*.33:abs(q.z)-P0*.33; d=max(d,-max(ar,q.x-4.5)); float fi=box(vec3(q.x,q.y-H*.80,q.z),vec3(.6,H*.075,.55)); d=max(d,-fi); return min(d,box2(vec2(q.x-6.6,q.y-H-.25),vec2(7.2,.3))); }
float m(vec3 p){ float d=p.y; gM=1.; gQ=p; set(d,portico(vec3(-p.x-21.,p.y,p.z),17.,9.),2.); vec3 w=p; w.xz=w.xz*R(-.10); set(d,portico(vec3(w.x-31.,w.y,w.z),13.,7.),3.); vec3 tt=p-vec3(-9.,0.,150.); float to=max(length(tt.xz)-(tt.y<26.?8.:tt.y<38.?6.:3.5),tt.y-46.)*.7; set(d,to,4.); set(d,box(p-vec3(20.,2.,190.),vec3(300.,3.,4.)),5.); set(d,(length((p-vec3(70.,-30.,290.))*vec3(.5,1.,1.))-58.)*.8,5.);
  if(p.y<24.) for(int i=0;i<5;i++){ float s; vec4 b=palla(i,s); vec3 q=p-b.xyz; float r=length(q); if(r>b.w*1.6){ if(r-b.w*1.35<d){ d=r-b.w*1.35; } continue; } vec3 e=vec3(1./sqrt(s),s,1./sqrt(s)); float g=(length(q/e)-b.w)*min(s,1./sqrt(s))*.9; if(g<d){ d=g; gM=10.+float(i); gQ=q/e/b.w; } } { float dd_=d; figure(dd_,p); return dd_; } }
void mat(vec3 p,vec3 n,vec3 rd,float t,out vec3 ch,out vec3 sc,out vec3 ta,inout vec3 pv,out float fi,inout float lu){ fi=.12; if(gM<1.5){ float f=fb(p.xz*vec2(.10,.05)); ch=mix(vec3(0.800,0.560,0.200),vec3(0.910,0.770,0.450),f); sc=mix(vec3(0.055,0.130,0.110),vec3(0.120,0.270,0.210),f*.6); ta=vec3(.35,0.,1.); return; } ta=vec3(0.,1.,0.);
  if(gM<2.5){ ch=mix(vec3(0.930,0.880,0.760),vec3(0.910,0.770,0.450),.4*fb(p.yz*.3)); sc=mix(vec3(0.290,0.350,0.370),vec3(0.060,0.140,0.200),.5); if(n.x<.5&&abs(n.x)<.5) sc=vec3(0.055,0.130,0.110); if(-p.x>25.) { ch=vec3(0.570,0.260,0.130); sc=vec3(0.070,0.075,0.075); } fi=.2; return; } if(gM<3.5){ ch=vec3(0.710,0.340,0.220); sc=mix(vec3(0.250,0.055,0.055),vec3(0.210,0.140,0.100),.6); fi=.2; return; } if(gM<4.5){ ch=vec3(0.880,0.670,0.520); sc=vec3(0.570,0.260,0.130); return; } if(gM<5.5){ ch=mix(vec3(0.290,0.330,0.180),vec3(0.100,0.250,0.280),.4); sc=vec3(0.055,0.130,0.110); ta=vec3(1.,0.,0.); return; }
  int i=int(gM-9.5); vec3 q=gQ; float ro=uS.y*.25; q.yz=q.yz*R(ro); float ba=abs(q.x+.15); if(i==0){ ch=ba<.22?vec3(0.930,0.880,0.760):vec3(0.870,0.320,0.130); sc=ba<.22?vec3(0.290,0.350,0.370):vec3(0.250,0.055,0.055); } else if(i==1){ ch=vec3(0.930,0.880,0.760); sc=vec3(0.060,0.140,0.200); } else if(i==2){ ch=abs(q.y)<.18?vec3(0.870,0.800,0.300):vec3(0.100,0.250,0.280); sc=abs(q.y)<.18?vec3(0.290,0.330,0.180):vec3(0.070,0.075,0.075); } else if(i==3){ ch=vec3(0.870,0.320,0.130); sc=vec3(0.250,0.055,0.055); } else { ch=q.x*q.y>0.?vec3(0.930,0.880,0.760):vec3(0.210,0.140,0.100); sc=q.x*q.y>0.?vec3(0.290,0.350,0.370):vec3(0.070,0.075,0.075); } ta=cross(n,vec3(.3,.9,.2)); fi=.34; pv.z-=15.*uDt; }
void aria(inout vec3 c,vec3 p,vec3 rd,float t,vec3 n){ c=mix(c,vec3(0.870,0.800,0.300),1.-exp(-t*t*.000012)); }
vec3 cielo(vec3 rd,out vec3 ta,out float fi){ fi=0.; ta=vec3(1.,.06*sin(rd.x*3.),0.); float y=rd.y+.05*fb(rd.xz*vec2(2.,3.)); return y<.22?mix(vec3(0.910,0.770,0.450),vec3(0.550,0.620,0.450),smoothstep(.0,.22,y)):mix(vec3(0.550,0.620,0.450),vec3(0.120,0.270,0.210),smoothstep(.22,.75,y)); }
`),
domino: mondo({ DOPO: PIEGHE, LUA: '.6', SOLE: 'vec3(.74,.50,-.45)', LONT: '260.', PASSI: '120', PASSO: '.62', T0: '.1', OMBL: '20.', OMBN: '28', OMBK: '30.', AOS: '.5' }, `
void prepara(){} const float ST=2.1,PX=27.; float cv(float z,float k){ return 8.5*sin(z*.115+k*1.9)+2.5*sin(z*.23+k); }
float m(vec3 p){ gM=1.; gQ=p; if(p.y>8.) return p.y-7.2; float d=p.y; float k=round(p.x/PX); float best=0.; for(int s=0;s<2;s++){ float kk=k+(s==0?0.:(p.x-k*PX>0.?1.:-1.)); float x=p.x-kk*PX; float i0=round(p.z/ST); for(int j=-4;j<=1;j++){ float i=i0+float(j),z=i*ST; float c=cv(z,kk),sl=(cv(z+.1,kk)-c)*10.; vec2 tg=normalize(vec2(sl,1.)); vec2 q=vec2(x-c,p.z-z); if(abs(q.x)>10.) continue; vec3 lo=vec3(dot(q,vec2(tg.y,-tg.x)),p.y,dot(q,tg)); float w=uS.x-i+3.2*sin(kk*2.7)*step(.5,abs(kk))-2.*abs(kk); float an=1.16*smoothstep(0.,3.4,w)+.06*sin(clamp(w-3.4,0.,6.)*5.)*exp(-max(w-3.4,0.)); float ca=cos(an),sa=sin(an); lo.z-=.26; lo.yz=vec2(lo.y*ca+lo.z*sa,lo.z*ca-lo.y*sa); lo.z+=.26; float e=box(lo-vec3(0.,3.4,0.),vec3(2.3,3.4,.24))-.05; if(e<d){ d=e; gM=lo.z>0.?3.:2.; gQ=vec3(lo.xy,i+kk*40.); } } } { float dd_=d; figure(dd_,p); return dd_; } }
void mat(vec3 p,vec3 n,vec3 rd,float t,out vec3 ch,out vec3 sc,out vec3 ta,inout vec3 pv,out float fi,inout float lu){ fi=.16; if(gM<1.5){ float f=fb(p.xz*.1); ch=mix(vec3(.880,.670,.520),vec3(.900,.550,.500),f); sc=mix(vec3(.240,.170,.210),vec3(.460,.350,.390),f); ta=normalize(vec3((cv(p.z+.1,0.)-cv(p.z,0.))*10.,0.,1.)); return; }
  float h=h1(gQ.z*3.7); if(gM<2.5){ ch=mix(vec3(.170,.300,.450),vec3(.440,.580,.640),h); sc=vec3(.060,.140,.200); } else { ch=mix(vec3(.930,.880,.760),vec3(.910,.770,.450),h); sc=vec3(.290,.350,.370); } if(abs(gQ.x)>2.27||gQ.y>6.8){ ch=vec3(.970,.940,.850); sc=vec3(.290,.350,.370); } ta=vec3(0.,1.,0.)-n*n.y+.05; fi=.28; }
void aria(inout vec3 c,vec3 p,vec3 rd,float t,vec3 n){ c=mix(c,vec3(.910,.770,.450),1.-exp(-t*t*.00005)); }
vec3 cielo(vec3 rd,out vec3 ta,out float fi){ fi=0.; ta=vec3(1.,0.,0.); return mix(vec3(.910,.770,.450),vec3(.530,.590,.600),smoothstep(0.,.45,rd.y+.15*fb(rd.xz*3.))); }
`),
labirinto: mondo({ DOPO: PIEGHE, LUA: '.6', SOLE: 'uCa*vec3(-.50,.62,-.60)', LONT: '95.', PASSI: '120', PASSO: '.75', OMBN: '22', OMBL: '4.2', OMBK: '30.', AOS: '.5' }, `
void prepara(){} const float S=8.;
float bu(vec2 q,float h){ if(h<.36) return length(q)-2.9; if(h<.70) return max(abs(q.x)-2.5,q.y>.6?length(vec2(q.x,q.y-.6))-2.5:-q.y-2.9); return box2(q,vec2(2.7,2.7)); }
float m(vec3 p){ vec3 c=floor(p/S+.5), q=p-c*S; vec3 s=sign(q), b=4.-abs(q); float d=1e3; gM=1.; 
  vec3 f=c+s*.5; float hx=h2(vec2(f.x*3.1+c.y,c.z*1.7)),hy=h2(vec2(f.y*5.3+c.x,c.z*2.9)),hz=h2(vec2(f.z*7.7+c.x,c.y*3.3));
  set(d,max(b.x-.42,-bu(q.zy,hx)),1.); set(d,max(b.y-.42,-bu(q.xz,hy)),2.); float ma=abs(c.x)+abs(c.y)<.5?1.36:1.; set(d,max(b.z-.42,-bu(q.xy/ma,hz)*ma),3.); set(d,min(max(abs(p.x)-1.,abs(abs(p.y)-4.)-.42),max(abs(p.y)-1.,abs(abs(p.x)-4.)-.42)),4.);
  if(abs(c.x)+abs(c.y)>.5){ float h=h2(vec2(c.x*1.3+c.y*7.1,c.z*3.7)); vec3 e=q; if(h<.25) e=q.zyx; else if(h<.5) e=vec3(-q.x,q.y,q.z); else if(h<.75) e=vec3(q.y,q.x,q.z); else e=vec3(-q.z,-q.y,q.x); e.x+=4.; e.y+=4.; vec2 st=vec2(.8,.8); float i=floor(e.x/st.x), fx=e.x-i*st.x, y=e.y-i*st.y; float g=y<st.y?min(y,st.x-fx):min(y,length(vec2(st.x-fx,y-st.y))); float pe=(e.y-e.x)*.7071; g=pe>0.?min(g,pe+.1):g; g=max(max(g,-pe-1.5),abs(e.z)-1.15); set(d,g*.9,4.); }
  gQ=c; { float dd_=d; figure(dd_,p); return dd_; } }
void mat(vec3 p,vec3 n,vec3 rd,float t,out vec3 ch,out vec3 sc,out vec3 ta,inout vec3 pv,out float fi,inout float lu){ vec3 a=abs(n); float h=h2(gQ.xy*1.7+gQ.z*3.1); fi=.18; 
  if(a.y>a.x&&a.y>a.z){ ch=n.y>0.?vec3(.880,.670,.520):vec3(.700,.450,.360); sc=vec3(.240,.170,.210); ta=vec3(1.,0.,.0); } else if(a.x>a.z){ ch=mix(vec3(.880,.670,.520),vec3(.930,.880,.760),h); sc=vec3(.460,.350,.390); ta=vec3(0.,1.,0.); } else { ch=mix(vec3(.550,.620,.450),vec3(.720,.770,.630),h); sc=vec3(.055,.130,.110); ta=vec3(.0,1.,0.); }
  if(gM>3.5){ ch=mix(ch,vec3(.930,.880,.760),.62); sc=mix(sc,vec3(.120,.270,.210),.4); ta=a.z>.5?vec3(1.,1.,0.):vec3(0.,0.,1.); } }
void aria(inout vec3 c,vec3 p,vec3 rd,float t,vec3 n){ c=mix(c,vec3(.870,.800,.300),1.-exp(-t*t*.0006)); }
vec3 cielo(vec3 rd,out vec3 ta,out float fi){ fi=0.; ta=vec3(1.,.2,0.); return vec3(.870,.800,.300); }
`),
campane: mondo({ DOPO: PIEGHE, LUA: '.6', SOLE: 'vec3(-.70,.10,-.60)', LONT: '210.', PASSI: '120', PASSO: '.72', T0: '.05', OMBL: '14.', OMBN: '16', AOS: '.6' }, `
void prepara(){} const float XC=15.,ZC=14.,YC=20.;
float m(vec3 p){ float d=1e3; gM=0.; float ky=clamp(round(p.y/YC),-1.,3.); float kz=round((p.z)/ZC); float ox=mod(ky,2.)*7.5; vec3 b0=vec3(0.,p.y-ky*YC-8.,p.z-kz*ZC); for(int s=0;s<2;s++){ float kx=floor((p.x-ox)/XC-.0)+float(s); vec3 q=b0; q.x=p.x-ox-kx*XC; set(d,length(q.xy)-.42,3.); float fa=kx*.55+kz*.8+ky*1.3; float th=uS.y*sin(uS.x*PI+fa),t2=uS.y*1.18*sin(uS.x*PI+fa-.75); vec3 c=q; c.xy=c.xy*R(-t2); q.xy=q.xy*R(-th); 
  float y=(q.y+8.2)/7.4; float r=length(q.xz); float yy=clamp(y,0.,1.); float Rb=7.4*(.285+.085*(1.-yy)+.20*exp(-yy*5.5)-.30*pow(smoothstep(.68,1.02,yy),2.2))+.09*sin(yy*90.)*(step(abs(yy-.16),.05)+step(abs(yy-.66),.05)); float w=r-Rb; float e=max(max(w,-(w+.42)-step(.93,y)*9.),max(-y,y-1.)*7.4)*.62; if(e<d){ d=e; gM=w>-.2?1.:2.; gQ=vec3(yy,atan(q.z,q.x),h2(vec2(kx+ky*3.,kz))); } set(d,cap(c,vec3(0.,-1.5,0.),vec3(0.,-7.9,0.),.13,.24),4.); set(d,(length(c-vec3(0.,-8.2,0.))-.82)*.9,4.); set(d,box(q-vec3(0.,.1,0.),vec3(1.1,.75,1.)),3.); } vec2 bo=vec2(ZC,YC)*.5-abs(b0.zy+vec2(0.,8.)); { float dd_=min(d,min(bo.x,bo.y)+2.2); figure(dd_,p); return dd_; } }
void mat(vec3 p,vec3 n,vec3 rd,float t,out vec3 ch,out vec3 sc,out vec3 ta,inout vec3 pv,out float fi,inout float lu){ fi=.22; float bo=pow(1.-abs(dot(n,rd)),3.); if(gM>3.5){ ch=vec3(.930,.880,.760); sc=vec3(.570,.260,.130); ta=vec3(0.,1.,0.); fi=.8; return; } if(gM>2.5){ ch=vec3(.870,.320,.130); sc=vec3(.250,.055,.055); ta=vec3(0.,0.,1.); fi=.6; return; }
  bool pa=gQ.z>.62; float f=vn(vec2(gQ.y*3.,gQ.x*9.)); if(gM<1.5){ ch=pa?mix(vec3(.550,.620,.450),vec3(.720,.770,.630),f):mix(vec3(.620,.400,.140),vec3(.910,.770,.450),f); sc=pa?mix(vec3(.055,.130,.110),vec3(.120,.270,.210),f):mix(vec3(.070,.075,.075),vec3(.210,.140,.100),f); sc=mix(sc,vec3(.440,.580,.640),bo*.6); } else { ch=mix(vec3(.710,.340,.220),vec3(.880,.670,.520),f); sc=mix(vec3(.070,.075,.075),vec3(.480,.100,.080),smoothstep(1.,.0,gQ.x)*(.6+.4*f)); } if(gQ.x<.03) { ch=vec3(.970,.940,.850); sc=vec3(.620,.400,.140); } ta=cross(n,normalize(cross(vec3(0.,1.,0.),n)+.001)); ta=vec3(-n.z,.0,n.x)+.01; }
void aria(inout vec3 c,vec3 p,vec3 rd,float t,vec3 n){ c=mix(c,vec3(.720,.770,.630),1.-exp(-t*t*.00055)); }
vec3 cielo(vec3 rd,out vec3 ta,out float fi){ fi=0.; vec2 q=rd.xz/(abs(rd.y)+.35); float f=fb(q*1.1+vec2(uT*.2,0.)+.8*vn(q*.8)); ta=vec3(1.,0.,1.2*sin(q.x*3.)); vec3 c=mix(vec3(.530,.590,.600),vec3(.720,.770,.630),smoothstep(.7,-.2,rd.y)); return mix(c,vec3(.970,.940,.850),smoothstep(.56,.74,f)); }
`),
piega: mondo({ DOPO: PIEGHE, LUA: '.6', SOLE: 'vec3(-.50,.66,.42)', LONT: '120.', PASSI: '110' }, `
float gx(float z){ return 4.2*sin(z*.085)+1.7*sin(z*.19+1.); } float gy(float z){ return 1.1*sin(z*.13+.6); }
void prepara(){}
float scala(vec2 q,vec2 s){ float i=floor(q.x/s.x), f=q.x-i*s.x, y=q.y-i*s.y; float d=y; if(y<s.y) d=min(d,s.x-f); else d=min(d,length(vec2(s.x-f,y-s.y))); vec2 u=s/length(s); float pe=dot(q,vec2(-u.y,u.x)); return pe>0.?min(d,pe+.12):d; }
float m(vec3 p){ float c=gx(p.z), x=p.x-c, s=x>0.?1.:-1.; float o=1.05+.35*sin(p.z*.21+s); vec2 q=vec2(abs(x)-o,p.y-gy(p.z)); gM=s>0.?1.:2.; gQ=vec3(q,s); float d=q.x<0.?q.y:scala(q,vec2(.62,.74)); 
  float k=fract(p.z/9.6-uS.x)-.5; float st=abs(k)*9.6-1.0; float tela=d-.055-.05*sin(p.x*3.+p.z*5.+uT*6.); if(st<.0&&tela<d){ d=tela; gM=3.; } { float dd_=d*.82; figure(dd_,p); return dd_; } }
void mat(vec3 p,vec3 n,vec3 rd,float t,out vec3 ch,out vec3 sc,out vec3 ta,inout vec3 pv,out float fi,inout float lu){
  bool al=abs(n.y)<.6; float r=h1(floor(gQ.x/.62)*3.1+gQ.z*17.);
  ch=mix(vec3(.930,.880,.760),vec3(.910,.770,.450),r*.7); sc=gM<1.5?vec3(.055,.130,.110):vec3(.060,.140,.200); if(al) sc=mix(sc,vec3(.120,.270,.210),.35*r);
  if(gM>2.5){ ch=vec3(.870,.320,.130); sc=vec3(.250,.055,.055); }
  float dz=.1; ta=normalize(vec3(gx(p.z+dz)-gx(p.z),gy(p.z+dz)-gy(p.z),dz)); fi=.12; if(gM>2.5) ta=vec3(1.,1.2*sign(gQ.z),0.); }
void aria(inout vec3 c,vec3 p,vec3 rd,float t,vec3 n){ c=mix(c,vec3(.870,.800,.300),1.-exp(-t*t*.00028)); }
vec3 cielo(vec3 rd,out vec3 ta,out float fi){ ta=normalize(cross(rd,vec3(.3,.2,1.))); fi=0.; float y=clamp(rd.y*1.4,0.,1.); return mix(vec3(.870,.800,.300),vec3(.120,.270,.210),smoothstep(.05,.75,y+.18*fb(rd.xz*3.+rd.y))); }
`),
tavola: mondo({ DOPO: PIEGHE, LUA: '.6', SOLE: 'vec3(cos(uS.x),.56,sin(uS.x))', LONT: '150.', PASSI: '110', PASSO: '.7', T0: '.05', OMBL: '26.', OMBN: '34', OMBK: '26.', AOS: '.5' }, `
void prepara(){} const float CT=8.4;
float giro(float r,float y,float h,float a,float b,float c,float e){ float k=clamp(y/h,0.,1.); return a*(1.-smoothstep(b,b+.16,k))+c*smoothstep(b,b+.16,k)+e; }
float m(vec3 p){ vec3 p0_=p; float sd=p.x-uS.w>0.?1.:-1.; float gp=uS.y; float bordo=(abs(p.x-uS.w+.5*sin(p.z*.21))-gp); p.x-=sd*gp; float d=max(p.y+.05*sin(p.x*1.1+2.*sin(p.z*.3)),-bordo-.0); gM=1.; gQ=vec3(bordo,0.,0.); if(gp>.02) d=max(d,-bordo); if(p.y>13.2) return p.y-12.6; vec2 id=floor(p.xz/CT),q=p.xz-(id+.5)*CT; float h=h2(id+1.),k=h2(id+7.),j=h2(id+13.); vec2 of=(vec2(k,j)-.5)*2.4; q-=of; float ox=(id.x+.5)*CT+of.x; bool c=abs(ox-uS.w)<3.1; float r=length(q); float e=1e3,mt=2.;
  if(!c){ if(h<.34){ float H=8.+4.4*k; float R=giro(r,p.y,H,1.75+.5*j,.46,.50,.0)+.16*smoothstep(H-.7,H-.5,p.y)+.12*sin(r); e=max(r-R,max(p.y-H,-p.y))*.72; } else if(h<.52){ e=length(vec3(q.x,p.y-1.75,q.y)*vec3(1.,1.06,1.))-1.8+.10*exp(-r*r*6.)*step(1.75,p.y); mt=3.; } else if(h<.70){ float R=2.6*sqrt(clamp((p.y+.35)/2.7,0.,1.)); float w=r-R; e=max(max(w,-(w+.24)),p.y-2.3)*.65; mt=4.; } else if(h<.88){ float H=4.6+2.*k; float R=1.5+.5*sin(p.y/H*3.6+.2)+.25*smoothstep(H-.8,H,p.y); float w=r-R; e=max(max(w,-(w+.22)-step(p.y,.4)*9.),max(p.y-H,-p.y))*.68; vec2 an=vec2(length(q)-2.15,p.y-H*.58); e=min(e,max(length(vec2(length(vec2(an.x,an.y)*vec2(1.,.62))-.85,q.y*.9+q.x*0.))-.16,1.6-q.x)); mt=5.; } else { float H=6.+3.*k; e=max(box2(q*R(j*2.),vec2(1.3,.9))-.05,max(p.y-H,-p.y)); mt=6.; } }
  if(e<d){ d=e; gM=mt; gQ=vec3(h2(id+19.),r,p.y); } vec2 bo=CT*.5-abs(p.xz-(id+.5)*CT); { float dd_=min(d,min(bo.x,bo.y)+1.1); figure(dd_,p0_); return dd_; } }
void mat(vec3 p,vec3 n,vec3 rd,float t,out vec3 ch,out vec3 sc,out vec3 ta,inout vec3 pv,out float fi,inout float lu){ fi=.22; if(gM<1.5){ if(gQ.x<.05){ ch=vec3(.870,.320,.130); sc=vec3(.480,.100,.080); ta=vec3(0.,1.,0.); fi=.6; return; } float f=fb(p.xz*.25); ch=mix(vec3(.930,.880,.760),vec3(.910,.770,.450),f); sc=mix(vec3(.290,.350,.370),vec3(.120,.270,.210),f); ta=normalize(vec3(-sole.x,0.,-sole.z)); fi=.06; return; }
  float h=gQ.x; ta=vec3(0.,1.,0.)-n*n.y+.02; if(gM<2.5){ ch=h<.3?vec3(.930,.880,.760):h<.55?vec3(.530,.590,.600):h<.8?vec3(.700,.450,.360):vec3(.170,.300,.450); } else if(gM<3.5){ ch=h<.6?vec3(.870,.320,.130):vec3(.800,.560,.200); ta=cross(n,vec3(.3,1.,.2)); } else if(gM<4.5){ ch=gQ.y<2.2&&n.y>.0?vec3(.480,.100,.080):vec3(.970,.940,.850); ta=vec3(-n.z,0.,n.x)+.01; } else if(gM<5.5) ch=h<.5?vec3(.880,.670,.520):vec3(.570,.260,.130); else ch=h<.5?vec3(.290,.330,.180):vec3(.620,.400,.140); sc=ch*vec3(.300,.320,.340)+vec3(.025,.026,.026); }
void aria(inout vec3 c,vec3 p,vec3 rd,float t,vec3 n){ if(p.y>-1.) c=mix(c,vec3(.910,.770,.450),1.-exp(-t*t*.00010)); else c=mix(c,vec3(.250,.055,.055),clamp(-p.y*.06,0.,1.)); }
vec3 cielo(vec3 rd,out vec3 ta,out float fi){ fi=0.; ta=vec3(1.,.2,0.); if(rd.y<-.03) return mix(vec3(.480,.100,.080),vec3(.250,.055,.055),smoothstep(-.2,-1.,rd.y)); return mix(vec3(.910,.770,.450),vec3(.100,.250,.280),smoothstep(0.,.5,rd.y+.2*fb(rd.xz*3.))); }
`),
crosta: mondo({ DOPO: PIEGHE, LUA: '.6', SOLE: 'vec3(-.50,.55,.62)', LONT: '120.', PASSI: '110', PASSO: '.62', OMBL: '7.', OMBN: '12', AOS: '.5' }, `
void prepara(){} vec2 pt(vec2 g){ return g+.5+.40*(vec2(h2(g),h2(g+77.))-.5)*2.; }
float m(vec3 p){ float su=uS.y*14.; if(p.y>4.2+su) return p.y-3.4-su; vec2 q=p.xz/5.4; vec2 b=floor(q); float d1=1e3; vec2 c1=vec2(0.),i1=b; for(int j=-1;j<=1;j++) for(int i=-1;i<=1;i++){ vec2 g=b+vec2(i,j),c=pt(g); float d=dot(q-c,q-c); if(d<d1){ d1=d; c1=c; i1=g; } }
  float ed=1e3; for(int j=-1;j<=1;j++) for(int i=-1;i<=1;i++){ if(i==0&&j==0) continue; vec2 c=pt(i1+vec2(i,j)); ed=min(ed,dot(.5*(c+c1)-q,normalize(c-c1))); } ed*=5.4; float dc=length(c1*5.4-uS.zw); float on=uS.x*exp(-dc*.012)*(.88+.24*h2(i1+5.)); float tr=.16*sin(uT*60.+h2(i1)*40.)*uS.x*(1.-uS.y); vec2 ti=(vec2(h2(i1+3.),h2(i1+8.))-.5)*(.05+.9*uS.y)*on; float y0=1.1*on+su*(.35+.65*h2(i1+13.))+tr+.25*vn(p.xz*1.3)+dot((q-c1)*5.4,ti); float w=.04+.62*on+.7*uS.y; float th=1.6+uS.y; float e=max(max(p.y-y0,y0-th-p.y),w-ed+.35*vn(p.xz*2.+p.y)-.17); gM=1.; gQ=vec3(ed-w,p.y-y0,h2(i1+21.)); float la=p.y+1.1+.25*sin(p.x*.9+uT*3.)*sin(p.z*.8-uT*2.); set(e,la,2.); { float dd_=e; figure(dd_,p); return dd_; } }
void mat(vec3 p,vec3 n,vec3 rd,float t,out vec3 ch,out vec3 sc,out vec3 ta,inout vec3 pv,out float fi,inout float lu){ if(gM>1.5){ float o=fb(p.xz*.55+vec2(0.,uT*.8)); gL=1.; ch=sc=mix(vec3(.870,.320,.130),vec3(.870,.800,.300),smoothstep(.30,.72,o)); ta=vec3(1.,0.,.6); fi=.2; return; }
  float o=fb(p.xz*.8+gQ.z*30.); ch=mix(vec3(.290,.350,.370),vec3(.530,.590,.600),o); ch=mix(ch,vec3(.460,.350,.390),gQ.z*.5); sc=mix(vec3(.070,.075,.075),vec3(.210,.140,.100),o); float ba=smoothstep(.0,-1.5,gQ.y); if(n.y<.5){ ch=mix(ch,vec3(.870,.320,.130),.25+.75*ba); sc=mix(vec3(.480,.100,.080),vec3(.870,.320,.130),ba); } float bo=smoothstep(.55,.0,gQ.x); sc=mix(sc,vec3(.480,.100,.080),bo*.7*smoothstep(-.4,.0,gQ.y)); ta=normalize(vec3(cos(gQ.z*20.),0.,sin(gQ.z*20.))); if(n.y<.5) ta=vec3(0.,1.,0.); fi=.18; }
void aria(inout vec3 c,vec3 p,vec3 rd,float t,vec3 n){ c=mix(c,vec3(.550,.620,.450),1.-exp(-t*t*.00022)); }
vec3 cielo(vec3 rd,out vec3 ta,out float fi){ fi=0.; ta=vec3(1.,.25*sin(rd.x*3.),0.); return mix(vec3(.870,.800,.300),vec3(.290,.330,.180),smoothstep(0.,.55,rd.y+.25*fb(rd.xz*vec2(2.,5.)))); }
`),
onda: mondo({ DOPO: PIEGHE, LUA: '.6', SOLE: 'uCa*vec3(-.45,.62,-.62)', LONT: '130.', PASSI: '120', PASSO: '.55', OMBN: '20', OMBL: '4.', AOS: '.45' }, `
void prepara(){} vec2 ce(float z){ return vec2(3.2*sin(z*.045)+1.2*sin(z*.11),1.5*sin(z*.06+1.)); }
float m(vec3 p){ vec2 q=p.xy-ce(p.z); float r=length(q),a=atan(q.y,q.x); float b=a-2.55-.35*sin(p.z*.05+uT*.7); b-=2.*PI*round(b/(2.*PI)); float ab=abs(b); float ap=.72+.24*sin(p.z*.08-uT*1.1); float rr=5.2+.9*b+.5*sin(p.z*.09+uT)+.20*sin(b*15.+p.z*.62-uT*5.)+.07*sin(b*41.+p.z*1.3-uT*8.); float d=max(abs(r-rr)-.16,(ap-ab)*r*.9); gM=1.; gQ=vec3(b,ab-ap,b*15.+p.z*.62-uT*5.); 
  float s=p.y+5.6+.5*sin(p.x*.22+uT*1.4)+.35*sin(p.z*.31-uT*1.7+p.x*.1); if(p.x<ce(p.z).x-3.5) set(d,s,2.); { float dd_=d*.8; figure(dd_,p); return dd_; } }
void mat(vec3 p,vec3 n,vec3 rd,float t,out vec3 ch,out vec3 sc,out vec3 ta,inout vec3 pv,out float fi,inout float lu){ fi=.12; if(gM>1.5){ ch=vec3(.870,.320,.130); sc=vec3(.060,.140,.200); lu=.8*smoothstep(.45,.75,vn(vec2(p.x*.5,p.z*.35-uT))); ta=vec3(1.,0.,.3); return; }
  float tr=exp(-max(gQ.y,0.)*.95); float co=.5+.5*sin(gQ.z); float or=step(.93,h1(floor(gQ.z/(2.*PI)))); ch=mix(mix(vec3(.100,.250,.280),vec3(.550,.620,.450),tr),vec3(.930,.880,.760),smoothstep(.16,.0,gQ.y)); sc=mix(vec3(.060,.140,.200),vec3(.120,.270,.210),tr*.9+.12*co); if(or>.5){ ch=vec3(.870,.320,.130); sc=vec3(.480,.100,.080); }
  vec2 q=p.xy-ce(p.z); float r=length(q); ta=normalize(vec3(vec2(-q.y,q.x)/r*(-.62/15.)*r,1.)); pv=p; vec2 qq=q*R(5./15.*uDt); pv.xy=ce(p.z)+qq; }
void aria(inout vec3 c,vec3 p,vec3 rd,float t,vec3 n){ c=mix(c,vec3(.240,.170,.210),1.-exp(-t*.010)); }
vec3 cielo(vec3 rd,out vec3 ta,out float fi){ fi=0.; vec3 lu=normalize(vec3(-.42,.20,1.)); float d=acos(clamp(dot(rd,lu),-1.,1.)); ta=cross(rd,lu); vec3 c=mix(vec3(.870,.320,.130),vec3(.480,.100,.080),smoothstep(.0,.9,d+.25*fb(rd.xy*6.))); c=mix(c,vec3(.910,.770,.450),smoothstep(.215,.205,d)); return c; }
`),
domenica: mondo({ DOPO: PIEGHE, LUA: '.6', SOLE: 'vec3(-.62,.55,.34)', LONT: '260.', PASSI: '120', PASSO: '.7', T0: '.1', OMBL: '16.', OMBN: '20', AOS: '.4' }, `
void prepara(){} const float CU=6.6; float riva(float z){ return 3.*sin(z*.06)+1.4*sin(z*.17+1.)+2.6*sin(uT*2.0+z*.03); }
float m(vec3 p){ float mare=p.x-riva(p.z); float on=.40*sin(p.x*.55+uT*3.+.8*sin(p.z*.2))*smoothstep(0.,-14.,mare)+.22*sin(p.z*.9+p.x*.5-uT*4.)*smoothstep(0.,-14.,mare); float su=mare>0.?.10*mare*exp(-mare*.10)+.12*vn(p.xz*1.4):on; float d=(p.y-su)*.85; gM=1.; gQ=vec3(mare,0.,0.); if(p.x<7.){ float e=min(d,length(vec2(max(9.-p.x,0.),max(p.y-6.5,0.)))+.4); figure(e,p); return e; } if(p.y>7.2) return p.y-6.; vec2 id=floor(p.xz/CU),q=p.xz-(id+.5)*CU; float h=h2(id+3.); float w=uS.x-length((id+.5)*CU-uS.zw)*.045; float o=mix(.10,1.,smoothstep(-.85,-.35,sin(w*PI+h*.5))); float sl=mix(5.,.40,o),Rg=mix(.55,2.95,sqrt(o)); float a=atan(q.y,q.x); float a8=mod(a+PI/8.,PI/4.)-PI/8.; float r=length(q)*cos(a8)/cos(PI/8.)*.97; vec2 k=vec2(r,p.y-4.9); float e=max(abs((k.y+k.x*sl)/sqrt(1.+sl*sl))-.05,(r-Rg)*(sl>1.?.35:.9)); e=max(e,-(p.y-.6)); set(d,e*.8,2.); if(gM==2.) gQ=vec3(a,h,r/Rg); set(d,cap(vec3(q.x,p.y,q.y),vec3(0.),vec3(0.,5.2,0.),.09,.09),3.);
  vec3 l=vec3(abs(q.x)-1.5,p.y-.75,q.y-.3); float s=box(l,vec3(.62,.12,1.5)); vec3 l2=l-vec3(0.,.5,-1.75); l2.yz=l2.yz*R(.7); s=min(s,box(l2,vec3(.62,.62,.10))); set(d,s,4.); if(gM==4.) gQ=vec3(h2(id+31.),0.,0.); vec2 bo=CU*.5-abs(q); { float dd_=min(d,min(bo.x,bo.y)+.8); figure(dd_,p); return dd_; } }
void mat(vec3 p,vec3 n,vec3 rd,float t,out vec3 ch,out vec3 sc,out vec3 ta,inout vec3 pv,out float fi,inout float lu){ fi=.12; if(gM<1.5){ float s=gQ.x; if(s>0.){ float f=fb(p.xz*.3); ch=mix(vec3(.910,.770,.450),vec3(.880,.670,.520),f); sc=mix(vec3(.120,.270,.210),vec3(.290,.350,.370),f); float ba=smoothstep(2.6,.2,s); ch=mix(ch,vec3(.700,.450,.360),ba); ta=vec3(.3,0.,1.); return; }
   float f=vn(p.xz*vec2(.7,.35)+vec2(uT*.8,0.)); float pr=smoothstep(0.,-46.,s); ch=mix(vec3(.550,.620,.450),vec3(.100,.250,.280),pr); sc=mix(vec3(.100,.250,.280),vec3(.060,.140,.200),pr); float sc2=smoothstep(.60,.80,.62*f+.38*vn(p.xz*vec2(.32,.09)+vec2(uT*.5,0.))+.35*exp(s*.5)+.5*smoothstep(.80,1.,sin(s*.55-uT*2.4+2.*vn(p.xz*.2)))*exp(s*.05)); ch=mix(ch,vec3(.970,.940,.850),sc2); sc=mix(sc,vec3(.530,.590,.600),sc2); ta=vec3(.25*sin(p.z*.3),0.,1.); return; }
  if(gM>3.5){ ch=gQ.x<.5?vec3(.930,.880,.760):vec3(.570,.260,.130); sc=ch*vec3(.360,.380,.400); ta=vec3(0.,0.,1.); fi=.5; return; } if(gM>2.5){ ch=vec3(.930,.880,.760); sc=vec3(.290,.350,.370); ta=vec3(0.,1.,0.); fi=.7; return; }
  float se=floor(gQ.x/(PI/4.)+.5); bool x=mod(se,2.)<.5; vec3 a=gQ.y<.4?vec3(.480,.100,.080):gQ.y<.65?vec3(.800,.560,.200):gQ.y<.85?vec3(.060,.140,.200):vec3(.870,.320,.130); ch=x?a:vec3(.930,.880,.760); if(gQ.z>.86) ch=a; sc=ch*vec3(.420,.340,.340)+vec3(.028,.030,.030); if(n.y<0.) sc=mix(sc,ch*vec3(1.000,.800,.620),.5); ta=normalize(vec3(cos(gQ.x),-.4,sin(gQ.x))); fi=.34; }
void aria(inout vec3 c,vec3 p,vec3 rd,float t,vec3 n){ c=mix(c,vec3(.870,.800,.300),1.-exp(-t*t*.00003)); }
vec3 cielo(vec3 rd,out vec3 ta,out float fi){ fi=0.; ta=vec3(1.,.1,0.); return mix(vec3(.870,.800,.300),vec3(.550,.620,.450),smoothstep(0.,.5,rd.y+.2*fb(rd.xz*vec2(2.,5.)))); }
`),
};
