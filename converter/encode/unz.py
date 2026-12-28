import struct,os
def zx0(s,maxout=1<<22):
    # port of the salvador/zx0 v2 68k depacker found in the boot block
    out=bytearray();p=0;bits=0x80;off=1
    n=len(s)
    def bit():
        nonlocal bits,p
        bits<<=1;c=bits>>8;bits&=255
        if bits==0:
            b=s[p];p+=1
            bits=(b<<1)|c;c=bits>>8;bits&=255
        return c
    def gamma(v=1):
        while not bit(): v=(v<<1)|bit()
        return v
    state='lit'
    while True:
        if state=='lit':
            k=gamma();out+=s[p:p+k];p+=k
            if bit()==0:
                k=gamma()
                for _ in range(k):out.append(out[-off])
                if bit()==0: continue
        state='new'
        v=0xFE   # msb, inverted gamma
        v=-2
        while not bit(): v=(v<<1)|bit()
        # addq.b #1 -> zero = end
        m=(v+1)&0xff
        if m==0: return bytes(out),p
        w=(m<<8)|s[p];p+=1
        w=w-65536 if w&0x8000 else w
        # sign: d2 upper word is ff; msb byte may be positive -> treat as 17 bit neg
        if w>=0:w-=65536
        c=w&1;w>>=1;off=-w
        if c: k=2
        else:
            v=1
            v=(v<<1)|bit()
            while not bit(): v=(v<<1)|bit()
            k=v+1
        for _ in range(k):out.append(out[-off])
        if len(out)>maxout: raise Exception('runaway')
        if bit()==0: state='lit'
        else: state='new'
