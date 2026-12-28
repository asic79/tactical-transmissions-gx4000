import numpy as np
from scipy.signal import resample_poly,butter,sosfilt
from scipy.io import wavfile
AY=np.array([0,.00999466,.0144503,.0210575,.0307012,.0455482,.0644999,.1073625,.1265888,.2049897,.2922103,.3728389,.4925307,.6353246,.8055848,1.0],np.float32)
N=117550
z=np.fromfile('/tmp/full.raw',np.uint8);z=z[:z.size//3*3].reshape(-1,3)[:N*312]
print('zdur',len(z)/15625)
w=AY[z&15];w-=w[-100:].mean(0)
S=np.stack([w[:,0]+.707*w[:,1],w[:,2]+.707*w[:,1]],1)
sos=butter(2,20,'high',fs=15625,output='sos');S=sosfilt(sos,S,axis=0)
# the AY holds each step until the next scanline: 15625*192/625... -> 48000 with a hold at 125 kHz
out=[]
B=15625*20;P=2000
pad=np.pad(S,((P,P),(0,0)))
for a in range(0,len(S),B):
    seg=np.repeat(pad[a:a+min(B,len(S)-a)+2*P],8,0)
    y=resample_poly(seg,48,125,axis=0).astype(np.float32);n=min(B,len(S)-a);s=P*8*48//125;out.append(y[s:s+int(round(n*48000/15625))])
o=np.concatenate(out);pk=abs(o).max();rms=np.sqrt((o**2).mean(0));print('dur',len(o)/48000,'peak',pk,'rms',rms)
o*=.89/pk;f=int(48000*.02);o[:f]*=np.linspace(0,1,f)[:,None];wavfile.write('/tmp/full.wav',48000,(o*32767).round().astype(np.int16));print('peak after',abs(o).max())
