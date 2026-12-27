// Shader: muro, campo, cielo e luce. Tutto analitico, nessuna immagine esterna.
export const VERT = `#version 300 es
in vec2 p; void main(){ gl_Position = vec4(p, 0., 1.); }`;

export const FRAG = `#version 300 es
precision highp float;
out vec4 O;
uniform vec2 uRes; uniform float uT;
uniform vec3 uCam; uniform vec2 uLook; uniform float uFov, uRoll;
uniform vec4 uWin;                       // finestra del muro coperta dalla tela delle ombre: x, y, larghezza, altezza
uniform sampler2D uSh, uPp;              // ombre (luce trasmessa) e persone
uniform vec3 uWall, uShade, uSkyT, uSkyH, uSun, uGrassD, uGrassL, uBloom;
uniform vec3 uL;                         // direzione verso il sole
uniform float uPen, uWind, uNight, uRep, uFade, uAlto, uLibero;
float gFig=0.;                            // 1 dove il muro e' ombra o luce colorata
uniform vec4 uWheel; uniform vec2 uWheelA; // ruota di limone: x, y, raggio, giro / apertura, forza
uniform vec4 uMoon;                      // x, y, raggio, luce

const float TH = 3.2;                    // spessore del muro
float h11(float n){ return fract(sin(n*127.1)*43758.5453); }
float h21(vec2 p){ p = fract(p*vec2(123.34, 456.21)); p += dot(p, p+45.32); return fract(p.x*p.y); }
float vn(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f);
  return mix(mix(h21(i),h21(i+vec2(1,0)),f.x), mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x), f.y); }
float fbm(vec2 p){ float a=.5,s=0.; for(int i=0;i<5;i++){ s+=a*vn(p); p=mat2(1.6,1.2,-1.2,1.6)*p; a*=.5; } return s; }

// ---- architettura: un muro il cui profilo e' una scala gigante
float topH(float x){
  if(uRep>.5) return 1e4;
  if(x < -13.5) return -1.;
  float k = floor((x-5.2)/1.55);
  return x < 5.2 ? 18.6 : 18.6 - 2.15*(k+1.);
}
float door(vec2 q){                      // portale stretto, arco a tutto sesto
  q -= vec2(7.35, 0.); if(uRep>.5) return 1.;
  return q.y < 4.6 ? max(abs(q.x)-1.05, -1.) : length(q-vec2(0.,4.6))-1.05;
}
bool solid(vec2 q){ return q.y < topH(q.x) && door(q) > 0.; }

// ---- fetta di limone: buccia, albedo, spicchi. Restituisce luce trasmessa
vec4 slice(vec2 q, float R, float spin, float open){
  float r = length(q)/R; if(r > 1.) return vec4(0.);
  float a = atan(q.x, q.y) + spin, N = 12., w = 6.28318/N;
  float c = (fract(a/w)-.5)*w, id = floor(a/w);
  float edge = r*sin(.5*w-abs(c));
  float seg = smoothstep(.018,.034,edge)*smoothstep(.885,.865,r)*smoothstep(.06,.10,r);
  float round_ = smoothstep(.0,.05, .885-r - .10*pow(abs(c)/(.5*w),6.));
  seg *= round_;
  float pulp = .80+.20*vn(vec2(id*7.+c*26., r*7.)) ;
  vec3 col = mix(vec3(1.,.86,.50), vec3(1.,.67,.02)*pulp*1.05, seg);
  col = mix(col, vec3(1.,.60,.012), smoothstep(.925,.945,r));
  return vec4(col, 1.);
}

// ---- terreno
float ground(vec2 q){
  return -6.6*smoothstep(1.5, 50., q.y) + .38*sin(q.x*.13+1.)*smoothstep(3.,20.,q.y) + .22*sin(q.y*.23+q.x*.08)*smoothstep(3.,14.,q.y);
}

vec3 sky(vec3 rd, vec2 wp){
  float y = clamp(rd.y*2.1+.04, 0., 1.);
  vec3 c = mix(uSkyH, uSkyT, pow(y,.72));
  c *= .985+.03*fbm(rd.xy*vec2(2.,9.)+uT*.004);
  float cl=fbm(wp*vec2(.055,.15)+vec2(uT*.03,3.)); c=mix(c,mix(uSkyH,vec3(1.),.12)*(uNight>.5?.75:1.02),smoothstep(.47,.74,cl)*.62); c=mix(c,uSkyT*.82,smoothstep(.50,.25,cl)*.35);
  if(uNight > .01){ vec2 g=rd.xy/abs(rd.z)*95.; vec2 i=floor(g); float s=h21(i);
    float d=length(fract(g)-.5-.3*(vec2(h21(i+3.),h21(i+7.))-.5));
    c += uNight*step(.965,s)*smoothstep(.12,.0,d)*vec3(1.,.93,.8)*(.6+.4*sin(uT*3.+s*90.)); }
  if(uMoon.w > .001){ vec2 q=wp-uMoon.xy; float d=length(q)/uMoon.z;
    float m=smoothstep(1.,.985,d); float tex=.86+.18*fbm(q*.55+3.)-.10*smoothstep(.45,.62,fbm(q*.32+9.));
    c = mix(c, vec3(1.,.95,.80)*tex, m*uMoon.w); c += uMoon.w*.16*exp(-max(d-1.,0.)*2.2)*vec3(.9,.9,1.)*(1.-m); }
  return c;
}

vec3 shadowTex(vec2 wp, float pen){
  vec2 uv = (wp-uWin.xy)/uWin.zw; uv.y = 1.-uv.y;
  float a = h21(gl_FragCoord.xy)*6.283; vec3 s=vec3(0.);
  for(int i=0;i<9;i++){ float r=sqrt((float(i)+.5)/9.), th=a+float(i)*2.39996;
    s += textureLod(uSh, uv+vec2(cos(th),sin(th))*r*pen/uWin.zw, clamp(log2(max(pen/uWin.w*float(textureSize(uSh,0).y)*.45,1.)),0.,4.)).rgb; }
  return s/9.;
}

vec3 plaster(vec2 q){                    // intonaco: macchie larghe, colature, grana, riprese orizzontali
  float big=fbm(q*.13+2.), str=fbm(vec2(q.x*.9,q.y*.07)+7.), fine=fbm(q*3.1), lift=0.;
  float v=.80+.26*big+.14*(str-.5)+.12*(fine-.5)-.035*lift;
  vec3 tinta=mix(vec3(1.06,.93,.80),vec3(.96,1.05,1.32),smoothstep(.30,.68,fbm(q*.17+11.)));
  return uWall*v*tinta;
}

vec3 wallShade(vec2 q){
  vec3 alb = plaster(q);
  float e=.05; float b=fbm(q*2.4), bx=fbm((q+vec2(e,0.))*2.4)-b, by=fbm((q+vec2(0.,e))*2.4)-b;
  vec3 n=normalize(vec3(-bx*1.1,-by*1.1,1.));
  float nl=max(dot(n,uL),0.)/max(uL.z,.25);
  vec3 li = shadowTex(q, uPen*(.012+.0045*max(min(q.y,20.),0.)));
  if(uWheelA.y > .001){                  // la ruota e' luce proiettata sul muro
    vec2 w=q-uWheel.xy; vec4 s=slice(w,uWheel.z,uWheel.w,1.);
    float rim=smoothstep(uWheel.z*1.0,uWheel.z*.985,length(w));
    li = mix(li, s.rgb*1.05, rim*uWheelA.y); }
  float ao = .72+.28*smoothstep(0.,2.6,q.y);
  vec3 lit = alb*uSun*nl;
  vec3 sh = uShade*(.80+.34*fbm(q*.22+4.)+.10*(fbm(q*3.)-.5));
  float lum = dot(li, vec3(.35,.45,.20));
  float tint = smoothstep(.10,.30,(max(li.r,max(li.g,li.b))-min(li.r,min(li.g,li.b)))/max(max(li.r,max(li.g,li.b)),.02));
  vec3 stained = li*uSun*nl*mix(.92,1.,b)*(.90+.18*fbm(q*.8));     // vetrata: il colore della luce vince sull'intonaco
  vec3 c = mix(sh, mix(lit*li, stained, tint), smoothstep(0.,1.,max(lum,li.r*.95)));
  gFig=max(1.-smoothstep(.40,.60,lum),smoothstep(.4,.6,tint));
  return c*ao;
}

// il campo visto dall'alto, arato in cerchio come un quadrante
vec3 dallAlto(vec2 q){
  float r=length(q), a=atan(q.y,q.x), gu=vn(q*.16-uT*uWind*.25), so=.5+.5*sin(r*3.4+1.6*vn(q*.35));
  vec3 b=uBloom*(.80+.30*gu)*mix(vec3(1.,.86,.66),vec3(1.04,1.02,1.),so)*(1.06-.012*r);
  b=mix(b,mix(uBloom,vec3(1.),.62),.55*smoothstep(.60,.80,vn(q*2.3+4.))*smoothstep(.40,.65,vn(q*.30+8.)));
  b=mix(b,uGrassL,.42*smoothstep(.56,.74,fbm(vec2(r*.42,a*1.6)+2.)));
  vec3 li=shadowTex(q,.05); float lum=dot(li,vec3(.35,.45,.20)), sat=(max(li.r,max(li.g,li.b))-min(li.r,min(li.g,li.b)))/max(li.r,.02), ti=smoothstep(.10,.30,sat);
  vec3 sh=uShade*(.78+.40*fbm(q*.25+4.)); gFig=max(1.-smoothstep(.40,.60,lum),smoothstep(.4,.6,ti));
  return mix(sh,mix(b*uSun*li,li*uSun*(.92+.16*fbm(q*.8)),ti),smoothstep(0.,1.,max(lum,li.r*.95)));
}

bool field(vec3 ro, vec3 rd, out vec3 p, out float gust){
  float t=2.5, dt=1.4; p=ro;
  for(int i=0;i<44;i++){
    p=ro+rd*t; if(p.z<.2) return false;
    float clump=.45*vn(p.xz*vec2(.5,.9))+.40*vn(vec2(p.x*3.6-uT*uWind*.4,p.z*1.4));
    if(p.y<ground(p.xz)+clump){
      if(dt>.12){ t-=dt; dt*=.35; } else break; }
    t+=dt; dt*=1.018; }
  gust=vn(vec2(p.x*.10-uT*uWind*.55, p.z*.12+uT*uWind*.12)); return true;
}

void main(){
  vec2 u=(gl_FragCoord.xy*2.-uRes)/uRes.y;
  float cr=cos(uRoll), sr=sin(uRoll); u=mat2(cr,-sr,sr,cr)*u;
  vec3 ro=uCam, rd=normalize(vec3(u*tan(uFov*.5)+uLook, -1.));   // decentramento ottico: le verticali restano dritte
  float tw=-ro.z/rd.z; vec2 wp=(ro+rd*tw).xy;
  vec3 col=sky(rd,wp); float tHit=1e5;
  if(uWheelA.y>.001){ vec2 w=wp-uWheel.xy; vec4 s=slice(w,uWheel.z,uWheel.w,1.); float d=length(w)/uWheel.z;
    col=mix(col,s.rgb*1.03,smoothstep(1.,.985,d)*s.a*uWheelA.y); col+=uWheelA.y*.20*exp(-max(d-1.,0.)*2.6)*vec3(1.,.75,.3)*step(1.,d); }
  // muro
  if(uAlto>.5){ col=dallAlto(wp); tHit=tw; }
  else if((solid(wp) || (uLibero>.5 && wp.y>0. && dot(shadowTex(wp,.02),vec3(.35,.45,.20))<.955)) && wp.y>-.6){ col=wallShade(wp); tHit=tw; }
  else {
    float tb=(-TH-ro.z)/rd.z; float best=1e5; vec3 bc=col;
    if(uRep<.5){
      for(int i=0;i<9;i++){               // alzate della scala, viste di taglio
        float xi=5.2+1.55*float(i); float t=(xi-ro.x)/rd.x; if(t<tw||t>tb||ro.x<xi) continue;
        vec3 p=ro+rd*t; float hi=18.6-2.15*float(i), lo=hi-2.15; if(p.y<hi&&p.y>max(lo,0.)&&t<best){ best=t;
          bc=plaster(vec2(p.z*1.3+float(i)*3.,p.y))*uSun*max(uL.x,0.)*.9+uShade*.62; } }
      float tl=(-13.5-ro.x)/rd.x; if(ro.x<-13.5&&tl>tw&&tl<tb){ vec3 p=ro+rd*tl; if(p.y<18.6&&p.y>0.){ best=tl; bc=plaster(p.zy)*uSun*max(-uL.x,0.)*.9+uShade*.62; } }
      if(door(wp)<0. && wp.y>-.6){        // dentro il portale: stipiti e cielo in fondo
        vec2 bp=(ro+rd*tb).xy; if(door(bp)>0.){ vec3 p=ro+rd*(tw+(tb-tw)*.5); best=tw; bc=uShade*(.62+.25*fbm(bp*2.)); } }
    }
    if(best<1e4){ col=bc; tHit=best; }
  }
  // persone (piano a 1.7 m dal muro)
  float tp=(1.7-ro.z)/rd.z; vec2 pp=(ro+rd*tp).xy; vec2 pu=(pp-uWin.xy)/uWin.zw; pu.y=1.-pu.y;
  if(all(greaterThan(pu,vec2(0.)))&&all(lessThan(pu,vec2(1.)))){ vec4 s=texture(uPp,pu); col=mix(col,s.rgb/max(s.a,.001)*mix(vec3(1.),uSun,.7)*mix(vec3(1.),vec3(.34,.44,.86),uNight),s.a); }
  // materia: guida la direzione e la finezza delle pennellate
  float m=.05; if(tHit<1e4) m=uAlto>.5?.44:.30; if(gFig>.5) m=.37;
  if(uWheelA.y>.05 && length(wp-uWheel.xy)<uWheel.z*1.04) m=.70;
  if(all(greaterThan(pu,vec2(0.)))&&all(lessThan(pu,vec2(1.)))) m=mix(m,1.,step(.4,texture(uPp,pu).a));
  // campo
  vec3 p; float gu;
  if(uAlto<.5 && m<.95 && rd.y<.06 && field(ro,rd,p,gu)){
    float d=ro.z-p.z, k=vn(vec2(p.x*3.1,p.z*1.3)), k2=vn(vec2(p.x*7.,p.z*2.3)+9.);
    float rows=vn(vec2(p.x*.35+p.z*.10,p.z*.62)); float l=clamp(.02+.58*gu+.40*(k-.35)+.55*(k2-.5)+.34*rows,0.,1.);
    col=mix(uGrassD,uGrassL,l*l*(3.-2.*l));
    float band=smoothstep(.46,.60,fbm(vec2(p.x*.10+3.,p.z*.16+1.))+.16*smoothstep(26.,5.,d)-.04);
    col=mix(col,uBloom*(.70+.45*gu),band*smoothstep(.50,.60,vn(vec2(p.x*5.5,p.z*3.2)+20.))*.95);
    col=mix(col,uShade*.55,.50*smoothstep(3.2,.6,p.z)*step(p.x,17.)*step(-13.5,p.x));
    if(uRep<.5){ vec2 lu=(vec2(p.x+.4*(gu-.5),4.6+p.z*.34)-uWin.xy)/uWin.zw; vec3 g=textureLod(uSh,vec2(lu.x,1.-lu.y),5.).rgb;     // il limone si rovescia sul prato
      col+=vec3(1.,.66,.06)*max(g.r-g.b,0.)*.62*exp(-p.z*.055)*(.35+.9*k2); }
    col*=mix(vec3(1.),uSun,.55); m=.50;
  }
  col*=1.-.16*dot(u*vec2(.75,.62),u*vec2(.75,.62));
  O=vec4(pow(clamp(col,0.,1.),vec3(1./2.2))*uFade,m);
}`;
