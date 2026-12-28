import numpy as np,sys,io,contextlib
with contextlib.redirect_stdout(io.StringIO()):import mktracker as M
sy={l.split()[0]:int(l.split()[1].strip('#'),16) for l in open('tracker.sym') if len(l.split())>1 and l.split()[1].startswith('#')}
font=M.font;TL=list(M.tracks);bad=ok=skip=0;seenpos=set()
def rowbytes(pos,row):
    o=np.zeros((8,64),np.uint8)
    def ch(x,c):
        for s,l in enumerate(M.GRAY):o[l,x]=font[s*256+c]
    b=0 if row%4==0 else 64;ch(7,M.code[str(row//10)]+b);ch(8,M.code[str(row%10)]+b)
    for c in range(4):
        t=M.txt[TL[M.plist[pos][0][c]][row]]
        for k,x in zip(t,(0,1,2,4,5,7,8,9)):ch(11+12*c+x,k)
    return o
for f in map(int,sys.argv[1].split(',')):
    try:d=np.fromfile('/tmp/shot_%d.bin'%f,np.uint8)
    except:continue
    g=lambda n,w=1:int(d[sy[n]])|(int(d[sy[n]+1])<<8 if w==2 else 0)
    pos=g('HPOS',2)-1;row=g('STARTED')-1;cur=g('CUR');seenpos.add(pos+1);ssa=(int(d[65536+0x2802])<<8|int(d[65536+0x2803]))//32;assert ssa==(cur-5)%32,(f,ssa,cur)
    for k in range(-5,7):
        p,r=pos,row+k
        if r>63:p,r=(pos+1)%484,r-64
        rr=(cur+k)%32;v=np.stack([d[rr*64+l*2048:][:64] for l in range(8)])
        if r<0:
            if not v.any():ok+=1;continue
            p,r=(pos-1)%484,r+64
        if (v==rowbytes(p,r)).all():ok+=1
        else:
            bad+=1
            if bad<8:print('frame',f,'pos',pos+1,'row',row,'offset',k,'pending',g('PENDING'))
print('visible rows checked',ok+bad,'wrong',bad,'positions visited',len(seenpos),'range',min(seenpos),max(seenpos))
