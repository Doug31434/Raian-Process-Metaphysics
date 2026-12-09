import numpy as np, wave, sys
from numpy.fft import rfft, irfft
from scipy.signal import fftconvolve
inp, outp = sys.argv[1], sys.argv[2]
w=wave.open(inp); sr=w.getframerate(); y=np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).astype(np.float64)/32768
D=253784; N=4096; hop=2048
win=np.hanning(N); Pxy=np.zeros(N//2+1,complex); Pyy=np.zeros(N//2+1)
for n in range(D+N, len(y)-N, hop):
    Y=rfft(y[n:n+N]*win); Yd=rfft(y[n-D:n-D+N]*win); Pxy+=Y*np.conj(Yd); Pyy+=np.abs(Yd)**2
He=Pxy/(Pyy+1e-12); a=np.clip(np.abs(He),1e-6,0.49); r=(1-np.sqrt(1-4*a*a))/(2*a); H=r*np.exp(1j*np.angle(He))
h=irfft(H,N); K=400; taps=np.concatenate([h[-K:],h[:K+1]])*np.hanning(2*K+1)
s=y.copy(); B=sr//2; Wn=2*sr; alphas=[]
st=D+K
prev=0.0
while st < len(y):
    en=min(len(y), st+B)
    a0=max(D+K, st-Wn); a1=min(len(y), en+Wn)
    if a1-D+K > st:   # window end must not need samples not yet cleaned
        a1 = st + (D-K) - 1 if st + (D-K) - 1 < a1 else a1
    ref=s[a0-D-K:a1-D+K]; e=fftconvolve(ref, taps[::-1], mode='valid')[:a1-a0]
    yy=y[a0:a1]; ee=np.dot(e,e)
    al=np.clip(np.dot(yy,e)/(ee+1e-12),0,1.3) if ee>1e-6 else 0.0
    al=0.6*al+0.4*prev; prev=al; alphas.append(al)
    eb=e[st-a0:en-a0]; s[st:en]=y[st:en]-al*eb
    st=en
alphas=np.array(alphas); print('alpha percentiles', np.percentile(alphas,[5,25,50,75,95]).round(2))
np.save(outp+'.alpha.npy',alphas)
s=s/np.max(np.abs(s))*0.89
wo=wave.open(outp,'wb'); wo.setnchannels(1); wo.setsampwidth(2); wo.setframerate(sr); wo.writeframes((s*32767).astype(np.int16).tobytes()); wo.close()
