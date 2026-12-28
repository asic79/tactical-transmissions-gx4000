import numpy as np
a=np.memmap('/tmp/z.raw',np.uint8,mode='r').reshape(-1,3)[1:];e=np.memmap('/home/claude/tx2/expect.raw',np.uint8,mode='r').reshape(-1,3);R=3840*2496;tot=np.zeros(3);bad=np.zeros(3);sh=[];d=0
for s in range(0,len(e),R):
    n=min(R,len(e)-s-50,len(a)-s-50)
    if n<5000:break
    d=max(range(d-6,d+7),key=lambda q:(a[s+q+2000:s+q+400000,:]==e[s+2000:s+400000,:]).mean() if s+q>=0 else -1);sh.append(d);x=a[max(0,s+d)+50:s+d+n-50];y=e[max(0,s+d)-d+50:][:len(x)]
    loop=(x==0)&False
    for ch in range(3):
        m=y[:,ch]!=255;b=m&(x[:,ch]!=y[:,ch]);tot[ch]+=m.sum();bad[ch]+=b.sum()
print('line shift per DMA rewind',sh);print('different incl. 1 LOOP line in 2496 (0.04%%): A %.3f%% B %.3f%% C %.3f%%'%tuple(100*bad/tot))
c=np.loadtxt('/tmp/z.cost');k=np.convolve(c,np.ones(25)/25,'same');print('\nNOPs 50/90/95/99/max',np.percentile(c,[50,90,95,99,100]).astype(int),'half second max',int(k.max()),'sec over 15500 %.0f 17000 %.0f'%((k>15500).sum()/50,(k>17000).sum()/50))
