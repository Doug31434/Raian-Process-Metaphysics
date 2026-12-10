import json,re,numpy as np
ch=json.load(open('chunks.json'))
t=open('tx.txt').read().split('\n',1)[1]
W=t.split()
L=np.array([len(re.sub(r'[^A-Za-z0-9]','',w))+1.5 for w in W])
P=[1 if re.search(r'[.,?!:;]$',w) else 0 for w in W]
P2=[1 if re.search(r'[.?!]$',w) else 0 for w in W]
dur=np.array([b-a for a,b in ch])
rate=dur.sum()/L.sum()
print('words',len(W),'sec per unit %.4f'%rate)
cs=np.concatenate([[0],np.cumsum(L)])
N=len(W);M=len(ch);INF=1e18;MAXW=45
D=np.full((M+1,N+1),INF);B=np.zeros((M+1,N+1),dtype=np.int32)
D[0,0]=0
for i in range(1,M+1):
    d=dur[i-1];sd=0.25+0.18*d
    prev=D[i-1]
    # empty chunk (noise/breath)
    emp=prev+ (8.0 if d>0.6 else 1.0)+ d*4
    D[i]=emp;B[i]=np.arange(N+1)
    for j in range(1,N+1):
        k0=max(0,j-MAXW)
        ks=np.arange(k0,j)
        exp=(cs[j]-cs[ks])*rate
        c=prev[ks]+((d-exp)/sd)**2
        # boundary rewards: end of chunk at punctuation, start after punctuation
        c=c-(1.5*P[j-1]+1.0*P2[j-1])
        bk=np.array([0 if k==0 else 1.0*P[k-1] for k in ks]); c=c-bk
        a=np.argmin(c)
        if c[a]<D[i,j]: D[i,j]=c[a];B[i,j]=ks[a]
j=N;asg=[None]*M
for i in range(M,0,-1):
    k=B[i,j]
    asg[i-1]=(int(k),int(j)) if k<j else None
    j=k
out=[]
for (a,b),s in zip(ch,asg):
    if s: out.append([a,b,s[0],s[1],' '.join(W[s[0]:s[1]])])
json.dump({'words':W,'map':out},open('align.json','w'))
for a,b,k,j,txt in out: print(f'{a:7.2f}-{b:7.2f} ({b-a:4.1f}s) {txt[:110]}')
