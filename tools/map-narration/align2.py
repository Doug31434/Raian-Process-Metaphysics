import json, re, difflib
words=json.load(open('/home/claude/otter/words.json'))
FIX={'fundamental':'fundamentum','ross':'ra','raw':'ra','roz':'ra','marion':'marian','meriology':'mereology','mariology':'mereology','affinity':'finity','asfinity':'finity','ank':'ankh','unk':'ankh','torrid':'toroidal','polonial':'poloidal','stela':'stella'}
def norm(s):
    s=re.sub(r"<[^>]+>","",s).lower().replace("’","").replace("'","")
    out=[]
    for w in re.sub(r"[^a-z0-9 ]"," ",s).split():
        w=FIX.get(w,w)
        if w.endswith('s') and len(w)>4: w=w[:-1]
        out.append(w)
    return out
T=[]; TT=[]
for t,w in words:
    for q in norm(w): T.append(q); TT.append(t)
on=json.load(open('/home/claude/test/onsets.json'))
items=[]
for t,i,txt in on:
    if re.match(r'Scene \d+ of 14',txt) or i in (115,118): continue
    items.append([t,txt])
src=open('/home/claude/rpm/marian-archetype.html').read()
EPI_BASE=445.6; OFF=[0,64,124,180]
items=[it for it in items if it[0]<445.6]
for k,v in enumerate(['L11','L12','L13','L14']):
    blk=src[src.index('const %s = ['%v):]; blk=blk[:blk.index('\n  ];')]
    for m in re.finditer(r'^\s*\[([0-9.]+), [0-9.]+, \[\[[0-9.]+, "([^"]+)"', blk, re.M):
        items.append([round(EPI_BASE+OFF[k]+float(m.group(1)),2), m.group(2)])
items.sort(key=lambda x:x[0])
# drop short label duplicates contained in a longer item at the same time
keep=[]
for it in items:
    n=norm(it[1])
    if len(n)<2: continue
    dup=any(o is not it and abs(o[0]-it[0])<0.6 and len(norm(o[1]))>len(n) and ' '.join(n) in ' '.join(norm(o[1])) for o in items)
    if not dup: keep.append(it)
S=[]; owner=[]
for k,it in enumerate(keep):
    for q in norm(it[1]): S.append(q); owner.append(k)
sm=difflib.SequenceMatcher(None,S,T,autojunk=False)
m=[None]*len(S)
for a,b,size in sm.get_matching_blocks():
    for d in range(size): m[a+d]=b+d
res=[]
for k,it in enumerate(keep):
    idx=[i for i,o in enumerate(owner) if o==k]; hits=[(i,m[i]) for i in idx if m[i] is not None]
    if len(hits)>=max(2,0.25*len(idx)):
        i0,j0=hits[0]; off=i0-idx[0]; j=max(0,j0-off)
        res.append([it[0],it[1],TT[j],round(len(hits)/len(idx),2)])
    else: res.append([it[0],it[1],None,round(len(hits)/max(1,len(idx)),2)])
json.dump(res,open('anchors.json','w'))
for tr,txt,a,sc in res: print(f"{tr:7.2f}  {('%7.2f'%a) if a is not None else '   --  '}  {sc:4}  {re.sub('<[^>]+>','',txt)[:84]}")
