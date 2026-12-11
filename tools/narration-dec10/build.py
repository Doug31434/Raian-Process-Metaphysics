import json,numpy as np,wave,sys,subprocess
SR=44100
w=wave.open('/home/claude/audio10/raw.wav');X=np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).astype(np.float32)/32768
words=json.load(open('/home/claude/audio10/words.json'))
A=json.load(open('/home/claude/audio10/align.json'))['map']
chunk_of={};first_in={}
for c,(a,b,k,j,_) in enumerate(A):
    for i in range(k,j): chunk_of[i]=c
    first_in[k]=c
hop=441;n=len(X)//hop;R=np.sqrt((X[:n*hop].reshape(n,hop)**2).mean(1));Rs=np.convolve(R,np.ones(5)/5,'same')
def onset(i):
    if i==688: return 564.42
    if i in first_in: return A[first_in[i]][0]
    return words[i][0]
def cutpoint(i):
    """a cut just before word i"""
    if i==796: return 663.5   # after "look", before the false start
    if i==688: return 564.36  # (Dec 10 eve) before "who am I", after "heart,"
    if i>=len(words): return len(X)/SR
    if i in first_in:
        c=first_in[i]; s=A[c][0]; pe=A[c-1][1] if c>0 else 0
        return max(pe, s-min(0.25,(s-pe)/2))
    t=words[i][0]; a,b=int((t-0.35)*100),int((t+0.15)*100)
    k=a+int(np.argmin(Rs[a:b])); return k/100
SUNG=None
INS_T=508.83
def build(cuts,name):
    global SUNG
    import wave as _w
    sw=_w.open('/home/claude/audio10/sung_who2.wav'); sung=np.frombuffer(sw.readframes(sw.getnframes()),dtype=np.int16).astype(np.float32)/32768*1.0
    ins_done=False
    cuts=sorted(cuts); keep=[]; t0=cutpoint(0)-0.4
    for a,b in cuts:
        keep.append((t0,cutpoint(a))); t0=cutpoint(b)
    keep.append((t0,A[-1][1]+0.8))
    # speech mask for silence compression
    m=R>10**(-62/20)
    out=[];tmap=[];pos=0
    for (s,e) in keep:
        i0,i1=int(s*100),int(e*100); i=i0
        while i<i1:
            j=i
            if not m[i]:
                while j<i1 and not m[j]: j+=1
                L=(j-i)/100
                if L>3.0:  # long silence -> 3.0 s
                    tmap.append((i/100,pos/SR)); out.append(X[i*hop:(i+150)*hop]); pos+=150*hop
                    tmap.append(((j-150)/100,pos/SR)); out.append(X[(j-150)*hop:j*hop]); pos+=150*hop
                    i=j; continue
            while j<i1 and (m[j] or j==i): j+=1
            if not ins_done and i/100 <= INS_T < j/100 + 1e-9 and not m[i]:
                k=int(INS_T*100); seg=X[i*hop:k*hop]; tmap.append((i/100,pos/SR)); out.append(seg); pos+=len(seg)
                pre=np.zeros(int(0.7*SR),np.float32); post=np.zeros(int(0.9*SR),np.float32)
                out.append(pre); pos+=len(pre); SUNG=pos/SR; out.append(sung); pos+=len(sung); out.append(post); pos+=len(post)
                tmap.append((k/100,pos/SR)); seg=X[k*hop:j*hop]; out.append(seg); pos+=len(seg); i=j; ins_done=True; continue
            tmap.append((i/100,pos/SR)); seg=X[i*hop:j*hop]; out.append(seg); pos+=len(seg); i=j
        # short crossfade guard: 10 ms fades at each kept-span edge
        f=int(0.01*SR); 
        if out and len(out[-1])>2*f: out[-1]=out[-1].copy(); out[-1][-f:]*=np.linspace(1,0,f)
    y=np.concatenate(out); tmap.append((keep[-1][1],len(y)/SR))
    return y,tmap,keep
def e(tmap,t):
    for (s0,e0),(s1,e1) in zip(tmap,tmap[1:]):
        if s0<=t<s1: return e0+min(t-s0,e1-e0)
    return None
items=json.load(open('located.json'))
RESTARTS=[(755,777),(796,809),(946,948)]   # (946,948): scene 11, the false start "That which, that which" (Doug, Dec 11)
N=len(words)
mapcuts=RESTARTS+[(906,917)]
spans_M=[(541,552),(675,688),(700,708),(731,748),(809,848),(897,906),(943,N)]
ftcuts=RESTARTS[:2]+spans_M   # the scene 11 cut lies inside the MAP-only span
out={}
for name,cuts,tags,END in [('map',mapcuts,('','M'),723.6),('ft',ftcuts,('','F'),None)]:
    y,tmap,keep=build(cuts,name)
    pts=[(0.0,0.0)]
    for tr,ph,tag,i in items:
        if tag not in tags: continue
        et=(SUNG-0.05) if ph=='__SUNG__' else e(tmap,onset(i)-0.05)
        if et is None: print(name,'nomap',tr,ph); continue
        if et<=pts[-1][1]+0.2 or tr<=pts[-1][0]: print(name,'skip',tr,round(et,1),ph); continue
        pts.append((tr,et))
    if END is None: END=pts[-1][0]+(len(y)/SR-pts[-1][1])+1.0
    pts.append((END,len(y)/SR))
    pieces=[];W=[];Ao=0.0
    for (tr0,e0),(tr1,e1) in zip(pts,pts[1:]):
        seg=y[int(e0*SR):int(e1*SR)];a=len(seg)/SR;p=tr1-tr0
        W.append([round(tr0,3),round(Ao,3)]);pieces.append(seg);Ao+=a
        if p>a+0.05: pieces.append(np.zeros(int((p-a)*SR),np.float32));Ao+=p-a
    W.append([round(END,3),round(Ao,3)])
    fin=np.concatenate(pieces)
    pk=np.abs(fin).max(); fin=fin*(0.89/pk)
    wav=f'{name}.wav'; ww=wave.open(wav,'w');ww.setnchannels(1);ww.setsampwidth(2);ww.setframerate(SR);ww.writeframes((fin*32767).astype(np.int16).tobytes());ww.close()
    json.dump({'W':W,'keep':keep,'dur':len(fin)/SR},open(f'{name}_warp.json','w'))
    rates=[(t1-t0)/max(1e-6,a1-a0) for (t0,a0),(t1,a1) in zip(W,W[1:])]
    print(name,'speech-edit %.1fs'%(len(y)/SR),'final %.1fs'%(len(fin)/SR),'anchors',len(W),'min rate %.2f'%min(rates))
