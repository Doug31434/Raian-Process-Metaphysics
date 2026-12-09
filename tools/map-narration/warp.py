import json, numpy as np, re
exec(open('build.py').read().split('json.dump({')[0].split('# ---------- main')[0])
D=json.load(open('edl.json')); tmap=[tuple(x) for x in D['tmap']]
main=np.load('main_edit.npy')
words=json.load(open('/home/claude/otter/words.json'))
def e(src,t):
    pts=[(st,et,g) for s,st,et,g in tmap if s==src]
    for k in range(len(pts)-1):
        (s0,e0,g0),(s1,e1,g1)=pts[k],pts[k+1]
        if g0==g1 and s0<=t<=s1 and s1>s0:
            if (e1-e0)<(s1-s0)-0.05: return e0+min(t-s0,max(0,e1-e0))
            return e0+(t-s0)*(e1-e0)/(s1-s0)
    return None
def find(phrase, near, rad=40):
    q=phrase.lower().split(); best=None
    for i,(t,w) in enumerate(words):
        if abs(t-near)>rad: continue
        ws=[re.sub(r'[^a-z0-9]','',x.lower()) for _,x in words[i:i+len(q)]]
        if ws==[re.sub(r'[^a-z0-9]','',x) for x in q]:
            if best is None or abs(t-near)<abs(best-near): best=t
    if best is None: raise SystemExit('not found: '+phrase)
    return best
def onset(src,t):   # first speech at/after t-0.4 (word times are estimates)
    m=M[src]; i=int((t-0.6)*100)
    while i<len(m)-1 and not m[i]: i+=1
    return max(0,i/100-0.15)
A=[]   # (TR, src, srcTime, label)
al=json.load(open('anchors.json'))
DROP={103.25,103.75,169.0,190.0,214.0,221.75,562.1,412.75,188.25,107.0,111.0}
for tr,txt,a,sc in al:
    if a is None or sc<0.8 or tr in DROP: continue
    A.append((tr,'SF',a,txt[:40]))
# scene 1 from the Zoom recording
A+= [(1.5,'Z',1814.2,'What is an archetype'),(9.5,'Z',1822.0,'from the Greek'),(22.0,'Z',1845.5,'one archetype beneath')]
# manual anchors (Doug's explanations placed on the visual moments they describe)
M2=[(188.25,'As the tension begets the',1136,'final take: As the tension begets'),
    (107.0,'Every part carries the',327,'Every part carries'),
    (273.6,'So here we have',1396,'harvest 1: downward-pointing triangle in sphere'),
    (278.5,'I am that for',1432,'I am that (octave 1)'),
    (284.0,'Thus, a new creation begins.',1460,'burst 2'),
    (318.4,'Now we have the original thought',1534,'harvest 2: cube'),
    (323.3,'And yet again, the creator',1555,'I am that (octave 2)'),
    (328.8,'sun and blowing out.',1594,'burst 3'),
    (363.3,'And here we have the third',1598,'harvest 3: pyramid'),
    (412.75,'the place of gestation,',1709,'place of gestation'),
    (390.0,'The polonial core,',1652,'ankh assembly begins')]
for tr,ph,near,lab in M2: A.append((tr,'SF',find(ph,near),lab))
SEGS=[(s,a,b) for s,a,b in D['EDL']]
def clampseg(s,t,orig):
    for ss,a,b in SEGS:
        if ss==s and a-0.05<=orig<=b+0.05: return min(max(t,a+0.02),b-0.02)
    return t
OVR={188.25:('SF',SEGS[3][1]+0.05),197.0:('SF',SEGS[5][1]+0.05)}
A=[(tr,)+OVR[tr]+(lab,) if tr in OVR else (tr,s,clampseg(s,onset(s,t),t),lab) for tr,s,t,lab in A]
A.sort(key=lambda x:x[0])
# edited times; enforce monotonic
pts=[(0.0,0.0,'start')]
for tr,s,t,lab in A:
    et=e(s,t)
    if et is None: print('no map',tr,s,t,lab); continue
    if et<=pts[-1][1]+0.3 or tr<=pts[-1][0]: print('skip non-monotonic',tr,round(et,1),lab); continue
    pts.append((tr,et,lab))
END_TR=723.6; pts.append((END_TR, len(main)/SR, 'end'))
# padding: where the picture needs longer than the voice, add silence just before the next anchor
SR_=SR; pieces=[]; W=[]; Aout=0.0
for k in range(len(pts)-1):
    tr0,e0,l0=pts[k]; tr1,e1,_=pts[k+1]
    seg=main[int(e0*SR):int(e1*SR)]; a=len(seg)/SR; p=tr1-tr0
    W.append((round(tr0,3),round(Aout,3)))
    pieces.append(seg); Aout+=a
    if p>a+0.05: pieces.append(np.zeros(int((p-a)*SR),np.float32)); Aout+=p-a
W.append((END_TR,round(Aout,3)))
final=np.concatenate(pieces)
np.save('main_final.npy',final); json.dump(W,open('warp.json','w'))
print('anchors',len(pts),'final audio',round(len(final)/SR/60,2),'min')
for (t0,a0),(t1,a1) in zip(W,W[1:]):
    r=(t1-t0)/max(1e-6,(a1-a0)); print(f'TR {t0:7.2f}-{t1:7.2f}  A {a0:7.1f}-{a1:7.1f}  rate {r:4.2f}')
