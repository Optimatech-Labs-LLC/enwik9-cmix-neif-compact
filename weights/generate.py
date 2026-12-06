"""Produce the same model reader in transcode/measurement and shipped decoder forms."""
from pathlib import Path
import sys,shutil
root=Path(sys.argv[1]); dest=Path(sys.argv[2])
tool=sys.argv[3]=='tool'
source=root/'src/tf1/weights_io_compressed.cpp'
s=source.read_text()
def replace(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
replace('#include "../meld.h"', '#include "lossless.hpp"\n'+('#include "transcode.hpp"\n' if tool else '')+'#include "../meld.h"')
replace('    uint32_t bound = (range >> 11) * *prob;', '    auto origprob=*prob;\n    uint32_t bound = (range >> 11) * *prob;' if tool else '    uint32_t bound = (range >> 11) * *prob;')
if tool:replace('    return bit;\n  }\n  // probs:', '    if(tap) mirror.bit(origprob,bit);\n    return bit;\n  }\n  // probs:')
replace('int decode_cbit(CountNode* n, uint32_t limit)', 'int decode_cbit(CountNode* n, uint32_t limit, int forced=-1)')
x=s.index('  int decode_cbit(');end=s.index('    if (bit) n->n1++;',x)
start=s.index('    uint32_t bound',x)
original=s[start:end]
s=s[:start]+'''    int bit=forced;
    if(forced<0){
'''+original.replace('    int bit;','')+'    }\n'+('    if(tap) mirror.bit(p,bit);\n' if tool else '')+s[end:]
replace('decode_ctree(CountNode* nodes, int nbits, uint32_t limit)', 'decode_ctree(CountNode* nodes, int nbits, uint32_t limit, int symbol=-1)')
replace('decode_cbit(&nodes[node], limit)', 'decode_cbit(&nodes[node], limit,symbol<0?-1:((symbol>>(nbits-1-k))&1))')
replace('  // stream A starts', '''  const uint8_t* aux=nullptr;
  const uint8_t* aux_end=nullptr;
  if('''+('reading_packed' if tool else 'true')+'''){
    if(r.left<4) msg_stop(235);
    uint32_t size; std::memcpy(&size,r.p+r.left-4,4);
    if(size>r.left-4 || lenA>r.left-4-size) msg_stop(235);
    aux_end=r.p+r.left-4; r.left-=4+size; aux=r.p+r.left;
  }
  // stream A starts''')
replace('    if (i == nA) {','    if (i == nA) {\n      if(aux && aux!=aux_end)msg_stop(235);\n'+('      tap=false;\n' if tool else ''))
mark='        int8_t* out = reinterpret_cast<int8_t*>(t.data);'
replace(mark,mark+'''
        bool custom=false;
        if(i<nA && aux){
          unsigned bytes=0,shift=0,b;
          do{ if(aux==aux_end || shift>21) msg_stop(235);
            b=*aux++;bytes|=(b&127)<<shift;shift+=7;
          }while(b&128);
          if(size_t(aux_end-aux)<bytes)msg_stop(235);
          if(bytes) weightpack::decode(aux,bytes,rows,cols,out);
          custom=bytes!=0;aux+=bytes;
        }
'''+('''        auto begin=dec.p;
        if(!reading_packed && i<nA && !counting){
          tap=!append_choice(ci,blk+1);
        }
''' if tool else ''))
replace('          if (dec.decode_cbit(&m->zrow, CNT_LIMIT_ZROW)) continue;', '''          int zero=-1;
          if(custom){zero=1;for(size_t j=0;j<cols;++j) if(row[j]){zero=0;break;}}
          if (dec.decode_cbit(&m->zrow, CNT_LIMIT_ZROW,zero)) continue;''')
replace('dec.decode_ctree(&m->cint4w[b * 16], 4, CNT_LIMIT_INT4W)','dec.decode_ctree(&m->cint4w[b * 16], 4, CNT_LIMIT_INT4W,custom?row[k]+7:-1)')
if tool:
    replace('        std::free(cs);', '''        if(i<nA && counting)std::printf("%zu %d %td\n",ci,blk+1,dec.p-begin);
        tap=i<nA;
        std::free(cs);'''.replace('%td\n','%td\\n'))
    replace('if (h != 0xaec368ac6a568632ULL)','if (!reading_packed && h != 0xaec368ac6a568632ULL)')
else:
    stamp=14695981039346656037
    for b in Path(sys.argv[4]).read_bytes():stamp=((stamp^b)*1099511628211)&0xffffffffffffffff
    replace('0xaec368ac6a568632ULL',f'0x{stamp:016x}ULL')
dest.write_text(s)
