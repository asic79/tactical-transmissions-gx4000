import numpy as np,struct,sys,pickle
from noise import aw
from evalay import AY,B
def load(fn):
    f=open(fn,'rb');n=struct.unpack('<i',f.read(4))[0];o=[]
    for _ in range(n):
        h=struct.unpack('<7i',f.read(28));q=np.frombuffer(f.read(h[4]),np.uint8);z=np.frombuffer(f.read(4*h[4]),np.float32);o.append((h,q,z))
    return o
def anoise(e,k,lo=300):
    n=512;fs=15625/k
    if len(e)<n:e=np.pad(e,(0,n-len(e)))
    w=np.hanning(n);f=np.arange(n//2+1)*fs/n;W=aw(f)*(f>lo);P=[(W*abs(np.fft.rfft(e[i:i+n]*w))**2).sum() for i in range(0,len(e)-n+1,256)];return np.mean(P)/(w**2).sum()/n*2
if __name__=='__main__':
    E=load(sys.argv[1]);t=np.fromfile(B+'trace.bin',np.int32).reshape(-1,26);R=np.loadtxt(B+'r_final.txt',int)
    A=R[np.minimum(t[:,0],483),0];C=R[np.minimum(t[:,0],483),1];T=np.zeros((3,160))
    for c in range(4):
        z=t[:,2+6*c:8+6*c];a=(z[:,0]>=0)&(z[:,2]>0)
        for k,m in enumerate((a&(A==c),a&(A!=c)&(C!=c),a&(C==c))):np.add.at(T[k],z[m,0],1)
    d={}
    for h,q,z in E:
        s=h[0]
        if s in d and h[4]<=d[s][0]:continue
        f=np.fft.rfftfreq(len(z),h[2]/15625);P=abs(np.fft.rfft(z))**2;cen=f[np.searchsorted(np.cumsum(P)/P.sum(),.8)]
        d[s]=(h[4],anoise(AY[q]-z,h[2]),anoise(z,h[2]),cen,h[2],h[3]/16)
    tot=sum(d[s][1]*T[0,s] for s in d);r=sorted(d,key=lambda s:-d[s][1]*T[0,s]);cum=0
    for s in r[:26]:
        cum+=d[s][1]*T[0,s]/tot;print('smp %3d on A %5.0fs  share %4.1f%% cum %.2f  80%%energy<%4.0fHz noise %.1f dB sig %.1f k%d vol%.0f'%(s,T[0,s]/53.2,100*d[s][1]*T[0,s]/tot,cum,d[s][3],10*np.log10(d[s][1]),10*np.log10(d[s][2]),d[s][4],d[s][5]))
    lf=[s for s in d if d[s][3]<300];print('LF samples',len(lf),'share of A noise %.2f B %.2f C %.2f'%tuple(sum(d[s][1]*T[k,s] for s in lf)/sum(d[s][1]*T[k,s] for s in d) for k in range(3)))
    print(sorted(lf))
