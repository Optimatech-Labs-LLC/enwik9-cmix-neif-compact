#include "output.hpp"
#include <fstream>
#include <iterator>
#include <string>
#include <set>
#include <utility>
static Enc mirror;
static bool counting=false,reading_packed=false,tap=true;
static std::vector<uint8_t> side;
static std::set<std::pair<int,int>> selected;
static std::vector<uint8_t> readfile(const std::string& p){
  std::ifstream f(p,std::ios::binary); if(!f)std::abort();
  return {std::istreambuf_iterator<char>(f),{}};
}
static bool append_choice(int ci,int layer){
  std::vector<uint8_t> bytes;
  if(selected.count({ci,layer})) bytes=readfile("picked/"+std::to_string(ci)+"-"+std::to_string(layer));
  size_t len=bytes.size();
  do{int b=len&127;len>>=7;side.push_back(uint8_t(b+(len?128:0)));}while(len);
  side.insert(side.end(),bytes.begin(),bytes.end());return !bytes.empty();
}
