import json, re, difflib
words=json.load(open('/home/claude/otter/words.json'))
norm=lambda s: re.sub(r"[^a-z0-9 ]"," ",re.sub(r"<[^>]+>","",s.lower().replace("’","'").replace("'",""))).split()
W=[(t,norm(w)[0] if norm(w) else '') for t,w in words]
on=json.load(open('/home/claude/test/onsets.json'))
skip={115,118}
items=[]
for t,i,txt in on:
    if i in skip: continue
    if len(norm(txt))<2 and txt not in ('TENSION',): continue
    items.append([t,txt])
# epilogue
src=open('/home/claude/rpm/marian-archetype.html').read()
EPI_BASE=445.6; OFF=[0,64,124,180]
for k,v in enumerate(['L11','L12','L13','L14']):
    blk=src[src.index('const %s = ['%v):]; blk=blk[:blk.index('\n  ];')]
    for m in re.finditer(r'^\s*\[([0-9.]+), [0-9.]+, \[\[[0-9.]+, "([^"]+)"', blk, re.M):
        items.append([round(EPI_BASE+OFF[k]+float(m.group(1)),2), m.group(2)])
items.sort(key=lambda x:x[0])
# dedupe items whose text is a substring/label of a neighbour
def sim(a,b): return a==b or (len(a)>3 and len(b)>3 and difflib.SequenceMatcher(None,a,b).ratio()>0.78)
ptr=0; out=[]
for tr,txt in items:
    q=[w for w in norm(txt) if w][:6]
    if len(q)<2: out.append([tr,txt,None,0]); continue
    best=(0,None)
    for j in range(ptr, min(len(W), ptr+500)):
        sc=sum(1 for k,w in enumerate(q) if j+k<len(W) and sim(w,W[j+k][1]))/len(q)
        if sc>best[0]+1e-9: best=(sc,j)
        if sc==1: break
    if best[0]>=0.6:
        j=best[1]; out.append([tr,txt,W[j][0],round(best[0],2)]); ptr=j+1
    else: out.append([tr,txt,None,round(best[0],2)])
json.dump(out,open('anchors_raw.json','w'))
for tr,txt,a,sc in out: print(f"{tr:7.2f}  {('%7.2f'%a) if a is not None else '   --  '}  {sc:4}  {re.sub('<[^>]+>','',txt)[:80]}")
