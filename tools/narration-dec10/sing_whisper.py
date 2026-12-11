import parselmouth, numpy as np, wave
from parselmouth.praat import call
from scipy.signal import butter, sosfilt, fftconvolve, resample_poly
SR=44100; B=0.8; LEAD=3.0
raw=parselmouth.Sound('/home/claude/audio10/raw.wav')
def whisper(a,b,stretch):
    s=raw.extract_part(a,b,preserve_times=False); s=call(s,"Resample",16000,50)
    if stretch>1.01: s=call(s,"Lengthen (overlap-add)",70,300,stretch)
    lpc=call(s,"To LPC (burg)",18,0.025,0.005,50)
    noise=call("Create Sound from formula","n",1,0,s.duration,16000,"randomGauss(0,0.1)")
    w=call([lpc,noise],"Filter","no")
    x=w.values[0]; o=s.values[0]
    # follow the original's loudness, so the word keeps its shape
    def env(y,n=320): return np.sqrt(np.convolve(y**2,np.ones(n)/n,'same'))+1e-6
    x=x*env(o)/env(x); x=np.nan_to_num(x)
    x=resample_poly(x,441,160).astype(np.float32)
    f=int(0.03*SR); x[:f]*=np.linspace(0,1,f); k=int(0.12*SR); x[-k:]*=np.linspace(1,0,k)
    return x
who=whisper(711.56,711.81,1.6); am=whisper(711.79,711.96,1.6); I=whisper(711.94,712.31,2.2)
print('whisper lens',len(who)/SR,len(am)/SR,len(I)/SR)
# the notes lead: E swells in from almost nothing for three seconds; the whisper enters inside it
tE=0.0; tWho=LEAD; tAm=LEAD+2*B; tI=LEAD+4*B; END=LEAD+8*B
def tone(fr,t0,t1,att,rel,fade_from=None,tail=1.6):
    n=int((t1-t0+tail)*SR); tt=np.arange(n)/SR
    y=sum(a*np.sin(2*np.pi*fr*r*tt*(1+c/1200)+ph) for r,a,c,ph in [(1,1,0,0),(1,0.6,5,1.0),(2,0.14,0,0.3),(0.5,0.28,0,0.7),(3,0.04,0,0)])
    y=y*(1+0.03*np.sin(2*np.pi*4.8*tt))
    d=t1-t0; e=np.where(tt<att,(tt/att)**2.2,1.0)*np.where(tt>d,np.exp(-(tt-d)/rel),1.0)
    if fade_from is not None: e=e*np.where(tt<fade_from,1,np.clip(1-(tt-fade_from)/(d-fade_from),0,1))
    return int(t0*SR),(y*e).astype(np.float32)
L=int((END+3.5)*SR); notes=np.zeros(L,np.float32)
for i,y in [tone(329.63,tE,tAm,LEAD,0.9), tone(392.0,tAm-0.15,tI,0.5,0.9), tone(261.63,tI-0.15,END,0.6,0.8,fade_from=2*B+0.15)]:
    notes[i:i+len(y)]+=y[:L-i]
vox=np.zeros(L,np.float32)
for x,t0 in [(who,tWho+0.15),(am,tAm+0.1),(I,tI+0.1)]:
    i=int(t0*SR); vox[i:i+len(x)]+=x[:L-i]
# the "I" whisper also fades, like its note
t=np.arange(L)/SR; vox*=np.where(t>tI+2*B, np.clip(1-(t-(tI+2*B))/(2*B),0,1), 1.0)
vox=sosfilt(butter(2,[180,5500],'band',fs=SR,output='sos'),vox).astype(np.float32)
mix=notes/np.abs(notes).max()*0.85 + vox/np.abs(vox).max()*0.28
np.random.seed(3); n=int(2.2*SR); ir=(np.random.randn(n)*np.exp(-np.arange(n)/SR/0.6)).astype(np.float32); ir=sosfilt(butter(2,3500,'low',fs=SR,output='sos'),ir)
wet=fftconvolve(mix,ir)[:L]; mix=mix+0.22*wet/np.abs(wet).max()
mix=mix/np.abs(mix).max()*0.9
nz=np.where(np.abs(mix)>0.002)[0][-1]; mix=mix[:nz+int(0.1*SR)]
w=wave.open('/home/claude/audio10/sung_who2.wav','w'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix*32767).astype(np.int16).tobytes()); w.close()
print('dur %.2f  who enters at %.2f'%(len(mix)/SR,tWho))
