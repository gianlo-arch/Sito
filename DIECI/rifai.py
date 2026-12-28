"""Isolated words come out badly: say three in a row and cut out the one that is needed."""
import sys; sys.argv=["x"]; sys.path.insert(0,"/home/user/Sito/E_FINITA/tempera")
import numpy as np, soundfile as sf; from clona import Clona
from parole import load, words; from voices import phrases
C=Clona(1)
for n,T,i,w in ((3,"Uno... due... tre!",2,"tre"),(8,"Sette... otto... nove!",1,"otto")):
    for k in range(2):
        x,ok=C.say("teo_vivo",T,.7,40+n+k,.7,.5); sf.write("suono_t.wav",x,48000); y=load("suono_t.wav"); L=phrases(y,.12,.03); W=words(y); print(n,k,[(round(a,2),round(b,2)) for a,b in L],W,flush=True)
        t=[q for a_,q in W if a_.lower().strip(".,!? ")==w]
        if t: a,b=min(L,key=lambda p:abs(p[0]-t[0])) if n==3 else (max(0,t[0]-.02),([q for a_,q in W if q>t[0]]+[t[0]+.6])[0]-.03); sf.write(f"voci/{n}.wav",y[int(a*48000):int(b*48000)],48000); break
