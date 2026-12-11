import json,re
exec(open('items.py').read())
words=json.load(open('/home/claude/audio10/words.json'))
FIX={'funamentum':'fundamentum','fundamental':'fundamentum','raw':'ra','wrong':'ra','marion':'marian','meriology':'mereology','mariology':'mereology','affinity':'finity','asfinity':'finity','ank':'ankh','maris':'mari','mary':'mary','marys':'mary'}
def nw(w):
    w=re.sub(r"[^a-z0-9]","",w.lower().replace("’","").replace("'",""))
    return FIX.get(w,w)
T=[];TI=[]
for i,(t,w) in enumerate(words):
    for part in re.split(r'[-\s]',w):
        q=nw(part)
        if q: T.append(q);TI.append(i)
pos=0;res=[]
for tr,ph,tag in ITEMS:
    if ph=='__SUNG__': res.append([tr,ph,tag,0]); continue
    q=[nw(x) for x in ph.split()]
    found=None
    for k in range(pos,len(T)-len(q)+1):
        if T[k:k+len(q)]==q: found=k;break
    if found is None: print('NOT FOUND',tr,ph); res.append([tr,ph,tag,None]); continue
    res.append([tr,ph,tag,TI[found]]); pos=found+1
json.dump(res,open('located.json','w'))
for tr,ph,tag,i in res: print(tr,tag or '-',i, words[i][0] if i is not None else '', ph[:40])
