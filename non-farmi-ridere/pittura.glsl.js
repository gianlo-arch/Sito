// Motore pittorico: orientamento, pennellate istanziate con rilievo, luce sull'impasto, tela.
export const QUAD = `#version 300 es
in vec2 p; out vec2 v; void main(){ v=p*.5+.5; gl_Position=vec4(p,0.,1.); }`;

// tensore di struttura: dove corrono i contorni, e quanto sono forti
export const TENSOR = `#version 300 es
precision highp float; in vec2 v; out vec4 O; uniform sampler2D uA; uniform vec2 uPx;
vec3 L(vec2 o){ return textureLod(uA,v+o*uPx,1.).rgb; }
void main(){
  vec3 gx=(L(vec2(1,-1))+2.*L(vec2(1,0))+L(vec2(1,1)))-(L(vec2(-1,-1))+2.*L(vec2(-1,0))+L(vec2(-1,1)));
  vec3 gy=(L(vec2(-1,1))+2.*L(vec2(0,1))+L(vec2(1,1)))-(L(vec2(-1,-1))+2.*L(vec2(0,-1))+L(vec2(1,-1)));
  O=vec4(dot(gx,gx)*.17,dot(gy,gy)*.17,dot(gx,gy)*.17,sqrt((dot(gx,gx)+dot(gy,gy))*.17)); }`;
export const BLUR = `#version 300 es
precision highp float; in vec2 v; out vec4 O; uniform sampler2D uA; uniform vec2 uD;
void main(){ vec4 s=vec4(0.); float w=0.,z=0.; for(int i=-6;i<=6;i++){ float j=float(i*i),k=exp(-j/14.),n=exp(-j/.7); vec4 t=texture(uA,v+uD*float(i)); s+=vec4(t.rgb*k,t.a*n); w+=k; z+=n; } O=vec4(s.rgb/w,s.a/z); }`;

export const STROKE_V = `#version 300 es
precision highp float; precision highp int; precision highp usampler2D;
in vec2 q;                                         // angolo del pennello, -1..1
uniform sampler2D uA, uG, uB, uGb, uVu; uniform usampler2D uPi;
uniform vec2 uRes, uOr; uniform ivec2 uN;
uniform float uT, uTick, uCell, uLen, uWid, uLod, uJit, uLevel, uSeed, uK, uForza, uOmbra, uPer;
uniform vec4 uSt[2], uQu[2], uCop[2], uArr[2], uVia[2], uBo[2], uWv; uniform vec3 uSole;
out vec2 vq; out vec3 vc; out float vs, va, vo;
struct Tr{ vec2 c, dc; float ang, sz, l, r, w, vs, lift, hs; vec3 col; };
float h(float n){ uint x=floatBitsToUint(n*1.37+uSeed*7.13+2.19); x^=x>>16; x*=0x45d9f3bu; x^=x>>15; x*=0x45d9f3bu; x^=x>>16; return float(x&0xffffffu)/16777216.; }
float h2(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }
float vn(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y); }
vec2 dop(float a){ return vec2(cos(2.*a),sin(2.*a)); }

Tr tratto(int id, sampler2D A, sampler2D G, int z){
  Tr s; float f=float(id); vec4 st=uSt[z], qu=uQu[z], cop=uCop[z], arr=uArr[z], via=uVia[z];
  float life=floor(uTick*.30+h(f*1.7));             // a ogni scatto si ridipinge circa un terzo delle pennellate
  float r1=h(f+life*13.1), r2=h(f*1.31+life*7.7+3.), r3=h(f*2.17+life*3.3+5.), r4=h(f*.77+life*11.+9.), hs=h(f*3.3+1.);
  vec2 c=(vec2(float(id%uN.x),float(id/uN.x))+.5+(vec2(r1,r2)-.5)*1.5)*uCell, uv=c/uRes, wp=qu.xy+(uv-.5)*qu.zw;
  float m=textureLod(A,uv,0.).a; vec4 g=textureLod(G,uv,0.);
  bool cielo=m<.2, muro=m>.2&&m<.34, fig=m>.34&&m<.41, alto=m>.41&&m<.47, campo=m>.47&&m<.6, gente=m>.9;
  float e=sqrt(max(g.x+g.y,0.)), edge=.5*atan(2.*g.z,g.x-g.y)+1.5708, bordo=smoothstep(.09,.42,g.a);
  // la direzione della mano, per materia
  float nz=vn(uv*vec2(3.2,4.)+uT*.02)*2.-1., dir=.18+nz*.95;
  if(muro||fig) dir=1.02+nz*.62+(r3-.5)*.5;
  if(alto||(fig&&via.w<-.5)) dir=atan(wp.y,wp.x)+1.5708+(r3-.5)*.35;                       // solchi in cerchio
  if(campo) dir=1.5708-.55*(vn(vec2(uv.x*5.-uT*.32,uv.y*7.))-.30)-(r3-.5)*.7;
  if(gente) dir=1.5+(r3-.5)*.5;
  float k=smoothstep(.006,.045,e); if(campo) k*=.10;
  vec2 dd=dop(dir);
  if(cielo||muro){ vec2 o=uv*vec2(2.4,3.)+vec2(uT*.05,0.); float n0=vn(o); vec2 gr=vec2(vn(o+vec2(.04,0.))-n0,vn(o+vec2(0.,.04))-n0); dd=mix(dd,dop(atan(gr.x,-gr.y)),st.y); }   // vortici
  dd=mix(dd,dop(edge),k); float ang=.5*atan(dd.y,dd.x)+(r4-.5)*uJit*st.z*(1.-.75*k);
  // i pennelli fini lavorano solo dove serve
  float need=bordo*(campo?.25:1.)+(gente?2.:0.)+(campo?.46:0.)+(alto?.30:0.)+(fig&&via.z>1.5?.75:0.), keep=1.;
  if(uLevel>1.5) keep=step(r3*.9+.06,max(need,.42*k)+.10);
  if(uLevel>2.5) keep=step(r3*.6+.34,need);
  if(uLevel>3.5) keep=max(float(gente),step(.42+.45*r3,bordo)*float(!campo));
  float zona=smoothstep(.30,.72,vn(uv*vec2(2.6,3.3)+uSeed*1.7)), sz=mix(.70,1.35,r2)*mix(1.,.80,bordo)*(uLevel<2.5&&!gente?(uLevel<.5?max(st.x,1.):st.x):mix(1.,st.x,.4));
  if((cielo||muro||fig||alto)&&uLevel<1.5){ sz*=mix(.80,1.85,zona)*mix(1.,.72,k); if(uLevel>.5&&r4<zona*.55) keep=0.; }
  float ln=uLen*sz*(uLevel>1.5&&uLevel<2.5?1.+.7*k:1.)*(campo?(uLevel>.5?1.75:1.1):1.)*(alto?1.35:1.), wd=uWid*sz*mix(.75,1.25,r1)*mix(1.,.72,bordo)*(campo&&uLevel>.5?.62:1.)*(alto?.75:1.);
  if(gente){ ln*=.55; wd*=.65; }
  // la pennellata si ferma dove cambia il colore: i contorni restano netti
  vec2 d=vec2(cos(ang),sin(ang)), n=vec2(-d.y,d.x); vec3 c0=textureLod(A,uv,1.).rgb; float L=ln,R=ln, so=campo?.42:.17;
  for(int i=3;i>=1;i--){ float x=ln*float(i)/3.; if(distance(textureLod(A,(c-d*x)/uRes,1.).rgb,c0)>so) L=x-ln*.22; if(distance(textureLod(A,(c+d*x)/uRes,1.).rgb,c0)>so) R=x-ln*.22; }
  if(distance(textureLod(A,(c+n*wd*.8)/uRes,1.).rgb,c0)>so||distance(textureLod(A,(c-n*wd*.8)/uRes,1.).rgb,c0)>so) wd*=fig?.34:.48;
  // colore spezzato: caldi e freddi accostati, non mescolati
  vec3 col=textureLod(A,uv,mix(uLod,.8,max(k,float(fig)*.5))).rgb; float amt=(uLevel>2.5?.6:1.)*(gente?.3:(campo||alto?1.45:1.))*(uLevel<.5?1.25:1.)*(1.-.35*bordo);
  float z1=vn(uv*vec2(3.1,2.7)+4.)-.5, z2=vn(uv*vec2(4.3,3.9)+17.+uT*.03)-.5; if(m<.41) col+=z1*vec3(.15,.03,-.11)+z2*vec3(-.06,.11,.10);
  col+=amt*((r1-.5)*.115*vec3(1.)+(r4-.5)*vec3(.09,.0,-.10)+(r3-.5)*vec3(-.02,.06,-.02));
  if(r2>.955&&!campo&&!gente&&uLevel<1.5) col=mix(col,vec3(1.)-col.brg*.8,.20*amt);
  col=mix(vec3(dot(col,vec3(.333))),col,1.12);
  // dove la tela resta nuda
  float cp=cielo?cop.x:muro?cop.y:fig?cop.z:(campo||alto)?cop.w:1., posto=.45*hs+.55*vn(uv*vec2(6.,7.)+3.); if(posto>cp*1.02) keep=0.;
  s.dc=vec2(0.); s.lift=0.; float H=uRes.y;
  if(arr.z>.5){                                     // pennellate che arrivano
    float ti=arr.x+arr.y*(.35*hs+.45*vn(uv*3.+9.)+.20*uv.x), du=.75, a=hs*6.283; vec2 da=vec2(cos(a),sin(a))*H*.75;
    if(arr.z>1.5){ ti=-9.; if(fig){ vec2 w=wp-uSole.xy; float rr=length(w)/uSole.z;
      if(rr<1.04) ti=arr.x+(floor(fract(atan(w.x,w.y)/6.28318+1.)*12.)+.45*rr+.4*hs)*uPer*2.; else ti=arr.y+.5*hs;
      vec2 ce=((uSole.xy-qu.xy)/qu.zw+.5)*uRes; if(h(f*4.7)>.45) da=ce-c; du=.95; } }
    float u=(ti-uT)/du; if(u>1.) keep=0.; else if(u>0.){ float w=u*u; float ro=u*1.8; s.dc=mat2(cos(ro),sin(ro),-sin(ro),cos(ro))*da*w; s.lift=min(1.,u*1.6); ang+=u*4.*(hs-.5); sz*=1.; } }
  if(via.z>.5){                                     // pennellate che se ne vanno
    float mk=textureLod(uVu,vec2((wp.x-uWv.x)/uWv.z,1.-(wp.y-uWv.y)/uWv.w),0.).r;
    if(mk>.5&&!campo&&!gente){ float ti=via.x+(wp.x+.9)/1.05*.4644+.55*hs, u=via.z>1.5?2.:(uT-ti)/1.55;
      if(u>1.) keep=0.; else if(u>0.){ float w=u*u*(3.-2.*u); vec2 po=((vec2(7.35,2.4+1.6*hs)-qu.xy)/qu.zw+.5)*uRes; s.dc=(po-c)*w+vec2(0.,sin(3.1416*u)*H*.20*(hs-.15)); s.lift=sin(3.1416*u); ang+=(1.2-ang)*0.+u*3.*(hs-.5); keep*=1.-.72*w; } }
    else if(via.z>1.5&&(muro||cielo)&&posto>via.w){ float u=uT-(via.x+via.y*((1.-uv.y)*.5+.5*h(f*5.1)));
      if(u>0.){ s.dc=vec2(sin(u*4.+f)*.012*H*min(u*2.,1.)+u*u*.03*H,-.42*u*u*H); s.lift=min(u*2.5,1.); ang+=u*3.5*(hs-.5); if(wp.y+s.dc.y/H*qu.w<-.2-1.4*hs) keep=0.; } } }
  s.c=c; s.ang=ang; s.sz=keep; s.l=L; s.r=R; s.w=wd; s.vs=mod(f*.137+life*3.1,97.); s.hs=hs; s.col=col; return s;
}

void main(){
  int n=uN.x*uN.y, id=int((uint(gl_InstanceID)*2654435761u)%uint(n)); Tr s; float H=uRes.y, piega=0.; vec2 off;
  if(uK<=0.) { s=tratto(id,uA,uG,0); off=s.dc; }
  else if(uLevel>3.5){ if(uK<.5){ s=tratto(id,uA,uG,0); s.sz*=1.-smoothstep(0.,.20,uK); } else { s=tratto(id,uB,uGb,1); s.sz*=smoothstep(.74,1.,uK); } off=s.dc; }
  else {                                            // la stessa pennellata, da un quadro all'altro
    int j=int(texelFetch(uPi,ivec2(id%uN.x,id/uN.x),0).r); Tr a=tratto(id,uA,uG,0), b=tratto(j,uB,uGb,1);
    float de=clamp(.62*length(a.c-uOr*uRes)/H+.38*h(float(id)*2.9),0.,1.), k=clamp(uK*1.6-.6*de,0.,1.), e=k*k*k*(k*(k*6.-15.)+10.), li=sin(3.14159*e);
    s=a; vec2 p=mix(a.c+a.dc,b.c+b.dc,e), u=p/H; vec2 cn=vec2(vn(u*2.6+7.+uT*.3)-.5,vn(u*2.6+19.-uT*.3)-.5)*2., ou=normalize(a.c-uOr*uRes+.01);
    off=p-a.c+li*uForza*H*(cn*.34+ou*.17+(a.hs-.5)*vec2(-ou.y,ou.x)*.25);
    s.ang=a.ang+(mod(b.ang-a.ang+1.5708,3.14159)-1.5708)*e+li*(a.hs-.5)*5.; s.sz=mix(a.sz,b.sz,e); s.l=mix(a.l,b.l,e); s.r=mix(a.r,b.r,e); s.w=mix(a.w,b.w,e);
    s.col=mix(a.col,b.col,smoothstep(.30,.75,e)); s.lift=max(li,mix(a.lift,b.lift,e)); if(e>.5) s.vs=b.vs;
  }
  // la risata: un'onda d'urto che attraversa il colore
  float onda=0.;
  for(int i=0;i<2;i++) if(uBo[i].z>0.001) for(int j=0;j<4;j++){ vec2 d=s.c-uBo[i].xy*uRes; float r=length(d)/H, age=uBo[i].w+float(j)*uPer, w=exp(-pow((r-.04-age*.95)/.030,2.))*exp(-age*1.9)*smoothstep(.07,.17,r);
    onda+=w*uBo[i].z; off+=normalize(d+.01)*w*uBo[i].z*H*.034; }
  s.ang+=onda*.9*(s.hs-.3); s.lift=max(s.lift,min(onda*.55,.6)); s.col+=onda*vec3(.10,.085,.03);
  if(uSt[0].w>0.) { float w=uSt[0].w; off+=w*H*vec2(sin(s.hs*90.+uT*61.),cos(s.hs*70.+uT*53.)); }
  float gr=(1.+.45*s.lift)*s.sz; vec2 o=vec2(q.x>0.?s.r:-s.l,q.y*s.w)*gr; o.y+=(q.x*q.x-.35)*(s.l+s.r)*.08*(s.hs-.5)*2.*gr;
  vec2 v=vec2(cos(s.ang)*o.x-sin(s.ang)*o.y,sin(s.ang)*o.x+cos(s.ang)*o.y), p=s.c+off+v;
  vc=clamp(s.col,0.,1.); va=uLevel<.5?1.:mix(.82,.98,s.hs); vo=0.;
  if(uOmbra>.5){ p+=vec2(.013,-.022)*s.lift*H; vc=vec3(.11,.07,.16); va=.26*smoothstep(.10,.6,s.lift); vo=1.; if(s.lift<.10) s.sz=0.; }
  gl_Position=vec4(p/uRes*2.-1.,0.,1.); if(s.sz<.02) gl_Position=vec4(2.,2.,2.,1.);
  vq=q; vs=s.vs;
}`;
export const STROKE_F = `#version 300 es
precision highp float; in vec2 vq; in vec3 vc; in float vs, va, vo; layout(location=0) out vec4 O; layout(location=1) out vec4 H;
float h(float n){ uint x=floatBitsToUint(n+3.5); x^=x>>16; x*=0x45d9f3bu; x^=x>>15; x*=0x45d9f3bu; x^=x>>16; return float(x&0xffffffu)/16777216.; }
float n1(float x){ float i=floor(x),f=fract(x); f=f*f*(3.-2.*f); return mix(h(i),h(i+1.),f); }
void main(){
  float y=vq.y, x=vq.x; float s=vs*37.7;
  float bristle=.55*n1(y*6.+s)+.30*n1(y*15.+s*1.7+x*.6)+.15*n1(y*34.+s*2.3+x*1.4);     // setole
  float endA=.80+.34*(bristle-.5)*1.7, endB=.94+.20*(n1(y*5.+s)-.5);
  float body=smoothstep(1.,.80,abs(y)+.12*(n1(x*3.+s)-.5))*smoothstep(endA+.05,endA-.12,x)*smoothstep(-endB,-endB+.10,x);
  float dry=smoothstep(.15,.95,x)*smoothstep(.62,.30,bristle);                           // il colore finisce
  float a=body*(1.-.80*dry)*va; if(a<.03) discard;
  float ridge=smoothstep(.55,.92,abs(y))*smoothstep(1.02,.90,abs(y));                     // cordolo ai bordi
  float height=.30+.52*bristle+.26*ridge+.22*smoothstep(.45,.80,x)*(1.-dry);
  O=vec4(vc*(.955+.09*bristle),a); H=vo>.5?vec4(0.):vec4(vec3(clamp(height,0.,1.)),a);
}`;

// La tela nuda: lino grezzo e il disegno a carboncino che sta sotto la pittura
export const LINO = `#version 300 es
precision highp float; in vec2 v; layout(location=0) out vec4 O; layout(location=1) out vec4 H; uniform sampler2D uG,uGb; uniform vec2 uRes; uniform float uK;
float h2(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }
float vn(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y); }
void main(){
  vec2 g=gl_FragCoord.xy*1080./uRes.x; float big=vn(g*.004)+.5*vn(g*.011), fili=.5*vn(g*vec2(.035,.75))+.5*vn(g*vec2(.75,.035));
  vec3 c=mix(vec3(.80,.715,.575),vec3(.90,.835,.715),.55*big+.35*fili); c*=.95+.08*fili; c-=.10*smoothstep(.83,.95,vn(g*vec2(.02,.9)+5.));
  vec2 j=(vec2(vn(g*.02),vn(g*.02+31.))-.5)*.006; float a=mix(texture(uG,v+j).a,texture(uGb,v+j).a,smoothstep(.3,.7,uK)), a2=mix(texture(uG,v-j*1.6+.0022).a,texture(uGb,v-j*1.6+.0022).a,smoothstep(.3,.7,uK));
  float grana=smoothstep(.22,.62,.6*vn(g*.55)+.4*fili), carb=max(smoothstep(.13,.34,a),.55*smoothstep(.16,.36,a2))*mix(.35,1.,grana)*(.55+.55*vn(g*.012+3.));
  c=mix(c,vec3(.17,.14,.16),clamp(carb,0.,1.)*.80); O=vec4(c,1.); H=vec4(0.);
}`;

export const FINISH = `#version 300 es
precision highp float; in vec2 v; out vec4 O; uniform sampler2D uC,uH,uA,uB; uniform vec2 uRes; uniform float uT,uFade,uK;
float h2(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }
void main(){
  vec2 px=1./uRes, g=gl_FragCoord.xy*1080./uRes.x; float k=uRes.x/1080.; vec2 e=vec2(1.1*k,0.);
  vec4 cH=texture(uH,v); float nudo=1.-cH.a;
  vec3 col=texture(uC,v).rgb;
  // le persone sono l'unica cosa ferma: sopra la pittura, quasi nitide
  vec4 pa=texture(uA,v), pb=texture(uB,v); float wa=smoothstep(.80,.97,pa.a)*(1.-smoothstep(.10,.38,uK)), wb=uK>0.?smoothstep(.80,.97,pb.a)*smoothstep(.62,.90,uK):0.;
  col=mix(col,pa.rgb,wa*.78); col=mix(col,pb.rgb,wb*.78);
  float w=.5+.5*sin(g.x*1.45)*cos(g.y*.18), w2=.5+.5*sin(g.y*1.45)*cos(g.x*.18), weave=mix(w,w2,step(0.,sin(g.x*.725)*sin(g.y*.725))), tr=.028+.035*nudo;
  #define HH(o) (texture(uH,v+(o)*px).r)
  vec3 n=normalize(vec3((HH(-e.xy)-HH(e.xy))*1.35+cos(g.x*1.45)*tr,(HH(-e.yx)-HH(e.yx))*1.35+cos(g.y*1.45)*tr,1.));
  vec3 l=normalize(vec3(-.55,.62,.62)), hv=normalize(l+vec3(0,0,1)); float df=dot(n,l)/l.z, sp=pow(max(dot(n,hv),0.),38.)*cH.a;
  col=pow(col,vec3(2.2)); col*=mix(1.,df,.62); col+=sp*.050*(.4+col); col*=.965+.05*weave; col=pow(max(col,0.),vec3(1./2.2));
  vec2 u=v*2.-1.; col*=1.-.07*dot(u,u); col=mix(vec3(.86,.79,.66),col,uFade); col+=(h2(gl_FragCoord.xy)-.5)*.012;
  O=vec4(col,1.);
}`;
