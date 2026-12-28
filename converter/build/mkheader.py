#!/usr/bin/env python3
"""256 x 96 mode 1 header graphic"""
import pickle,numpy as np
G,code=pickle.load(open('font.pkl','rb'));from mktracker_glyph import glyph
im=np.zeros((96,256),np.uint8)
def put(x,y,t,p,s=1):
    for ch in t:
        for r,b in enumerate(glyph(ch)):
            for k in range(3):
                if b>>(2-k)&1:im[y+r*s:y+r*s+s,x+k*s:x+k*s+s]=p
        x+=4*s
C=lambda n:n*4
t='TACTICAL TRANSMISSIONS';put(128-len(t)*4,3,t,1,2);im[20,40:216]=3
t='PATTERN SYNDICATE   DMA-AY 15.6 KHZ';put(128-len(t)*2,26,t,2)
for r,n in((5,'A'),(6,'B'),(7,'C')):put(C(7),r*8,'VU '+n,1)
put(C(7),9*8,'CPU',1);put(C(12),10*8-1,'',2)
put(C(47),5*8,'POS',2);put(C(47),6*8,'OF 484',2);put(C(47),7*8,'< > SKIP',2)
for c in range(4):put(C(11+12*c),11*8-5,'CHANNEL %d'%(c+1),3)
im[93,28:228]=2
b=bytearray()
for l in range(8):
    for row in range(12):
        v=im[row*8+l].reshape(64,4);b+=bytes(int(sum(((q[k]&1)<<(7-k))|((q[k]>>1)<<(3-k)) for k in range(4))) for q in v)
open('header.bin','wb').write(b);print(len(b))
