import cv2,numpy as np,glob,sys
rng=np.random.default_rng(1)
def logo(files,box,pad=70):
    x,y,w,h=box; prev=cv2.imread(files[0]); tpl=cv2.cvtColor(prev,cv2.COLOR_BGR2GRAY)[y:y+h,x:x+w]; px,py=x,y
    out=[]
    for f in files:
        im=cv2.imread(f); g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY)
        x0,y0=max(0,px-pad),max(0,py-pad); s=g[y0:py+h+pad,x0:px+w+pad]
        r=cv2.matchTemplate(s,tpl,cv2.TM_CCOEFF_NORMED); _,v,_,l=cv2.minMaxLoc(r)
        px,py=x0+l[0],y0+l[1]; tpl=g[py:py+h,px:px+w]
        out.append((im,px,py,v))
    return out
def clean(im,x,y,w,h,k,thr):
    roi=im[y-14:y+h+14,x-14:x+w+14]; g=cv2.cvtColor(roi,cv2.COLOR_BGR2GRAY).astype(np.float32)
    bg=cv2.medianBlur(g.astype(np.uint8),k).astype(np.float32)
    m=((g-bg)>thr).astype(np.uint8); m[:6]=0; m[-6:]=0; m[:,:6]=0; m[:,-6:]=0
    return roi,m
def fill(roi,m):
    f=cv2.inpaint(roi,m*255,7,cv2.INPAINT_TELEA).astype(np.float32)
    a=cv2.GaussianBlur(m.astype(np.float32),(0,0),1.2)[...,None]; a=np.clip(a*1.6,0,1)
    n=cv2.GaussianBlur(rng.normal(0,3.2,roi.shape[:2]).astype(np.float32),(0,0),.8)[...,None]
    return np.clip(roi*(1-a)+(f+n)*a,0,255).astype(np.uint8)
# A
A=sorted(glob.glob('lens/a*.png')); B=sorted(glob.glob('lens/b*.png'))
bx=(328,204,56,40); mins=1
for f,(im,x,y,v) in zip(A,logo(A,bx)):
    mins=min(mins,v); roi,m=clean(im,x,y,*bx[2:],31,14); m=cv2.dilate(m,np.ones((5,5),np.uint8)); im[y-14:y+bx[3]+14,x-14:x+bx[2]+14]=fill(roi,m); cv2.imwrite(f.replace('lens/a','lens/ca'),im)
print('A',mins); mins=1
bx=(150,98,118,80); orig={f:cv2.imread(f) for f in B}
for f,(im,x,y,v) in zip(B,logo(B,bx)):
    mins=min(mins,v); roi,m=clean(im,x,y,*bx[2:],41,9); m=cv2.dilate(m,np.ones((7,7),np.uint8)); im[y-14:y+bx[3]+14,x-14:x+bx[2]+14]=fill(roi,m)
    # luce rossa: solo dentro le lenti, seguendo il movimento della montatura
    if f==B[0]: ref=cv2.cvtColor(orig[f],cv2.COLOR_BGR2GRAY)[80:215,630:820]
    _,_,_,l=cv2.minMaxLoc(cv2.matchTemplate(cv2.cvtColor(orig[f],cv2.COLOR_BGR2GRAY)[50:245,600:850],ref,cv2.TM_CCOEFF_NORMED))
    dx,dy=l[0]-30,l[1]-30
    S=1470/1202
    Ls=np.array([(280,90),(480,72),(518,115),(524,150),(505,215),(462,278),(400,330),(280,330)])*S+(dx,dy)
    Rs=np.array([(664,150),(668,100),(740,70),(1010,70),(1010,330),(800,330),(735,268),(690,215)])*S+(dx,dy)
    lens=np.zeros(im.shape[:2],np.uint8); cv2.fillPoly(lens,[Ls.astype(np.int32)],1); cv2.fillPoly(lens,[Rs.astype(np.int32)],1)
    bl,g,R=[im[...,i].astype(np.float32) for i in range(3)]
    core=((R>95)&(R-g>50)&(R-bl>35)).astype(np.uint8)*lens
    band=np.zeros_like(core); band[int(225*S+dy)-40:int(225*S+dy)+45]=1; core*=band
    core=cv2.dilate(core,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(13,13)))*lens
    r2=cv2.inpaint(im,core*255,5,cv2.INPAINT_TELEA).astype(np.float32)
    near=np.clip(cv2.GaussianBlur(cv2.dilate(core,np.ones((71,121),np.uint8)).astype(np.float32),(0,0),14)*1.2,0,1)*cv2.GaussianBlur(cv2.erode(lens,np.ones((5,5),np.uint8)).astype(np.float32),(0,0),2)
    r2[...,2]-=np.clip(r2[...,2]-1.45*r2[...,1]-5,0,None)*near*.92
    r2+=cv2.GaussianBlur(rng.normal(0,3,im.shape[:2]).astype(np.float32),(0,0),.8)[...,None]*core[...,None]
    cv2.imwrite(f.replace('lens/b','lens/cb'),np.clip(r2,0,255).astype(np.uint8))
print('B',mins)
