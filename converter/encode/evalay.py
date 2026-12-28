import numpy as np,sys
from scipy.signal import resample_poly,stft
B='/home/claude/ps/ext/'
AY=np.array([0,.00999466,.0144503,.0210575,.0307012,.0455482,.0644999,.1073625,.1265888,.2049897,.2922103,.3728389,.4925307,.6353246,.8055848,1.0])
def ref(a,b):
    x=np.memmap(B+'ch.raw',np.int16,mode='r').reshape(-1,4);return resample_poly(np.asarray(x[a*46875:b*46875]).astype(float)/8192,1,3,axis=0)
def met(r,y,F=15625):
    n=min(len(r),len(y));r=r[:n]-r[:n].mean();y=y[:n]-y[:n].mean()
    f,_,R=stft(r,F,nperseg=512);_,_,Y=stft(y,F,nperseg=512);R=abs(R)**2;Y=abs(Y)**2
    ed=700*(10**(np.linspace(0.02,2595*np.log10(1+7000/700),33)/2595)-1);W=np.array([((f>=a)&(f<max(b,a+31))) for a,b in zip(ed[:-1],ed[1:])],float)
    R=W@R;Y=W@Y;g=R.sum()/Y.sum();fl=R.mean()*1e-4
    return np.sqrt((((10*np.log10(R+fl)-10*np.log10(g*Y+fl))**2)).mean())
def snr(r,y):
    from scipy.signal import butter,sosfilt
    n=min(len(r),len(y));s=butter(4,[60,4000],'band',fs=15625,output='sos');a=sosfilt(s,r[:n]);b=sosfilt(s,y[:n]);g=(a@b)/(b@b);return 10*np.log10((a@a)/((a-g*b)**2).sum())
if __name__=='__main__':
    w=AY[np.fromfile(sys.argv[1],np.uint8)].reshape(-1,3);gb=float(sys.argv[2]) # mix gain used for B
    res=[]
    for T in range(60,2300,140):
        r=ref(T,T+20).sum(1);y=w[T*15625:(T+20)*15625];y=y[:,0]+y[:,2]+y[:,1]/gb
        res.append((met(r,y),snr(r,y)))
    a=np.array(res);print(sys.argv[1].split('/')[-1],'logspec dB %.2f  snr<4k %.2f'%tuple(a.mean(0)),np.round(a[:,1],1))
