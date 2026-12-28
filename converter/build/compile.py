#!/usr/bin/env python3
"""Compile the simulated song state into ROM banks + event stream for tx_player.asm"""
import numpy as np,struct,sys,collections
sys.path.insert(0,'/home/claude/tools')
from worst import load
AY=np.array([0,.00999466,.0144503,.0210575,.0307012,.0455482,.0644999,.1073625,.1265888,.2049897,.2922103,.3728389,.4925307,.6353246,.8055848,1.0])
vt=np.dtype([('e','<i4'),('vol','<i4'),('pp','<f8'),('st','<f8'),('r','<f8')])
S=np.fromfile('/home/claude/tx2/state.bin',np.dtype([('P','<i4'),('A','<i4'),('C','<i4'),('trig','<i4')]+[(f'v{c}',vt) for c in range(4)]))
E=load('/home/claude/ps/ext/ay_85.bin');NT=len(S)
# ---- samples: k=2 entries doubled, loop / end padding of 16 nibbles
ent=[]
for h,q,z in E:
    s,p,k,vb,n,ls,le=h;q=np.repeat(q,2) if k==2 else np.array(q);n*=k;ls,le=(ls*k,le*k) if ls>=0 else (-1,-1)
    if ls>=0:ls+=ls&1;L=(le-ls)&~1;le=ls+L;body=q[:le];pad=np.array([body[ls+i%L] for i in range(16)]);n=le
    else:
        t=len(np.trim_zeros(q,'b'));n=(t+1)&~1;body=np.pad(q,(0,2))[:n];pad=np.zeros(16,int)
    ent.append(dict(q=np.concatenate([body,pad]).astype(np.uint8),n=n,ls=ls,le=le,k=k,s=s))
LINE=15625*2.5/133;CH=int(round(LINE/8*65536/256*1.0))*256;print('chunks per tick',CH/65536)
acc=0;tl=np.zeros(NT,int)
for i in range(NT):
    if i==0 or S['P'][i]!=S['P'][i-1]:acc=0
    acc+=CH;tl[i]=acc>>16;acc&=65535
near=lambda x:tuple(int(v) for v in np.abs(np.asarray(x)[:,None]-AY).argmin(1))

# ---- nibble order: B wants one voice stored hi-first (N) and one lo-first (S); 2-colour the co-play graph
import pickle,os
ORI=np.array(pickle.load(open('/home/claude/tx2/ori.pkl','rb')))
# ---- placement: samples are laid end to end, split where they cross a 16K bank (8 byte overlap)
BK=16384;banks=[bytearray()]
from scipy.ndimage import binary_dilation
USED=[np.unpackbits(x).astype(bool) for x in pickle.load(open('/home/claude/tx2/used.pkl','rb'))]
# 1. cut every sample into items of at most one bank   2. glue samples that are mixed together   3. bin packing
items=[]
for idx,(e,o,us) in enumerate(zip(ent,ORI,USED)):
    q=e['q'];q=np.append(q,0) if len(q)&1 else q;b=(q[0::2]<<4|q[1::2]) if o==0 else (q[1::2]<<4|q[0::2]);b=b.astype(np.uint8).tobytes();e['o']=int(o);e['pc']=[];N=len(b)-8
    us=us[:N].copy();us=np.convolve(np.pad(us.astype(int),(0,40)),np.ones(40),'full')[24:24+N]>0
    d=np.flatnonzero(np.diff(np.r_[0,us.astype(int),0]));runs=[(int(x),int(y)) for x,y in zip(d[::2],d[1::2])];m=[]
    for x,y in runs:
        x&=~3;y=min(N,(y+3)&~3)
        if m and x-m[-1][1]<48:m[-1][1]=y
        else:m.append([x,y])
    it=[idx,[],0];items.append(it)
    for a,N1 in m:
        while a<N1:
            room=BK-it[2]-8
            if room<512:it=[idx,[],0];items.append(it);room=BK-8
            n=min(N1-a,room&~3);it[1].append((a,a+n,b[a:a+n+8].ljust(n+8,b'\0')));it[2]+=n+8;a+=n
W=pickle.load(open('/home/claude/tx2/pairs2.pkl','rb')) if os.path.exists('/home/claude/tx2/pairs2.pkl') else {}
partno=collections.Counter();key={}
for k,it in enumerate(items):it.append((it[0],partno[it[0]]));partno[it[0]]+=1;key[it[3]]=k
W={(key[a],key[b]):v for (a,b),v in W.items() if a in key and b in key}
COPYKB=float(os.environ.get('COPYKB','64'));GM=float(os.environ.get('GM','1'))
cl={k:[(k,ent[items[k][0]]['o'])] for k in range(len(items))};csz={k:items[k][2] for k in cl}
OP=lambda a,b:ent[items[a][0]]['o']!=ent[items[b][0]]['o']
ALTKB=float(os.environ.get('ALTKB','28'));lf={p:v for p,v in W.items() if not OP(*p)};ak=0;alts=set()
while lf:
    G=collections.Counter()
    for (a,b),v in lf.items():
        G[a]+=v
        if a!=b:G[b]+=v
    cand=[z for z in G if ak+items[z][2]<=ALTKB*1024]
    if not cand:break
    x=max(cand,key=lambda z:G[z]/(items[z][2]/1024+.1));ak+=items[x][2];alts.add(x);k=len(items)+len(alts);cl[k]=[(x,1-ent[items[x][0]]['o'])];csz[k]=items[x][2];lf={p:v for p,v in lf.items() if x not in p}
print('opposite order copies %.0f KB, swaps left %.3f'%(ak/1024,sum(lf.values())/max(1,sum(W.values()))))
def ok(a,b):
    return any({p for k,p in m if k==a}!={p for k,p in m if k==b} or (a==b and len({p for k,p in m if k==a})==2) for m in cl.values() if any(k==a for k,_ in m) and any(k==b for k,_ in m))
sat=set()
where=collections.defaultdict(set)
for c,m in cl.items():
    for k,o in m:where[k].add((c,o))
while True:
    L=collections.Counter()
    for p,v in W.items():
        if p in sat:continue
        a,b=p
        for ca,oa in where[a]:
            for cb,ob in where[b]:
                if oa!=ob:
                    if ca==cb:sat.add(p)
                    elif csz[ca]+csz[cb]<=BK:L[(min(ca,cb),max(ca,cb))]+=v
    if not L:break
    x,y=max(L,key=lambda p:L[p]/(min(csz[p[0]],csz[p[1]])/1024+1)**GM)
    for k,o in cl[y]:where[k].discard((y,o));where[k].add((x,o))
    cl[x]+=cl.pop(y);csz[x]+=csz.pop(y)
used=0
def happy(a,b):
    for c,m in cl.items():
        A=[o for k,o in m if k==a];B=[o for k,o in m if k==b]
        if any(p!=q for p in A for q in B):return True
    return False
tot=sum(W.values());left={p:v for p,v in W.items() if not happy(*p)}
print('pairs sharing a bank %.3f'%(1-sum(left.values())/max(1,tot)))
while left:
    G=collections.Counter()
    for (a,b),v in left.items():
        v=v*(1.0 if OP(a,b) else 2.6)
        for p,q in((a,b),(b,a)):      # put a copy of q next to p
            for c,m in cl.items():
                for k,o in m:
                    if k==p and csz[c]+items[q][2]<=BK:G[(c,q,1-o)]+=v
    if not G:break
    c,q,o=max(G,key=lambda z:G[z]/(items[z[1]][2]/1024+.1))
    if used+items[q][2]>COPYKB*1024:
        break
    used+=items[q][2];cl[c].append((q,o));csz[c]+=items[q][2];left={p:v for p,v in left.items() if not happy(*p)}
print('companion copies %.0f KB, pairs left %.3f'%(used/1024,sum(left.values())/max(1,tot)))
bins=[]
for c in sorted(cl,key=lambda c:-csz[c]):
    t=csz[c];best=None
    for z in bins:
        if z[0]+t<=BK and (best is None or z[0]>best[0]):best=z
    if best is None:best=[0,[]];bins.append(best)
    best[0]+=t;best[1]+=cl[c]
banks=[];place=collections.defaultdict(list)      # item -> [(order, [(from,to,bank,address)])]
for z in sorted(bins,key=lambda z:-z[0]):
    B=bytearray()
    for k,o in z[1]:
        P=[]
        for a,b,d in items[k][1]:
            if o!=ent[items[k][0]]['o']:d=bytes((x>>4|x<<4)&255 for x in d)
            P.append((a,b,len(banks),0xC000+len(B)));B+=d
        place[k].append((o,P))
    assert len(B)<=BK;banks.append(B)
for k,it in enumerate(items):
    e=ent[it[0]];place[k].sort(key=lambda p:p[0]!=e['o'])
    e['pc']+=place[k][0][1];e.setdefault('pl',[]).append((min(p[0] for p in it[1]),max(p[1] for p in it[1]),place[k],it[3]))
for e in ent:e['pc'].sort()
def places(en,pos):
    """all copies that hold this position: [(order,bank,address)]"""
    B=int(pos)//2
    if 'pl' not in en:k,a=ptr(en,pos);return [(en['o'],k,a)]
    out=[]
    for a,b,pl,_ in en['pl']:
        if a<=B<b:
            for o,P in pl:
                for x,y,k,ad in P:
                    if x<=B<y:out.append((o,k,ad+B-x));break
            return out
    k,a=ptr(en,pos);return [(en['o'],k,a)]
def partof(en,pos):
    B=int(pos)//2
    for a,b,pl,ky in en.get('pl',[]):
        if a<=B<b:return ky
    return None
print('sample banks before extras',len(banks),'free in them %.0f KB'%(sum(BK-len(b) for b in banks)/1024))
def put(b,mn=8):
    c=[k for k in range(len(banks)) if len(banks[k])+len(b)+mn<=BK]
    if not c:banks.append(bytearray());c=[len(banks)-1]
    k=max(c,key=lambda k:len(banks[k]));a=(k,0xC000+len(banks[k]));banks[k]+=b+bytes(mn);return a
def pend(en,pos):
    for a,b,_,_ in en['pc']:
        if 2*a<=pos<2*b:return 2*b
    return en['n']
def ptr(en,pos,alt=0):
    B=int(pos)//2;en={'pc':en['alt'] if alt else en['pc'],'s':en['s']}
    for a,b,k,ad in en['pc']:
        if a<=B<b:return k,ad+B-a
    for a,b,k,ad in en['pc']:
        if b<=B<b+3:return k,ad+B-a
    raise Exception(('gap',en['s'],B,en['pc']))
# ---- pass 1 : voices -> segments.  every channel becomes a list of (tick,chunk) events with explicit source
def cum(ch,t):return 0
ev=[[] for _ in range(NT)]   # per tick: list of (chunk, ch, kind, ...)
MAXSEG=[None]
seq=[]  # per tick : list of (chunk, [cfg0..cfg3]) , cfg=(entry,nibpos,sf,ratio,seekflag,trig) or None
cur=[None]*4
for i in range(NT):
    x=S[i];rows={0:[None]*4};out=[]
    ends=[]
    for c in range(4):
        v=x[f'v{c}'];tr=(int(x['trig'])>>c)&1
        if v['e']<0 or v['r']<=0:cur[c]=None;continue
        e=int(v['e']);en=ent[e];st=float(v['st'])*en['k'];sf=0 if abs(st-1)<1e-9 else max(1,min(255,int(round(st*128))))
        want=float(v['pp'])*en['k'];r=round(float(v['r']),4)
        if en['ls']>=0:
            while want>=en['le']:want-=en['le']-en['ls']
        u=cur[c];sk=u[4] if u else 0
        if u is None or u[0]!=e or tr or abs(u[1]-want)>40 or (sf==0 and u[1]%2):
            pos=int(round(want/2))*2;sk=1
            if en['ls']<0 and pos>=en['n']:cur[c]=None;continue
            u=[e,float(pos)]
        cur[c]=[u[0],u[1],sf,r,sk,tr]
    k=0;out=[]
    while k<tl[i]:
        # next boundary: a voice reaching its end / loop
        nx=tl[i]-k
        for c in range(4):
            u=cur[c]
            if u is None:continue
            en=ent[u[0]];step=8 if u[2]==0 else u[2]*8/128;nx=min(nx,max(1,int(np.ceil((min(en['n'],pend(en,u[1]))-u[1])/step))))
        out.append((k,nx,[None if u is None else tuple(u) for u in cur]))
        for c in range(4):
            u=cur[c]
            if u is None:continue
            en=ent[u[0]];step=8 if u[2]==0 else u[2]*8/128;p=u[1]+step*nx;u[4]=0;u[5]=0
            if p>=en['n']:
                if en['ls']>=0:p-=en['le']-en['ls'];p=int(p/2)*2.0;u[1]=p;u[4]=1
                else:cur[c]=None;continue
            if pend(en,p)!=pend(en,u[1]) and p<en['n']:p=int(p/2)*2.0;u[4]=1
            u[1]=p
        k+=nx
    seq.append(out)
print('segments',sum(map(len,seq)),'seeks',sum(1 for o in seq for g in o for u in g[2] if u and u[4]))

# ---- slides chosen by sel.py are pre-rendered: they become plain one nibble per line samples
bounce={}
if os.path.exists('/home/claude/tx2/bounce.pkl') and not os.environ.get('NOBOUNCE'):
    want=set(pickle.load(open('/home/claude/tx2/bounce.pkl','rb')));runs=[];cr=[None]*4;part={}
    for i,o in enumerate(seq):
        A,C=int(S[i]['A']),int(S[i]['C'])
        for gi,(k,n,g) in enumerate(o):
            for ch in range(4):
                u=g[ch]
                if u and u[2]:
                    if not(cr[ch] and cr[ch][0]==u[0] and not u[4] and len(cr[ch][2])<74):cr[ch]=[u[0],float(u[1]),[],[]];runs.append(cr[ch])
                    cr[ch][2]+=[u[2]]*int(n);cr[ch][3].append((i,gi,ch,int(n)))
                else:cr[ch]=None
    for e,p,sf,wh in runs:
        key=(e,p,tuple(sf))
        if key not in want:continue
        if key not in bounce:
            q=ent[e]['q'];st=np.repeat(np.array(sf)/128,8);ix=np.floor(p+np.r_[0,np.cumsum(st)[:-1]]+1e-9).astype(int);v=q[np.minimum(ix,len(q)-1)]
            vote=[0,0]
            for i,gi,ch,n in wh:
                for c in range(4):
                    w=seq[i][gi][2][c]
                    if c!=ch and w and c not in(int(S[i]['A']),int(S[i]['C'])) and ch not in(int(S[i]['A']),int(S[i]['C'])):vote[ent[w[0]]['o']]+=n
            o=0 if vote[1]>=vote[0] else 1
            b=(v[0::2]<<4|v[1::2]) if o==0 else (v[1::2]<<4|v[0::2]);bk,ad=put(b.astype(np.uint8).tobytes())
            bounce[key]=len(ent);ent.append(dict(q=np.concatenate([v,np.zeros(16,np.uint8)]).astype(np.uint8),n=len(v),ls=-1,le=-1,k=1,s=1000,o=o,pc=[(0,len(b),bk,ad)]))
        z=0
        for i,gi,ch,n in wh:
            u=seq[i][gi][2][ch];seq[i][gi][2][ch]=(bounce[key],float(z*8),0,u[3],1 if z==0 else 0,u[5]);z+=n
    print('pre-rendered slides',len(bounce),'KB',sum(ent[x]['n'] for x in bounce.values())/2048)
PW=collections.Counter()
for i,o in enumerate(seq):
    A,C=int(S[i]['A']),int(S[i]['C'])
    for k,n,g in o:
        b=[g[c] for c in range(4) if c not in(A,C) and g[c]]
        if len(b)==2 and not b[0][2] and not b[1][2]:
            p=[partof(ent[u[0]],u[1]) for u in b]
            if None not in p:PW[tuple(sorted(p))]+=int(n)
pickle.dump(dict(PW),open('/home/claude/tx2/pairs2.pkl','wb'))
# ---- pass 2 : roles and commands
maps={};luts={}
def mapid(r):
    m=near(AY*r);return maps.setdefault(m,len(maps))
_l={}
def lutid(rn,rs):
    if (rn,rs) not in _l:
        x=(AY[:,None]*rn+AY[None,:]*rs).ravel();p0=np.abs(x[:,None]-AY).argmin(1).astype(np.uint8);_l[(rn,rs)]=luts.setdefault(p0.tobytes(),len(luts))
    return _l[(rn,rs)]
slot=[None]*4;mode=[0,0,0];tab=[None]*3;sfs=[0]*4
OFF,DN,DS,FN,FS=0,1,2,3,4
def cid(u,p):return (p[0],p[1],p[2]-int(u[1])//2)      # identifies a copy independent of the position
def src(cmd,s,c,u,p):
    """slot s plays voice u of channel c from copy p=(order,bank,address)"""
    w=slot[s];ID=cid(u,p)
    if w is None or w[0]!=c or w[1]!=u[0] or w[3]!=ID or u[4] or abs(w[2]-u[1])>1e-6:
        cmd.append(bytes([0x10|s|(8 if u[5] else 0),p[1],p[2]&255,p[2]>>8]))
    if u[2] and sfs[s]!=u[2]:cmd.append(bytes([0x40|s,u[2]]));sfs[s]=u[2]
    slot[s]=[c,u[0],u[1],ID]
def playing(s,c,u,P):
    w=slot[s]
    if w and w[0]==c and w[1]==u[0] and abs(w[2]-u[1])<1e-6:
        for p in P:
            if cid(u,p)==w[3]:return p
    return None
def adv(s,u,nx):slot[s][2]+= (8 if u[2]==0 else u[2]*8/128)*nx
def single(cmd,o,s,c,u):
    if u is None:
        m=OFF;slot[s]=None
    else:
        P=places(ent[u[0]],u[1]);p=playing(s,c,u,P) or P[0];src(cmd,s,c,u,p);oo=p[0];m=(DS if oo else DN) if u[2]==0 else (FS if oo else FN)
        t=mapid(u[3])
        if tab[o]!=('d',t):cmd.append(bytes([0x30|o,t]));tab[o]=('d',t)
    if mode[o]!=m:cmd.append(bytes([0x20|o,m]));mode[o]=m
blocks={};stream=[];stat=collections.Counter();trace=[]
for i,o in enumerate(seq):
    S_i=S[i];newp=i==0 or S['P'][i]!=S['P'][i-1]
    if newp:slot=[None]*4;mode=[-1]*3;tab=[None]*3;sfs=[0]*4   # every position can be entered on its own
    A,C=int(S_i['A']),int(S_i['C']);b=[b'\x50'] if newp else [];T=[]
    for gi,(k,nx,g) in enumerate(o):
        cmd=[]
        single(cmd,0,0,A,g[A]);single(cmd,1,1,C,g[C])
        B=[c for c in range(4) if c not in(A,C)];v=[c for c in B if g[c]]
        if len(v)<2:
            slot[3]=None;single(cmd,2,2,v[0] if v else B[0],g[v[0]] if v else None)
        else:
            x,y=v;best=None
            for n,s_ in((x,y),(y,x)):
                un,us=g[n],g[s_];Pn=places(ent[un[0]],un[1]);Ps=places(ent[us[0]],us[1]);kn=playing(2,n,un,Pn);ks=playing(3,s_,us,Ps)
                for pn in Pn:
                    for ps in Ps:
                        fn=2 if un[2] else (0 if pn[0]==0 else 1);fs=2 if us[2] else (0 if ps[0]==1 else 1)
                        cost={0:0,1:12,2:20}[fn]+{0:0,1:12,2:20}[fs]
                        if fn==0 and fs==0 and pn[1]!=ps[1]:cost+=5
                        cost=cost*4*nx+60*(pn is not kn)+60*(ps is not ks)
                        if best is None or cost<best[0]:best=(cost,n,s_,pn,ps,fn,fs)
            _,n,s,pn,ps,fn,fs=best;un,us=g[n],g[s]
            src(cmd,2,n,un,pn);src(cmd,3,s,us,ps)
            m=0x80|fn|(pn[0]<<2)|(fs|(ps[0]<<2))<<3
            t=lutid(un[3],us[3])
            if tab[2]!=('m',t):cmd.append(bytes([0x38,t]));tab[2]=('m',t)
            if mode[2]!=m:cmd.append(bytes([0x22,m]));mode[2]=m
            stat['dual']+=nx;stat['dual_conv']+=nx*bool((m&3)|(m>>3&3));stat['nocopy']+=nx*(not(m&3) and not(m>>3&3) and pn[1]==ps[1])
            adv(2,un,nx);adv(3,us,nx)
        if len(v)==1:adv(2,g[v[0]],nx)
        if g[A]:adv(0,g[A],nx)
        if g[C]:adv(1,g[C],nx)
        for z in cmd:stat['c%02x'%(z[0]&0xf0)]+=1
        T+=[(z[0],z[1]) for z in cmd if z[0]&0xf0==0x30]
        b+=cmd
        if gi<len(o)-1:b.append(bytes([1,nx]))
    b=tuple(b)
    stream.append(blocks.setdefault(b,len(blocks)) if b else -1);trace.append(T)
print(dict(stat));print('maps',len(maps),'luts',len(luts),'blocks',len(blocks),'bytes',sum(map(len,blocks)),'nonempty ticks',sum(x>=0 for x in stream),'sample banks',len(banks))
for nd,nm in((4,3),(5,4),(6,4),(6,6)):
    for kind,nn in((0,nd),(1,nm)):
        L=[];miss=0
        for T in trace:
            for a,t in T:
                if (a==0x38)==bool(kind):
                    if t in L:L.remove(t)
                    else:
                        miss+=1
                        if len(L)>=nn:L.pop(0)
                    L.append(t)
        print('LUT' if kind else 'direct','slots',nn,'misses',miss)
import pickle;pickle.dump((ent,tl,seq,CH,banks,maps,luts,blocks,stream,S['P'].copy()),open('/home/claude/tx2/seq.pkl','wb'))
