"""Fit sparse, causal column predictors; the archive carries each index and integer slope."""
from pathlib import Path
import struct
import numpy as np

def nibble(a):
    a=np.asarray(a,dtype=np.uint8).ravel()&15
    a=np.pad(a,(0,len(a)%2))
    return (a[::2] | a[1::2]<<4).tobytes()

def fit(base, w, transpose):
    if transpose:w=w.T
    r,c=w.shape
    if c>256:return
    w=w.astype('int32')
    gram=w.astype('float64').T@w
    power=gram.diagonal().copy()
    for depth in (1,2,4,8):
        pred=np.zeros((r,c),'int32')
        features=bytearray()
        for j in range(c):
            active=[]; corr=gram[:j,j].copy(); coeff=[]
            for _ in range(min(depth,j)):
                strength=corr*corr/(power[:j]+1.)
                if active:strength[active]=-1.
                k=int(np.argmax(strength));active.append(k)
                sub=gram[np.ix_(active,active)].copy()
                sub.flat[::len(active)+1]+=np.maximum(1.,power[active]*.035)
                coeff=np.linalg.solve(sub,gram[active,j])
                corr=gram[:j,j]-gram[:j,active]@coeff
            if active:
                q=np.rint(coeff*32).clip(-127,127).astype('int32')
                pred[:,j]=w[:,active]@q*8
                for k,v in zip(active,q):features+=bytes([k,int(v)&255])
        resid=np.abs(w-pred/256.)
        row=np.rint(resid.mean(axis=1)*4).clip(1,15).astype('uint8')
        row[(w==0).all(axis=1)]=0
        live=row>0
        col=np.rint((resid[live]/(row[live,None]/4)).mean(axis=0)*7).clip(1,15).astype('uint8') if live.any() else np.ones(c)
        for causal in (0,1):
            mode=64+transpose*128+causal*16+depth
            tail=b'' if causal else nibble(row)+nibble(col)
            (base/f'{mode}.hint').write_bytes(bytes([mode])+features+tail)
with open('stock-int4','rb') as f:
    while h:=f.read(16):
        ci,l,r,c=struct.unpack('<4I',h)
        w=np.frombuffer(f.read(r*c),dtype='int8').reshape(r,c)
        base=Path('choices')/f'{ci}-{l}'
        for trans in (0,1):fit(base,w,trans)
