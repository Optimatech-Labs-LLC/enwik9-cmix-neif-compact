"""Fit integer low-rank predictors. Every byte needed by the decoder is serialized."""
from pathlib import Path
import struct
import numpy as np

def nibbles(a):
    a = np.asarray(a, dtype=np.uint8).ravel() & 15
    a = np.pad(a, (0, len(a)%2))
    return (a[::2] | (a[1::2] << 4)).tobytes()

def fit(ci, layer, w):
    u,s,v = np.linalg.svd(w.astype(float), full_matrices=False)
    rank_limit=min(32,len(s))
    base=Path('choices')/f'{ci}-{layer}'
    base.mkdir(parents=True,exist_ok=True)
    pred=np.zeros(w.shape,dtype='int32')
    factors=b''
    for rank in range(rank_limit+1):
        if rank:
            j=rank-1
            a=u[:,j]; b=v[j]
            sa=max(np.percentile(abs(a),99.2)/7,1e-12)
            sb=max(np.percentile(abs(b),99.2)/7,1e-12)
            left=np.rint(a/sa).clip(-7,7).astype('int32')
            right=np.rint(b/sb).clip(-7,7).astype('int32')
            scale=int(np.clip(round(sa*sb*s[j]*256),0,32767))
            factors+=struct.pack('<H',scale)+nibbles(left)+nibbles(right)
            pred+=np.outer(left,right)*scale
        if rank not in (0,1,2,4,8,16,32):continue
        resid=np.abs(w-pred/256.)
        row=np.rint(resid.mean(axis=1)*4).clip(1,15).astype('uint8')
        row[(w==0).all(axis=1)]=0
        live=row>0
        if live.any():
            mean=(resid[live]/(row[live,None]/4)).mean(axis=0)
        else:
            mean=np.ones(w.shape[1])
        col=np.rint(mean*7).clip(1,15).astype('uint8')
        (base/f'{rank}.hint').write_bytes(bytes([rank])+factors+nibbles(row)+nibbles(col))
with open('stock-int4','rb') as f:
    while header:=f.read(16):
        ci,layer,r,c=struct.unpack('<4I',header)
        matrix=np.frombuffer(f.read(r*c),dtype='int8').reshape(r,c)
        fit(ci,layer,matrix)
