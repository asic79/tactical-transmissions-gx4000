# per-output-channel audible noise: A-weighted, 60 Hz - 7.5 kHz, segmental (32 ms), vs the clean Amiga channels
import numpy as np,sys
from scipy.signal import resample_poly,stft
from evalay import AY,B
def aw(f):
    f=np.maximum(f,1);r=12194**2*f**4/((f*f+20.6**2)*np.sqrt((f*f+107.7**2)*(f*f+737.9**2))*(f*f+12194**2));return (r*1.2589)**2
pos=np.loadtxt(B+'pos.txt')[:,1]
def run(raw,route,verbose=True):
    w=AY[np.fromfile(raw,np.uint8)].reshape(-1,3);R=np.loadtxt(route,int);x=np.memmap(B+'ch.raw',np.int16,mode='r').reshape(-1,4)
    out=[]
    for T in range(20,2330,45):
        n0=int(T*15625);r=resample_poly(np.asarray(x[T*46875:(T+8)*46875]).astype(float)/8192,1,3,axis=0)
        p=np.searchsorted(pos,T+np.arange(len(r))/15625,side='right')-1;rt=R[np.minimum(p,483)];ix=np.arange(len(r))
        A=r[ix,rt[:,0]];C=r[ix,rt[:,1]];M=r.sum(1)-A-C;y=w[n0:n0+len(r)]
        for k,s in enumerate((A,M,C)):
            f,_,S=stft(s,15625,nperseg=512);_,_,Y=stft(y[:,k],15625,nperseg=512);b=(f>60)&(f<7500);W=aw(f[b])[:,None];S=S[b];Y=Y[b]
            g=(np.conj(Y)*S).real.sum()/(abs(Y)**2).sum();N=g*Y-S
            ps=(W*abs(S)**2).sum(0);pn=(W*abs(N)**2).sum(0);ok=ps>ps.max()*1e-5
            out.append((k,10*np.log10(ps.sum()/pn.sum()),np.mean(np.clip(10*np.log10(ps[ok]/(pn[ok]+1e-12)),-20,40)), 10*np.log10(np.percentile(pn,20)/ps.mean()+1e-9),10*np.log10((W[f[b]>4000]*abs(N[f[b]>4000])**2).sum()/pn.sum())))
    o=np.array(out)
    for k,nm in enumerate('ABC'):print(raw.split('/')[-1],nm,'SNR(A) %.1f  segSNR %.1f  noise in quiet moments %.1f dB  share>4k %.1f dB'%tuple(np.nanmean(o[o[:,0]==k,1:],0)))
if __name__=='__main__':run(sys.argv[1],sys.argv[2])
