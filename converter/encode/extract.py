import struct,zlib,sys,pickle
sys.path.insert(0,'/home/claude/tools')
from unz import zx0
d=open('/home/claude/ps/fast_r.bin','rb').read();a=open('/home/claude/ps/ps.adf','rb').read();B=0x100000
W=lambda p:struct.unpack('>H',d[p-B:p-B+2])[0]
E=[struct.unpack('>4I',a[0x400+i*16:0x410+i*16]) for i in range(163)][3:]
print('tail of nibble table',d[0x100736-B:0x100746-B].hex())
nt=d[0x100736-B:0x100746-B]
smp=[];bad=0
for i,o,pl,ul in E:
    s=a[o:o+pl]
    ok=False;res=None
    # inflate container: 3 bit header? stored block type jump table -> plain raw deflate
    z=zlib.decompressobj(-15)
    try: res=z.decompress(s);ok=z.eof
    except Exception as x: res=None;err=x
    if res is None or len(res)*2 not in(ul,ul+1,ul+2): 
        bad+=1;print('smp',i,'fail',ul,None if res is None else len(res), '' if res else err)
        smp.append(b'\0'*ul);continue
    out=bytearray();v=0
    for b in res:
        v=(v-nt[b>>4])&255;out.append(v)
        v=(v-nt[b&15])&255;out.append(v)
    smp.append(bytes(out[:ul]))
print('bad',bad,'total',sum(map(len,smp)))
p=0x128c10;links=[]
for i in range(160):
    l=[]
    while W(p)<0x8000:l.append(W(p));p+=2
    p+=2;links.append(l)
i2s={x:i for i,l in enumerate(links) for x in l}
base=0x11d0a2
print('title',d[base-B:base-B+20])
ins=[]
for n in range(226):
    h=d[base-B+20+30*n:base-B+50+30*n]
    ins.append((h[:22],)+struct.unpack('>HBBHH',h[22:])+(i2s.get(n,-1),))
off=[W(0x11ee32+2*i) for i in range(484)]
pats=[];cache={}
for i,o in enumerate(off):
    if o not in cache:
        q=0x11f1fa+o-B
        r,u=zx0(d[q:q+3000]);assert len(r)==1024,(i,len(r));cache[o]=r
    pats.append(cache[o])
pickle.dump(dict(smp=smp,ins=ins,pats=pats,links=links,off=off),open('/home/claude/ps/ext/m.pkl','wb'))
f=open('/home/claude/ps/ext/m.bin','wb')
f.write(struct.pack('<3i',226,160,484))
for x in ins:f.write(struct.pack('<6i',*x[1:]))
for s in smp:f.write(struct.pack('<i',len(s))+s)
for q in pats:f.write(q)
f.write(b''.join(struct.pack('<h',struct.unpack('>h',d[0x1019b2-B+2*i:0x1019b4-B+2*i])[0]) for i in range(16*36)))
f.close()
for n,x in enumerate(ins):
    if n<40 or x[4]==0 and x[5]>1: print(n+1,x, len(smp[x[6]]))
from collections import Counter
C=Counter();mx=0;periods=Counter()
for q in pats:
    for r in range(256):
        c=q[r*4:r*4+4];k=c[2]&15
        inst=(c[0]&0xf0)|c[2]>>4;mx=max(mx,inst)
        if k or c[3]: C['%X'%k if k!=14 else 'E%X'%(c[3]>>4)]+=1
        if k==15:C['F%02X'%c[3]]+=1
print('fx',C,'maxinst',mx)
print('dma order: tempo', [ (i,r,q[r*16+j*4+3]) for i,q in enumerate(pats) for r in range(64) for j in range(4) if q[r*16+j*4+2]&15==15][:20])
print('E8',[(i,r,j,hex(q[r*16+j*4+3])) for i,q in enumerate(pats) for r in range(64) for j in range(4) if q[r*16+j*4+2]&15==14 and q[r*16+j*4+3]>>4==8])
