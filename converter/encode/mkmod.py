# split the giant module into standard 31-sample M.K. modules covering consecutive position ranges
import pickle,struct,os,json
m=pickle.load(open('/home/claude/ps/ext/m.pkl','rb'));P=m['pats'];os.makedirs('/home/claude/ps/ext/mods',exist_ok=True)
def used(q):return {(q[i]&0xf0)|q[i+2]>>4 for i in range(0,1024,4)}-{0}
segs=[];s=0;cur=set();up=set()
for i,q in enumerate(P):
    n=cur|{(m['ins'][k-1][1:]) for k in used(q) if k<=226};u=up|{q}
    if len(n)>31 or i-s>=127 or len(u)>64:
        segs.append((s,i));s=i;n={(m['ins'][k-1][1:]) for k in used(q) if k<=226};u={q}
    cur=n;up=u
segs.append((s,484))
print(segs)

def state(pos):
    sp,bp=6,133
    for q in P[:pos]:
        for r in range(64):
            for j in range(4):
                e=q[r*16+j*4+2]&15;v=q[r*16+j*4+3]
                if e==15:
                    if v<32:sp=v
                    else:bp=v
                if e in(13,11) : pass
    return sp,bp
for k,(a,b) in enumerate(segs):
    keys=[];pl=[];od=[]
    for i in range(a,b):
        q=bytearray(P[i])
        for j in range(0,1024,4):
            n=(q[j]&0xf0)|q[j+2]>>4
            if n:
                h=m['ins'][n-1][1:]
                if h not in keys:keys.append(h)
                x=keys.index(h)+1;q[j]=(q[j]&15)|(x&0xf0);q[j+2]=(q[j+2]&15)|(x&15)<<4
        if i==a and k:
            sp,bp=state(a);need=[v for v,t in((sp,1),(bp,0)) if not any(q[j*4+2]&15==15 and (q[j*4+3]<32)==bool(t) for j in range(4))]
            for v in need:
                fr=[j for j in range(4) if q[j*4+2]&15==0 and q[j*4+3]==0]
                if fr:q[fr[-1]*4+2]|=15;q[fr[-1]*4+3]=v
                else:print('NO ROOM',k+1,v)
            print('start state',k+1,sp,bp,need)
        q=bytes(q)
        if q not in pl:pl.append(q)
        od.append(pl.index(q))
    f=bytearray(('tactical tx part %02d'%(k+1)).encode().ljust(20,b'\0'))
    for n in range(31):
        if n<len(keys):
            L,ft,v,r,rl,sm=keys[n];f+=('smp %03d'%sm).encode().ljust(22,b'\0')+struct.pack('>HBBHH',L,ft,v,r,rl)
        else:f+=bytes(22)+struct.pack('>HBBHH',0,0,0,0,1)
    f+=bytes([len(od),127])+bytes(od).ljust(128,b'\0')+(b'M.K.' )
    f+=b''.join(pl)
    for h in keys:
        sm=bytearray(m['smp'][h[5]][:h[0]*2].ljust(h[0]*2,b'\0'));f+=sm
    open('/home/claude/ps/ext/mods/part%02d.mod'%(k+1),'wb').write(f);print(k+1,a,b,len(pl),len(keys),len(f))
json.dump(segs,open('/home/claude/ps/ext/segs.json','w'))
