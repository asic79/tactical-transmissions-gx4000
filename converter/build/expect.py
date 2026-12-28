import pickle,numpy as np,sys
sys.path.insert(0,'/home/claude/tools')
AY=np.array([0,.00999466,.0144503,.0210575,.0307012,.0455482,.0644999,.1073625,.1265888,.2049897,.2922103,.3728389,.4925307,.6353246,.8055848,1.0])
ent,tl,seq,CH,sb,maps,luts,blocks,stream,POS=pickle.load(open('/home/claude/tx2/seq.pkl','rb'));S=np.fromfile('/home/claude/tx2/state.bin',np.int32).reshape(125179,-1)
near=lambda x:np.abs(np.asarray(x)[...,None]-AY).argmin(-1).astype(np.uint8)
mc={};lc={}
N=int(tl.sum())*8;out=np.full((N,3),255,np.uint8);t=0;info=[]
def nib(u,n):
    e=ent[u[0]];q=e['q'];st=1 if u[2]==0 else u[2]/128;ix=(int(u[1]/2)*2 if u[2]==0 else u[1])+np.arange(n)*st;ix=np.floor(ix+1e-9).astype(int);return q[np.minimum(ix,len(q)-1)]
for i,o in enumerate(seq):
    A,C=S[i,1],S[i,2]
    for k,nx,g in o:
        n=nx*8
        for col,c in((0,A),(2,C)):
            if g[c]:
                r=g[c][3]
                if r not in mc:mc[r]=near(AY*r)
                out[t:t+n,col]=mc[r][nib(g[c],n)]
        b=[c for c in range(4) if c not in(A,C) and g[c]]
        if b:
            x=sum(AY[nib(g[c],n)]*g[c][3] for c in b);out[t:t+n,1]=near(x)
        t+=n
out.tofile('/home/claude/tx2/expect.raw');print(out.shape)
