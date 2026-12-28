import struct
def load(fn,base,chipbase):
    d=bytearray(open(fn,'rb').read())
    n=struct.unpack('>I',d[:4])[0]
    p=4+n   # adda (a2)+ : a2 points after the long? see use
    return d,n
