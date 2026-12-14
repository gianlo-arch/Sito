#version 300 es
// MY ACHILLES' HEEL — mondo raymarchato
// 0 piazza metafisica · 1 colosseo quadrato · 2 arena del circo · 3 mare di Amarcord
// 4 architettura frattale (assolo) · 5 manichini · 6 finale notturno
precision highp float;
uniform vec2 uRes;
uniform float uTime, uLocal;
uniform int uScene;
uniform vec3 uRo, uTa;
uniform float uRoll, uFov;
uniform float uKick, uPulse, uRms, uBeat, uBass;
uniform float uNight, uCrack, uGold, uBend, uGrass, uLights, uSpots, uShip;
uniform vec3 uSunDir, uSunCol, uAmb, uSkyTop, uSkyHor, uFogCol;
uniform float uFogDen;
uniform float uFT[4];
uniform float uFS[4];
out vec4 fragColor;

#define PI 3.14159265
vec3 gGlow;

float hash11(float p){p=fract(p*.1031);p*=p+33.33;p*=p+p;return fract(p);}
float hash21(vec2 p){vec3 p3=fract(vec3(p.xyx)*.1031);p3+=dot(p3,p3.yzx+33.33);return fract((p3.x+p3.y)*p3.z);}
float hash31(vec3 p3){p3=fract(p3*.1031);p3+=dot(p3,p3.zyx+31.32);return fract((p3.x+p3.y)*p3.z);}
vec3 hash33(vec3 p3){p3=fract(p3*vec3(.1031,.1030,.0973));p3+=dot(p3,p3.yxz+33.33);return fract((p3.xxy+p3.yxx)*p3.zyx);}
float noise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
  return mix(mix(hash21(i),hash21(i+vec2(1,0)),f.x),mix(hash21(i+vec2(0,1)),hash21(i+vec2(1,1)),f.x),f.y);}
float noise3(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
  float a=mix(mix(hash31(i),hash31(i+vec3(1,0,0)),f.x),mix(hash31(i+vec3(0,1,0)),hash31(i+vec3(1,1,0)),f.x),f.y);
  float b=mix(mix(hash31(i+vec3(0,0,1)),hash31(i+vec3(1,0,1)),f.x),mix(hash31(i+vec3(0,1,1)),hash31(i+vec3(1,1,1)),f.x),f.y);
  return mix(a,b,f.z);}
mat2 rot(float a){float c=cos(a),s=sin(a);return mat2(c,-s,s,c);}

float sdBox(vec3 p,vec3 b){vec3 q=abs(p)-b;return length(max(q,0.))+min(max(q.x,max(q.y,q.z)),0.);}
float sdBox2(vec2 p,vec2 b){vec2 q=abs(p)-b;return length(max(q,0.))+min(max(q.x,q.y),0.);}
float sdCyl(vec3 p,float r,float h){vec2 d=abs(vec2(length(p.xz),p.y))-vec2(r,h);return min(max(d.x,d.y),0.)+length(max(d,0.));}
float sdCapsule(vec3 p,float h,float r){p.y-=clamp(p.y,0.,h);return length(p)-r;}
float sdEll(vec3 p,vec3 r){float k0=length(p/r);float k1=length(p/(r*r));return k0*(k0-1.)/k1;}
// apertura ad arco a tutto sesto (2D): semilarghezza w, imposta h
float sdArch2(vec2 p,float w,float h){
  float b=sdBox2(p-vec2(0.,h*.5),vec2(w,h*.5));
  float c=length(p-vec2(0.,h))-w;
  return min(b,c);
}
vec2 opU(vec2 a,vec2 b){return a.x<b.x?a:b;}

// ------------------------------------------------------------------ oggetti
vec2 mannequin(vec3 p,vec3 o,float s){
  vec3 q=(p-o)/s;
  float base=sdBox(q-vec3(0.,.3,0.),vec3(1.3,.3,1.3));
  float body=sdCyl(q-vec3(0.,3.4,0.),.95-.08*q.y,3.);
  float ang=atan(q.z,q.x);
  body+=.035*smoothstep(.3,1.,sin(ang*14.))*step(q.y,6.3);
  float torso=sdEll(q-vec3(0.,7.,0.),vec3(1.35,1.25,.85));
  float neck=sdCyl(q-vec3(0.,8.45,0.),.32,.5);
  float head=sdEll(q-vec3(0.,9.65,.05),vec3(.78,1.02,.84));
  float d=min(min(min(base,body),torso),min(neck,head));
  return vec2(d*s*.85,5.);
}
float goldHead(vec3 p,vec3 c,float s){
  vec3 q=(p-c)/s;
  q.xz*=rot(uTime*.35);
  float h=sdEll(q,vec3(1.,1.32,1.08));
  h=min(h,sdEll(q-vec3(0.,-.15,.95),vec3(.18,.32,.2)));          // naso
  float neck=sdCyl(q-vec3(0.,-1.5,-.1),.48,.5);
  return min(h,neck)*s;
}

vec2 mPiazza(vec3 p){
  vec2 res=vec2(p.y,1.);
  // portico a sinistra (infinito verso l'orizzonte)
  float b=sdBox(p-vec3(-12.,4.75,-60.),vec3(4.,4.75,170.));
  vec3 a=p; a.z=mod(a.z,4.5)-2.25;
  float arch=max(sdArch2(vec2(a.z,a.y),1.5,3.2),abs(p.x+8.6)-1.);
  float corr=sdBox(p-vec3(-10.,2.35,-60.),vec3(1.6,2.35,169.));
  float win=sdBox(vec3(p.x+8.,p.y-7.,a.z),vec3(.4,.85,.5));
  b=max(b,-min(min(arch,corr),win));
  b=min(b,sdBox(p-vec3(-11.8,9.6,-60.),vec3(4.4,.22,170.3)));
  res=opU(res,vec2(b,2.));
  // palazzo scuro a destra
  float r=sdBox(p-vec3(17.,8.,-20.),vec3(6.,8.,26.));
  vec3 ra=p; ra.z=mod(ra.z,6.)-3.;
  r=max(r,-max(sdArch2(vec2(ra.z,ra.y),1.7,4.),abs(p.x-11.)-.7));
  res=opU(res,vec2(r,3.));
  // torre rossa a tamburi
  vec3 tp=p-vec3(26.,0.,115.);
  float tw=1e5; float rr=5.; float y0=0.;
  for(int i=0;i<5;i++){
    float hh=3.5-float(i)*.4;
    tw=min(tw,sdCyl(tp-vec3(0.,y0+hh,0.),rr,hh));
    tw=min(tw,sdCyl(tp-vec3(0.,y0+2.*hh,0.),rr+.45,.22));
    y0+=2.*hh; rr*=.78;
  }
  res=opU(res,vec2(tw,4.));
  // muro di fondo, ciminiera, treno
  float wl=sdBox(p-vec3(10.,1.1,175.),vec3(90.,1.1,1.));
  wl=min(wl,sdCyl(p-vec3(-28.,10.,185.),1.,10.));
  float tx=mod(uTime*5.,180.)-80.;
  wl=min(wl,sdBox(p-vec3(tx,2.8,173.5),vec3(5.,.7,.7)));
  wl=min(wl,sdBox(p-vec3(tx-4.,3.8,173.5),vec3(.5,.6,.5)));
  res=opU(res,vec2(wl,4.));
  // piedistallo con busto
  vec3 sp=p-vec3(3.,0.,26.);
  float ped=sdBox(sp-vec3(0.,1.6,0.),vec3(1.,1.6,1.));
  ped=min(ped,sdBox(sp-vec3(0.,3.3,0.),vec3(1.2,.12,1.2)));
  res=opU(res,vec2(ped,2.));
  if(uScene!=5){
    float bust=sdEll(sp-vec3(0.,5.5,0.),vec3(.55,.8,.6));
    bust=min(bust,sdCapsule(sp-vec3(0.,3.4,0.),1.1,.55));
    res=opU(res,vec2(bust,5.));
  }
  if(uScene==5){
    res=opU(res,mannequin(p,vec3(-1.5,0.,12.),1.15));
    res=opU(res,mannequin(p,vec3(4.5,0.,19.),.95));
  }
  if(uScene==6){
    vec3 cp=p-vec3(0.,0.,40.);
    float col=sdCyl(cp-vec3(0.,2.,0.),1.3,2.);
    res=opU(res,vec2(col,2.));
    res=opU(res,vec2(goldHead(p,vec3(0.,7.4,40.),1.8),6.));
  }
  return res;
}

vec2 mPalazzo(vec3 p){
  if(uBend>0.){
    p.x+=sin(p.y*.09+uTime*1.3)*uBend*3.5;
    p.z+=cos(p.y*.07+uTime)*uBend*2.5;
  }
  vec2 res=vec2(p.y,1.);
  float pod=sdBox(p-vec3(0.,.5,0.),vec3(21.,.5,21.));
  pod=min(pod,sdBox(p-vec3(0.,1.25,0.),vec3(19.,.25,19.)));
  pod=min(pod,sdBox(p-vec3(0.,1.75,0.),vec3(17.,.25,17.)));
  res=opU(res,vec2(pod,2.));
  vec3 q=p-vec3(0.,12.,0.);
  float outer=sdBox(q,vec3(13.5,10.,13.5));
  float inner=sdBox(q,vec3(11.,9.55,11.));
  float cx=mod(q.x+1.5,3.)-1.5;
  float cz=mod(q.z+1.5,3.)-1.5;
  float cy=mod(q.y+10.,3.3333)-.2;
  float aX=sdArch2(vec2(cx,cy),.95,1.75);
  float aZ=sdArch2(vec2(cz,cy),.95,1.75);
  float holes=min(max(aX,abs(q.z)-14.),max(aZ,abs(q.x)-14.));
  float shell=max(max(outer,-inner),-holes);
  float slabs=max(inner+.01,abs(mod(q.y+10.,3.3333)-.1)-.12);
  shell=min(shell,slabs);
  shell=min(shell,sdBox(q-vec3(0.,10.25,0.),vec3(13.8,.3,13.8)));
  res=opU(res,vec2(shell,2.));
  // statue sul podio
  vec3 s=p; s.xz=abs(s.xz)-vec2(16.,16.);
  float st=sdBox(s-vec3(0.,2.8,0.),vec3(.8,.8,.8));
  st=min(st,sdCapsule(s-vec3(0.,3.6,0.),2.6,.45));
  st=min(st,length(s-vec3(0.,6.8,0.))-.4);
  res=opU(res,vec2(st,5.));
  return res;
}

vec2 mCirco(vec3 p){
  vec2 res=vec2(p.y,1.);
  float N=18.; float sec=2.*PI/N;
  float r=length(p.xz); float a=atan(p.z,p.x);
  float ai=floor(a/sec+.5); float an=a-ai*sec;
  vec3 lp=vec3(r*cos(an)-24.,p.y,r*sin(an));
  float wall=sdBox(lp-vec3(0.,5.5,0.),vec3(1.,5.5,4.3));
  float arch=max(sdArch2(vec2(lp.z,lp.y),2.5,4.2),abs(lp.x)-2.);
  wall=max(wall,-arch);
  wall=min(wall,sdBox(lp-vec3(0.,11.3,0.),vec3(1.4,.3,4.4)));
  res=opU(res,vec2(wall,2.));
  float col=sdCyl(p-vec3(0.,2.,0.),1.8,2.);
  col=min(col,sdCyl(p-vec3(0.,4.15,0.),2.2,.15));
  res=opU(res,vec2(col,2.));
  res=opU(res,vec2(goldHead(p,vec3(0.,9.6,0.),2.6),6.));
  // palo centrale delle luminarie
  res=opU(res,vec2(sdCyl(p-vec3(0.,22.,0.),.18,6.),3.));
  return res;
}

float seaH(vec2 xz){
  float t=uTime;
  float h=.55*sin(xz.x*.14+t*.7+sin(xz.y*.09));
  h+=.32*sin(xz.y*.21-t*1.05+xz.x*.05);
  h+=.12*sin((xz.x+xz.y)*.55+t*1.6);
  return h*.9;
}
vec3 shipPos(){return vec3(80.-uShip*5.,0.,95.);}
vec2 mMare(vec3 p){
  vec2 res=vec2((p.y-seaH(p.xz))*.55,7.);
  vec3 s=p-shipPos();
  float hull=sdBox(s-vec3(0.,2.5,0.),vec3(30.,3.2,4.2));
  hull=max(hull,dot(s-vec3(-30.,0.,0.),normalize(vec3(-1.,-.45,0.))));
  float sup=sdBox(s-vec3(3.,7.,0.),vec3(22.,1.4,3.4));
  sup=min(sup,sdBox(s-vec3(5.,9.6,0.),vec3(16.,1.2,3.)));
  sup=min(sup,sdBox(s-vec3(7.,12.,0.),vec3(10.,1.2,2.6)));
  sup=min(sup,sdCyl(s-vec3(-1.,16.,0.),1.8,3.5));
  sup=min(sup,sdCyl(s-vec3(10.,16.,0.),1.8,3.5));
  sup=min(sup,sdCapsule(s-vec3(-22.,5.,0.),17.,.12));
  sup=min(sup,sdCapsule(s-vec3(25.,5.,0.),15.,.12));
  res=opU(res,vec2(min(hull,sup),8.));
  // rocchi di colonna nel mare ("salt and stone")
  vec3 c=p; c.x=mod(c.x+18.,36.)-18.;
  float cl=sdCyl(c-vec3(0.,1.,22.),1.6,6.+2.*hash11(floor((p.x+18.)/36.)));
  cl=min(cl,sdBox(c-vec3(0.,7.5,22.),vec3(2.1,.35,2.1)));
  res=opU(res,vec2(cl,2.));
  return res;
}

vec3 asPal(float k){
  int i=int(mod(k,4.));
  if(i==0) return vec3(1.,.78,.4);
  if(i==1) return vec3(1.,.25,.18);
  if(i==2) return vec3(.3,.9,.8);
  return vec3(.95,.92,.85);
}
vec2 mAssolo(vec3 p){
  vec3 q=p;
  q.xy*=rot(q.z*.025+uTime*.07);
  vec3 c=q; c.z=mod(c.z,9.)-4.5;
  vec3 f=c;
  for(int i=0;i<3;i++){
    f=abs(f)-vec3(3.4,2.8,1.9);
    f.xy*=rot(.38);
    f.xz*=rot(.22+.12*uBass);
  }
  float beams=min(sdBox(f,vec3(4.5,.16,.16)),sdBox(f,vec3(.16,4.5,.16)));
  beams=min(beams,sdBox(f,vec3(.16,.16,4.5)));
  // portali ad arco attorno al corridoio
  float fr=sdBox(vec3(c.xy,c.z),vec3(6.,5.,.45));
  fr=max(fr,-sdArch2(vec2(c.x,c.y+5.),3.,5.));
  float d=min(beams,fr);
  d=max(d,-sdBox2(q.xy,vec2(1.8,1.8)));
  return vec2(d,10.);
}

vec2 map(vec3 p){
  if(uScene==1) return mPalazzo(p);
  if(uScene==2) return mCirco(p);
  if(uScene==3) return mMare(p);
  if(uScene==4) return mAssolo(p);
  return mPiazza(p);
}

// ------------------------------------------------------------------ luci
vec3 bulbs(vec3 p){
  if(uLights<=0.) return vec3(0.);
  float d=1e5, id=0.;
  if(uScene==2){
    float N=18.; float sec=2.*PI/N;
    float r=length(p.xz); float a=atan(p.z,p.x);
    float ai=floor(a/sec+.5); float an=a-ai*sec;
    vec3 lp=vec3(r*cos(an),p.y,r*sin(an));
    float rk=clamp(floor(r/1.7+.5)*1.7,1.7,23.8);
    float yk=mix(27.,11.8,rk/23.8)-1.5*sin(PI*rk/23.8);
    d=length(lp-vec3(rk,yk,0.)); id=ai*31.+rk;
  } else {
    float x0=-8.,x1=14.,yt=9.,sag=2.8,zmin=0.,zmax=63.;
    if(uScene==1){x0=-24.;x1=24.;yt=15.;sag=5.;zmin=-50.;zmax=-22.;}
    float zc=clamp(floor(p.z/7.+.5)*7.,zmin,zmax);
    float xk=clamp(floor(p.x/1.25+.5)*1.25,x0,x1);
    float yk=yt-sag*sin(PI*(xk-x0)/(x1-x0));
    d=length(p-vec3(xk,yk,zc)); id=zc*13.+xk;
  }
  float tw=.55+.45*sin(uTime*3.+id*1.7);
  tw=mix(tw,2.2,step(.75,hash11(id+floor(uBeat)))*uPulse);
  vec3 c=mix(vec3(1.,.5,.18),vec3(1.,.82,.5),hash11(id*1.3));
  if(hash11(id*.37)>.82) c=vec3(.45,.65,1.);
  if(hash11(id*.71)>.88) c=vec3(1.,.25,.2);
  return c*tw*.45/(1.+d*d*260.)*uLights;
}

vec3 spots(vec3 ro,vec3 rd,float tmax){
  if(uSpots<=0.) return vec3(0.);
  vec3 acc=vec3(0.);
  for(int i=0;i<3;i++){
    float fi=float(i);
    vec3 a,dir;
    if(uScene==2){
      a=vec3(cos(fi*2.1)*20.,34.,sin(fi*2.1)*20.);
      vec3 tg=vec3(sin(uTime*.6+fi*2.)*10.,0.,cos(uTime*.5+fi*1.3)*10.);
      dir=normalize(tg-a);
    } else {
      float zz=uScene==1?-30.:20.+fi*12.;
      a=vec3(-22.+fi*22.,.3,zz);
      dir=normalize(vec3(sin(uTime*.55+fi*2.)*.55,1.,cos(uTime*.4+fi)*.45));
    }
    vec3 w=ro-a; float b=dot(rd,dir); float dd=dot(rd,w); float e=dot(dir,w);
    float den=max(1.-b*b,1e-4);
    float s=clamp((b*e-dd)/den,0.,tmax); float u=max((e-b*dd)/den,0.);
    float dist=length((ro+rd*s)-(a+dir*u));
    float wd=.35+u*.11;
    acc+=vec3(1.,.9,.75)*exp(-dist*dist/(wd*wd))*exp(-u*.015)*(uScene==2?.16:.28);
  }
  return acc*uSpots*(.55+.9*uPulse);
}

vec3 sky(vec3 rd){
  float y=max(rd.y,0.);
  vec3 c=mix(uSkyHor,uSkyTop,pow(y,.28));
  float s=max(dot(rd,uSunDir),0.);
  c+=uSunCol*(pow(s,6.)*.22+pow(s,60.)*.5)*(1.-.7*uNight);
  c+=uSunCol*smoothstep(.9993,.9997,s)*(2.5-1.5*uNight);
  if(uNight>.3){
    vec3 q=rd*280.;
    float st=hash31(floor(q));
    c+=vec3(.9,.9,1.)*step(.9975,st)*smoothstep(0.,.25,y)*uNight*1.5;
  }
  // fuochi d'artificio
  for(int k=0;k<4;k++){
    float age=uFT[k];
    if(age<0.||age>2.6) continue;
    float sd=uFS[k];
    vec3 cd=normalize(vec3(hash11(sd)*1.6-.8,.22+.3*hash11(sd+1.3),1.));
    vec3 v=rd-cd; v.y+=.015*age*age;
    float R=.16*(1.-exp(-age*2.2));
    float ang=atan(v.y,v.x); float r=length(v.xy);
    float k40=ang/(2.*PI)*36.;
    float ac=(floor(k40)+.5)/36.*2.*PI;
    vec2 spk=R*vec2(cos(ac),sin(ac));
    float d=length(v.xy-spk);
    vec3 fc=mix(vec3(1.,.7,.3),vec3(1.,.35,.3),hash11(sd+5.));
    if(hash11(sd+7.)>.6) fc=vec3(.6,.8,1.);
    c+=fc*exp(-d*d/.000018)*(1.-age/2.6)*2.5;
    c+=fc*exp(-r*r/(R*R+.002))*.06*(1.-age/2.6);
  }
  if(rd.y<0.) c=mix(uSkyHor,uFogCol,.5);
  return c;
}

// ------------------------------------------------------------------ marcia
float stepK(){return (uScene==3)?.8:((uBend>0.||uScene==4||uScene==5)?.7:1.);}
vec2 march(vec3 ro,vec3 rd,float maxd,bool glow){
  float t=.05; float m=-1.; float k=stepK();
  for(int i=0;i<150;i++){
    vec3 p=ro+rd*t;
    vec2 h=map(p);
    if(glow){
      gGlow+=bulbs(p)*max(h.x*k,.15);
      if(uScene==4) gGlow+=asPal(floor(uBeat/8.)+floor(p.z/9.))*.009/(1.+h.x*h.x*60.)*(.4+uPulse)*max(h.x*k,.1);
    }
    if(abs(h.x)<.0006*t+.0005){m=h.y;break;}
    t+=h.x*k;
    if(t>maxd)break;
  }
  return vec2(t,m);
}
vec3 calcNormal(vec3 p){
  vec2 e=vec2(.6,-.6)*.003;
  return normalize(e.xyy*map(p+e.xyy).x+e.yyx*map(p+e.yyx).x+e.yxy*map(p+e.yxy).x+e.xxx*map(p+e.xxx).x);
}
float softShadow(vec3 ro,vec3 rd,float tmax){
  float res=1.; float t=.06;
  for(int i=0;i<48;i++){
    float h=map(ro+rd*t).x;
    res=min(res,10.*h/t);
    t+=clamp(h,.06,2.);
    if(res<.004||t>tmax)break;
  }
  return clamp(res,0.,1.);
}
float ao(vec3 p,vec3 n){
  float o=0.,s=1.;
  for(int i=1;i<5;i++){float h=.12*float(i);o+=(h-map(p+n*h).x)*s;s*=.7;}
  return clamp(1.-1.6*o,0.,1.);
}

float crackMask(vec3 q,float prog){
  vec3 i=floor(q),f=fract(q); float d1=8.,d2=8.;
  for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++)for(int z=-1;z<=1;z++){
    vec3 g=vec3(x,y,z); vec3 o=hash33(i+g);
    float d=length(g+o-f);
    if(d<d1){d2=d1;d1=d;}else if(d<d2){d2=d;}
  }
  float edge=1.-smoothstep(0.,.06,d2-d1);
  float grow=step(noise3(q*.7),prog*1.15);
  return edge*grow;
}

void material(float m,vec3 p,vec3 n,out vec3 alb,out vec3 emi,out float spec,out float refl){
  emi=vec3(0.); spec=.04; refl=0.;
  if(m<1.5){
    if(uScene==1){
      alb=vec3(.78,.74,.66);
      vec2 g=abs(fract(p.xz*.25)-.5);
      alb*=.82+.18*smoothstep(0.,.03,.5-max(g.x,g.y));
      if(uGrass>0.){
        float gn=noise(p.xz*4.)*.6+noise(p.xz*.35)*.6;
        alb=mix(alb,vec3(.16,.34,.07)*(.5+gn),uGrass*smoothstep(.35,.7,gn+uGrass*.4));
      }
    } else if(uScene==2){
      alb=vec3(.10,.025,.02)*(.8+.4*noise(p.xz*.8));
      float r=length(p.xz);
      alb=mix(alb,vec3(.92,.86,.74),smoothstep(.22,.0,abs(r-15.)));
      alb=mix(alb,vec3(.5,.22,.1),smoothstep(15.,14.6,r)*.6);
    } else {
      alb=vec3(.74,.47,.22)*(.85+.25*noise(p.xz*.4));
      vec2 g=abs(fract(p.xz*.2)-.5);
      alb*=.9+.1*smoothstep(0.,.02,.5-max(g.x,g.y));
      if(uScene==5) alb=vec3(.55,.22,.14)*(.85+.25*noise(p.xz*.4));
    }
  } else if(m<2.5){
    alb=vec3(.88,.78,.6);
    if(uScene==1){
      alb=vec3(.93,.91,.86);
      vec3 q=p-vec3(0.,12.,0.);
      if(abs(q.x)<11.3&&abs(q.z)<11.3&&abs(q.y)<9.7){
        alb*=.22;
        float cxi=floor((q.x+1.5)/3.),czi=floor((q.z+1.5)/3.),cyi=floor((q.y+10.)/3.3333);
        float on=step(hash31(vec3(cxi+czi*7.,cyi,floor(uBeat))),.12+.45*uLights*uPulse+.1*uNight);
        emi=vec3(1.,.6,.25)*on*(1.2+3.5*uPulse)*(.25+uNight);
      }
    }
    if(uScene==2) alb=mix(vec3(.7,.66,.58),vec3(.45,.03,.03),step(.5,fract(p.y*.42)));
    if(uScene==3) alb=vec3(.8,.76,.7);
  } else if(m<3.5){
    alb=vec3(.22,.13,.09);
  } else if(m<4.5){
    alb=vec3(.58,.16,.08);
    if(p.z>100.&&p.z<130.){float a=atan(p.z-115.,p.x-26.);alb*=.55+.45*step(.35,fract(a*20./6.2831));}
    if(p.z>170.) alb=vec3(.4,.15,.1);
  } else if(m<5.5){
    alb=vec3(.86,.8,.7);
    if(uScene==5){
      if(p.x>1.5) alb=vec3(.75,.28,.2);
      float cm=crackMask(p*1.7,uCrack)*smoothstep(6.,7.5,p.y);
      alb=mix(alb,vec3(1.,.75,.3),cm);
      emi=vec3(1.,.6,.2)*cm*(1.2+2.5*uRms+uPulse);
      spec=.15+cm*.8;
    }
  } else if(m<6.5){
    vec3 gold=vec3(1.,.7,.28),flesh=vec3(.9,.58,.48);
    alb=mix(gold,flesh,uGold); spec=mix(1.4,.25,uGold); refl=mix(.85,.08,uGold);
    if(uCrack>0.){
      float cm=crackMask(p*2.2,uCrack);
      emi=vec3(1.,.55,.2)*cm*(1.5+2.*uPulse);
    }
  } else if(m<7.5){
    alb=vec3(.008,.025,.07); spec=.9; refl=.85;
  } else if(m<8.5){
    vec3 s=p-shipPos();
    if(s.y<5.7){
      alb=vec3(.025,.025,.035);
      if(s.y<.9) alb=vec3(.45,.05,.04);
      float row=min(abs(s.y-2.2),abs(s.y-3.7));
      float ph=step(fract(s.x*.75),.33)*step(row,.22)*step(.5,abs(n.z));
      emi=vec3(1.,.75,.38)*ph*2.2;
    } else {
      alb=vec3(.82,.8,.74);
      float wnd=step(fract(s.x*1.1),.55)*step(fract(s.y*.42+.1),.25)*step(.5,abs(n.z))*step(s.y,13.3);
      emi=vec3(1.,.78,.45)*wnd*2.;
      if(s.y>13.3){alb=vec3(.88,.84,.76); if(s.y>17.8) alb=vec3(.7,.1,.08); else if(s.y>17.) alb=vec3(.05,.35,.15);}
    }
  } else {
    float k=floor(uBeat/8.)+floor(p.z/9.);
    alb=mix(vec3(.45,.42,.4),asPal(k)*.5,.4);
    float band=step(.8,fract(p.z*.111-uTime*.35));
    emi=asPal(k+1.)*band*(1.+3.*uPulse);
    spec=.4;
  }
}

vec3 shadeSimple(vec3 ro,vec3 rd,vec2 h){
  if(h.y<0.) return sky(rd);
  vec3 p=ro+rd*h.x; vec3 n=calcNormal(p);
  vec3 alb,emi; float sp,rf;
  material(h.y,p,n,alb,emi,sp,rf);
  vec3 c=alb*(uAmb+uSunCol*clamp(dot(n,uSunDir),0.,1.)*.5)+emi;
  return mix(c,uFogCol,1.-exp(-uFogDen*h.x));
}

vec3 aces(vec3 x){return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}

void main(){
  vec2 uv=(gl_FragCoord.xy-.5*uRes)/uRes.y;
  uv*=rot(uRoll);
  vec3 ro=uRo;
  vec3 fw=normalize(uTa-ro);
  vec3 rt=normalize(cross(fw,vec3(0.,1.,0.)));
  vec3 up=cross(rt,fw);
  vec3 rd=normalize(fw*uFov+uv.x*rt+uv.y*up);
  if(uBend>0.){rd.y+=sin(rd.x*5.+uTime*1.7)*.07*uBend;rd.x+=sin(rd.y*4.+uTime)*.04*uBend;rd=normalize(rd);}
  gGlow=vec3(0.);
  vec2 h=march(ro,rd,280.,true);
  vec3 col;
  if(h.y<0.){
    col=sky(rd);
  } else {
    vec3 p=ro+rd*h.x; vec3 n=calcNormal(p);
    vec3 alb,emi; float sp,rf;
    material(h.y,p,n,alb,emi,sp,rf);
    float sh=softShadow(p+n*.03,uSunDir,90.);
    float dif=clamp(dot(n,uSunDir),0.,1.);
    float oc=ao(p,n);
    vec3 lin=uSunCol*dif*sh*2.6;
    lin+=uAmb*oc*(.55+.45*n.y);
    lin+=uAmb*.35*oc*clamp(dot(n,-uSunDir*vec3(1.,0.,1.)),0.,1.);
    if(uLights>0.) lin+=vec3(1.,.6,.3)*(uScene==2?.10:.18)*uLights*(.6+.6*uPulse)*oc*clamp(n.y*.5+.5,0.,1.);
    vec3 hl=normalize(uSunDir-rd);
    float spc=pow(clamp(dot(n,hl),0.,1.),48.)*sp*sh;
    col=alb*lin+uSunCol*spc*4.+emi;
    if(rf>0.){
      vec3 r=reflect(rd,n);
      float fre=.04+.96*pow(1.-clamp(dot(n,-rd),0.,1.),5.);
      vec3 rc;
      if(uScene==3){
        vec2 h2=march(p+n*.08,r,160.,false);
        rc=shadeSimple(p,r,h2);
      } else rc=sky(r)*.6+vec3(1.,.62,.25)*(.35+.9*uLights*(.6+.6*uPulse))*smoothstep(-.4,.6,r.y);
      col=mix(col,rc,clamp(rf*(fre+.25),0.,1.));
    }
    float fog=1.-exp(-uFogDen*h.x);
    vec3 fc=uFogCol+uSunCol*pow(max(dot(rd,uSunDir),0.),8.)*.35*(1.-uNight);
    col=mix(col,fc,fog);
  }
  col+=gGlow;
  col+=spots(ro,rd,h.y<0.?300.:h.x);
  col=aces(col*1.05);
  col=pow(col,vec3(1./2.2));
  col=mix(col,col*col*(3.-2.*col),.45);                      // contrasto
  float lm=dot(col,vec3(.299,.587,.114)); col=mix(vec3(lm),col,1.2);  // saturazione
  fragColor=vec4(col,1.);
}
