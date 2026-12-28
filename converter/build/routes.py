import numpy as np,sys
vt=np.dtype([('e','<i4'),('vol','<i4'),('pp','<f8'),('st','<f8'),('r','<f8')])
s=np.fromfile('/home/claude/tx/state.bin',np.dtype([('P','<i4'),('A','<i4'),('C','<i4'),('trig','<i4')]+[(f'v{c}',vt) for c in range(4)]))
P=s['P'];n=np.bincount(P,minlength=484).clip(1);f=np.zeros((484,4))
for c in range(4):
    v=s[f'v{c}'];m=(v['e']>=0)&(v['r']>0)&(v['st']!=1)&(v['st']!=.5);f[:,c]=np.bincount(P[m],minlength=484)/n
T=float(sys.argv[1]);R=[];ex=[]
for p in range(484):
    A,C=0,1
    if max(f[p,2],f[p,3])>T:
        w=3 if f[p,3]>=f[p,2] else 2
        cand=[(f[p,0]+(0 if w==3 else .02),'A'),(f[p,1]+(0 if w==2 else .02),'C')];side=min(cand)[1]
        if min(cand)[0]<f[p,w]:
            if side=='A':A=w
            else:C=w
            ex.append(p)
    R.append((A,C))
open('r_fix.txt','w').write('\n'.join('%d %d'%r for r in R));print('T',T,'exceptions',len(ex),'of 484',ex)
