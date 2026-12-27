// Il costume: maniche troppo lunghe, casacca a campana, gorgiera, calzoni larghi. Chi 0: calotta nera e bottoni neri. Chi 1: cono bianco e bottoni rossi.
export const PIERROT = n => `
#define NF ${n}
uniform vec3 uJ[NF*24],uJ1[NF*24]; uniform vec4 uF[NF]; float gO; int gW,gK; float gH; vec3 gL3;
#define J(k) uJ[w*24+(k)]
#define J1(k) uJ1[w*24+(k)]
float capo(vec3 p,vec3 a,vec3 b,float r1,float r2,out float h){ vec3 pa=p-a,ba=b-a; h=clamp(dot(pa,ba)/max(dot(ba,ba),1e-6),0.,1.); return length(pa-ba*h)-mix(r1,r2,h); }
void parte(inout float d,float e,int w,int k,float h){ if(e<d){ d=e; gW=w; gK=k; gH=h; } }
float pier(vec3 p,int w){ float s=uF[w].x; if(s<=0.) return 1e4; vec3 c=mix(J(0),J(3),.2); float bd=length(p-c)-1.32*s; if(bd>.5*s) return bd;
  p=(p-c)/s; 
  #define Q(k) ((J(k)-c)/s)
  float d=1e3,h,h2,e; vec3 F=J(21)-J(3), Rt=J(23), ch=Q(1), or=Q(20), ax=normalize(or-ch), Fr=normalize(cross(Rt,-ax)), Rr=cross(-ax,Fr);
  // casacca
  vec3 q=p-ch; float an=atan(dot(q,Rr),dot(q,Fr)); e=capo(p,ch-ax*.06,or,.138,.262,h); float pi_=h*h*(.022*sin(an*8.+h*3.)+.010*sin(an*17.-h*3.)); e=max(e+pi_,dot(p-or,ax)-.02-.03*sin(an*4.)); parte(d,e*.86,w,0,h);
  // gambe
  for(int g=0;g<2;g++){ int b=12+g*4; float l=capo(p,Q(b),Q(b+1),.108,.086,h), k=capo(p,Q(b+1),Q(b+2),.084,.104,h2); vec3 ca=Q(b+2), sd=normalize(ca-Q(b+1)); k=max(k+.007*sin(h2*9.+an*5.+float(g)*2.),dot(p-ca,sd)+.015); float u=smin(l,k,.07); parte(d,u,w,k<l?2+g*2:1+g*2,k<l?h2:h); parte(d,capo(p,ca+sd*.03,Q(b+3),.040,.026,h),w,5+g,h); }
  // braccia
  for(int g=0;g<2;g++){ int b=4+g*4; float l=capo(p,Q(b),Q(b+1),.072,.070,h), k=capo(p,Q(b+1),Q(b+2),.068,.088,h2), z,t=capo(p,Q(b+2),Q(b+3),.086,.016,z); k+=.006*sin(h2*8.+an*5.); float u=smin(smin(l,k,.05),t,.06); parte(d,u,w,t<k?9+g*3:k<l?8+g*3:7+g*3,t<k?z:k<l?h2:h); }
  // gorgiera
  vec3 nk=Q(2), up=normalize(nk-ch+F*.05*0.); q=p-nk-up*.018; vec3 rx=normalize(cross(up,F)), rz=cross(rx,up); vec3 k3=vec3(dot(q,rx),dot(q,up),dot(q,rz)); float r=length(k3.xz), ag=atan(k3.x,k3.z); e=max(abs(k3.y-.024*sin(ag*16.)*smoothstep(.05,.22,r)+r*r*.8)-.020,r-.240-.010*sin(ag*16.+1.5)); parte(d,e*.6,w,13,r/.245);
  // testa
  vec3 hd=Q(3), hz=normalize(F), hx=normalize(cross(up,hz)), hy=cross(hz,hx); q=p-hd; k3=vec3(dot(q,hx),dot(q,hy),dot(q,hz)); vec3 z3=k3; z3.y+=.012; 
  float te=length(z3*vec3(1.16,.86,1.02))-.108; te=smin(te,length(k3-vec3(0.,-.085,.052))-.045,.07); te=smin(te,capo(k3,vec3(0.,.012,.098),vec3(0.,-.028,.128),.010,.016,h),.030); te=min(te,length(k3-vec3(0.,-.10,0.))-.05);
  if(te<d){ gL3=k3; } parte(d,te*.9,w,14,0.);
  if(uF[w].y<.5){ float cu=max(length(z3*vec3(1.13,.84,1.0)-vec3(0.,.004,-.006))-.117,-(k3.y*.80-k3.z*.62-.012)); parte(d,cu*.9,w,15,0.); }
  else { vec3 tp=Q(22); float co=capo(p,hd+hy*.055-hz*.02,tp,.118,.012,h); co=max(co,-(k3.y*.95-k3.z*.30-.040)); parte(d,co*.9,w,16,h); parte(d,length(p-tp)-.048,w,17,0.); parte(d,length(p-mix(hd+hy*.06,tp,.40)-hz*.095)-.032,w,17,0.); }
  // bottoni
  if(gO<.5) for(int i=0;i<3;i++){ float u=.10+.33*float(i); vec3 bp=mix(ch-ax*.06,or,u)+Fr*(mix(.138,.262,u)+.010); parte(d,length(p-bp)-.040,w,17,0.); }
  return min(d*s*.92,1e4); }
#define FIG 40.
void figure(inout float d,vec3 p){ for(int w=0;w<NF;w++){ int a=gW,b=gK; float h=gH; vec3 l=gL3; float e=pier(p,w); if(e<d){ d=e; gM=FIG; } else { gW=a; gK=b; gH=h; gL3=l; } } }
// colore: chi 0 ha le ombre blu, chi 1 le ha rosa sangue
void matPier(vec3 p,vec3 n,out vec3 ch,out vec3 sc,out vec3 ta,inout vec3 pv,out float fi){ int w=gW,k=gK; bool u=uF[w].y>.5; ch=u?vec3(.985,.915,.800):vec3(.965,.955,.890); sc=u?vec3(.520,.350,.310):vec3(.195,.325,.395); fi=uF[w].x>8.?.22:.85; ivec2 b=ivec2(1,20);
  if(k==1) b=ivec2(12,13); else if(k==2) b=ivec2(13,14); else if(k==3) b=ivec2(16,17); else if(k==4) b=ivec2(17,18); else if(k==5) b=ivec2(14,15); else if(k==6) b=ivec2(18,19); else if(k==7) b=ivec2(4,5); else if(k==8) b=ivec2(5,6); else if(k==9) b=ivec2(6,7); else if(k==10) b=ivec2(8,9); else if(k==11) b=ivec2(9,10); else if(k==12) b=ivec2(10,11); else if(k==13) b=ivec2(2,2); else if(k>=14) b=ivec2(3,3);
  vec3 a0=J(b.x),b0=J(b.y),a1=J1(b.x),b1=J1(b.y); pv=p+mix(a1-a0,b1-b0,gH); ta=b.x==b.y?vec3(0.):b0-a0; if(k==17) { b=ivec2(3,3); }
  vec3 blu=vec3(.055,.065,.085);
  if(k==5||k==6){ ch=u?vec3(.58,.09,.07):blu*2.2; sc=u?vec3(.20,.03,.04):blu; }
  float ff=fi;
  if(k==17){ ch=u?vec3(.66,.10,.07):blu*2.4; sc=u?vec3(.25,.03,.04):blu; fi=1.; ta=vec3(0.); }
  if(k==15){ ch=blu*2.6; sc=blu; ta=cross(n,J(21)-J(3)); fi=1.; }
  if(k==16){ ta=J(22)-J(3); fi=1.; }
  if(k==13){ vec3 q=p-J(2); ta=q-dot(q,n)*n; fi=1.; sc=mix(sc,ch,.22); }
  if(k==14){ fi=1.; vec3 q=gL3; ta=vec3(0.,1.,0.); sc=mix(sc,ch,.30); float x=abs(q.x); 
    if(q.z>0.){ float oc=length((vec2(x-.043,q.y-.012)-vec2(0.,-.05*(x-.043)))*vec2(1.,1.75)); float om=smoothstep(.040,.012,oc); ch=mix(ch,vec3(.42,.36,.36),om*.75); sc=mix(sc,vec3(.10,.10,.13),om*.8); float pu=smoothstep(.019,.012,oc); ch=mix(ch,blu,pu); sc=mix(sc,blu*.7,pu);
      float so=smoothstep(.0075,.003,abs(q.y-.052+.9*(x-.05)*(x-.05)*6.-(.030-x)*.25))*step(.014,x)*step(x,.078); ch=mix(ch,blu,so); sc=mix(sc,blu,so);
      float ri=uF[w].w; if(ri>.02){ float e0=smoothstep(.034,.026,oc); vec3 pe=u?vec3(.985,.915,.800):vec3(.965,.955,.890); ch=mix(ch,pe,e0*.9); sc=mix(sc,pe*.62,e0*.9); float ar=smoothstep(.0065,.003,abs(q.y-.020+(x-.043)*(x-.043)*16.))*step(abs(x-.043),.027); ch=mix(ch,blu,ar); sc=mix(sc,blu,ar); } float bo=(ri>.02?0.:1.)*smoothstep(.0,.006,.0125-abs(q.y+.066+x*x*7.)-x*.22); if(ri>.02){ float ma=.050,y0=-.054+x*x*7.,y1=y0-.050*ri*(1.-x*x/(ma*ma)); float ap=step(x,ma)*smoothstep(-.001,.002,y0-q.y)*smoothstep(-.001,.002,q.y-y1); ch=mix(ch,vec3(.30,.03,.05),ap); sc=mix(sc,vec3(.16,.02,.04),ap); float de=ap*smoothstep(.012,.009,y0-q.y); ch=mix(ch,vec3(.97,.94,.85),de); sc=mix(sc,vec3(.75,.72,.66),de); float li=step(x,ma+.006)*smoothstep(.007,.004,min(abs(q.y-y0),abs(q.y-y1)))*(1.-ap); ch=mix(ch,vec3(.72,.10,.08),li); sc=mix(sc,vec3(.34,.04,.05),li); } ch=mix(ch,vec3(.72,.10,.08),bo); sc=mix(sc,vec3(.34,.04,.05),bo); float gu=smoothstep(.034,.008,length(vec2(x-.058,q.y+.034))); ch=mix(ch,vec3(.93,.52,.40),gu*(u?.65:.28));
      if(!u){ float la=smoothstep(.0,.004,.0085-length(vec2(q.x-.045,max(q.y+.036,-(q.y+.036)*.55)))); ch=mix(ch,blu,la); sc=mix(sc,blu,la); } }
    if(u&&(q.z<.02+.25*q.y&&q.y>-.05)){ ch=vec3(.30,.10,.06); sc=vec3(.10,.03,.03); } }
  if(uF[w].x>8.) fi=min(fi,k>=14?.55:.30);
}
`;
