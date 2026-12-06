// Archive decoder for int4 matrices predicted by a quantized low-rank factorization.
#pragma once
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <algorithm>

namespace weightpack {
struct Input {
  static constexpr bool reading=true;
  const uint8_t *p,*end;
  uint32_t range=~0u,code=0;
  uint8_t byte(){return p<end?*p++:0;}
  Input(const uint8_t* begin,const uint8_t* last):p(begin+1),end(last){
    for(int i=0;i<4;++i) code=code*256+byte();
  }
  int bit(unsigned prob,int){
    const uint32_t bound=(range>>11)*prob;
    int result=code>=bound;
    if(result){code-=bound;range-=bound;}else range=bound;
    while(range<(1u<<24)){range<<=8;code=code*256+byte();}
    return result;
  }
};
struct Node {
  uint16_t zero=1,one=1;
  void observe(int b){
    if(b)++one;else ++zero;
    if(zero+one>2048){zero=(zero+1)/2;one=(one+1)/2;}
  }
};
inline int nibble(const uint8_t* data,int k){return (data[k/2]>>(4*(k%2)))&15;}
inline int signed4(const uint8_t* data,int k){int x=nibble(data,k);return x<8?x:x-16;}
inline size_t hints_size(int rows,int cols,int rank){
  if(rank&64){
    int c=(rank&128)?rows:cols,r=(rank&128)?cols:rows;
    int d=std::min(c,rank&15);
    size_t pairs=size_t(d)*(d-1)/2+size_t(c-d)*d;
    return 1+2*pairs+((rank&16)?0:(r+1)/2+(c+1)/2);
  }
  return 1+(rows+1)/2+(cols+1)/2+rank*(size_t(2)+(rows+1)/2+(cols+1)/2);
}
struct Entropy {
  Node pooled[16][16]{}, local[16][16][16]{};
  template<class IO> int symbol(IO &io,int width,int mean,int sym){
    unsigned node=1;
    for(int k=3;k>=0;--k){
      auto &p=pooled[width][node];
      auto &q=local[width][mean][node];
      unsigned coarse=2048u*p.zero/(p.zero+p.one);
      unsigned prob=(2048u*q.zero+24*coarse)/(q.zero+q.one+24);
      int b=io.bit(std::clamp(prob,1u,2047u),(sym>>k)&1);
      p.observe(b);q.observe(b);node=node*2+b;
    }
    return int(node)-16;
  }
};
template<class IO>
void column_matrix(IO& io,const uint8_t* hints,int rows,int cols,int8_t* w){
  int mode=*hints,depth=mode&15;
  bool trans=mode&128,causal=mode&16;
  int rcount=trans?cols:rows,ccount=trans?rows:cols;
  if(ccount>256 || !depth || depth>8)std::abort();
  const uint8_t* scales=hints+hints_size(rows,cols,mode)-(causal?0:(rcount+1)/2+(ccount+1)/2);
  int column_sum[256]{},all_sum=0,nrows=0;
  Node zero_rows;
  Entropy model{};
  for(int r=0;r<rcount;r++){
    auto at=[&](int c)->int8_t&{return w[trans?size_t(c)*cols+r:size_t(r)*cols+c];};
    int rw=causal?0:nibble(scales,r);
    bool zero=!rw;
    if(causal){
      if constexpr(!IO::reading){zero=true;for(int c=0;c<ccount;c++)if(at(c)){zero=false;break;}}
      zero=io.bit(2048u*zero_rows.zero/(zero_rows.zero+zero_rows.one),zero);
      zero_rows.observe(zero);
    }
    if(zero){if constexpr(IO::reading)for(int c=0;c<ccount;c++)at(c)=0;continue;}
    const uint8_t* edge=hints+1;
    int row_sum=0,avg=(all_sum+256*10)/(nrows*ccount+256);
    for(int c=0;c<ccount;c++){
      int v=0;
      for(int e=0;e<std::min(c,depth);e++,edge+=2){
        if(edge[0]>=c)std::abort();
        v+=int(at(edge[0]))*int(int8_t(edge[1]))*8;
      }
      int width;
      if(causal){
        int rr=(row_sum+24*avg)/(c+24),cc=(column_sum[c]+16*avg)/(nrows+16);
        width=std::min(15,(rr*cc+avg/2)/std::max(1,avg));
      }else width=std::min(15,(rw*nibble(scales+(rcount+1)/2,c)+3)/7);
      int sign=v<0?-1:1,mean=std::min(15,(std::abs(v)+64)/128),input=0;
      if constexpr(!IO::reading)input=sign*at(c)+7;
      int out=model.symbol(io,width,mean,input);
      if constexpr(IO::reading) at(c)=(out-7)*sign;
      int err=(std::abs(256*at(c)-v)+32)/64;
      row_sum+=err;column_sum[c]+=err;
    }
    nrows++; all_sum+=row_sum;
  }
}
template<class IO>
void matrix(IO& io,const uint8_t* hints,int rows,int cols,int8_t* w){
  int rank=*hints;
  if(rank&64){column_matrix(io,hints,rows,cols,w);return;}
  int rbytes=(rows+1)/2,cbytes=(cols+1)/2,step=2+rbytes+cbytes;
  const uint8_t* row=hints+1+rank*step;
  const uint8_t* col=row+rbytes;
  Entropy model{};
  auto *pred=static_cast<int*>(std::calloc(cols,sizeof(int)));
  if(!pred) std::abort();
  for(int r=0;r<rows;++r){
    int rw=nibble(row,r);
    int8_t *values=w+size_t(r)*cols;
    if(!rw){if constexpr(IO::reading)std::memset(values,0,cols);continue;}
    std::memset(pred,0,cols*sizeof(int));
    for(int j=0;j<rank;++j){
      const uint8_t* f=hints+1+j*step;
      int a=(f[0]+256*f[1])*signed4(f+2,r);
      const uint8_t* right=f+2+rbytes;
      for(int c=0;c<cols;++c) pred[c]+=a*signed4(right,c);
    }
    for(int c=0;c<cols;++c){
      int v=pred[c], sign=v<0?-1:1;
      int mean=std::min(15,(std::abs(v)+64)/128);
      int width=std::min(15,(rw*nibble(col,c)+3)/7);
      int sym=0;
      if constexpr(!IO::reading) sym=int(values[c])*sign+7;
      int decoded=model.symbol(io,width,mean,sym);
      if constexpr(IO::reading) values[c]=int8_t((decoded-7)*sign);
    }
  }
  std::free(pred);
}
inline void decode(const uint8_t* data,size_t len,int rows,int cols,int8_t* w){
  if(len==0 || (data[0]>32 && !(data[0]&64))) std::abort();
  size_t hs=hints_size(rows,cols,data[0]);
  if(hs+5>len) std::abort();
  Input input(data+hs,data+len);matrix(input,data,rows,cols,w);
}
} // namespace weightpack
