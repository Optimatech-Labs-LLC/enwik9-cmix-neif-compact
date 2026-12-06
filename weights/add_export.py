from pathlib import Path
p=Path('src/src/tf1/weights_io_compressed.cpp')
s=p.read_text().replace('#include "lossless.hpp"','#include "lossless.hpp"\n#include "export.hpp"')
s=s.replace('    uint32_t bound = (range >> 11) * *prob;', '    uint16_t saved=*prob;\n    uint32_t bound = (range >> 11) * *prob;')
s=s.replace('    return bit;\n  }\n  // probs:', '    original.bit(saved,bit);\n    return bit;\n  }\n  // probs:')
s=s.replace('    if (bit) n->n1++;', '    original.bit(p,bit);\n    if (bit) n->n1++;')
s=s.replace('  const uint8_t* aux=nullptr;', '  if(original.file)original.header(r.p-24);\n  const uint8_t* aux=nullptr;')
s=s.replace('    if (i == nA) {','    if (i == nA) {\n      if(original.file)original.finish(r.p+lenA,r.left-lenA);')
s+='''
int recover_original_weights(const char* input){
  original.file=std::fopen("restored.np2","wbx");
  if(!original.file)return 1;
  auto model=fx2::WeightsFile::load_compressed(input);
  return original.file?1:0;
}
'''
p.write_text(s)
p=Path('src/src/runner.cpp');s=p.read_text()
mark='int main(int argc, char** argv) {'
assert s.count(mark)==1
p.write_text(s.replace(mark,'int recover_original_weights(const char*);\n'+mark+'\n  if (const char* path=std::getenv("NEIF_RESTORE_NP2")) return recover_original_weights(path);'))
