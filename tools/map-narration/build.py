import json, numpy as np, wave, re
from scipy.ndimage import binary_closing
SR=44100
def load(f):
    w=wave.open(f); return np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).astype(np.float32)/32768
SRC={'SF':load('/home/claude/audio/sf_clean2.wav'),'Z':load('zoom.wav')}
def mask(x):
    hop=SR//100; n=len(x)//hop; r=np.sqrt((x[:n*hop].reshape(n,hop)**2).mean(1)); db=20*np.log10(r+1e-9)
    thr=np.percentile(db,10)+5; m=db>thr; return binary_closing(m,structure=np.ones(25))
M={k:mask(v) for k,v in SRC.items()}
AUD=dict(SRC); AUD['SF']=load('/home/claude/fix/sf_clean3.wav')   # Dec 9 pm: adaptive echo removal; masks and cut points stay from sf_clean2
def snap(src,t,rad=0.8,prefer=None):
    """move t to the middle of the nearest silence (non-speech run) within rad seconds"""
    m=M[src]; i=int(t*100); best=None
    for d in range(0,int(rad*100)):
        for j in (i-d,i+d):
            if 0<=j<len(m) and not m[j]:
                a=j
                while a>0 and not m[a-1]: a-=1
                b=j
                while b<len(m)-1 and not m[b+1]: b+=1
                return ((a+b)/2)/100
    return t
def quiet(src,a,b):
    x=SRC[src]; hop=441; i0=int(a*SR); n=int((b-a)*SR)//hop
    r=[np.sqrt(np.mean(x[i0+k*hop:i0+(k+1)*hop]**2)) for k in range(n)]
    k=int(np.argmin(np.convolve(r,np.ones(5)/5,'same'))); return a+k*hop/SR
def lvl(x):  # loudness-ish normalize speech parts to -20 dBFS rms
    m=np.abs(x)>0.02; r=np.sqrt(np.mean(x[m]**2)) if m.sum()>100 else 0.05
    return x*(10**(-20/20)/r)
# ---------- main narration EDL: (source, start, end); cuts inside are listed as separate segments
EDL=[('Z',1814.0,1833.2),('Z',1835.6,1850.9),
     ('SF',62.6,566.0),           # scene 2 "The fundamentum." through "...what we here are calling self."
     ('SF',1134.7,1158.75),        # final clean take: "As the tension begets ... discerns a concept, finity."
     ('SF',599.0,647.5),           # "The Ra Contact, 13.12" and the upper-screen explanation
     ('SF',1158.75,2132.1),('SF',2134.0,2296.2)]        # "The self, the phenomenon of Ra's Finity..." to the end
CUTS=[('SF',2141.0,2142.6)]        # placeholder: ", Danny's insight" (refined below)
FIXED={('SF',2132.1):(2131.95,2132.3),('SF',2134.0):(2133.6,2134.2),('SF',1134.7):(1134.4,1135.1),('SF',1158.75):(1158.3,1159.2),('SF',599.0):(598.6,599.6)}
def place(s,t):
    if (s,t)==('SF',62.6): return t
    if (s,t) in FIXED: return quiet(s,*FIXED[(s,t)])
    return snap(s,t)
EDL=[(s,place(s,a),place(s,b)) for s,a,b in EDL]
# build with silence compression (> 2.0 s -> 1.2 s), keeping a source->edited time map
out=[]; tmap=[]  # (src, src_t, edit_t)
pos=0
def emit(arr): 
    global pos; out.append(arr); pos+=len(arr)
for SEG,(s,a,b) in enumerate(EDL):
    x=lvl(AUD[s][int(a*SR):int(b*SR)].copy()); m=M[s][int(a*100):int(b*100)]
    # find silences
    i=0; runs=[]
    while i<len(m):
        if not m[i]:
            j=i
            while j<len(m) and not m[j]: j+=1
            if (j-i)>200: runs.append((i,j))
            i=j
        else: i+=1
    cur=0
    for (i0,j0) in runs:
        tmap.append((s,a+cur/100,pos/SR,SEG)); emit(x[cur*441:i0*441+int(0.6*SR)]); 
        tmap.append((s,a+(j0-60)/100,pos/SR,SEG)); cur=j0-60
    tmap.append((s,a+cur/100,pos/SR,SEG)); emit(x[cur*441:]); tmap.append((s,b,pos/SR,SEG))
    emit(np.zeros(int(0.5*SR),np.float32))
main=np.concatenate(out)
def e(src,t):
    """edited time of source time t"""
    pts=[(st,et) for s,st,et in tmap if s==src]
    cand=None
    for k in range(len(pts)-1):
        (s0,e0),(s1,e1)=pts[k],pts[k+1]
        if s0<=t<=s1 and s1>s0 and (e1-e0)>=0:
            if (e1-e0)<(s1-s0)-0.05 and e1-e0<1.3: return e0+min(t-s0,e1-e0)  # compressed silence
            return e0+(t-s0)*(e1-e0)/(s1-s0)
    return None
json.dump({'tmap':tmap,'EDL':EDL},open('edl.json','w'))
np.save('main_edit.npy',main)
print('main length', round(len(main)/SR,1),'s', 'segments',EDL)
