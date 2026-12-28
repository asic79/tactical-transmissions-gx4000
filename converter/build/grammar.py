import pickle,collections,heapq
ent,tl,seq,CH,banks,maps,luts,blocks,stream,POS=pickle.load(open('/home/claude/tx2/seq.pkl','rb'));bl=list(blocks)
sy={};out=[]
def S(x):return sy.setdefault(x,len(sy))
i=0;N=len(stream)
while i<N:
    if stream[i]>=0:
        for c in bl[stream[i]]:out.append(S(c))
    k=0;j=i+1
    while j<N and stream[j]<0 and k<126 and POS[j]==POS[i]:k+=1;j+=1
    out.append(S(bytes([2,k+1])))
    if j>=N or POS[j]!=POS[i]:out.append(-1-int(POS[i]))   # unique: no phrase may cross a position
    i=j      # END: this tick plus k silent-command ticks
nt=len(sy);print('symbols in stream',len(out),'distinct commands',nt)
# Re-Pair with linked list
n=len(out);seqv=out[:];nxt=list(range(1,n+1));prv=list(range(-1,n-1));occ=collections.defaultdict(set)
for i in range(n-1):occ[(seqv[i],seqv[i+1])].add(i)
h=[(-len(v),k) for k,v in occ.items() if len(v)>1];heapq.heapify(h);rules=[]
while h:
    c,p=heapq.heappop(h);o=occ.get(p)
    if not o or len(o)<2:continue
    if -c!=len(o):heapq.heappush(h,(-len(o),p));continue
    if len(o)<3:break
    if p[0]<0 or p[1]<0:continue
    r=nt+len(rules);rules.append(p);touched=set()
    for i in sorted(o):
        if seqv[i]!=p[0]:continue
        j=nxt[i]
        if j>=n or seqv[j]!=p[1]:continue
        a=prv[i];b=nxt[j]
        if a>=0:
            q=(seqv[a],seqv[i]);occ[q].discard(a);occ[(seqv[a],r)].add(a);touched.add((seqv[a],r))
        if b<n:
            occ[(seqv[j],seqv[b])].discard(j);occ[(r,seqv[b])].add(i);touched.add((r,seqv[b]))
        seqv[i]=r;seqv[j]=-1;nxt[i]=b
        if b<n:prv[b]=i
    occ.pop(p,None)
    for q in touched:
        if len(occ[q])>1:heapq.heappush(h,(-len(occ[q]),q))
top=[];i=0
while i<n:top.append(seqv[i]);i=nxt[i]
# inline rules used only inside one rule
use=collections.Counter(top)
for a,b in rules:use[a]+=1;use[b]+=1
R={nt+k:list(p) for k,p in enumerate(rules)}
for r in sorted(R):
    x=[]
    for z in R[r]:
        if z>=nt and use[z]==1:x+=R[z];R[z]=None
        else:x.append(z)
    R[r]=x
R={k:v for k,v in R.items() if v and use[k]}
top2=[]
for z in top:top2+=R.pop(z) if z>=nt and use[z]==1 and z in R else [z]
posl=[[]]
for z in top2:
    if z<0:posl.append([])
    else:posl[-1].append(z)
posl.pop();print('positions',len(posl))
dep={}
def D(z):
    if z<nt:return 0
    if z not in dep:dep[z]=1+max(map(D,R[z]))
    return dep[z]
print('rules',len(R),'depth',max(D(z) for p in posl for z in p),'bytes: cmds',sum(map(len,sy)),'rules',sum(2*len(v)+2 for v in R.values()),'positions',sum(2*len(p)+2 for p in set(map(tuple,posl))))
pickle.dump((list(sy),R,posl,nt),open('/home/claude/tx2/gram.pkl','wb'))
def ex(z,o):
    st=[z]
    while st:
        z=st.pop()
        if z<nt:o.append(z)
        else:st+=R[z][::-1]
o=[]
for p in posl:
    for z in p:ex(z,o)
assert o==[z for z in out if z>=0];print('verified')
