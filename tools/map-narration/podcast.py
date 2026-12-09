import numpy as np, json, wave, subprocess
from scipy.signal import lfilter, butter, oaconvolve
SR=44100; rng=np.random.default_rng(7)
def rd(f):
    subprocess.run(['ffmpeg','-v','error','-y','-i',f,'-ac','1','-ar',str(SR),'/tmp/_r.wav'],check=True)
    w=wave.open('/tmp/_r.wav'); return np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).astype(np.float32)/32768
W=json.load(open('warp.json'))
def aOf(tr):
    for (t0,a0),(t1,a1) in zip(W,W[1:]):
        if tr<t1: return a0+(tr-t0)*(a1-a0)/(t1-t0)
    return W[-1][1]
pro=[rd('narr-title.mp3'),rd('narr-feast.mp3'),rd('narr-sources.mp3')]; main=rd('narr-main.mp3')
INTRO=4.0; GAP=2.0
voice=[np.zeros(int(INTRO*SR),np.float32)]; off=INTRO
for x in pro: voice+= [x, np.zeros(int(GAP*SR),np.float32)]; off+=len(x)/SR+GAP
MAIN0=off; voice+=[main, np.zeros(int(8*SR),np.float32)]
voice=np.concatenate(voice); N=len(voice); dur=N/SR; print('total min', round(dur/60,2))
# the bed and the churning, rendered in 30-second chunks
blk=int(0.25*SR); nb=N//blk+1
Wa=np.array(W)
def trOfA(a): return np.interp(a, Wa[:,1], Wa[:,0])
def tension_at(T):
    CY0=190+9.2; CYC=44.8; CYE=34
    if CY0<=T<333.6:
        c=(T-CY0)%CYC; return 0.25+0.6*(c/CYE)**1.6 if c<CYE else 0.3+0.5*min(1,(c-CYE)/(CYC-CYE))
    if 126<=T<190: return 0.3+0.25*(T-126)/64
    return 0.22
ten=np.full(nb,0.18,np.float32)
for bi in range(nb):
    pt=bi*blk/SR
    if pt>=MAIN0:
        tr=float(trOfA(pt-MAIN0)); T=tr if tr<52 else (51.999 if tr<92 else tr-40)
        ten[bi]=0.2 if T>=405.6 else tension_at(T)
ten=lfilter([0.05],[1,-0.95],ten).astype(np.float32)
lfo=np.sin(2*np.pi*0.06*np.arange(nb)*0.25)
mus=np.zeros(N,np.float32); zb=np.zeros(2); zn=np.zeros(4); bstate=0.0
CH=120*blk
for c0 in range(0,N,CH):
    c1=min(N,c0+CH); tt=np.arange(c0,c1)/SR
    saw=lambda f,ph=0: sum(np.sin(2*np.pi*f*k*tt+ph*k)/k for k in range(1,7))*0.55
    bed=(0.22*(saw(54.75)+saw(55.3,1.1))+0.3*(np.sin(2*np.pi*82.56*tt)+np.sin(2*np.pi*109.9*tt+0.4)+0.6*np.sin(2*np.pi*165*tt+1.3)))
    wn=rng.standard_normal(c1-c0)
    for s0 in range(c0,c1,blk):
        s1=min(c1,s0+blk); bi=s0//blk
        fc=np.clip(220+900*ten[bi]+140*lfo[bi],80,4000); bb,aa=butter(2,fc/(SR/2))
        y,zb=lfilter(bb,aa,bed[s0-c0:s1-c0],zi=zb); mus[s0:s1]=y*(0.11+0.12*ten[bi])
        br=np.empty(s1-s0)
        x=wn[s0-c0:s1-c0]
        br,bstate_arr=lfilter([0.02],[1,-0.98],x,zi=[bstate]); bstate=bstate_arr[0]
        f0=260+120*np.sin(2*np.pi*0.045*bi*0.25); bb,aa=butter(2,[max(60,f0*0.55)/(SR/2),f0*1.6/(SR/2)],'band')
        y,zn=lfilter(bb,aa,br*4.0,zi=zn); mus[s0:s1]+=y*(0.05+0.14*ten[bi])*3.0
# events
ev=np.zeros(N,np.float32)
def bell(at,f=392,amt=1):
    i=int(at*SR); L=int(9*SR); tt=np.arange(L)/SR
    for r,a in [(1,.5),(2.76,.22),(5.4,.1),(8.93,.05),(0.5,.18)]:
        env=np.minimum(tt/0.02,1)*np.exp(-tt*(0.6+r*0.4)/6*6.9/1)  # ~ -60 dB over 6/(.6+.4r) s
        sig=a*0.22*amt*env*np.sin(2*np.pi*f*r*tt)
        ev[i:i+L]+=sig[:max(0,min(L,N-i))]
def whoomp(at,amt=1):
    i=int(at*SR); L=int(3.2*SR); tt=np.arange(L)/SR; f=140*(36/140)**np.minimum(tt/2.2,1); ph=2*np.pi*np.cumsum(f)/SR
    env=np.minimum(tt/0.08,1)*np.exp(-tt*2.3); ev[i:i+L]+=(0.5*amt*env*np.sin(ph))[:max(0,min(L,N-i))]
def at_tr(tr): return MAIN0+aOf(tr)
for T,f,a in [(70.56,330,.6),(88.3,330,.6)]: bell(at_tr(T+40),f,a)
whoomp(at_tr(166.05),.8); bell(at_tr(166.05),261.6,.8)
for k,f in enumerate([293.7,349.2,392]): tr=190+9.2+k*44.8+40; whoomp(at_tr(tr)); bell(at_tr(tr),f)
bell(at_tr(333.6+40+0.5),220,.7)
E=445.6; bell(at_tr(E+25.8),1174.7,.49); bell(at_tr(E+54.5),311.1,.9); whoomp(at_tr(E+54.5),.5)
for n in range(12): bell(at_tr(E+28.2+n*2.3),1174.7,.17)
bell(at_tr(E+180+64.2),392,.8)
# space: a long, soft reverb
L=int(4.5*SR); imp=(rng.standard_normal(L)*(1-np.arange(L)/L)**3).astype(np.float32); imp/=np.sqrt(np.sum(imp**2))
mus+=ev; del ev
wet=np.zeros(N+L,np.float32); CH2=60*SR
for c0 in range(0,N,CH2):
    seg=mus[c0:c0+CH2]; y=oaconvolve(seg,imp).astype(np.float32); wet[c0:c0+len(y)]+=y
mus+=0.55*wet[:N]; del wet
# duck under the voice
env=np.abs(voice); env=lfilter([0.0005],[1,-0.9995],env); env=env/np.max(env)
duck=1-0.6*np.clip(env*6,0,1)
tt=np.arange(N,dtype=np.float32)/SR; fade=np.minimum(1,tt/4.0)*np.minimum(1,(dur-tt)/6.0); del tt
musmix=mus*duck*fade
musmix*=0.03/np.sqrt(np.mean(musmix**2)+1e-9)
mix=voice+musmix
mix=mix/np.max(np.abs(mix))*0.95
w=wave.open('podcast.wav','wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix*32767).astype(np.int16).tobytes()); w.close()
print('MAIN0',MAIN0)
