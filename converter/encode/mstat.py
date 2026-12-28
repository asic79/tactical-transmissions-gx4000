import numpy as np,pickle
t=np.fromfile('/home/claude/ps/ext/trace.bin',np.int32).reshape(-1,26);T=len(t);print('ticks',T,T/53.2/60)
m=pickle.load(open('/home/claude/ps/ext/m.pkl','rb'))
use={}
act=0;volset={}
for c in range(4):
    z=t[:,2+6*c:8+6*c];a=(z[:,0]>=0)&(z[:,2]>0);act+=a.sum();print('ch',c,'active %.2f'%a.mean(),'retrigs',z[a,3].sum(),'vol changes w/o trig',((np.diff(z[:,2])!=0)&(z[1:,3]==0)&a[1:]).sum())
    for s,p in z[a][:,:2]:use.setdefault(s,{}).setdefault(p,0);use[s][p]+=1
one=sum(sum(u.values()) for u in use.values() if len(u)==1);dom=sum(max(u.values()) for u in use.values())
print('active ticks',act,'samples w/ one rate',sum(len(u)==1 for u in use.values()),'time share one-rate %.3f'%(one/act),'share at dominant %.3f'%(dom/act))
multi=[(s,len(u),sum(u.values()),sorted(u.items(),key=lambda x:-x[1])[:5],len(m['smp'][s])) for s,u in use.items() if len(u)>1]
for x in sorted(multi,key=lambda x:-x[2]):print(x)
A=[(t[:,2+6*c]>=0)&(t[:,4+6*c]>0) for c in range(4)]
print('simultaneous',np.bincount(sum(a.astype(int) for a in A)))
