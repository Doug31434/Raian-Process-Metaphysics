import numpy as np, wave, sys
from numpy.fft import rfft, irfft
inp, outp = sys.argv[1], sys.argv[2]
w=wave.open(inp); sr=w.getframerate(); y=np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).astype(np.float64)/32768
D=253784; N=4096; hop=2048; win=np.hanning(N)
Pxy=np.zeros(N//2+1,complex); Pyy=np.zeros(N//2+1)
for n in range(D+N, len(y)-N, hop):
    Y=rfft(y[n:n+N]*win); Yd=rfft(y[n-D:n-D+N]*win)
    Pxy+=Y*np.conj(Yd); Pyy+=np.abs(Yd)**2
He=Pxy/(Pyy+1e-12); a=np.clip(np.abs(He),1e-6,0.49)
r=(1-np.sqrt(1-4*a*a))/(2*a); H=r*np.exp(1j*np.angle(He))
h=irfft(H,N); K=400
taps=np.concatenate([h[-K:],h[:K+1]])   # lags -K..K
taps*=np.hanning(2*K+1)
print("echo gain ~", round(float(np.sqrt(np.sum(taps**2))),3))
s=y.copy(); B=D//2
for st in range(D-K, len(y), B):
    en=min(len(y), st+B)
    src=s[st-D-K: en-D+K] if st-D-K>=0 else None
    if src is None: continue
    s[st:en] = y[st:en] - np.convolve(src, taps[::-1], mode='valid')[:en-st]
s=s/np.max(np.abs(s))*0.89
wo=wave.open(outp,'wb'); wo.setnchannels(1); wo.setsampwidth(2); wo.setframerate(sr); wo.writeframes((s*32767).astype(np.int16).tobytes()); wo.close()
