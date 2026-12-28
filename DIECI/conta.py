import sys; I=int(sys.argv[1]); sys.argv=["x"]; sys.path.insert(0,"/home/user/Sito/E_FINITA/tempera")
import soundfile as sf; from clona import Clona
C=Clona(1); W="Uno! Due! Tre! Quattro! Cinque! Sei. Sette! Otto! Nove! Dieci!".split()
for j,w in enumerate(W):
    if j%4==I: x,ok=C.say("nina_tenera" if w=="Sei." else "teo_vivo",w,.6 if w=="Sei." else .9,50+j,.8,.4); sf.write(f"voci/{j+1}.wav",x,48000)
