// Emit the original NP2 range stream while decoding the alternative representation.
#pragma once
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <cstdlib>
struct OriginalNP2 {
  FILE* file=nullptr;
  uint64_t low=0,pending=1;
  uint32_t range=~0u;
  uint8_t cache=0;
  bool initial=true;
  void header(const uint8_t* h){
    uint8_t b[24];std::memcpy(b,h,24);b[7]='5';std::fwrite(b,1,24,file);
  }
  void byte(uint8_t c){
    if(initial){if(c)std::abort();initial=false;return;}
    std::fputc(c,file);
  }
  void shift(){
    if(low<0xff000000ULL || low>0xffffffffULL){
      uint8_t carry=low>>32;byte(cache+carry);
      while(--pending)byte(255+carry);
      cache=uint8_t(low>>24);
    }
    ++pending;low=uint32_t(low<<8);
  }
  void bit(unsigned p,int b){
    if(!file)return;
    uint32_t bound=(range>>11)*p;
    if(b){low+=bound;range-=bound;}else range=bound;
    while(range<(1u<<24)){range<<=8;shift();}
  }
  void finish(const uint8_t* tail,size_t bytes){
    for(int i=0;i<5;i++)shift();
    long offset=std::ftell(file);if(offset<24)std::abort();
    uint32_t stream_size=uint32_t(offset-24);
    if(std::fwrite(tail,1,bytes,file)!=bytes || std::fseek(file,16,SEEK_SET) ||
       std::fwrite(&stream_size,4,1,file)!=1 || std::ferror(file) || std::fclose(file))std::abort();
    file=nullptr;
  }
};
static OriginalNP2 original;
