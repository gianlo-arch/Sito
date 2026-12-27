// I mondi. Ognuno ha la sua materia, la sua scala, la sua luce e i suoi colori: niente passa da uno all'altro.
// m(p) = distanza; gM = materia; mat() = colore in luce e in ombra, direzione del pennello, dov'era il punto un attimo prima.
const TESTA = `#version 300 es
precision highp float; precision highp int;
in vec2 v; layout(location=0) out vec4 O0; layout(location=1) out vec4 O1;
uniform vec3 uRo,uRo1; uniform mat3 uCa,uCa1; uniform float uFo,uFo1,uT,uDt,uAsp,uB,uP,uK; uniform vec4 uS; uniform sampler2D uAt;
#define PI 3.14159265
float gM,gL; vec3 gQ,gP; vec3 sole;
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
// una figura che cammina, sottile e lunga: serve solo a misurare lo spazio
float uomo(vec3 p,float h,float f){ p/=h; float s=sin(f),c=cos(f); float d=cap(p,vec3(0.,.50,0.),vec3(0.,.78,.01),.075,.062);
  d=min(d,cap(p,vec3(0.,.50,0.),vec3(.03,.02,s*.17),.045,.020)); d=min(d,cap(p,vec3(0.,.50,0.),vec3(-.03,.02+.05*max(c,0.),-s*.17),.045,.020));
  d=smin(d,cap(p,vec3(0.,.70,0.),vec3(0.,.34,-.03*s),.055,.105),.05); d=min(d,length((p-vec3(0.,.925,.012))*vec3(1.1,.85,1.))-.052); return d*h*.9; }
`;
const CODA = `
vec3 nor(vec3 p,float e){ vec2 k=vec2(1.,-1.); return normalize(k.xyy*m(p+k.xyy*e)+k.yyx*m(p+k.yyx*e)+k.yxy*m(p+k.yxy*e)+k.xxx*m(p+k.xxx*e)); }
float ombra(vec3 p,vec3 l,float mx){ float t=OMB0,r=1.; for(int i=0;i<OMBN;i++){ float d=m(p+l*t); r=min(r,OMBK*d/t); t+=clamp(d,OMB0*.6,mx*.12); if(r<.02||t>mx) break; } return clamp(r,0.,1.); }
float occ(vec3 p,vec3 n,float s){ float a=0.,w=1.; for(int i=1;i<=4;i++){ float h=s*float(i); a+=w*max(h*PASSO-m(p+n*h),0.)/PASSO; w*=.6; } return clamp(1.-a/s*.55,0.,1.); }
vec2 prj(vec3 p,vec3 o,mat3 c,float f){ vec3 q=(p-o)*c; return q.xy/max(q.z,.02)*f; }
void main(){
  vec2 u=(v*2.-1.)*vec2(uAsp,1.); vec3 rd=normalize(uCa*vec3(u,uFo)), ro=uRo; sole=normalize(SOLE); prepara();
  float t=T0,d=0.; bool ok=false; for(int i=0;i<PASSI;i++){ d=m(ro+rd*t); if(d<.0008*t+EPS){ ok=true; break; } t+=d*PASSO; if(t>LONT) break; }
  if(!ok&&t<LONT&&d<TOLL*t) ok=true;
  vec3 col,ta,pv; float fino=0.; vec3 p=ro+rd*t;
  if(ok){ float dd=m(p); float mt=gM; vec3 q=gQ; vec3 n=nor(p,max(.0012*t,EPS)); gM=mt; gQ=q; gL=0.; pv=p; ta=vec3(0.); vec3 ch,sc; float lu=1.; mat(p,n,rd,t,ch,sc,ta,pv,fino,lu);
    float nl=max(dot(n,sole),0.); if(nl>0.&&lu>0.) nl*=ombra(p+n*EPS*6.,sole,OMBL); float ao=occ(p,n,AOS); nl=smoothstep(.02,.85,nl)*lu;
    col=mix(sc*mix(.55,1.,ao),ch,nl); col+=ch*sc*(1.-abs(2.*nl-1.))*.35; col=mix(col,ch,gL); aria(col,p,rd,t,n); }
  else { t=LONT; p=ro+rd*t; pv=p; col=cielo(rd,ta,fino); }
  vec2 a=prj(p,ro,uCa,uFo), z=prj(pv,uRo1,uCa1,uFo1), b=prj(p+ta*t*.02,ro,uCa,uFo)-a; float lb=length(b); vec2 dr=lb>1e-5?b/lb:vec2(0.); vec2 c2=vec2(dr.x*dr.x-dr.y*dr.y,2.*dr.x*dr.y)*smoothstep(0.,.004,lb);
  O0=vec4(clamp(col,0.,1.),fino); O1=vec4(c2,clamp((a-z)*.5/uDt,-6.,6.));
}`;
const D = (o = {}) => { const d = { SOLE: 'vec3(.5,.7,.3)', T0: '.02', EPS: '.002', PASSI: '90', PASSO: '.8', LONT: '90.', OMB0: '.06', OMBN: '26', OMBK: '14.', OMBL: '24.', AOS: '.25', TOLL: '.02', ...o }; return Object.entries(d).map(([k, v]) => `#define ${k} ${v}`).join('\n') + '\n'; };
const mondo = (def, corpo) => TESTA + D(def) + corpo + CODA;

export const MONDI = {
// 1. La gola di scale: due pareti a gradini, corsa a pelo di terra, una stoffa rossa che le attraversa a ogni battito
piega: mondo({ SOLE: 'vec3(-.62,.62,.20)', LONT: '120.', PASSI: '110' }, `
float gx(float z){ return 4.2*sin(z*.085)+1.7*sin(z*.19+1.); } float gy(float z){ return 1.1*sin(z*.13+.6); }
void prepara(){}
float scala(vec2 q,vec2 s){ float i=floor(q.x/s.x), f=q.x-i*s.x, y=q.y-i*s.y; float d=y; if(y<s.y) d=min(d,s.x-f); else d=min(d,length(vec2(s.x-f,y-s.y))); vec2 u=s/length(s); float pe=dot(q,vec2(-u.y,u.x)); return pe>0.?min(d,pe+.12):d; }
float m(vec3 p){ float c=gx(p.z), x=p.x-c, s=x>0.?1.:-1.; float o=.55+.35*sin(p.z*.21+s); vec2 q=vec2(abs(x)-o,p.y-gy(p.z)); gM=s>0.?1.:2.; gQ=vec3(q,s); float d=q.x<0.?q.y:scala(q,vec2(.62,.74)); 
  float k=fract(p.z/9.6-uS.x)-.5; float st=abs(k)*9.6-1.0; float tela=d-.055-.05*sin(p.x*3.+p.z*5.+uT*6.); if(st<.0&&tela<d){ d=tela; gM=3.; } return d*.82; }
void mat(vec3 p,vec3 n,vec3 rd,float t,out vec3 ch,out vec3 sc,out vec3 ta,inout vec3 pv,out float fi,inout float lu){
  bool al=abs(n.y)<.6; float r=h1(floor(gQ.x/.62)*3.1+gQ.z*17.);
  ch=mix(vec3(.930,.880,.760),vec3(.910,.770,.450),r*.7); sc=gM<1.5?vec3(.055,.130,.110):vec3(.060,.140,.200); if(al) sc=mix(sc,vec3(.120,.270,.210),.35*r);
  if(gM>2.5){ ch=vec3(.870,.320,.130); sc=vec3(.250,.055,.055); }
  float dz=.1; ta=normalize(vec3(gx(p.z+dz)-gx(p.z),gy(p.z+dz)-gy(p.z),dz)); fi=.12; if(gM>2.5) ta=vec3(1.,1.2*sign(gQ.z),0.); }
void aria(inout vec3 c,vec3 p,vec3 rd,float t,vec3 n){ c=mix(c,vec3(.870,.800,.300),1.-exp(-t*t*.00028)); }
vec3 cielo(vec3 rd,out vec3 ta,out float fi){ ta=normalize(cross(rd,vec3(.3,.2,1.))); fi=0.; float y=clamp(rd.y*1.4,0.,1.); return mix(vec3(.870,.800,.300),vec3(.120,.270,.210),smoothstep(.05,.75,y+.18*fb(rd.xz*3.+rd.y))); }
`),
// 2. Sotto la gonna del mondo: un disco nero colossale, plissettato a raggi, visto da sotto su un deserto giallo
tesa: mondo({ SOLE: 'vec3(.80,.26,.36)', LONT: '260.', PASSI: '100', PASSO: '.62', OMBL: '60.', OMBN: '34', OMBK: '20.', AOS: '.5' }, `
void prepara(){}
vec4 disco(vec3 p,vec3 c,float R0,float g,float n,float inc){ bool b0=c.x<-1.; vec3 q=p-c; q.xy=q.xy*R(inc); float r=length(q.xz), a=atan(q.z,q.x)+g; float tw=a/(2.*PI)*n+r*.035; float pl=tri(tw); float amp=.95*smoothstep(1.,R0,r)*R0/16.; float y=q.y+.012*r*r-.4*cos(r*.4-uT*4.)*uP+(b0?0.:(1.-uS.y)*.55*r); float d=max(abs(y-(pl-.5)*2.*amp)-.10,r-R0); return vec4(d*.6,r,a,pl); }
float m(vec3 p){ float d=p.y+.35*sin(p.x*.09+.5)*sin(p.z*.07); gM=1.; gQ=p; vec4 k=disco(p,vec3(0.,11.,0.),2.+15.*uS.y,uS.x,54.,.10+.25*(1.-uS.y)); if(k.x<d){ d=k.x; gM=2.; gQ=k.yzw; } k=disco(p,vec3(-34.,27.,-38.),20.,-uS.x*1.3,40.,-.16); if(k.x<d){ d=k.x; gM=3.; gQ=k.yzw; }
  float a=cap(p,vec3(0.,0.,0.),vec3(0.,11.,0.),.16,.10); set(d,a,4.); return d; }
void mat(vec3 p,vec3 n,vec3 rd,float t,out vec3 ch,out vec3 sc,out vec3 ta,inout vec3 pv,out float fi,inout float lu){ fi=.1; ta=vec3(0.);
  if(gM<1.5){ float f=fb(p.xz*.12); ch=mix(vec3(.460,.450,.230),vec3(.550,.620,.450),f); sc=mix(vec3(.055,.130,.110),vec3(.210,.140,.100),f); ta=vec3(1.,0.,.35+.6*sin(p.x*.05)); return; }
  if(gM>3.5){ ch=vec3(.970,.940,.850); sc=vec3(.250,.055,.055); ta=vec3(0.,1.,0.); fi=1.; return; }
  bool b=gM>2.5; float giu=smoothstep(.1,-.6,n.y), f=gQ.z; float e=smoothstep(2.,17.,gQ.x); ch=b?vec3(.930,.880,.760):vec3(.880,.670,.520); sc=b?vec3(.290,.350,.370):mix(mix(vec3(.250,.055,.055),vec3(.480,.100,.080),e),mix(vec3(.710,.340,.220),vec3(.880,.670,.520),e),f*f*(.45+.55*giu));
  vec3 c=b?vec3(-34.,27.,-38.):vec3(0.,11.,0.); ta=normalize(vec3(p.x-c.x,0.,p.z-c.z)); float w=b?-1.3:1.; vec3 q=p-c; q.xz=q.xz*R(-uS.w*w*uDt); pv=c+q; }
void aria(inout vec3 c,vec3 p,vec3 rd,float t,vec3 n){ if(gM<1.5) c=mix(c,vec3(.910,.770,.450),1.-exp(-t*.007)); }
vec3 cielo(vec3 rd,out vec3 ta,out float fi){ fi=0.; ta=vec3(1.,.15,0.); float y=rd.y; return mix(vec3(.910,.770,.450),vec3(.550,.620,.450),smoothstep(0.,.55,y+.25*fb(rd.xz*vec2(2.,6.)))); }
`),
// 3. Sipari: una tenda dietro l'altra, ogni mezzo battito un colore intero che si squarcia
tende: mondo({ SOLE: 'vec3(-.55,.42,-.62)', LONT: '46.', PASSI: '100', PASSO: '.55', OMBN: '14', OMBL: '3.', AOS: '.35' }, `
const float Z=5.2; void prepara(){}
float apre(float k,float y){ float d=k*Z-uS.x; float o=smoothstep(2.6*Z,.10*Z,d)*4.6; return o*(.30+.85*smoothstep(0.,5.5,sqrt((y+.6)*(y+.6)+1.2)-1.))+.0; }
float m(vec3 p){ float k=round(p.z/Z); if(k*Z<uS.x-2.) k=ceil((uS.x-2.)/Z); vec3 q=p; q.x+=.8*sin(k*2.4)+.25*sin(p.y*.6+uT*2.+k); float g=apre(k,p.y), s=sign(q.x), x=abs(q.x)-g; float stringe=1.+g*.55;
  float f=.30*sin(x*3.4*stringe+k*3.+.35*sin(p.y*.7+k))+.14*sin(x*7.7*stringe+k+.5*sin(p.y*.5)); f*=min(1.,.35+x*.6)*(.75+.35*sin(p.y*.35+k)); f+=.55*sin(p.y*.55-uT*3.2+k*1.7)*.35; float z=p.z-k*Z-f; gM=k; gQ=vec3(x,p.y,s); float d=max(abs(z)-.04,-x); return d*.72; }
vec3 pal(float k,bool o){ int i=int(mod(k,7.)); 
  if(!o) return i==0?vec3(.480,.100,.080):i==1?vec3(.800,.560,.200):i==2?vec3(.100,.250,.280):i==3?vec3(.880,.670,.520):i==4?vec3(.170,.300,.450):i==5?vec3(.870,.320,.130):vec3(.930,.880,.760);
  return i==0?vec3(.250,.055,.055):i==1?vec3(.456,.208,.104):i==2?vec3(.055,.130,.110):i==3?vec3(.700,.450,.360):i==4?vec3(.060,.140,.200):i==5?vec3(.264,.055,.044):vec3(.290,.350,.370); }
void mat(vec3 p,vec3 n,vec3 rd,float t,out vec3 ch,out vec3 sc,out vec3 ta,inout vec3 pv,out float fi,inout float lu){ ch=pal(gM,false); sc=pal(gM,true); ta=vec3(.12*sin(p.y+gM)-gQ.z*.35*exp(-gQ.x*.5),1.,0.); fi=.08; pv.x-=gQ.z*(apre(gM,p.y)-apre(gM+uS.y*uDt/Z,p.y)); }
void aria(inout vec3 c,vec3 p,vec3 rd,float t,vec3 n){ c=mix(c,vec3(.070,.075,.075),1.-exp(-max(t-9.,0.)*.035)); }
vec3 cielo(vec3 rd,out vec3 ta,out float fi){ fi=0.; ta=vec3(0.,1.,0.); return vec3(.070,.075,.075); }
`),
// 5. La chiocciola: una scala senza fondo vista dal vuoto centrale, in caduta
spirale: mondo({ SOLE: 'vec3(.45,.80,.25)', LONT: '70.', PASSI: '110', PASSO: '.6', OMBN: '16', OMBL: '6.', AOS: '.4' }, `
void prepara(){} const float PP=5.6,NN=22.;
float m(vec3 p){ float r=length(p.xz)*(1.+.10*sin(atan(p.z,p.x)*2.+p.y*.12)), a=atan(p.z,p.x)/(2.*PI), an=a*NN, i=floor(an), f=an-i; float d=1e3; float ra=max(2.5-r,r-7.4);
  for(int k=-1;k<=1;k++){ float yy=p.y-PP*(i+float(k))/NN; yy-=PP*round(yy/PP); float g=(k==0?0.:(k<0?f:1.-f)*2.*PI*r/NN); d=min(d,max(max(abs(yy)-.24,ra),g>0.?g:-1e3)); } gM=1.; gQ=vec3(r,a,i);
  float yc=p.y-PP*a; yc-=PP*round(yc/PP); set(d,length(vec2(r-2.6,yc-1.15))-.09,2.); set(d,8.-r,3.); return d*.8; }
vec3 fondo(float y){ float k=clamp(-(y-uRo.y)/46.,0.,1.); return k<.33?mix(vec3(.970,.940,.850),vec3(.720,.770,.630),k*3.):k<.66?mix(vec3(.720,.770,.630),vec3(.100,.250,.280),k*3.-1.):mix(vec3(.100,.250,.280),vec3(.480,.100,.080),k*3.-2.); }
void mat(vec3 p,vec3 n,vec3 rd,float t,out vec3 ch,out vec3 sc,out vec3 ta,inout vec3 pv,out float fi,inout float lu){ fi=.12; vec3 c=fondo(p.y); ch=c; sc=mix(c*vec3(.340,.400,.420),vec3(.055,.130,.110),.45); ta=normalize(vec3(-p.z,PP*length(p.xz)/40.,p.x)); if(gM<1.5&&n.y>.5&&fract(p.y*.0+gQ.z*.5)>.4) ch=mix(ch,vec3(.970,.940,.850),.5); if(gM>2.5){ ch=mix(c,vec3(.530,.590,.600),.55); sc=mix(c*.4,vec3(.060,.140,.200),.6); } if(gM>1.5&&gM<2.5){ ch=vec3(.070,.075,.075); sc=vec3(.070,.075,.075); } }
void aria(inout vec3 c,vec3 p,vec3 rd,float t,vec3 n){ c=mix(c,vec3(.480,.100,.080),1.-exp(-max(t-22.,0.)*.035)); }
vec3 cielo(vec3 rd,out vec3 ta,out float fi){ fi=0.; ta=vec3(-rd.z,0.,rd.x); return vec3(.870,.320,.130); }
`),
// 6. La citta' arrotolata: tetti sopra, sotto e di fianco, un fiume che fa il giro, il sole in fondo al tubo
citta: mondo({ SOLE: 'vec3(.62,.50,-.60)', LONT: '210.', PASSI: '120', PASSO: '.62', T0: '.1', OMBL: '9.', OMBN: '18', AOS: '.5' }, `
void prepara(){} const float RR=17.; const float CW=2.*PI*17./17.,CZ=7.6;
float fiume(vec2 g){ float u=mod(g.x-RR*(1.1*sin(g.y*.030)+g.y*.018)+PI*RR,2.*PI*RR)-PI*RR; return abs(u)-3.6; }
float m(vec3 p){ float r=length(p.xy), a=atan(p.x,-p.y); vec2 g=vec2(a*RR,p.z); float y=RR-r; float fi=fiume(g); vec2 id=floor(g/vec2(CW,CZ)), q=g-(id+.5)*vec2(CW,CZ); float h=h2(vec2(mod(id.x,17.),id.y)), H=1.4+6.2*h*h*h+1.2*h2(id.yx+3.); float d=y; gM=1.; gQ=vec3(q,h);
  if(fiume((id+.5)*vec2(CW,CZ))>1.9){ vec3 b=vec3(q.x*max(r,6.)/RR,y-H*.5,q.y); float e=box(b,vec3(CW*.5-.5,H*.5,CZ*.5-.62)); float k=fract(h*7.3); if(k<.35) e=max(e,(y-H+.1+abs(q.y)*.62)*.85); else if(k>.82) e=min(e,box(b-vec3(0.,H*.5+1.2,0.),vec3(.55,1.6,.55))); if(e<d){ d=e; gM=2.; gQ=vec3(q,h); } }
  vec2 bo=vec2(CW,CZ)*.5-abs(q); d=min(d,min(bo.x*max(r,6.)/RR,bo.y)+.32); return d; }
void mat(vec3 p,vec3 n,vec3 rd,float t,out vec3 ch,out vec3 sc,out vec3 ta,inout vec3 pv,out float fi,inout float lu){ float r=length(p.xy); vec3 su=vec3(-p.xy/r,0.), gi=vec3(su.y,-su.x,0.); float y=RR-r; fi=.22; float h=gQ.z; float nu=dot(n,su); vec2 g=vec2(atan(p.x,-p.y)*RR,p.z);
  if(gM<1.5){ float f=fiume(g); if(f<0.){ float o=vn(vec2(g.x*.9,g.y*.35-uT*2.)); ch=mix(vec3(.100,.250,.280),vec3(.720,.770,.630),smoothstep(.6,.8,o)); sc=mix(vec3(.060,.140,.200),vec3(.100,.250,.280),o); } else { ch=vec3(.910,.770,.450); sc=vec3(.290,.330,.180); } ta=vec3(0.,0.,1.); return; }
  int i=int(h*5.99); ch=i==0?vec3(.710,.340,.220):i==1?vec3(.930,.880,.760):i==2?vec3(.530,.590,.600):i==3?vec3(.720,.770,.630):i==4?vec3(.930,.880,.760):vec3(.880,.670,.520); sc=i==0?vec3(.250,.055,.055):i==1?vec3(.290,.350,.370):i==2?vec3(.060,.140,.200):i==3?vec3(.120,.270,.210):i==4?vec3(.290,.350,.370):vec3(.570,.260,.130);
  if(nu>.35){ ch=mix(ch,vec3(.570,.260,.130),.55); ta=gi; } else { ta=su; float lato=abs(n.z)>.6?gQ.x:gQ.y; vec2 w=vec2(fract(lato*.62+.5)-.5,mod(y,2.3)-1.05); float ar=max(abs(w.x)-.24,w.y>.35?length(vec2(w.x,(w.y-.35)*.7))-.24:-w.y-.60); if(ar<0.&&abs(lato)<2.4){ ch=vec3(.070,.075,.075); sc=vec3(.070,.075,.075); fi=.5; } } }
void aria(inout vec3 c,vec3 p,vec3 rd,float t,vec3 n){ c=mix(c,vec3(.870,.800,.300),1.-exp(-t*t*.00016)); }
vec3 cielo(vec3 rd,out vec3 ta,out float fi){ fi=0.; ta=cross(rd,vec3(0.,0.,1.)); return mix(vec3(.970,.940,.850),vec3(.870,.800,.300),smoothstep(0.,.25,length(rd.xy))); }
`),
// Piazza vuota: sfere grandi come case rimbalzano a tempo e si schiacciano; le ombre arrivano prima di loro
piazza: mondo({ SOLE: 'vec3(.70,.34,-.46)', LONT: '320.', PASSI: '120', PASSO: '.8', T0: '.05', OMBL: '60.', OMBN: '40', OMBK: '40.', AOS: '.6' }, `
void prepara(){}
vec4 palla(int i,out float s){ float R0=i==0?3.4:i==1?2.1:i==2?5.2:i==3?1.5:2.7; float pe=i==1||i==3?1.:2.; float f=fract((uS.x+(i==2?1.:i==4?.5:0.))/pe); float h=i==1?6.:i==3?9.:i==2?9.:13.; s=1.-.34*exp(-f*9.)-.34*exp(-(1.-f)*14.)+.10*sin(f*PI); float x=i==0?4.:i==1?-3.5:i==2?13.:i==3?-9.:-6.; float z=i==0?7.:i==1?1.:i==2?22.:i==3?15.:34.; return vec4(x+1.5*sin(uS.x*.7+float(i)*2.),R0*s+h*4.*f*(1.-f),uS.y*(i==2?.80:i==4?.7:1.)+z,R0); }
float portico(vec3 p,float H,float P0){ float k=floor(p.z/P0); vec3 q=vec3(p.x,p.y,p.z-(k+.5)*P0); float d=box2(vec2(q.x-7.,q.y-H*.5),vec2(7.,H*.5)); float ar=q.y>H*.40?length(q.yz-vec2(H*.40,0.))-P0*.33:abs(q.z)-P0*.33; d=max(d,-max(ar,q.x-4.5)); float fi=box(vec3(q.x,q.y-H*.80,q.z),vec3(.6,H*.075,.55)); d=max(d,-fi); return min(d,box2(vec2(q.x-6.6,q.y-H-.25),vec2(7.2,.3))); }
float m(vec3 p){ float d=p.y; gM=1.; gQ=p; set(d,portico(vec3(-p.x-21.,p.y,p.z),17.,9.),2.); vec3 w=p; w.xz=w.xz*R(-.10); set(d,portico(vec3(w.x-31.,w.y,w.z),13.,7.),3.); vec3 tt=p-vec3(-9.,0.,150.); float to=max(length(tt.xz)-(tt.y<26.?8.:tt.y<38.?6.:3.5),tt.y-46.)*.7; set(d,to,4.); set(d,box(p-vec3(20.,2.,190.),vec3(300.,3.,4.)),5.); set(d,(length((p-vec3(70.,-30.,290.))*vec3(.5,1.,1.))-58.)*.8,5.);
  if(p.y<24.) for(int i=0;i<5;i++){ float s; vec4 b=palla(i,s); vec3 q=p-b.xyz; float r=length(q); if(r>b.w*1.6){ if(r-b.w*1.35<d){ d=r-b.w*1.35; } continue; } vec3 e=vec3(1./sqrt(s),s,1./sqrt(s)); float g=(length(q/e)-b.w)*min(s,1./sqrt(s))*.9; if(g<d){ d=g; gM=10.+float(i); gQ=q/e/b.w; } } return d; }
void mat(vec3 p,vec3 n,vec3 rd,float t,out vec3 ch,out vec3 sc,out vec3 ta,inout vec3 pv,out float fi,inout float lu){ fi=.12; if(gM<1.5){ float f=fb(p.xz*vec2(.10,.05)); ch=mix(vec3(0.800,0.560,0.200),vec3(0.910,0.770,0.450),f); sc=mix(vec3(0.055,0.130,0.110),vec3(0.120,0.270,0.210),f*.6); ta=vec3(.35,0.,1.); return; } ta=vec3(0.,1.,0.);
  if(gM<2.5){ ch=mix(vec3(0.930,0.880,0.760),vec3(0.910,0.770,0.450),.4*fb(p.yz*.3)); sc=mix(vec3(0.290,0.350,0.370),vec3(0.060,0.140,0.200),.5); if(n.x<.5&&abs(n.x)<.5) sc=vec3(0.055,0.130,0.110); if(-p.x>25.) { ch=vec3(0.570,0.260,0.130); sc=vec3(0.070,0.075,0.075); } fi=.2; return; } if(gM<3.5){ ch=vec3(0.710,0.340,0.220); sc=mix(vec3(0.250,0.055,0.055),vec3(0.210,0.140,0.100),.6); fi=.2; return; } if(gM<4.5){ ch=vec3(0.880,0.670,0.520); sc=vec3(0.570,0.260,0.130); return; } if(gM<5.5){ ch=mix(vec3(0.290,0.330,0.180),vec3(0.100,0.250,0.280),.4); sc=vec3(0.055,0.130,0.110); ta=vec3(1.,0.,0.); return; }
  int i=int(gM-9.5); vec3 q=gQ; float ro=uS.y*.25; q.yz=q.yz*R(ro); float ba=abs(q.x+.15); if(i==0){ ch=ba<.22?vec3(0.930,0.880,0.760):vec3(0.870,0.320,0.130); sc=ba<.22?vec3(0.290,0.350,0.370):vec3(0.250,0.055,0.055); } else if(i==1){ ch=vec3(0.930,0.880,0.760); sc=vec3(0.060,0.140,0.200); } else if(i==2){ ch=abs(q.y)<.18?vec3(0.870,0.800,0.300):vec3(0.100,0.250,0.280); sc=abs(q.y)<.18?vec3(0.290,0.330,0.180):vec3(0.070,0.075,0.075); } else if(i==3){ ch=vec3(0.870,0.320,0.130); sc=vec3(0.250,0.055,0.055); } else { ch=q.x*q.y>0.?vec3(0.930,0.880,0.760):vec3(0.210,0.140,0.100); sc=q.x*q.y>0.?vec3(0.290,0.350,0.370):vec3(0.070,0.075,0.075); } ta=cross(n,vec3(.3,.9,.2)); fi=.34; pv.z-=15.*uDt; }
void aria(inout vec3 c,vec3 p,vec3 rd,float t,vec3 n){ c=mix(c,vec3(0.870,0.800,0.300),1.-exp(-t*t*.000012)); }
vec3 cielo(vec3 rd,out vec3 ta,out float fi){ fi=0.; ta=vec3(1.,.06*sin(rd.x*3.),0.); float y=rd.y+.05*fb(rd.xz*vec2(2.,3.)); return y<.22?mix(vec3(0.910,0.770,0.450),vec3(0.550,0.620,0.450),smoothstep(.0,.22,y)):mix(vec3(0.550,0.620,0.450),vec3(0.120,0.270,0.210),smoothstep(.22,.75,y)); }
`),
onda: mondo({ SOLE: 'vec3(-.60,.42,.66)', LONT: '130.', PASSI: '120', PASSO: '.55', OMBN: '20', OMBL: '14.', AOS: '.45' }, `
void prepara(){} vec2 ce(float z){ return vec2(3.2*sin(z*.045)+1.2*sin(z*.11),1.5*sin(z*.06+1.)); }
float m(vec3 p){ vec2 q=p.xy-ce(p.z); float r=length(q),a=atan(q.y,q.x); float b=a-2.55-.35*sin(p.z*.05+uT*.7); b-=2.*PI*round(b/(2.*PI)); float ab=abs(b); float ap=.72+.24*sin(p.z*.08-uT*1.1); float rr=5.2+.9*b+.5*sin(p.z*.09+uT)+.20*sin(b*15.+p.z*.62-uT*5.)+.07*sin(b*41.+p.z*1.3-uT*8.); float d=max(abs(r-rr)-.16,(ap-ab)*r*.9); gM=1.; gQ=vec3(b,ab-ap,b*15.+p.z*.62-uT*5.); 
  float s=p.y+5.6+.5*sin(p.x*.22+uT*1.4)+.35*sin(p.z*.31-uT*1.7+p.x*.1); if(p.x<ce(p.z).x-3.5) set(d,s,2.); return d*.8; }
void mat(vec3 p,vec3 n,vec3 rd,float t,out vec3 ch,out vec3 sc,out vec3 ta,inout vec3 pv,out float fi,inout float lu){ fi=.12; if(gM>1.5){ ch=vec3(.870,.320,.130); sc=vec3(.060,.140,.200); lu=.8*smoothstep(.45,.75,vn(vec2(p.x*.5,p.z*.35-uT))); ta=vec3(1.,0.,.3); return; }
  float tr=exp(-max(gQ.y,0.)*.95); float co=.5+.5*sin(gQ.z); float or=step(.93,h1(floor(gQ.z/(2.*PI)))); ch=mix(mix(vec3(.100,.250,.280),vec3(.550,.620,.450),tr),vec3(.930,.880,.760),smoothstep(.16,.0,gQ.y)); sc=mix(vec3(.060,.140,.200),vec3(.120,.270,.210),tr*.9+.12*co); if(or>.5){ ch=vec3(.870,.320,.130); sc=vec3(.480,.100,.080); }
  vec2 q=p.xy-ce(p.z); float r=length(q); ta=normalize(vec3(vec2(-q.y,q.x)/r*(-.62/15.)*r,1.)); pv=p; vec2 qq=q*R(5./15.*uDt); pv.xy=ce(p.z)+qq; }
void aria(inout vec3 c,vec3 p,vec3 rd,float t,vec3 n){ c=mix(c,vec3(.240,.170,.210),1.-exp(-t*.010)); }
vec3 cielo(vec3 rd,out vec3 ta,out float fi){ fi=0.; vec3 lu=normalize(vec3(-.42,.20,1.)); float d=acos(clamp(dot(rd,lu),-1.,1.)); ta=cross(rd,lu); vec3 c=mix(vec3(.870,.320,.130),vec3(.480,.100,.080),smoothstep(.0,.9,d+.25*fb(rd.xy*6.))); c=mix(c,vec3(.910,.770,.450),smoothstep(.215,.205,d)); return c; }
`),
// 9. Il labirinto: stanze a cubo, scale in ogni verso, e la gravita' che cambia idea ogni due battiti
labirinto: mondo({ SOLE: 'vec3(.50,.58,-.64)', LONT: '95.', PASSI: '120', PASSO: '.75', OMBN: '22', OMBL: '4.2', OMBK: '30.', AOS: '.5' }, `
void prepara(){} const float S=8.;
float bu(vec2 q,float h){ if(h<.36) return length(q)-2.9; if(h<.70) return max(abs(q.x)-2.5,q.y>.6?length(vec2(q.x,q.y-.6))-2.5:-q.y-2.9); return box2(q,vec2(2.7,2.7)); }
float m(vec3 p){ vec3 c=floor(p/S+.5), q=p-c*S; vec3 s=sign(q), b=4.-abs(q); float d=1e3; gM=1.; 
  vec3 f=c+s*.5; float hx=h2(vec2(f.x*3.1+c.y,c.z*1.7)),hy=h2(vec2(f.y*5.3+c.x,c.z*2.9)),hz=h2(vec2(f.z*7.7+c.x,c.y*3.3));
  set(d,max(b.x-.42,-bu(q.zy,hx)),1.); set(d,max(b.y-.42,-bu(q.xz,hy)),2.); set(d,max(b.z-.42,-bu(q.xy,hz)),3.);
  if(abs(c.x)+abs(c.y)>.5){ float h=h2(vec2(c.x*1.3+c.y*7.1,c.z*3.7)); vec3 e=q; if(h<.25) e=q.zyx; else if(h<.5) e=vec3(-q.x,q.y,q.z); else if(h<.75) e=vec3(q.y,q.x,q.z); else e=vec3(-q.z,-q.y,q.x); e.x+=4.; e.y+=4.; vec2 st=vec2(.8,.8); float i=floor(e.x/st.x), fx=e.x-i*st.x, y=e.y-i*st.y; float g=y<st.y?min(y,st.x-fx):min(y,length(vec2(st.x-fx,y-st.y))); float pe=(e.y-e.x)*.7071; g=pe>0.?min(g,pe+.1):g; g=max(max(g,-pe-1.5),abs(e.z)-1.15); set(d,g*.9,4.); }
  gQ=c; return d; }
void mat(vec3 p,vec3 n,vec3 rd,float t,out vec3 ch,out vec3 sc,out vec3 ta,inout vec3 pv,out float fi,inout float lu){ vec3 a=abs(n); float h=h2(gQ.xy*1.7+gQ.z*3.1); fi=.18; 
  if(a.y>a.x&&a.y>a.z){ ch=n.y>0.?vec3(.880,.670,.520):vec3(.700,.450,.360); sc=vec3(.240,.170,.210); ta=vec3(1.,0.,.0); } else if(a.x>a.z){ ch=mix(vec3(.880,.670,.520),vec3(.930,.880,.760),h); sc=vec3(.460,.350,.390); ta=vec3(0.,1.,0.); } else { ch=mix(vec3(.550,.620,.450),vec3(.720,.770,.630),h); sc=vec3(.055,.130,.110); ta=vec3(.0,1.,0.); }
  if(gM>3.5){ ch=mix(ch,vec3(.930,.880,.760),.62); sc=mix(sc,vec3(.120,.270,.210),.4); ta=a.z>.5?vec3(1.,1.,0.):vec3(0.,0.,1.); } }
void aria(inout vec3 c,vec3 p,vec3 rd,float t,vec3 n){ c=mix(c,vec3(.870,.800,.300),1.-exp(-t*t*.0006)); }
vec3 cielo(vec3 rd,out vec3 ta,out float fi){ fi=0.; ta=vec3(1.,.2,0.); return vec3(.870,.800,.300); }
`),
// 10. Lungarno: archi neri che col riflesso diventano cerchi, uno dentro l'altro; il fiume si ribalta e il cielo e' acqua
arco: mondo({ SOLE: 'vec3(-.45,.35,-.82)', LONT: '230.', PASSI: '110', PASSO: '.8', T0: '.05', OMBL: '6.', OMBN: '10', AOS: '.8' }, `
void prepara(){} const float ZP=24.;
float m(vec3 p){ float fr=length(p.xz-uRo.xz); float o=(.10*sin(p.z*1.3-uT*5.+2.*sin(p.x*.3))+.07*sin(p.x*1.7+p.z*.6+uT*3.))*min(1.,4./(fr+1.))*8.; bool ac=p.y<0.; if(ac) p.x+=o*.35*min(-p.y,2.5); p.y=abs(p.y); 
  float k=round(p.z/ZP), z=p.z-k*ZP; float sx=5.*sin(k*2.1); float x=p.x-sx; float i=round(x/16.); x-=i*16.; float cu=9.6+1.4*cos((p.x-sx)*.05); float ar=length(vec2(x,p.y))-6.4; float d=max(max(abs(z)-2.3,p.y-cu),-ar); d=min(d,max(max(abs(z)-2.6,abs(p.y-cu+.35)-.35),-1e3)); gM=1.; gQ=vec3(x,p.y,z);
  float lx=p.x-sx-8.*round((p.x-sx)/8.); float pa=cap(vec3(lx,p.y-cu,abs(z)-2.2),vec3(0.),vec3(0.,2.2,0.),.09,.07); set(d,pa,4.); vec3 l=vec3(lx,p.y-cu-2.7,abs(z)-2.2); if(ac) l.y*=.30; set(d,(length(l)-.52)*(ac?.6:1.),2.);
  float sd=p.x>0.?1.:-1.; float bz=floor(p.z/7.); vec3 b=vec3(abs(p.x)-52.,p.y,p.z-(bz+.5)*7.); float H=12.+9.*h2(vec2(bz,sd)); float e=box(b-vec3(6.,H*.5,0.),vec3(6.,H*.5,3.46)); set(d,min(e,abs(b.x-20.)),3.); if(gM==3.) gQ=vec3(b.z,p.y,bz*2.+sd); return d; }
void mat(vec3 p,vec3 n,vec3 rd,float t,out vec3 ch,out vec3 sc,out vec3 ta,inout vec3 pv,out float fi,inout float lu){ bool ac=p.y<0.; fi=.15; 
  if(gM>1.5&&gM<2.5){ gL=1.; ch=sc=vec3(.870,.800,.300); ta=ac?vec3(0.,1.,0.):vec3(1.,0.,0.); fi=1.; return; }
  if(gM>3.5){ ch=vec3(.070,.075,.075); sc=ch*.5; ta=vec3(0.,1.,0.); fi=1.; return; }
  if(gM>2.5){ float h=h1(gQ.z); ch=mix(vec3(.570,.260,.130),vec3(.620,.400,.140),h); sc=mix(vec3(.210,.140,.100),vec3(.070,.075,.075),h); vec2 w=fract(vec2(gQ.x/1.75,gQ.y/3.1))-.5; if(max(abs(w.x)-.2,abs(w.y)-.28)<0.&&h2(floor(vec2(gQ.x/1.75,gQ.y/3.1))+gQ.z)>.45) ch=sc=vec3(.910,.770,.450); ta=vec3(0.,1.,0.); fi=.3; if(ac){ ch*=.75; sc=mix(sc,vec3(.070,.075,.075),.4);} return; }
  bool intr=abs(n.z)<.6&&abs(gQ.y)<8.; float an=atan(gQ.y,gQ.x); float con=h1(floor(an*7.)+floor(p.z/ZP)*9.); float vic=smoothstep(8.6,6.4,length(gQ.xy)); 
  ch=mix(vec3(.120,.270,.210),vec3(.620,.400,.140),con*.4+.35*vic); sc=mix(vec3(.070,.075,.075),vec3(.055,.130,.110),con); if(intr){ float g=.5+.5*cos(gQ.z*1.2); ch=mix(vec3(.800,.560,.200),vec3(.910,.770,.450),con); sc=mix(vec3(.210,.140,.100),vec3(.570,.260,.130),g*(.4+.6*con)); }
  ta=intr||length(gQ.xy)<8.4?vec3(-gQ.y,gQ.x*(ac?-1.:1.),0.):vec3(1.,0.,0.); if(ac){ ch=mix(ch,vec3(.055,.130,.110),.28); sc=mix(sc,vec3(.070,.075,.075),.35); ta=mix(ta,vec3(1.,0.,0.),.35); } }
void aria(inout vec3 c,vec3 p,vec3 rd,float t,vec3 n){ if(gM<1.5||gM>2.5) c=mix(c,vec3(.550,.620,.450),1.-exp(-t*t*.000075)); }
vec3 cielo(vec3 rd,out vec3 ta,out float fi){ fi=0.; float y=abs(rd.y); bool ac=rd.y<0.; float g=rd.x*3.+1.5*fb(rd.xy*vec2(3.,14.)); vec3 c=mix(vec3(.910,.770,.450),vec3(.550,.620,.450),smoothstep(0.,.20,y+.05*sin(g))); c=mix(c,vec3(.100,.250,.280),smoothstep(.12,.62,y+.12*sin(g*1.3))); if(ac) c=mix(c,vec3(.055,.130,.110),.35+.25*sin(rd.x/max(y,.03)*2.+uT*3.)*sin(1./max(y,.03)*1.3-uT*6.)); ta=vec3(1.,.12*sin(rd.x*6.),0.); return c; }
`),
// 11. Papaveri visti dall'erba: coppe di luce rossa alte come alberi, contro un cielo turchese
papaveri: mondo({ SOLE: 'vec3(.25,.72,.64)', LONT: '120.', PASSI: '150', PASSO: '.62', OMBL: '9.', OMBN: '14', AOS: '.35', TOLL: '.0035' }, `
void prepara(){} const float CP=5.6;
float m(vec3 p){ if(p.y>15.6) return p.y-14.6; vec2 id=floor(p.xz/CP), q=p.xz-(id+.5)*CP; float a1=h2(id),a2=h2(id+31.),a3=h2(id+57.); float H=5.5+6.5*a1; vec2 of=(vec2(a2,a3)-.5)*1.5; float y=clamp(p.y/H,0.,1.05); vec2 be=vec2(.9*sin(uT*2.2+id.x*.8+id.y*.5+uP*.6),.6*cos(uT*1.7+id.x))*y*y*(.5+.5*a2); vec2 g=q-of-be; float d=p.y+.3-.5*vn(p.xz*.7); gM=1.; gQ=vec3(0.);
  float s=(length(g)-.10-.03*sin(p.y*9.))*.8; if(p.y<H) set(d,s,2.);
  vec3 f=vec3(g.x,p.y-H,g.y); f.xy=f.xy*R((a2-.5)*1.3); f.zy=f.zy*R((a3-.5)*1.1); float a=atan(f.z,f.x)+a1*6.; float R0=1.75+.5*a3; float rr=length(f.xz); float orlo=.22*sin(a*2.)+.10*sin(a*9.+a1*20.)+.05*sin(a*17.); float cop=abs(length(vec3(f.x,(f.y-R0*.95)*1.05,f.z))-R0*(1.+.10*sin(a*4.)*smoothstep(0.,R0,rr)))-.035; cop=max(cop,f.y-R0*(1.05+orlo)); if(cop<d){ d=cop; gM=3.; gQ=vec3(a,f.y/R0,h2(id+9.)); }
  float cu=length(f-vec3(0.,.42,0.))-.42; set(d,cu,4.); vec2 bo=CP*.5-abs(q); return min(d*.85,min(bo.x,bo.y)+.75); }
void mat(vec3 p,vec3 n,vec3 rd,float t,out vec3 ch,out vec3 sc,out vec3 ta,inout vec3 pv,out float fi,inout float lu){ fi=.18; if(gM<1.5){ float o=vn(p.xz*1.4); ch=mix(vec3(.460,.450,.230),vec3(.800,.560,.200),o); sc=vec3(.055,.130,.110); ta=vec3(.2,1.,.0); return; }
  if(gM<2.5){ ch=vec3(.290,.330,.180); sc=vec3(.070,.075,.075); ta=vec3(0.,1.,0.); fi=.7; return; } if(gM>3.5){ ch=vec3(.210,.140,.100); sc=vec3(.070,.075,.075); ta=vec3(1.,0.,0.); fi=.5; return; }
  float h=gQ.z; vec3 b=h<.12?vec3(.930,.880,.760):h<.30?vec3(.880,.670,.520):vec3(.870,.320,.130); float tr=max(-dot(n,sole),0.); float ve=.5+.5*sin(gQ.x*22.); ch=mix(b,vec3(.880,.670,.520),.25*ve); sc=mix(b*vec3(.520,.100,.160),mix(b,vec3(.870,.320,.130),.35),smoothstep(.1,.9,tr)*(.65+.35*ve)); float ne=smoothstep(.42,.12,gQ.y); sc=mix(sc,vec3(.070,.075,.075),ne*.85); ch=mix(ch,vec3(.210,.140,.100),ne*.7); ta=vec3(0.,1.,0.)-n*n.y+.15*vec3(-n.z,0.,n.x); }
void aria(inout vec3 c,vec3 p,vec3 rd,float t,vec3 n){ c=mix(c,vec3(.720,.770,.630),1.-exp(-t*t*.0002)); }
vec3 cielo(vec3 rd,out vec3 ta,out float fi){ fi=0.; float d=acos(clamp(dot(rd,sole),-1.,1.)); ta=cross(rd,sole); vec3 c=mix(vec3(.720,.770,.630),vec3(.120,.270,.210),smoothstep(.1,1.2,d+.35*fb(rd.xz*3.))); c=mix(c,vec3(.910,.770,.450),smoothstep(.17,.155,d)); return c; }
`),
// 13. La crosta: una risata tenuta dentro. A ogni battito le lastre si spaccano; quando la musica si ferma restano per aria
crosta: mondo({ SOLE: 'vec3(-.50,.55,-.66)', LONT: '120.', PASSI: '110', PASSO: '.62', OMBL: '7.', OMBN: '12', AOS: '.5' }, `
void prepara(){} vec2 pt(vec2 g){ return g+.5+.40*(vec2(h2(g),h2(g+77.))-.5)*2.; }
float m(vec3 p){ float su=uS.y*14.; if(p.y>4.2+su) return p.y-3.4-su; vec2 q=p.xz/5.4; vec2 b=floor(q); float d1=1e3; vec2 c1=vec2(0.),i1=b; for(int j=-1;j<=1;j++) for(int i=-1;i<=1;i++){ vec2 g=b+vec2(i,j),c=pt(g); float d=dot(q-c,q-c); if(d<d1){ d1=d; c1=c; i1=g; } }
  float ed=1e3; for(int j=-1;j<=1;j++) for(int i=-1;i<=1;i++){ if(i==0&&j==0) continue; vec2 c=pt(i1+vec2(i,j)); ed=min(ed,dot(.5*(c+c1)-q,normalize(c-c1))); } ed*=5.4; float dc=length(c1*5.4-uS.zw); float on=uS.x*exp(-dc*.012)*(.7+.6*h2(i1+5.)); float tr=.16*sin(uT*60.+h2(i1)*40.)*uS.x*(1.-uS.y); vec2 ti=(vec2(h2(i1+3.),h2(i1+8.))-.5)*(.10+.9*uS.y)*on; float y0=1.1*on+su*(.35+.65*h2(i1+13.))+tr+.25*vn(p.xz*1.3)+dot((q-c1)*5.4,ti); float w=.04+.62*on+.7*uS.y; float th=1.6+uS.y; float e=max(max(p.y-y0,y0-th-p.y),w-ed+.35*vn(p.xz*2.+p.y)-.17); gM=1.; gQ=vec3(ed-w,p.y-y0,h2(i1+21.)); float la=p.y+1.1+.25*sin(p.x*.9+uT*3.)*sin(p.z*.8-uT*2.); set(e,la,2.); return e; }
void mat(vec3 p,vec3 n,vec3 rd,float t,out vec3 ch,out vec3 sc,out vec3 ta,inout vec3 pv,out float fi,inout float lu){ if(gM>1.5){ float o=fb(p.xz*.55+vec2(0.,uT*.8)); gL=1.; ch=sc=mix(vec3(.870,.320,.130),vec3(.870,.800,.300),smoothstep(.30,.72,o)); ta=vec3(1.,0.,.6); fi=.2; return; }
  float o=fb(p.xz*.8+gQ.z*30.); ch=mix(vec3(.290,.350,.370),vec3(.530,.590,.600),o); ch=mix(ch,vec3(.460,.350,.390),gQ.z*.5); sc=mix(vec3(.070,.075,.075),vec3(.210,.140,.100),o); float ba=smoothstep(.0,-1.5,gQ.y); if(n.y<.5){ ch=mix(ch,vec3(.870,.320,.130),.25+.75*ba); sc=mix(vec3(.480,.100,.080),vec3(.870,.320,.130),ba); } float bo=smoothstep(.55,.0,gQ.x); sc=mix(sc,vec3(.480,.100,.080),bo*.7*smoothstep(-.4,.0,gQ.y)); ta=normalize(vec3(cos(gQ.z*20.),0.,sin(gQ.z*20.))); if(n.y<.5) ta=vec3(0.,1.,0.); fi=.18; }
void aria(inout vec3 c,vec3 p,vec3 rd,float t,vec3 n){ c=mix(c,vec3(.550,.620,.450),1.-exp(-t*t*.00022)); }
vec3 cielo(vec3 rd,out vec3 ta,out float fi){ fi=0.; ta=vec3(1.,.25*sin(rd.x*3.),0.); return mix(vec3(.870,.800,.300),vec3(.290,.330,.180),smoothstep(0.,.55,rd.y+.25*fb(rd.xz*vec2(2.,5.)))); }
`),
// 16. La gola dei profili: scogliere una dietro l'altra che si guardano; il cielo tra loro si stringe finche' si toccano
profili: mondo({ SOLE: 'vec3(-.20,.30,.93)', LONT: '330.', PASSI: '110', PASSO: '.55', T0: '.2', OMBL: '14.', OMBN: '8', AOS: '1.2' }, `
void prepara(){} float G(float x,float c,float s){ x=(x-c)/s; return exp(-x*x); } const float ZP=62.;
// quota -> quanto sporge: collo, mento, labbra, naso, fronte, capelli
const int NP=21; const vec2 PF[21]=vec2[21](vec2(-2.,-3.4),vec2(.2,-3.0),vec2(1.0,-1.2),vec2(1.5,.75),vec2(2.2,1.25),vec2(3.05,.62),vec2(3.75,1.22),vec2(4.18,.92),vec2(4.66,1.42),vec2(5.25,1.02),vec2(5.72,1.22),vec2(6.05,2.20),vec2(6.5,2.42),vec2(7.5,1.88),vec2(8.7,1.18),vec2(9.6,1.52),vec2(11.2,1.60),vec2(12.9,1.05),vec2(14.4,-.2),vec2(15.8,-2.6),vec2(17.,-6.5));
float prof(float y){ if(y<=PF[0].x) return PF[0].y; for(int i=0;i<NP-1;i++) if(y<PF[i+1].x){ float f=(y-PF[i].x)/(PF[i+1].x-PF[i].x); float m0=i>0?(PF[i+1].y-PF[i-1].y)/(PF[i+1].x-PF[i-1].x):0., m1=i<NP-2?(PF[i+2].y-PF[i].y)/(PF[i+2].x-PF[i].x):-4.; float h=PF[i+1].x-PF[i].x,f2=f*f,f3=f2*f; return (2.*f3-3.*f2+1.)*PF[i].y+(f3-2.*f2+f)*h*m0+(3.*f2-2.*f3)*PF[i+1].y+(f3-f2)*h*m1; } return PF[NP-1].y-(y-17.)*4.; }
float m(vec3 p){ float k=max(round(p.z/ZP),0.); float z=p.z-k*ZP; float sd=p.x>0.?1.:-1.; float S=2.35*(1.+.10*sin(k*2.3+sd)); float gap=uS.x+k*1.1; float fo=smoothstep(11.,1.,abs(z)); float st=.13*sin(p.y*2.6+.7*sin(p.z*.3)+sd)*(1.-fo*.55); float pr=prof(p.y/S-(sd>0.?.0:.45*(1.-uS.w)))*S; float fa=gap+3.05*S-pr; float bo=(fa+(1.-fo)*(5.+.5*pr)+st-abs(p.x))*.62; float d=max(bo,(abs(z)-13.)*.8); gM=1.; gQ=vec3(k,fo,sd); d=max(d,-1e3);
  float neb=p.y+.2-.6*sin(p.x*.18+uT*.6)*sin(p.z*.13-uT*.8); set(d,neb,2.); return d; }
void mat(vec3 p,vec3 n,vec3 rd,float t,out vec3 ch,out vec3 sc,out vec3 ta,inout vec3 pv,out float fi,inout float lu){ if(gM>1.5){ float g=exp(-abs(p.x)*.12); ch=mix(vec3(.100,.250,.280),vec3(.910,.770,.450),g); sc=mix(vec3(.060,.140,.200),vec3(.460,.450,.230),g*(.5+.5*sin(p.z*.7-uT*3.+p.x*.3))); ta=vec3(1.,0.,0.); fi=0.; return; }
  float s=smoothstep(7.,.5,abs(p.x)-uS.x)*.75+.25*fb(vec2(p.y*.5,p.x*.12+gQ.z*4.)); ch=mix(vec3(.880,.670,.520),vec3(.800,.560,.200),s*.6); sc=gQ.z>0.?mix(vec3(.060,.140,.200),vec3(.170,.300,.450),s):mix(vec3(.210,.140,.100),vec3(.570,.260,.130),s); float co=smoothstep(.35,.0,abs(dot(n,rd)))*smoothstep(.35,.75,gQ.y); sc=mix(sc,vec3(.910,.770,.450),co*.8); { float S=2.35,y=p.y/S; float dp=(prof(y+.05)-prof(y-.05))*10.; ta=normalize(vec3(-gQ.z*dp,1.,0.)); ta=mix(normalize(vec3(.3*gQ.z,.12*sin(p.z*.3),1.)),ta,smoothstep(.15,.6,gQ.y)); } fi=.10+.35*co; }
void aria(inout vec3 c,vec3 p,vec3 rd,float t,vec3 n){ c=mix(c,vec3(.880,.670,.520),1.-exp(-max(t-34.,0.)*.0125)); }
vec3 cielo(vec3 rd,out vec3 ta,out float fi){ fi=0.; float d=length(rd.xy-vec2(0.,.10)); ta=vec3(-rd.y+.10,rd.x,0.); vec3 c=mix(vec3(.910,.770,.450),vec3(.870,.320,.130),smoothstep(.05,.6,d+.1*fb(rd.xy*5.))); return mix(c,vec3(.460,.350,.390),smoothstep(.5,1.1,d)); }
`),
// Le setole: un pennello grande come un palazzo ci passa sopra e lascia il mondo a strisce
setole: mondo({ SOLE: 'vec3(-.66,.50,.30)', LONT: '170.', PASSI: '130', PASSO: '.62', T0: '.05', OMBL: '14.', OMBN: '20', AOS: '.35' }, `
void prepara(){} const float HS=15.;
vec3 tubo(float h){ int i=int(h*7.99); return i==0?vec3(.480,.100,.080):i==1?vec3(.800,.560,.200):i==2?vec3(.060,.140,.200):i==3?vec3(.880,.670,.520):i==4?vec3(.120,.270,.210):i==5?vec3(.930,.880,.760):i==6?vec3(.870,.320,.130):vec3(.460,.350,.390); }
float cumulo(vec2 q,out float hh){ vec2 c=floor(q/10.5); hh=h2(c+3.); if(hh<.22) return 0.; vec2 l=q-(c+.5)*10.5-(vec2(h2(c+9.),h2(c+17.))-.5)*3.5; float r=length(l)/(2.2+1.5*h2(c+5.)); return (2.4+2.2*hh)*exp(-r*r*1.1)*(1.+.16*sin(atan(l.y,l.x)*2.+r*5.))+.35*exp(-pow((r-1.6)/.3,2.)); }
float m(vec3 p){ float die=p.z-uS.x, in_=smoothstep(14.2,13.0,abs(p.x)); float pas=smoothstep(-1.4,2.,die)*in_; float hh; float cu=cumulo(p.xz,hh); float so=.42*abs(sin(p.x*2.73+.25*sin(p.z*.35)))+.26*vn(vec2(p.x*5.5,p.z*.22)); float h=mix(cu,so,pas)+(1.9+.6*sin(p.z*.9))*exp(-pow((abs(p.x)-14.)/1.15,2.))*smoothstep(-3.,1.,die)+1.9*exp(-pow((die+1.8)/1.5,2.))*in_*(.7+.5*sin(p.x*1.1+uT*3.)); float d=(p.y-h)*.6; gM=1.; gQ=vec3(pas,hh,cu);
  float bb=box(vec3(p.x,p.y-HS*.5,die-1.6),vec3(14.2,HS*.5,7.)); if(bb>1.) d=min(d,bb+.2); else { float k=clamp(1.-p.y/HS,0.,1.); vec2 b=vec2(p.x+.35*sin(p.y*.8+p.x)*k,die-6.2*k*k+.5*sin(p.x*.7+uT*9.)*k); vec2 i=clamp(round(b/1.25),vec2(-11.,-2.),vec2(11.,2.)); vec2 w=b-1.25*i-(vec2(h2(i),h2(i+50.))-.5)*.45*(1.-.0*k); float e=(length(w)-mix(.40,.16,k*k))*.62; e=max(e,1.7-length(p-uRo)); if(p.y<HS&&e<d){ d=e; gM=2.; gQ=vec3(i,k); } }
  float gh=box(vec3(p.x,p.y-HS-5.5,die),vec3(13.6,5.5,2.9))-.5+.12*sin(p.y*4.)*step(abs(p.y-HS-4.),1.6); set(d,gh,3.); float ma=(length(vec2(p.x*.36,die))-3.1+.02*(p.y-HS-11.))*.7; set(d,max(ma,HS+10.5-p.y),4.); return d; }
vec3 striscia(float x,float z){ float l=x/2.3+.5*sin(z*.06+x*.4)+.9*(vn(vec2(x*3.,z*.12))-.5); float i=floor(l); return mix(tubo(h1(i*1.7+4.)),tubo(h1(i*1.7+5.7)),smoothstep(.75,1.,fract(l)+.5*(vn(vec2(x*9.,z*.2))-.5))); }
void mat(vec3 p,vec3 n,vec3 rd,float t,out vec3 ch,out vec3 sc,out vec3 ta,inout vec3 pv,out float fi,inout float lu){ fi=.15; float v=uS.y; if(gM<1.5){ vec3 base=mix(vec3(.930,.880,.760),vec3(.720,.770,.630),fb(p.xz*.4)); vec3 a=mix(base,tubo(gQ.y*1.27-.27),smoothstep(.10,.34,gQ.z)); vec3 b=striscia(p.x,p.z); ch=mix(a,b,smoothstep(.35,.65,gQ.x)); sc=ch*vec3(.420,.380,.360)+vec3(.028,.030,.030); ta=gQ.x>.5?vec3(.06*sin(p.z*.4),0.,1.):vec3(1.,0.,.35+.5*sin(p.x*.3+p.z*.2)); if(gQ.x<.5&&gQ.z>.1) ta=cross(n,vec3(0.,1.,0.))+.001; return; }
  pv.z+=v*uDt; if(gM<2.5){ vec3 c=striscia(gQ.x*1.25,0.); float k=gQ.z; float s=h2(gQ.xy+7.); ch=mix(mix(vec3(.910,.770,.450),vec3(.620,.400,.140),s),c,smoothstep(.35,.62,k+.2*(s-.5))); sc=mix(vec3(.210,.140,.100),c*vec3(.380,.300,.280),smoothstep(.35,.62,k)); ta=vec3(0.,1.,-1.*k); fi=.4; return; }
  if(gM<3.5){ float o=.5+.5*sin(p.x*.5+p.y*.2); ch=mix(vec3(.720,.770,.630),vec3(.970,.940,.850),o); sc=mix(vec3(.060,.140,.200),vec3(.290,.350,.370),o); ta=vec3(1.,0.,0.); } else { ch=vec3(.480,.100,.080); sc=vec3(.250,.055,.055); ta=vec3(0.,1.,0.); } }
void aria(inout vec3 c,vec3 p,vec3 rd,float t,vec3 n){ c=mix(c,vec3(.720,.770,.630),1.-exp(-t*t*.00010)); }
vec3 cielo(vec3 rd,out vec3 ta,out float fi){ fi=0.; ta=vec3(1.,.4*sin(rd.x*3.),0.); return mix(vec3(.720,.770,.630),vec3(.100,.250,.280),smoothstep(0.,.8,rd.y+.3*fb(rd.xz*vec2(2.,4.)))); }
`),
// Uno comincia e gli altri seguono: file di lastre alte come case che si passano la caduta
domino: mondo({ SOLE: 'vec3(.74,.50,-.45)', LONT: '260.', PASSI: '120', PASSO: '.62', T0: '.1', OMBL: '20.', OMBN: '28', OMBK: '30.', AOS: '.5' }, `
void prepara(){} const float ST=2.1,PX=27.; float cv(float z,float k){ return 8.5*sin(z*.115+k*1.9)+2.5*sin(z*.23+k); }
float m(vec3 p){ gM=1.; gQ=p; if(p.y>8.) return p.y-7.2; float d=p.y; float k=round(p.x/PX); float best=0.; for(int s=0;s<2;s++){ float kk=k+(s==0?0.:(p.x-k*PX>0.?1.:-1.)); float x=p.x-kk*PX; float i0=round(p.z/ST); for(int j=-4;j<=1;j++){ float i=i0+float(j),z=i*ST; float c=cv(z,kk),sl=(cv(z+.1,kk)-c)*10.; vec2 tg=normalize(vec2(sl,1.)); vec2 q=vec2(x-c,p.z-z); if(abs(q.x)>10.) continue; vec3 lo=vec3(dot(q,vec2(tg.y,-tg.x)),p.y,dot(q,tg)); float w=uS.x-i+3.2*sin(kk*2.7)*step(.5,abs(kk))-2.*abs(kk); float an=1.16*smoothstep(0.,3.4,w)+.06*sin(clamp(w-3.4,0.,6.)*5.)*exp(-max(w-3.4,0.)); float ca=cos(an),sa=sin(an); lo.z-=.26; lo.yz=vec2(lo.y*ca+lo.z*sa,lo.z*ca-lo.y*sa); lo.z+=.26; float e=box(lo-vec3(0.,3.4,0.),vec3(2.3,3.4,.24))-.05; if(e<d){ d=e; gM=lo.z>0.?3.:2.; gQ=vec3(lo.xy,i+kk*40.); } } } return d; }
void mat(vec3 p,vec3 n,vec3 rd,float t,out vec3 ch,out vec3 sc,out vec3 ta,inout vec3 pv,out float fi,inout float lu){ fi=.16; if(gM<1.5){ float f=fb(p.xz*.1); ch=mix(vec3(.880,.670,.520),vec3(.900,.550,.500),f); sc=mix(vec3(.240,.170,.210),vec3(.460,.350,.390),f); ta=normalize(vec3((cv(p.z+.1,0.)-cv(p.z,0.))*10.,0.,1.)); return; }
  float h=h1(gQ.z*3.7); if(gM<2.5){ ch=mix(vec3(.170,.300,.450),vec3(.440,.580,.640),h); sc=vec3(.060,.140,.200); } else { ch=mix(vec3(.930,.880,.760),vec3(.910,.770,.450),h); sc=vec3(.290,.350,.370); } if(abs(gQ.x)>2.27||gQ.y>6.8){ ch=vec3(.970,.940,.850); sc=vec3(.290,.350,.370); } ta=vec3(0.,1.,0.)-n*n.y+.05; fi=.28; }
void aria(inout vec3 c,vec3 p,vec3 rd,float t,vec3 n){ c=mix(c,vec3(.910,.770,.450),1.-exp(-t*t*.00005)); }
vec3 cielo(vec3 rd,out vec3 ta,out float fi){ fi=0.; ta=vec3(1.,0.,0.); return mix(vec3(.910,.770,.450),vec3(.530,.590,.600),smoothstep(0.,.45,rd.y+.15*fb(rd.xz*3.))); }
`),
// Cento candele: la risata e' un soffio che le attraversa
candele: mondo({ TOLL: '.004', SOLE: 'vec3(-.40,.75,.52)', LONT: '120.', PASSI: '150', PASSO: '.62', T0: '.05', OMBL: '6.', OMBN: '10', AOS: '.5' }, `
void prepara(){} const float CC=4.4;
float m(vec3 p){ if(p.y>21.) return p.y-19.8; vec2 id=floor(p.xz/CC); vec2 q=p.xz-(id+.5)*CC; float h=h2(id+2.),k=h2(id+12.); vec2 of=(vec2(h2(id+21.),h2(id+33.))-.5)*1.7; if(abs(id.x)+abs(id.y)<.5){ h=k=.5; of=vec2(0.); } q-=of; float H=4.5+7.5*h*h+1.5*k, Rr=.46+.42*k; vec2 c=(id+.5)*CC; float dist=length(c-uS.yz)*(1.+.25*(k-.5)); float sp=uS.x-dist; float acc=1.-smoothstep(0.,1.2,sp); float ve=exp(-pow((sp-.2)/3.,2.))*1.0+.10*sin(uT*9.+h*40.)+.06*sin(uT*17.+k*30.); vec2 di=normalize(c-uS.yz+.01);
  float r=length(q),a=atan(q.y,q.x); float gocce=.10*sin(a*3.+h*20.)*sin(p.y*.8+k*9.)+.07*smoothstep(.55,.9,sin(a*5.+k*30.))*smoothstep(H-4.*k-1.,H-.3,p.y); float d=max(r-Rr-gocce-.22*smoothstep(2.5,0.,p.y),p.y-H-.12*sin(a*2.+h*9.))*.8; gM=1.; gQ=vec3(H-p.y,acc,h2(id+44.)); float pav=p.y-.25*sin(p.x*.7)*sin(p.z*.6); set(d,pav,2.); if(gM==2.) gQ=vec3(r,acc,0.);
  vec3 f=vec3(q.x,p.y-H-.12,q.y); set(d,cap(f,vec3(0.),vec3(0.,.42,0.),.05,.05),3.); float yy=max(f.y,0.); f.xz-=di*ve*(.10*yy*yy+.42*yy); float s=acc*(1.+.10*sin(uT*13.+k*20.)); if(s>.03){ float y=(f.y-.95*s)/s; float ry=.62*sqrt(max(y+.95,0.))*pow(clamp((2.0-y)/2.95,0.,1.),1.25); float g=max(length(f.xz)/s-ry,max(-y-.95,y-2.))*s*.5; if(g<d){ d=g; gM=4.; gQ=vec3(y,s,0.); } }
  if(sp>.8){ vec3 w=vec3(q.x,p.y-H-.4,q.y); float y2=max(w.y,0.); w.x+=(.34*sin(y2*1.1-uT*4.+h*9.)+.2*sin(y2*2.6-uT*6.))*min(y2*.5,1.); w.z+=.3*cos(y2*.9-uT*3.+k*9.)*min(y2*.5,1.); float lun=min(sp*.9,7.5); float g=max(length(w.xz)-.07-.045*y2*smoothstep(lun,lun*.4,y2),max(-w.y,w.y-lun))*.6; if(g<d){ d=g; gM=5.; gQ=vec3(y2/lun,0.,0.); } }
  vec2 bo=CC*.5-abs(p.xz-(id+.5)*CC); return min(d,min(bo.x,bo.y)+.55); }
void mat(vec3 p,vec3 n,vec3 rd,float t,out vec3 ch,out vec3 sc,out vec3 ta,inout vec3 pv,out float fi,inout float lu){ fi=.25; ta=vec3(0.,1.,0.); if(gM>4.5){ gL=.7; ch=mix(vec3(.720,.770,.630),vec3(.290,.350,.370),gQ.x); sc=ch*.8; fi=.5; return; } if(gM>3.5){ float y=gQ.x; float bo=1.-abs(dot(n,rd)); vec3 c=mix(vec3(0.170,0.300,0.450),mix(vec3(0.970,0.940,0.850),vec3(0.870,0.800,0.300),smoothstep(.15,.75,bo)),smoothstep(-.95,-.45,y)); c=mix(c,vec3(0.870,0.320,0.130),smoothstep(.55,1.5,y+.7*bo)); gL=1.; ch=sc=c; fi=1.; return; } if(gM>2.5){ ch=sc=vec3(.070,.075,.075); fi=1.; return; }
  if(gM>1.5){ float g=exp(-gQ.x*.55)*gQ.y; ch=vec3(.290,.330,.180); sc=mix(vec3(.070,.075,.075),vec3(.570,.260,.130),g); ta=vec3(1.,0.,.3); lu=.45; return; }
  float g=exp(-max(gQ.x,0.)*.62)*gQ.y, h=gQ.z; vec3 a=h<.25?vec3(.440,.580,.640):h<.5?vec3(.880,.670,.520):h<.75?vec3(.930,.880,.760):vec3(.550,.620,.450); ch=mix(a*vec3(.620,.700,.660),vec3(.910,.770,.450),g); sc=mix(a*vec3(.200,.260,.240)+vec3(.020,.030,.030),vec3(.870,.320,.130),g); lu=.75; if(gQ.x<.25&&n.y>.5&&gQ.y>.4) ch=sc=vec3(.910,.770,.450); }
void aria(inout vec3 c,vec3 p,vec3 rd,float t,vec3 n){ if(gM<3.5||gM>4.5) c=mix(c,vec3(.055,.130,.110),1.-exp(-t*t*.00055)); }
vec3 cielo(vec3 rd,out vec3 ta,out float fi){ fi=0.; ta=vec3(1.,.5*sin(rd.x*4.),0.); return mix(vec3(.100,.250,.280),vec3(.070,.075,.075),smoothstep(-.1,.6,rd.y+.25*fb(rd.xz*4.))); }
`),
// Natura morta: bottiglie grandi come torri, le ombre che girano come se i giorni corressero, e la tavola che si divide
tavola: mondo({ SOLE: 'vec3(cos(uS.x),.56,sin(uS.x))', LONT: '150.', PASSI: '110', PASSO: '.7', T0: '.05', OMBL: '26.', OMBN: '34', OMBK: '26.', AOS: '.5' }, `
void prepara(){} const float CT=8.4;
float giro(float r,float y,float h,float a,float b,float c,float e){ float k=clamp(y/h,0.,1.); return a*(1.-smoothstep(b,b+.16,k))+c*smoothstep(b,b+.16,k)+e; }
float m(vec3 p){ float sd=p.x-uS.w>0.?1.:-1.; float gp=uS.y; float bordo=(abs(p.x-uS.w+.5*sin(p.z*.21))-gp); p.x-=sd*gp; float d=max(p.y+.05*sin(p.x*1.1+2.*sin(p.z*.3)),-bordo-.0); gM=1.; gQ=vec3(bordo,0.,0.); if(gp>.02) d=max(d,-bordo); if(p.y>13.2) return p.y-12.6; vec2 id=floor(p.xz/CT),q=p.xz-(id+.5)*CT; float h=h2(id+1.),k=h2(id+7.),j=h2(id+13.); vec2 of=(vec2(k,j)-.5)*2.4; q-=of; float ox=(id.x+.5)*CT+of.x; bool c=abs(ox-uS.w)<3.1; float r=length(q); float e=1e3,mt=2.;
  if(!c){ if(h<.34){ float H=8.+4.4*k; float R=giro(r,p.y,H,1.75+.5*j,.46,.50,.0)+.16*smoothstep(H-.7,H-.5,p.y)+.12*sin(r); e=max(r-R,max(p.y-H,-p.y))*.72; } else if(h<.52){ e=length(vec3(q.x,p.y-1.75,q.y)*vec3(1.,1.06,1.))-1.8+.10*exp(-r*r*6.)*step(1.75,p.y); mt=3.; } else if(h<.70){ float R=2.6*sqrt(clamp((p.y+.35)/2.7,0.,1.)); float w=r-R; e=max(max(w,-(w+.24)),p.y-2.3)*.65; mt=4.; } else if(h<.88){ float H=4.6+2.*k; float R=1.5+.5*sin(p.y/H*3.6+.2)+.25*smoothstep(H-.8,H,p.y); float w=r-R; e=max(max(w,-(w+.22)-step(p.y,.4)*9.),max(p.y-H,-p.y))*.68; vec2 an=vec2(length(q)-2.15,p.y-H*.58); e=min(e,max(length(vec2(length(vec2(an.x,an.y)*vec2(1.,.62))-.85,q.y*.9+q.x*0.))-.16,1.6-q.x)); mt=5.; } else { float H=6.+3.*k; e=max(box2(q*R(j*2.),vec2(1.3,.9))-.05,max(p.y-H,-p.y)); mt=6.; } }
  if(e<d){ d=e; gM=mt; gQ=vec3(h2(id+19.),r,p.y); } vec2 bo=CT*.5-abs(p.xz-(id+.5)*CT); return min(d,min(bo.x,bo.y)+1.1); }
void mat(vec3 p,vec3 n,vec3 rd,float t,out vec3 ch,out vec3 sc,out vec3 ta,inout vec3 pv,out float fi,inout float lu){ fi=.22; if(gM<1.5){ if(gQ.x<.05){ ch=vec3(.870,.320,.130); sc=vec3(.480,.100,.080); ta=vec3(0.,1.,0.); fi=.6; return; } float f=fb(p.xz*.25); ch=mix(vec3(.930,.880,.760),vec3(.910,.770,.450),f); sc=mix(vec3(.290,.350,.370),vec3(.120,.270,.210),f); ta=normalize(vec3(-sole.x,0.,-sole.z)); fi=.06; return; }
  float h=gQ.x; ta=vec3(0.,1.,0.)-n*n.y+.02; if(gM<2.5){ ch=h<.3?vec3(.930,.880,.760):h<.55?vec3(.530,.590,.600):h<.8?vec3(.700,.450,.360):vec3(.170,.300,.450); } else if(gM<3.5){ ch=h<.6?vec3(.870,.320,.130):vec3(.800,.560,.200); ta=cross(n,vec3(.3,1.,.2)); } else if(gM<4.5){ ch=gQ.y<2.2&&n.y>.0?vec3(.480,.100,.080):vec3(.970,.940,.850); ta=vec3(-n.z,0.,n.x)+.01; } else if(gM<5.5) ch=h<.5?vec3(.880,.670,.520):vec3(.570,.260,.130); else ch=h<.5?vec3(.290,.330,.180):vec3(.620,.400,.140); sc=ch*vec3(.300,.320,.340)+vec3(.025,.026,.026); }
void aria(inout vec3 c,vec3 p,vec3 rd,float t,vec3 n){ if(p.y>-1.) c=mix(c,vec3(.910,.770,.450),1.-exp(-t*t*.00010)); else c=mix(c,vec3(.250,.055,.055),clamp(-p.y*.06,0.,1.)); }
vec3 cielo(vec3 rd,out vec3 ta,out float fi){ fi=0.; ta=vec3(1.,.2,0.); if(rd.y<-.03) return mix(vec3(.480,.100,.080),vec3(.250,.055,.055),smoothstep(-.2,-1.,rd.y)); return mix(vec3(.910,.770,.450),vec3(.100,.250,.280),smoothstep(0.,.5,rd.y+.2*fb(rd.xz*3.))); }
`),
// Le campane: bronzi enormi che dondolano fuori fase, e noi sotto
campane: mondo({ SOLE: 'vec3(-.70,.10,-.60)', LONT: '210.', PASSI: '120', PASSO: '.72', T0: '.05', OMBL: '14.', OMBN: '16', AOS: '.6' }, `
void prepara(){} const float XC=15.,ZC=14.,YC=20.;
float m(vec3 p){ float d=1e3; gM=0.; float ky=clamp(round(p.y/YC),-1.,3.); float kz=round((p.z)/ZC); float ox=mod(ky,2.)*7.5; vec3 b0=vec3(0.,p.y-ky*YC-8.,p.z-kz*ZC); for(int s=0;s<2;s++){ float kx=floor((p.x-ox)/XC-.0)+float(s); vec3 q=b0; q.x=p.x-ox-kx*XC; set(d,length(q.xy)-.42,3.); float fa=kx*.55+kz*.8+ky*1.3; float th=uS.y*sin(uS.x*PI+fa),t2=uS.y*1.18*sin(uS.x*PI+fa-.75); vec3 c=q; c.xy=c.xy*R(-t2); q.xy=q.xy*R(-th); 
  float y=(q.y+8.2)/7.4; float r=length(q.xz); float yy=clamp(y,0.,1.); float Rb=7.4*(.285+.085*(1.-yy)+.20*exp(-yy*5.5)-.30*pow(smoothstep(.68,1.02,yy),2.2))+.09*sin(yy*90.)*(step(abs(yy-.16),.05)+step(abs(yy-.66),.05)); float w=r-Rb; float e=max(max(w,-(w+.42)-step(.93,y)*9.),max(-y,y-1.)*7.4)*.62; if(e<d){ d=e; gM=w>-.2?1.:2.; gQ=vec3(yy,atan(q.z,q.x),h2(vec2(kx+ky*3.,kz))); } set(d,cap(c,vec3(0.,-1.5,0.),vec3(0.,-7.9,0.),.13,.24),4.); set(d,(length(c-vec3(0.,-8.2,0.))-.82)*.9,4.); set(d,box(q-vec3(0.,.1,0.),vec3(1.1,.75,1.)),3.); } vec2 bo=vec2(ZC,YC)*.5-abs(b0.zy+vec2(0.,8.)); return min(d,min(bo.x,bo.y)+2.2); }
void mat(vec3 p,vec3 n,vec3 rd,float t,out vec3 ch,out vec3 sc,out vec3 ta,inout vec3 pv,out float fi,inout float lu){ fi=.22; float bo=pow(1.-abs(dot(n,rd)),3.); if(gM>3.5){ ch=vec3(.930,.880,.760); sc=vec3(.570,.260,.130); ta=vec3(0.,1.,0.); fi=.8; return; } if(gM>2.5){ ch=vec3(.870,.320,.130); sc=vec3(.250,.055,.055); ta=vec3(0.,0.,1.); fi=.6; return; }
  bool pa=gQ.z>.62; float f=vn(vec2(gQ.y*3.,gQ.x*9.)); if(gM<1.5){ ch=pa?mix(vec3(.550,.620,.450),vec3(.720,.770,.630),f):mix(vec3(.620,.400,.140),vec3(.910,.770,.450),f); sc=pa?mix(vec3(.055,.130,.110),vec3(.120,.270,.210),f):mix(vec3(.070,.075,.075),vec3(.210,.140,.100),f); sc=mix(sc,vec3(.440,.580,.640),bo*.6); } else { ch=mix(vec3(.710,.340,.220),vec3(.880,.670,.520),f); sc=mix(vec3(.070,.075,.075),vec3(.480,.100,.080),smoothstep(1.,.0,gQ.x)*(.6+.4*f)); } if(gQ.x<.03) { ch=vec3(.970,.940,.850); sc=vec3(.620,.400,.140); } ta=cross(n,normalize(cross(vec3(0.,1.,0.),n)+.001)); ta=vec3(-n.z,.0,n.x)+.01; }
void aria(inout vec3 c,vec3 p,vec3 rd,float t,vec3 n){ c=mix(c,vec3(.720,.770,.630),1.-exp(-t*t*.00055)); }
vec3 cielo(vec3 rd,out vec3 ta,out float fi){ fi=0.; vec2 q=rd.xz/(abs(rd.y)+.35); float f=fb(q*1.1+vec2(uT*.2,0.)+.8*vn(q*.8)); ta=vec3(1.,0.,1.2*sin(q.x*3.)); vec3 c=mix(vec3(.530,.590,.600),vec3(.720,.770,.630),smoothstep(.7,-.2,rd.y)); return mix(c,vec3(.970,.940,.850),smoothstep(.56,.74,f)); }
`),
// Domenica: un lido intero che si apre e si chiude a tempo, visto da un'altalena
domenica: mondo({ SOLE: 'vec3(.62,.42,.40)', LONT: '260.', PASSI: '120', PASSO: '.7', T0: '.1', OMBL: '16.', OMBN: '20', AOS: '.4' }, `
void prepara(){} const float CU=6.6; float riva(float z){ return 3.*sin(z*.06)+1.4*sin(z*.17+1.)+2.6*sin(uT*2.0+z*.03); }
float m(vec3 p){ float mare=p.x-riva(p.z); float on=.40*sin(p.x*.55+uT*3.+.8*sin(p.z*.2))*smoothstep(0.,-14.,mare)+.22*sin(p.z*.9+p.x*.5-uT*4.)*smoothstep(0.,-14.,mare); float su=mare>0.?.10*mare*exp(-mare*.10)+.12*vn(p.xz*1.4):on; float d=(p.y-su)*.85; gM=1.; gQ=vec3(mare,0.,0.); if(p.x<7.) return min(d,length(vec2(max(9.-p.x,0.),max(p.y-6.5,0.)))+.4); if(p.y>7.2) return p.y-6.; vec2 id=floor(p.xz/CU),q=p.xz-(id+.5)*CU; float h=h2(id+3.); float w=uS.x-length((id+.5)*CU-uS.zw)*.045; float o=mix(.10,1.,smoothstep(-.85,-.35,sin(w*PI+h*.5))); float sl=mix(5.,.40,o),Rg=mix(.55,2.95,sqrt(o)); float a=atan(q.y,q.x); float a8=mod(a+PI/8.,PI/4.)-PI/8.; float r=length(q)*cos(a8)/cos(PI/8.)*.97; vec2 k=vec2(r,p.y-4.9); float e=max(abs((k.y+k.x*sl)/sqrt(1.+sl*sl))-.05,(r-Rg)*(sl>1.?.35:.9)); e=max(e,-(p.y-.6)); set(d,e*.8,2.); if(gM==2.) gQ=vec3(a,h,r/Rg); set(d,cap(vec3(q.x,p.y,q.y),vec3(0.),vec3(0.,5.2,0.),.09,.09),3.);
  vec3 l=vec3(abs(q.x)-1.5,p.y-.75,q.y-.3); float s=box(l,vec3(.62,.12,1.5)); vec3 l2=l-vec3(0.,.5,-1.75); l2.yz=l2.yz*R(.7); s=min(s,box(l2,vec3(.62,.62,.10))); set(d,s,4.); if(gM==4.) gQ=vec3(h2(id+31.),0.,0.); vec2 bo=CU*.5-abs(q); return min(d,min(bo.x,bo.y)+.8); }
void mat(vec3 p,vec3 n,vec3 rd,float t,out vec3 ch,out vec3 sc,out vec3 ta,inout vec3 pv,out float fi,inout float lu){ fi=.12; if(gM<1.5){ float s=gQ.x; if(s>0.){ float f=fb(p.xz*.3); ch=mix(vec3(.910,.770,.450),vec3(.880,.670,.520),f); sc=mix(vec3(.120,.270,.210),vec3(.290,.350,.370),f); float ba=smoothstep(2.6,.2,s); ch=mix(ch,vec3(.700,.450,.360),ba); ta=vec3(.3,0.,1.); return; }
   float f=vn(p.xz*vec2(.7,.35)+vec2(uT*.8,0.)); float pr=smoothstep(0.,-46.,s); ch=mix(vec3(.550,.620,.450),vec3(.100,.250,.280),pr); sc=mix(vec3(.100,.250,.280),vec3(.060,.140,.200),pr); float sc2=smoothstep(.60,.80,.62*f+.38*vn(p.xz*vec2(.32,.09)+vec2(uT*.5,0.))+.35*exp(s*.5)+.5*smoothstep(.80,1.,sin(s*.55-uT*2.4+2.*vn(p.xz*.2)))*exp(s*.05)); ch=mix(ch,vec3(.970,.940,.850),sc2); sc=mix(sc,vec3(.530,.590,.600),sc2); ta=vec3(.25*sin(p.z*.3),0.,1.); return; }
  if(gM>3.5){ ch=gQ.x<.5?vec3(.930,.880,.760):vec3(.570,.260,.130); sc=ch*vec3(.360,.380,.400); ta=vec3(0.,0.,1.); fi=.5; return; } if(gM>2.5){ ch=vec3(.930,.880,.760); sc=vec3(.290,.350,.370); ta=vec3(0.,1.,0.); fi=.7; return; }
  float se=floor(gQ.x/(PI/4.)+.5); bool x=mod(se,2.)<.5; vec3 a=gQ.y<.4?vec3(.480,.100,.080):gQ.y<.65?vec3(.800,.560,.200):gQ.y<.85?vec3(.060,.140,.200):vec3(.870,.320,.130); ch=x?a:vec3(.930,.880,.760); if(gQ.z>.86) ch=a; sc=ch*vec3(.420,.340,.340)+vec3(.028,.030,.030); if(n.y<0.) sc=mix(sc,ch*vec3(1.000,.800,.620),.5); ta=normalize(vec3(cos(gQ.x),-.4,sin(gQ.x))); fi=.34; }
void aria(inout vec3 c,vec3 p,vec3 rd,float t,vec3 n){ c=mix(c,vec3(.870,.800,.300),1.-exp(-t*t*.00003)); }
vec3 cielo(vec3 rd,out vec3 ta,out float fi){ fi=0.; ta=vec3(1.,.1,0.); return mix(vec3(.870,.800,.300),vec3(.550,.620,.450),smoothstep(0.,.5,rd.y+.2*fb(rd.xz*vec2(2.,5.)))); }
`),
// E buona notte: ogni finestra ha dentro un mondo ancora vivo; poi le luci si spengono, una alla volta
finestre: mondo({ SOLE: 'vec3(-.55,.62,-.55)', LONT: '240.', PASSI: '110', PASSO: '.7', T0: '.02', EPS: '.0015', OMBL: '4.', OMBN: '14', OMBK: '18.', AOS: '.3' }, `
void prepara(){} const vec2 CW=vec2(5.4,7.2); float curva(float x){ return -.010*x*x*uS.z; }
float acceso(vec2 id){ float r=length((id+.0)*vec2(.8,1.))+.9*h2(id+61.); if(abs(id.x)+abs(id.y)<.5) return uS.w; return smoothstep(uS.y+.35,uS.y-.35,r); }
float m(vec3 p){ float z=p.z-curva(p.x); vec2 id=floor(p.xy/CW+.5),q=p.xy-id*CW; float ap=q.y>1.1?length(vec2(q.x,q.y-1.1))-1.35:max(abs(q.x)-1.35,-q.y-2.1); float corn=.16*smoothstep(.30,.24,abs(ap-.28)); float marc=.34*smoothstep(.30,.22,abs(q.y+2.95)); float muro=-z-corn-marc-.03*vn(p.xy*3.); float d=max(muro,-ap); d=max(d,-z-.0-3.*step(ap,0.)*0.); float ve=-(z-.75); d=ap<.0?min(max(muro,-ap),ve):min(d,1e3); gM=1.; if(ap<0.&&ve<=max(muro,-ap)+.001) gM=2.; gQ=vec3(ap,0.,0.);
  float cr=max(min(abs(q.x)-.05,abs(q.y-.25)-.05),max(abs(z-.62)-.06,ap)); set(d,cr,3.);
  float h=h2(id+7.); float on=acceso(id); float an=mix(2.95,.22+.55*(.5+.5*sin(uS.x*PI+h*6.3)),on); vec3 s=vec3(abs(q.x)-1.42,q.y+.45,z+.14); float ca=cos(an),sa=sin(an); float sh=box(vec3(s.x*ca-s.z*sa-.68,s.y,s.x*sa+s.z*ca),vec3(.66,1.66,.05))+.02*sin(p.y*16.); if(abs(id.x)+abs(id.y)<.5&&uS.z<.02) sh=1e3; set(d,sh*.85,4.); if(gM==4.) gQ=vec3(h,on,0.); gP=vec3(q,z); vec2 bo=CW*.5-abs(q); return z<-3.2?min(d,-z-2.):min(d,min(bo.x,bo.y)+.4); }
void mat(vec3 p,vec3 n,vec3 rd,float t,out vec3 ch,out vec3 sc,out vec3 ta,inout vec3 pv,out float fi,inout float lu){ vec2 id=floor(p.xy/CW+.5),q=p.xy-id*CW; float ac=acceso(id); float i=floor(h2(id+23.)*15.999); if(abs(id.x)+abs(id.y)<.5) i=4.; vec2 c=vec2(mod(i,4.),floor(i/4.)); 
  if(gM>1.5&&gM<2.5){ vec2 u=clamp((q+rd.xy/max(rd.z,.2)*.5-vec2(0.,.2))/4.9+.5,.02,.98); float e=.006; vec3 k=textureLod(uAt,(c+u)/4.,0.).rgb; float lx=dot(textureLod(uAt,(c+clamp(u+vec2(e*3.,0.),.02,.98))/4.,0.).rgb-k,vec3(1.)),ly=dot(textureLod(uAt,(c+clamp(u+vec2(0.,e*3.),.02,.98))/4.,0.).rgb-k,vec3(1.)); ch=sc=mix(vec3(.070,.075,.075)+.10*vec3(.170,.300,.450)*smoothstep(.2,1.,u.x+u.y-.5),min(pow(k,vec3(.80))*1.15+.04,1.),ac); ta=vec3(-ly,lx,0.)+.0005; fi=.55; gL=1.; return; }
  vec3 al=pow(textureLod(uAt,(c+.5)/4.,4.).rgb,vec3(.7)); float piano=h1(id.y*1.3+2.); vec3 in_=mix(vec3(0.710,0.340,0.220),vec3(0.570,0.260,0.130),piano); if(gM<1.5){ ch=mix(in_,vec3(0.800,0.560,0.200),.35); sc=mix(vec3(.17,.12,.13),vec3(0.060,0.140,0.200),piano*.8); float gl=exp(-max(gQ.x,0.)*1.1)*ac; sc=mix(sc,(al*.8+vec3(.910,.770,.450)*.4),gl*.75); ch=mix(ch,al*.6+vec3(.910,.770,.450)*.5,gl*.7); lu=.55; ta=vec3(1.,.15*sin(p.x*2.),0.); fi=.10+.4*smoothstep(.6,.2,abs(gQ.x-.28)); return; }
  if(gM<3.5){ ch=mix(vec3(.290,.350,.370),vec3(.910,.770,.450),ac*.4); sc=vec3(.070,.075,.075); ta=vec3(0.,1.,0.); fi=.8; return; } ch=gQ.x<.5?vec3(.120,.270,.210):vec3(.480,.100,.080); ch=mix(ch,vec3(.530,.590,.600),.25); sc=ch*vec3(.260,.300,.320); sc=mix(sc,al*.55+vec3(.360,.220,.060),.45*gQ.y); lu=.6; ta=vec3(1.,0.,0.); fi=.5; }
void aria(inout vec3 c,vec3 p,vec3 rd,float t,vec3 n){ c=mix(c,vec3(.060,.140,.200),1.-exp(-t*t*.00016)); }
vec3 cielo(vec3 rd,out vec3 ta,out float fi){ fi=0.; ta=vec3(1.,0.,0.); return vec3(.060,.140,.200); }
`),
};
