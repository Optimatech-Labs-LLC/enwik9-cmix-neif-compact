#include "reader_tool.cpp"
int main(int argc,char** argv){
  if(argc!=4) return 2;
  std::string mode=argv[1];counting=mode=="count";reading_packed=mode=="restore";
  if(!counting && !reading_packed && mode!="pack")return 2;
  if(mode=="pack"){std::ifstream f("selected");if(!f)return 3;int c,l;while(f>>c>>l)selected.insert({c,l});}
  auto wf=fx2::WeightsFile::load_compressed(argv[2]);
  if(counting)return 0;
  auto b=readfile(argv[2]);
  auto word=[&](size_t i){uint32_t n;memcpy(&n,b.data()+i,4);return n;};
  size_t tail_end=b.size();if(reading_packed)tail_end-=4+word(b.size()-4);
  size_t tail_start=24+word(16);mirror.finish();
  if(tail_start>tail_end || mirror.out[0])return 4;
  std::ofstream f(argv[3],std::ios::binary);b[7]=reading_packed?'5':'7';
  uint32_t n=mirror.out.size()-1;memcpy(b.data()+16,&n,4);
  f.write((char*)b.data(),24);f.write((char*)mirror.out.data()+1,n);
  f.write((char*)b.data()+tail_start,tail_end-tail_start);
  if(!reading_packed){uint32_t len=side.size();f.write((char*)side.data(),len);f.write((char*)&len,4);}
  return f.good()?0:5;
}
