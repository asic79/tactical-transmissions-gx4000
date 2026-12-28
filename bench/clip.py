import numpy as np,struct,sys,pickle
sys.path.insert(0,'/home/claude/tools')
from evalay import AY
ent,tl,seq,*_=pickle.load(open('seq.pkl','rb'));S=np.fromfile('state.bin',np.int32).reshape(125179,-1);T=np.r_[0,np.cumsum(tl)*8]
P=S[:,0];tot=0;over={1.0:0,1.1:0,1.25:0};pk=np.zeros(484);n1=0;dpk=0
for i,o in enumerate(seq):
    A,C=S[i,1],S[i,2]
    for k,nx,g in o:
        n=int(nx)*8;b=[g[c] for c in range(4) if c not in(A,C) and g[c]]
        for c in(A,C):
            if g[c]:dpk=max(dpk,g[c][3])
        if not b:continue
        u=np.zeros(n)
        for v in b:
            q=ent[v[0]]['q'];st=1 if v[2]==0 else v[2]/128;ix=np.minimum((v[1]+np.arange(n)*st).astype(int),len(q)-1);u+=AY[q[ix]]*v[3]
        tot+=n;pk[P[i]]=max(pk[P[i]],u.max())
        for t in over:over[t]+=(u>t).sum()
print('B lines above full scale',{t:'%.3f%%'%(100*v/tot) for t,v in over.items()},'highest sum %.2f'%pk.max())
print('positions whose B peak is over 1.0:',(pk>1.001).sum(),' over 1.1:',(pk>1.1).sum(),' percentiles 50/75/90/99',np.percentile(pk,[50,75,90,99]).round(2));print('largest table gain on A/C',dpk)
np.save('/tmp/pk.npy',pk)
