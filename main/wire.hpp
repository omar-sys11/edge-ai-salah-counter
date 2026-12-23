#pragma once
#include <array>
#include <cstddef>
#include <cstdint>
#include <cstring>
namespace wire {
constexpr size_t HEADER=20, MAX_JPEG=65536, FRAME_META=12, MAX_PACKET=MAX_JPEG+FRAME_META;
constexpr uint8_t MAGIC[4]={'P','4','P','1'};
enum Kind:uint8_t { HELLO=1, FRAME=2, RESULT=3, ERROR=4, ACK=5, PING=6, SET_BAUD=7, BAUD_ACK=8, FRAME2=9, RESULT2=10, RESET=11, SET_MODE=12, SET_MODEL=13, SEG_MASK=15, SEG_DONE=16, DIFF_PLANE=17, DIFF_DONE=18 };
constexpr auto make_table(){std::array<uint32_t,256> t{};for(uint32_t i=0;i<256;i++){uint32_t x=i;for(int j=0;j<8;j++)x=(x>>1)^((x&1)?0xedb88320U:0);t[i]=x;}return t;}
constexpr auto TABLE=make_table();
inline uint32_t crc(uint32_t seed,const uint8_t* p,size_t n){uint32_t c=~seed;while(n--)c=TABLE[(c^*p++)&255]^(c>>8);return ~c;}
inline uint16_t u16(const uint8_t*p){return uint16_t(p[0])|(uint16_t(p[1])<<8);}
inline uint32_t u32(const uint8_t*p){return uint32_t(p[0])|(uint32_t(p[1])<<8)|(uint32_t(p[2])<<16)|(uint32_t(p[3])<<24);}
inline void put16(uint8_t*p,uint16_t n){p[0]=n;p[1]=n>>8;}
inline void put32(uint8_t*p,uint32_t n){for(int i=0;i<4;i++)p[i]=n>>(8*i);}
inline void putfloat(uint8_t*p,float x){uint32_t n;std::memcpy(&n,&x,4);put32(p,n);}
inline std::array<uint8_t,HEADER> header(Kind kind,uint32_t seq,const uint8_t*data,size_t len){
 std::array<uint8_t,HEADER> h{};std::memcpy(h.data(),MAGIC,4);h[4]=1;h[5]=kind;put32(h.data()+8,seq);put32(h.data()+12,len);
 put32(h.data()+16,crc(crc(0,h.data()+4,12),data,len));return h;
}
}
