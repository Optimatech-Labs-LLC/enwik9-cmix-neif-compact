#include "lossless.hpp"
#include "output.hpp"
#include <fstream>
#include <iterator>
#include <iostream>
#include <string>
#include <filesystem>
using namespace std;
int main(){
  ifstream raw("stock-int4",ios::binary);
  ofstream log("ranks.tsv");log<<"family\tlayer\trows\tcolumns\trank\thints\ttotal\n";
  uint32_t h[4];filesystem::create_directories("picked");
  while(raw.read((char*)h,sizeof(h))){
    int r=h[2],c=h[3];
    vector<int8_t> w(r*c),check(w.size());raw.read((char*)w.data(),w.size());
    string tag=to_string(h[0])+"-"+to_string(h[1]);vector<uint8_t> best;
    for(int rank=0;rank<256;rank++){
      ifstream f("choices/"+tag+"/"+to_string(rank)+".hint",ios::binary);
      if(!f)continue;
      vector<uint8_t> b{istreambuf_iterator<char>(f),{}};
      Enc out;weightpack::matrix(out,b.data(),r,c,w.data());out.finish();
      size_t hints=b.size();b.insert(b.end(),out.out.begin(),out.out.end());
      log<<h[0]<<'\t'<<h[1]<<'\t'<<r<<'\t'<<c<<'\t'<<rank<<'\t'<<hints<<'\t'<<b.size()<<'\n';
      if(best.empty() || b.size()<best.size())best=move(b);
    }
    weightpack::decode(best.data(),best.size(),r,c,check.data());if(check!=w)return 2;
    ofstream f("picked/"+tag,ios::binary);f.write((char*)best.data(),best.size());
  }
}
