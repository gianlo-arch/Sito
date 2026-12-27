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
};
