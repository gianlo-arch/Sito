# Mixa le 15 battute (voci/NN.wav, già normalizzate) sul montaggio rivisto, con ducking della musica.
import subprocess
T=[17.3,21.1,21.7,24.4,26.0,27.5,44.6,47.3,57.3,65.0,70.0,74.8,92.4,105.5,108.3]
inp=["-i","hf/rivisto.mp4"]; parts=[]
for i,t in enumerate(T):
    inp+=["-i",f"vp/{i:02d}.wav"]; d=int(t*1000)
    parts.append(f"[{i+1}:a]adelay=delays={d}:all=1,apad=whole_dur=118.833[v{i}]")
n=len(T)
fg=";".join(parts)+";"+"".join(f"[v{i}]" for i in range(n))+f"amix=inputs={n}:normalize=0:duration=longest,atrim=0:118.833,asplit=3[vox1][vox2][vox3];[0:a][vox1]sidechaincompress=threshold=0.02:ratio=3:attack=30:release=500[duck];[duck][vox2]amix=inputs=2:normalize=0,alimiter=limit=0.95[aout]"
subprocess.run(["ffmpeg","-loglevel","error","-y"]+inp+["-filter_complex",fg,"-map","0:v","-map","[aout]","-c:v","copy","-c:a","aac","-b:a","256k","-t","118.833","hf/primavera_voci.mp4","-map","[vox3]","-c:a","pcm_s16le","vox.wav"],check=True)
