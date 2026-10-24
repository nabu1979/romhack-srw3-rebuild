#pragma once
#include <array>
#include <cstddef>
#include <cstdint>
namespace srw3::map_presentation {
// Source 870B8..870E8 defines immutable sprite fields. Links, colour, UV and CLUT
// are deliberately left to the original current-buffer builder.
class WindowTemplateRepair {
 static constexpr std::array<std::uint32_t,4> expected{0x80182f1c,0x8017e91c,0x8018ce1c,0x8018881c};
 unsigned char* owner_{};std::uint64_t epoch_{};unsigned pending_{};
 static std::uint32_t u(const unsigned char*p,std::uint32_t a){a&=0x1fffff;return p[a]|std::uint32_t(p[a+1])<<8|std::uint32_t(p[a+2])<<16|std::uint32_t(p[a+3])<<24;}
 static bool layout(const unsigned char*p,std::size_t n){
  if(!p||n!=0x200000)return false;
  for(unsigned i=0;i<4;++i){
   const auto a=expected[i];if(a<0x80000000||a>0x80200000-17920)return false;
   if(u(p,0x8012252c+4*i)!=a||u(p,0x80153798+(i/2)*3796+616+(i%2)*4)!=a)return false;
   for(unsigned j=0;j<i;++j)if(a<expected[j]+17920&&expected[j]<a+17920)return false;
  }return true;
 }
public:
 void reset(){owner_=nullptr;epoch_=0;pending_=0;}
 bool mark(unsigned char*p,std::size_t n,std::uint64_t e){if(!layout(p,n))return false;owner_=p;epoch_=e;pending_=15;return true;}
 unsigned pending()const{return pending_;}
 void timeline_changed(unsigned char*p,std::uint64_t e){if(pending_&&(p!=owner_||e!=epoch_))reset();}
 // Returns -1 on invalid ownership, 0 on no work, 1 after one arena repair.
 int build(unsigned char*p,std::size_t n,std::uint64_t e,unsigned window,unsigned row,std::uint32_t arena,bool display_active){
  if(!pending_)return 0;
  if(p!=owner_||e!=epoch_)return -1;
  if(row!=0)return 0; // Subsequent rows must never rewrite a live constructed buffer.
  if(display_active||window>1||!layout(p,n))return -1;
  const auto buffer=u(p,0x8013c060);if(buffer>1)return -1;
  const unsigned i=window*2+buffer;if(arena!=expected[i])return -1;
  if(!(pending_&(1u<<i)))return 0;
  for(unsigned k=0;k<1120;++k){auto*q=p+(arena&0x1fffff)+16*k;const unsigned x=(k%40)*8,y=(k/40)*8;q[3]=3;q[7]=0x75;q[8]=x;q[9]=x>>8;q[10]=y;q[11]=y>>8;}
  pending_&=~(1u<<i);return 1;
 }
};
}
