#!/usr/bin/env python3
"""Where two notes on B would add up past full scale, lower that pair by 1-3 volume steps (1.9 dB). Edits state.bin."""
import numpy as np,pickle,sys
sys.path.insert(0,'/home/claude/tools')
from evalay import AY
from worst import load
vt=np.dtype([('e','<i4'),('vol','<i4'),('pp','<f8'),('st','<f8'),('r','<f8')]);dt=np.dtype([('P','<i4'),('A','<i4'),('C','<i4'),('trig','<i4')]+[(f'v{c}',vt) for c in range(4)])
S=np.fromfile('state.bin',dt);E=[(h,AY[q]) for h,q,z in load('/home/claude/ps/ext/ay_85.bin')];LIM=1.097;N=294
def wave(v):
    h,q=E[v['e']];ls,le=h[5],h[6];ix=v['pp']+np.arange(N)*v['st'];ix=ix.astype(int)
    if ls>=0:ix=np.where(ix>=le,ls+(ix-ls)%max(1,le-ls),ix)
    return np.where(ix<len(q),q[np.minimum(ix,len(q)-1)],0)*v['r']
# positions whose volumes change all the time keep one constant trim (fewer mix tables to load)
nB=lambda s:tuple(round(float(s[f'v{c}']['r']),4) if s[f'v{c}']['e']>=0 else 0 for c in range(4) if c not in(s['A'],s['C']))
ch=np.zeros(484);cnt=np.zeros(484);last=None
for s_ in S:
    b=nB(s_);ch[s_['P']]+=b!=last;cnt[s_['P']]+=1;last=b
busy=ch/cnt.clip(1)>float(sys.argv[1])
t0=np.cumsum(np.r_[0,cnt])/53.2*50.08     # frame where each position starts
for a,b in ((58500,59700),):busy|=(t0[1:]>a)&(t0[:-1]<b)     # the heaviest passage of the mix
print('positions with a constant trim',int(busy.sum()))
spans=[];key=None;peak=0;start=0;tot=0;hist={}
def close(end):
    global tot
    if key is None or peak<=LIM:return
    k=1
    while peak*10**(-1.9*k/20)>LIM:k+=1
    f=10**(-1.9*k/20);hist[k]=hist.get(k,0)+end-start;tot+=end-start
    for c in key[0]:
        m=(S['A'][start:end]!=c)&(S['C'][start:end]!=c);S[f'v{c}']['r'][start:end]*=np.where(m,f,1.)
for i in range(len(S)):
    s=S[i];B=tuple(c for c in range(4) if c not in(s['A'],s['C']) and s[f'v{c}']['e']>=0 and s[f'v{c}']['r']>0)
    k=(B,tuple(int(s[f'v{c}']['e']) for c in B),int(s['A']),int(s['C'])) if B else None
    if busy[s['P']]:k=((0,1,2,3),int(s['P']))
    if k!=key or (not busy[s['P']] and any(s['trig']>>c&1 for c in B)):
        close(i);key=k;peak=0;start=i
    if B:peak=max(peak,sum(wave(s[f'v{c}']) for c in B).max())
close(len(S))
print('time with B turned down: %.2f%%'%(100*tot/len(S)),{'-%.1f dB'%(1.9*k):'%.2f%%'%(100*v/len(S)) for k,v in sorted(hist.items())})
S.tofile('state.bin')
