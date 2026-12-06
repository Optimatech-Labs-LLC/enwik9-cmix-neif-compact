#pragma once
#include <cstdint>
#include <vector>
struct Enc {
  static constexpr bool reading=false;
  uint64_t low=0,pending=1;uint32_t range=~0u;uint8_t cache=0;
  std::vector<uint8_t> out;
  void shift(){
    if(low<0xff000000ULL || low>0xffffffffULL){
      uint8_t carry=low>>32;out.push_back(cache+carry);
      while(--pending)out.push_back(uint8_t(255+carry));
      cache=uint8_t(low>>24);
    }
    ++pending;low=uint32_t(low<<8);
  }
  int bit(unsigned p,int b){
    uint32_t bound=(range>>11)*p;
    if(b){low+=bound;range-=bound;}else range=bound;
    while(range<(1u<<24)){range<<=8;shift();}
    return b;
  }
  void finish(){for(int i=0;i<5;++i)shift();}
};
