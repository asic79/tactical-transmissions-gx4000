import numpy as np,sys
from PIL import Image
def shot(f):
    d=np.fromfile('/tmp/shot_%s.bin'%f,np.uint8);r=d[:65536];a=d[65536:]
    pal=lambda x:((a[x]>>4)*17,(a[x+1]&15)*17,(a[x]&15)*17)
    P=np.array([pal(0x2400+2*i) for i in range(4)],np.uint8);im=np.zeros((192,512,3),np.uint8)
    ssa=(int(a[0x2802])<<8|int(a[0x2803]));split=int(a[0x2801])+1
    for y in range(192):
        w,yy=(0x1000,y) if y<split else (ssa,y-split)
        ma=w+(yy//8)*32;ad=[((ma+i)&0x3ff)*2+((ma+i)>>12&3)*0x4000+(yy%8)*0x800 for i in range(32)]
        b=np.array([r[x+k] for x in ad for k in(0,1)]);px=np.stack([((b>>(7-p))&1)|(((b>>(3-p))&1)<<1) for p in range(4)],1).ravel();im[y]=np.repeat(P[px],2,0)
    for s in range(15,-1,-1):
        q=a[0x2000+8*s:0x2008+8*s].astype(int);x=int(q[0])|int(q[1])<<8;y=int(q[2])|int(q[3])<<8;mx=(q[4]>>2)&3;my=q[4]&3
        if not mx or not my:continue
        for j in range(16):
            for i in range(16):
                c=int(a[s*256+j*16+i])&15
                if c:
                    X=x+i*(1<<(mx-1));Y=y+j*(1<<(my-1));im[Y:Y+(1<<(my-1)),X:X+(1<<(mx-1))]=pal(0x2420+2*c)
    b=np.zeros((232,600,3),np.uint8);b[:]=pal(0x2420);b[20:212,44:556]=im;return Image.fromarray(b).resize((1200,928),0)
ims=[shot(f) for f in sys.argv[2:]];W=Image.new('RGB',(1200*min(2,len(ims)),928*((len(ims)+1)//2)))
for i,m in enumerate(ims):W.paste(m,((i%2)*1200,(i//2)*928))
W.save(sys.argv[1])
