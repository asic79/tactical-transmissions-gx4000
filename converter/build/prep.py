# orientation colouring and used-data map from seq.pkl
import pickle,numpy as np,collections
ent,tl,seq,*_=pickle.load(open('/home/claude/tx2/seq.pkl','rb'));S=np.fromfile('/home/claude/tx2/state.bin',np.int32).reshape(125179,-1);P=collections.Counter();n=278
U=[np.zeros(len(e['q'])//2+20,bool) for e in ent]
for i,o in enumerate(seq):
    A,C=S[i,1],S[i,2]
    for k,m,g in o:
        b=[g[c] for c in range(4) if c not in(A,C) and g[c]]
        if len(b)==2:P[tuple(sorted((b[0][0],b[1][0])))]+=int(m)
        for u in g:
            if u:a=int(u[1])//2;U[u[0]][a:int(np.ceil((u[1]+(8 if u[2]==0 else u[2]/16)*m)/2))+1]=1
W=np.zeros((n,n))
for (a,b),v in P.items():
    if a!=b:W[a,b]+=v;W[b,a]+=v
rng=np.random.default_rng(1);best=None
for T in range(200):
    x=rng.integers(0,2,n);ch=1
    while ch:
        ch=0
        for a in rng.permutation(n):
            if W[a][x==x[a]].sum()>W[a][x!=x[a]].sum():x[a]^=1;ch=1
    c=sum(v for (a,b),v in P.items() if x[a]==x[b])
    if best is None or c<best[0]:best=(c,x.copy())
print('order conflicts %.3f'%(best[0]/sum(P.values())),'played KB %.0f'%(sum(int(u.sum()) for u in U)/1024))
pickle.dump(best[1].tolist(),open('/home/claude/tx2/ori.pkl','wb'));pickle.dump([np.packbits(u) for u in U[:n]],open('/home/claude/tx2/used.pkl','wb'))
