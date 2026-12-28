import sys; I=int(sys.argv[1]); sys.argv=["x"]; sys.path.insert(0,"/home/user/Sito/E_FINITA/tempera")
import re, soundfile as sf, clona
src=open(clona.__file__).read()
if "[it]" in src: exec(compile(src.replace("[it]","[ru]").split("if __name__")[0],clona.__file__,"exec"),clona.__dict__)
C=clona.Clona(1); W="Раз! Два! Три! Четыре! Пять! Шесть! Семь! Восемь! Девять! Десять!".split()
for j,w in enumerate(W):
    if j%4==I: x,ok=C.say("teo_vivo",w,1.1,50+j,.8,.35); sf.write(f"/home/user/Sito/DESYAT/voci/{j+1}.wav",x,48000); print(j+1,len(x)/48000,ok,flush=True)
