// Il pittore. Prende un mondo (colore, direzione della forma, movimento) e lo ridipinge con pennellate lunghe e curve
// che nascono, viaggiano insieme alla materia e muoiono sotto altre pennellate.
const RUMORE = `
uint U(uint x){ x^=x>>16; x*=0x45d9f3bu; x^=x>>16; x*=0x45d9f3bu; x^=x>>16; return x; }
float H1(uint x){ return float(U(x)&0xffffffu)/16777216.; }
float hf(float n){ return H1(floatBitsToUint(n+3.5)); }
float n1(float x){ float i=floor(x),f=fract(x); f=f*f*(3.-2.*f); return mix(hf(i),hf(i+1.),f); }
float h2(vec2 p){ return H1(floatBitsToUint(p.x+7.13)^(U(floatBitsToUint(p.y+1.7)))); }
float vn(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y); }
`;
export const QUAD = `#version 300 es
in vec2 p; out vec2 v; void main(){ v=p*.5+.5; gl_Position=vec4(p,0.,1.); }`;

// direzione del pennello: la forma, piegata lungo i contorni dove c'e' un contorno
export const CAMPO = `#version 300 es
precision highp float; in vec2 v; out vec4 O; uniform sampler2D uA,uB; uniform vec2 uPx;
void main(){
  vec3 c[9]; int k=0; for(int j=-1;j<=1;j++) for(int i=-1;i<=1;i++) c[k++]=textureLod(uA,v+vec2(i,j)*uPx*1.3,0.).rgb;
  vec3 gx=c[2]+2.*c[5]+c[8]-c[0]-2.*c[3]-c[6], gy=c[6]+2.*c[7]+c[8]-c[0]-2.*c[1]-c[2];
  float E=dot(gx,gx),G=dot(gy,gy),F=dot(gx,gy), e=sqrt(E+G)*.25, th=.5*atan(2.*F,E-G)+1.5708;
  vec2 s=vec2(0.); float w=0.; for(int j=-2;j<=2;j++) for(int i=-2;i<=2;i++){ float q=exp(-float(i*i+j*j)*.3); s+=texture(uB,v+vec2(i,j)*uPx*1.6).xy*q; w+=q; } s/=w;
  vec2 b=vec2(cos(2.*th),sin(2.*th)); s=mix(s,b,smoothstep(.10,.45,e)*.85); O=vec4(s,e,texture(uA,v).a);
}`;

export const TRATTO_V = `#version 300 es
precision highp float; precision highp int;
in vec2 q; out vec2 vq; out vec3 c1,c2; out float vs,va,vl;
uniform sampler2D uA0,uB0,uG0,uA1,uB1,uG1; uniform vec2 uRes; uniform ivec2 uN; uniform float uCell,uLen,uWid,uLod,uLev,uT,uVita,uK,uKv,uTol; uniform vec2 uOr; uniform vec4 uM0,uM1; uniform ivec4 uRg;   // maniera: lunghezza, larghezza, turbolenza, colore rotto
${RUMORE}
vec4 A(bool b,vec2 p,float l){ return b?textureLod(uA1,p,l):textureLod(uA0,p,l); }
vec4 G(bool b,vec2 p){ return b?textureLod(uG1,p,0.):textureLod(uG0,p,0.); }
void main(){
  bool FI=uLev>4.5; uint n=FI?uint(uRg.z*uRg.w):uint(uN.x*uN.y), id=(uint(gl_InstanceID)*2654435761u)%n; if(FI) id=uint(uRg.y+int(id)/uRg.z)*uint(uN.x)+uint(uRg.x+int(id)%uRg.z); float hh=H1(id*7u+uint(uLev)*991u);
  float fa=uT/uVita+hh, gen=floor(fa), a=fract(fa); uint s=U(id*31u+uint(gen+64.)*7919u+uint(uLev)*104729u);
  float r1=H1(s),r2=H1(s+1u),r3=H1(s+2u),r4=H1(s+3u),r5=H1(s+4u);
  vec2 cell=vec2(id%uint(uN.x),id/uint(uN.x)), p0=((cell+.5+(vec2(r1,r2)-.5)*1.25)*uCell)/uRes*1.2-.1;
  float kb=uK-a*uVita*uKv, so=.52*clamp(length((p0-uOr)*vec2(uRes.x/uRes.y,1.)),0.,1.15)/1.15+.16*vn(p0*5.)+.06*r5; bool B=uK>0.&&kb>so;
  float gesto=uK>0.?exp(-pow((kb-so-.05)/.13,2.)):0.; vec4 M=B?uM1:uM0;
  gl_Position=vec4(2.,2.,2.,1.); vq=q; vs=0.; va=0.; vl=0.; c1=c2=vec3(0.);
  vec2 ve=(B?textureLod(uB1,p0,0.):textureLod(uB0,p0,0.)).zw*uVita; float lv=length(ve); ve*=min(1.,.20/max(lv,1e-4)); ve.x*=uRes.y/uRes.x;
  vec2 p=p0+ve*(a-.5); vec4 g=G(B,p);
  float fine=max(g.z*1.5,g.w); if(uLev>2.5&&uLev<3.5&&fine<.10+.30*r5&&gesto<.2) { if(r4>.22) return; } if(uLev>3.5&&fine<.22+.4*r5) return; if(FI&&g.w<.62) return; bool fg=g.w>.62; if(fg&&uLev<1.5) return;
  vec4 col=A(B,p,uLod); vec3 k0=col.rgb;
  // il gesto: lungo la forma, con un po' di mano
  float W=uWid*(fg?(uLev<2.5?.55:.80):M.y)*mix(.65,1.45,r3*r3)*(1.+.5*gesto)*mix(1.,.62,smoothstep(.15,.5,g.z)); if(uLev>2.5&&uLev<3.5&&r5<.62) W*=mix(1.,.75,smoothstep(.13,.30,g.z)); float Ln=uLen*(fg?.8:M.x)*mix(.55,1.35,r4)*(1.+.9*gesto+min(lv*3.,.9));
  float sv=smoothstep(0.,.30,a), ss_=-1.+(q.x+1.)*sv; vec2 px=uRes, pos=p*px; float dirs=ss_<0.?-1.:1., resto=abs(ss_)*Ln*.5, ds=max(Ln*.5/5.,1.); vec2 d0; { float th=.5*atan(g.y,g.x); d0=vec2(cos(th),sin(th)); }
  float mano=(vn(p0*vec2(4.,5.)+uLev*9.)-.5)*M.z*2.2+(r5-.5)*M.z; if(length(g.xy)<.15) mano+=(r3-.5)*1.2; float cm=cos(mano),sm=sin(mano); vec2 d=mat2(cm,sm,-sm,cm)*d0; if(gesto>.01){ vec2 ra=normalize((p-uOr)*px+.01), to=vec2(-ra.y,ra.x); if(dot(to,d)<0.) to=-to; d=normalize(mix(d,to,gesto*.8)); }
  vec2 dp=d; d*=dirs; 
  for(int i=0;i<5;i++){ if(resto<=0.) break; float st=min(ds,resto); vec2 nx=pos+d*st; vec3 cn=A(B,nx/px,max(uLod-1.,0.)).rgb; if(distance(cn,k0)>uTol+gesto*.6) break; pos=nx; resto-=st;
    vec4 gg=G(B,pos/px); float th=.5*atan(gg.y,gg.x)+mano; vec2 e=vec2(cos(th),sin(th)); if(dot(e,d)<0.) e=-e; if(gesto<.3) d=normalize(mix(d,e,.75)); }
  vec2 no=vec2(-d.y,d.x)*dirs; float pr=pow(max(1.-pow(abs(q.x),2.3),0.),.62)*mix(.86,1.,n1(q.x*1.5+r1*50.)); float mo=1.-smoothstep(.80,1.,a);
  pos+=no*q.y*W*.5*pr*mix(.35,1.,mo);
  vec3 kb1=A(B,p+vec2(-dp.y,dp.x)*W*.75/px,uLod).rgb; if(distance(kb1,k0)>uTol*1.3) kb1=k0;
  float con=(uLev>2.5&&uLev<3.5)?step(r5,.62)*smoothstep(.13,.30,g.z)*(1.-gesto):0.; vec3 scu=mix(vec3(.055,.085,.085),k0*.25,.35); k0=mix(k0,scu,con*.86); kb1=mix(kb1,scu,con*.70); float ro=M.w*(1.-.6*con); vec3 j=vec3(r1-.5,(r1-.5)*.6+(r2-.5)*.4,(r2-.5)*.7); c1=k0*(1.+ro*(r4-.5)*.8)+j*ro*.28; c2=kb1*(1.+ro*(r5-.5)*.9)+j.zxy*ro*.34;
  vs=r2*90.; va=mix(.90,1.,r1); vl=W; gl_Position=vec4(pos/px*2.-1.,0.,1.);
}`;
export const TRATTO_F = `#version 300 es
precision highp float; precision highp int; in vec2 vq; in vec3 c1,c2; in float vs,va,vl; layout(location=0) out vec4 O; layout(location=1) out vec4 Hh;
${RUMORE}
void main(){
  float y=vq.y,x=vq.x, se=n1(y*vl*.32+vs), sg=n1(y*vl*.09+vs*3.), lu=n1(x*2.3+vs*7.);      // setole fini, gruppi di setole
  float se2=n1(y*vl*.32+vs+.8);
  float te=.88+.12*se-abs(x), bo=1.-abs(y); float al=smoothstep(0.,.10+.10*sg,te)*smoothstep(0.,min(3.2/max(vl,1.),.5)+.10*sg,bo);
  float secco=smoothstep(.35,1.,x*.9)*smoothstep(.50,.85,se+.25*(1.-sg)); al*=1.-.85*secco;
  if(al<.02) discard;
  float m=smoothstep(.25,.75,.5+.42*y+.55*(sg-.5)+.22*(lu-.5)); vec3 c=mix(c1,c2,m)*(1.+.10*(se-.5)+.08*(sg-.5));
  O=vec4(clamp(c,0.,1.),al*va); float cr=smoothstep(.45,.05,bo)*.5; Hh=vec4(.32+.30*se+.22*sg+cr*.35-.12*x,0.,0.,al*va);
}`;

// l'imprimitura: il colore del mondo steso magro sotto le pennellate, netto solo sulle figure
export const FONDO = `#version 300 es
precision highp float; precision highp int; in vec2 v; layout(location=0) out vec4 O; layout(location=1) out vec4 Hh; uniform sampler2D uA0,uA1; uniform float uK; uniform vec2 uOr,uRes;
${RUMORE}
void main(){ float so=.52*clamp(length((v-uOr)*vec2(uRes.x/uRes.y,1.)),0.,1.15)/1.15+.16*vn(v*5.)+.03; bool B=uK>0.&&uK-.12>so; float f=B?textureLod(uA1,v,0.).a:textureLod(uA0,v,0.).a, l=f>.62?0.:3.2; vec3 c=B?textureLod(uA1,v,l).rgb:textureLod(uA0,v,l).rgb;
  float g=vn(v*uRes/uRes.y*vec2(260.,40.)); c=mix(c,vec3(.34,.24,.15),f>.62?.04:.10+.22*g); O=vec4(c,1.); Hh=vec4(.25+.12*g,0.,0.,1.); }`;

export const FINE = `#version 300 es
precision highp float; precision highp int; in vec2 v; out vec4 O; uniform sampler2D uC,uH,uF; uniform vec4 uFr; uniform vec2 uRes; uniform float uFade,uFi; uniform vec3 uCarta;
${RUMORE}
void main(){
  vec2 e=1./uRes; float s=uRes.y/1350.; vec2 d=e*1.2*s; 
  float hx=texture(uH,v+vec2(d.x,0.)).r-texture(uH,v-vec2(d.x,0.)).r, hy=texture(uH,v+vec2(0.,d.y)).r-texture(uH,v-vec2(0.,d.y)).r;
  float gx=texture(uH,v+vec2(d.x*4.,0.)).r-texture(uH,v-vec2(d.x*4.,0.)).r, gy=texture(uH,v+vec2(0.,d.y*4.)).r-texture(uH,v-vec2(0.,d.y*4.)).r;
  vec3 n=normalize(vec3(-(hx*.9+gx*.5),-(hy*.9+gy*.5),1.)), l=normalize(vec3(-.55,.70,.75)); float nl=dot(n,l)/l.z, sp=pow(max(dot(reflect(-l,n),vec3(0.,0.,1.)),0.),26.);
  vec3 c=texture(uC,v).rgb;
  if(uFi>0.){ vec2 f=(v-uFr.xy)/uFr.zw+(vec2(vn(v*uRes/s*.05),vn(v*uRes/s*.05+9.))-.5)*vec2(.004,.016); if(f.x>0.&&f.x<1.&&f.y>0.&&f.y<1.){ float a=texture(uF,f).r,ax=texture(uF,f+vec2(.004,0.)).r-texture(uF,f-vec2(.004,0.)).r,ay=texture(uF,f+vec2(0.,.016)).r-texture(uF,f-vec2(0.,.016)).r; float k=smoothstep(.35,.6,a)*uFi; c=mix(c,vec3(.95,.90,.78)*(.92+.12*vn(v*uRes/s*.12)),k); n=normalize(vec3(n.xy*(1.-.5*k)-vec2(ax,ay)*.9*uFi,1.)); } } vec2 g=v*uRes/s; float lm=dot(c,vec3(.3,.55,.15)), gr=mix(.30,1.,smoothstep(.10,.72,lm)); n=normalize(vec3(n.xy*gr,n.z)); nl=dot(n,l)/l.z; sp*=gr; float tr=(.5+.5*sin(g.x*1.7))*(.5+.5*sin(g.y*1.7)); 
  c*=mix(1.,nl,.55); c+=sp*.16*(.35+c); float ma=vn(g*.012)+.5*vn(g*.05); c*=1.+(tr-.5)*mix(.13,.035,smoothstep(.1,.6,lm))*smoothstep(.45,1.05,ma); c*=.965+.07*vn(g*.006+3.); float lu=dot(c,vec3(.3,.55,.15)); c=mix(vec3(lu),c,1.02); c+=(h2(g)-.5)*.012; O=vec4(mix(uCarta,c,uFade),1.);
}`;
