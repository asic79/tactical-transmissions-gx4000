import numpy as np,sys,re
sy={l.split()[0]:int(l.split()[1].strip('#'),16) for l in open('tracker.sym') if len(l.split())>1 and l.split()[1].startswith('#')}
r=np.fromfile('rows.bin',np.int32).reshape(-1,2);import pickle
tl=pickle.load(open('seq.pkl','rb'))[1];T=np.r_[0,np.cumsum(tl)*8];first=np.r_[0,np.flatnonzero(np.diff(r[:,0]))+1]
e=np.memmap('expect.raw',np.uint8,mode='r').reshape(-1,3);a=np.memmap('/tmp/z.raw',np.uint8,mode='r').reshape(-1,3)[1:]
for f in sys.argv[1:]:
    d=np.fromfile('/tmp/shot_%s.bin'%f,np.uint8);g=lambda n,w=1:int(d[sy[n]])|(int(d[sy[n]+1])<<8 if w==2 else 0)
    pos=g('HPOS',2)-1;row=g('STARTED')-1;s=int(f)*312+96   # lines heard so far at the photo
    # where in the song is the sound really? match the last 6000 lines on A..C against the expected output near this position
    best=(0,0)
    lo=int(T[first[pos]])-3000;hi=int(T[first[pos+1]] if pos<483 else T[-1])+3000;x=np.array(a[max(0,s-1500):s]);n=len(x)
    for t in range(max(n,lo),min(hi,len(e))):
        y=e[t-n:t:7];m=(y!=255);k=((x[::7]==y)&m).sum()/max(1,m.sum())
        if k>best[0]:best=(k,t)
    t=best[1];tk=int(np.searchsorted(T,t,'right'))-1;q=[i for i in range(tk+1) if r[i,1]>=0 and i>tk-20][-1]
    print('frame',f,'screen shows position',pos+1,'row',row,'| sound is at position',r[q,0]+1,'row',r[q,1],'(match %.3f)'%best[0],'pending',g('PENDING'))
