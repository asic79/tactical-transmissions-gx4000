import os
import numpy as np,pickle,ctypes,struct,sys
from scipy.signal import resample
B='/home/claude/ps/ext/';clk=3546895;F=15625
Q=ctypes.CDLL('/home/claude/tools/quant2.so')
from scipy.ndimage import maximum_filter1d
Q.setshelf(ctypes.c_double(float(os.environ.get('S0','.8'))),ctypes.c_double(float(os.environ.get('S1','.96'))))
Q.setpre(ctypes.c_double(float(os.environ.get('PRE','.95'))))
G1=float(os.environ.get('G1','.9'));G2=float(os.environ.get('G2','.5'));WIN=float(os.environ.get('WIN','12'))
WMAX=float(os.environ.get('WMAX','12'));ALPHA=float(os.environ.get('ALPHA','.5'))
def track(z,k,L):
    # resting level B0; rises smoothly (REL ms) only where the waveform would go below zero
    need=np.maximum(-z*HR-B0,0)
    h=max(3,int(REL*15.625/k));e=maximum_filter1d(need,2*h+1,mode='nearest');w=np.hanning(2*h+3)[1:-1];w/=w.sum()
    b=np.convolve(np.pad(e,h,mode='edge'),w,'valid')
    if L:b[L[0]:]=max(need[L[0]:].max(),b[L[0]] if L[0]>0 else 0)
    return B0+b
REL=float(os.environ.get('REL','60'));HR=float(os.environ.get('HR','1'));B0=float(os.environ.get('B0','.2049897'))
AY=np.array([0,.00999466,.0144503,.0210575,.0307012,.0455482,.0644999,.1073625,.1265888,.2049897,.2922103,.3728389,.4925307,.6353246,.8055848,1.0])
m=pickle.load(open(B+'m.pkl','rb'));C=pickle.load(open(B+os.environ.get('COP','copies.pkl'),'rb'))
t=np.fromfile(B+'trace.bin',np.int32).reshape(-1,26)
use={};
for c in range(4):
    z=t[:,2+6*c:8+6*c];z=z[(z[:,0]>=0)&(z[:,2]>0)]
    for s,p,v,e in z[:,[0,1,2,4]]:use.setdefault(int(s),[]).append((int(p),int(v),int(e)))
loops={}
for i in m['ins']:
    if i[5]>1:loops.setdefault(i[6],(i[4]*2,(i[4]+i[5])*2))
def halfband(s,p):return clk/p<=8400
LOW=set(map(int,sys.argv[2].split(','))) if len(sys.argv)>2 and sys.argv[2] else set()
import os
BO=float(os.environ.get("BO","1"))
out=[];tot=0
for s in range(160):
    x=np.frombuffer(m['smp'][s],np.int8).astype(float)/128;U=use[s];per=[u[0] for u in U];dom=max(set(per),key=per.count)
    L=loops.get(s)
    for (ss,p) in sorted(C):
        if ss!=s:continue
        k=2 if halfband(s,p) or s in LOW else 1
        uu=U if p==dom else [u for u in U if u[0]==p]
        n=len(x) if L else min(len(x),max(u[2] for u in uu)+int(clk/p*2.5/133)+4)
        y=x[:n];r=clk/p;M=max(4,int(round(n/r*F/k)));M+=M&1
        pad=np.concatenate([y,np.linspace(y[-1],0,64)]) if not L else np.concatenate([y,np.zeros(64)+0])
        y=resample(np.concatenate([np.zeros(64),pad]),int(round((n+128)/r*F/k)));o=int(round(64/r*F/k));y=y[o:o+M]
        if len(y)<M:y=np.pad(y,(0,M-len(y)))
        vs=sorted(u[1] for u in uu);vb=vs[int(.93*(len(vs)-1))]
        pk=max(np.abs(y).max(),1e-3);bo=min(BO,max(1,.97/(pk*vb/64)));vb=max(1,vb*16/bo);g=vb/1024*float(os.environ.get("GA","1"));vb=int(round(vb))
        ls,le=(-1,-1) if not L else (int(L[0]/r*F/k),int(min(L[1],n)/r*F/k))
        z=.5*g*y;b=track(z,k,None if not L else (ls,le))
        u=np.clip(b+z,0,1).astype(np.float32);zz=z.astype(np.float32);q=np.zeros(M,np.uint8)
        Q.quant2(u.ctypes.data_as(ctypes.c_void_p),zz.ctypes.data_as(ctypes.c_void_p),M,q.ctypes.data_as(ctypes.c_void_p),16,ctypes.c_double(G1),ctypes.c_double(G2))
        out.append((s,p,k,vb,M,ls,le,q,z.astype(np.float32)));tot+=M/2
print('entries',len(out),'KB',tot/1024)
f=open(sys.argv[1],'wb');f.write(struct.pack('<i',len(out)))
for e in out:f.write(struct.pack('<7i',*e[:7])+e[7].tobytes()+e[8].tobytes())
