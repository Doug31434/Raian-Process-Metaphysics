#!/bin/sh
# (Dec 10) after build.py: silence the rustle before the first word (0-3.97 s), then normalize in linear mode
# (two passes), so quiet stretches are never pumped up the way loudnorm's dynamic mode did at the start
for n in map ft; do
  python3 - "$n" <<'P'
import sys,wave,numpy as np
n=sys.argv[1]; w=wave.open(n+'.wav'); p=w.getparams(); a=np.frombuffer(w.readframes(w.getnframes()),np.int16).copy(); w.close()
sr=p.framerate; ch=p.nchannels; cut=int(3.97*sr)*ch; fade=int(0.03*sr)*ch
a[:cut]=0; a[cut:cut+fade]=(a[cut:cut+fade]*np.linspace(0,1,fade)).astype(np.int16)
o=wave.open(n+'_clean.wav','w'); o.setparams(p); o.writeframes(a.tobytes()); o.close()
P
  set -- $(ffmpeg -hide_banner -i ${n}_clean.wav -af loudnorm=I=-20:TP=-1.5:LRA=11:print_format=json -f null - 2>&1 | sed -n '/{/,/}/p' | python3 -c "import sys,json;d=json.load(sys.stdin);print(d['input_i'],d['input_tp'],d['input_lra'],d['input_thresh'],d['target_offset'])")
  ffmpeg -hide_banner -loglevel error -y -i ${n}_clean.wav -af "loudnorm=I=-20:TP=-1.5:LRA=11:measured_I=$1:measured_TP=$2:measured_LRA=$3:measured_thresh=$4:offset=$5:linear=true" -ar 44100 -ac 1 -b:a 64k $n.mp3
done
