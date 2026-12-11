import numpy as np, wave
from scipy.signal import butter, sosfilt, fftconvolve, lfilter
SR=44100; B=0.8; LEAD=3.0
rng=np.random.default_rng(7)
def glottal(f0, n, vib_rate, vib_depth, jitter=0.002):
    t=np.arange(n)/SR
    drift=np.cumsum(rng.normal(0,1,n)); drift=drift/ (np.abs(drift).max()+1e-9)*jitter
    vib=vib_depth*np.sin(2*np.pi*vib_rate*t+rng.uniform(0,6.28))*np.clip(t/0.8,0,1)
    f=f0*(1+vib+drift); ph=np.cumsum(f)/SR
    x=2*(ph%1)-1                       # sawtooth source
    x=lfilter([1],[1,-0.9],x)          # soften toward a glottal tilt
    x+=rng.normal(0,0.15,n)            # breath
    return x
def formants(x, F):
    y=np.zeros_like(x)
    for fc,bw,g in F:
        sos=butter(2,[max(60,fc-bw/2),fc+bw/2],'band',fs=SR,output='sos'); y+=g*sosfilt(sos,x)
    return y
OO=[(320,90,1.0),(800,110,0.35),(2300,160,0.06)]
AH=[(700,110,1.0),(1150,120,0.55),(2500,180,0.10)]
EE=[(300,90,0.9),(2100,160,0.25),(2900,200,0.08)]
MM=[(250,80,1.0),(1000,200,0.05)]
def voice_part(f0, dur, segs, n_voices=8, oct_mult=1.0):
    n=int(dur*SR); out=np.zeros(n)
    for v in range(n_voices):
        src=glottal(f0*oct_mult*(1+rng.normal(0,0.0025)), n, rng.uniform(4.6,5.6), rng.uniform(0.006,0.012))
        # each segment: (start_frac, end_frac, formant set); crossfaded
        acc=np.zeros(n); t=np.arange(n)/n
        for a,b,F in segs:
            w=np.clip((t-a)/0.08,0,1)*np.clip((b-t)/0.08,0,1) if a>0 else np.clip((b-t)/0.08,0,1)
            if b>=1: w=np.clip((t-a)/0.08,0,1) if a>0 else np.ones(n)
            acc+=w*formants(src,F)
        d=int(rng.uniform(0,0.04)*SR); acc=np.concatenate([np.zeros(d),acc[:n-d]])
        out+=acc
    return out/n_voices
def env(n, att, rel_from, fade_to_end=False):
    t=np.arange(n)/SR; e=np.clip(t/att,0,1)**1.6
    if fade_to_end: e*=np.where(t>rel_from, np.clip(1-(t-rel_from)/(n/SR-rel_from),0,1)**1.3, 1)
    else: e*=np.where(t>rel_from, np.exp(-(t-rel_from)/0.35), 1)
    return e
tWho=LEAD; tAm=LEAD+2*B; tI=LEAD+4*B; END=LEAD+8*B
L=int((END+4)*SR); choir=np.zeros(L); notes=np.zeros(L)
def put(buf,t0,y):
    i=int(t0*SR); buf[i:i+len(y)]+=y[:len(buf)-i]
# the choir: a low hum, men an octave below the melody, women's voices softly at pitch
for f0,t0,dur,segs,fade in [
    (164.81,tWho,2*B+0.3,[(0,0.12,MM),(0.12,1.0,OO)],False),               # "(h)oo"
    (196.0, tAm, 2*B+0.3,[(0,0.7,AH),(0.7,1.0,MM)],False),                 # "a-m"
    (130.81,tI, 4*B+0.2,[(0,0.55,AH),(0.55,1.0,EE)],True)]:                # "a-ee", fading from beat two
    n=int(dur*SR)
    low=voice_part(f0,dur,segs,8,1.0); high=voice_part(f0,dur,segs,6,2.0)
    e=env(n,0.35,2*B if fade else dur-0.3,fade_to_end=fade)
    put(choir,t0-0.1,(low*1.0+high*0.35)*e)
choir=sosfilt(butter(2,3500,'low',fs=SR,output='sos'),choir)
# the instrument: the same notes, the E rising out of silence for three seconds before the choir enters
def tone(fr,t0,t1,att,rel,fade_from=None,tail=1.8):
    n=int((t1-t0+tail)*SR); tt=np.arange(n)/SR
    y=sum(a*np.sin(2*np.pi*fr*r*tt*(1+c/1200)+ph) for r,a,c,ph in [(1,1,0,0),(1,0.6,5,1.0),(2,0.14,0,0.3),(0.5,0.28,0,0.7)])
    d=t1-t0; e=np.where(tt<att,(tt/att)**2.2,1.0)*np.where(tt>d,np.exp(-(tt-d)/rel),1.0)
    if fade_from is not None: e=e*np.where(tt<fade_from,1,np.clip(1-(tt-fade_from)/(d-fade_from),0,1))
    return y*e
put(notes,0,tone(329.63,0,tAm,LEAD,0.9)); put(notes,tAm-0.15,tone(392.0,tAm-0.15,tI,0.5,0.9)); put(notes,tI-0.15,tone(261.63,tI-0.15,END,0.6,0.8,fade_from=2*B+0.15))
mix=notes/np.abs(notes).max()*0.6 + choir/np.abs(choir).max()*0.75
n=int(2.6*SR); ir=rng.normal(0,1,n)*np.exp(-np.arange(n)/SR/0.75); ir=sosfilt(butter(2,3200,'low',fs=SR,output='sos'),ir)
wet=fftconvolve(mix,ir)[:L]; mix=mix+0.3*wet/np.abs(wet).max()
mix=mix/np.abs(mix).max()*0.9
nz=np.where(np.abs(mix)>0.002)[0][-1]; mix=mix[:nz+int(0.1*SR)]
w=wave.open('/home/claude/audio10/sung_who2.wav','w'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix*32767).astype(np.int16).tobytes()); w.close()
print('dur %.2f'%(len(mix)/SR))
