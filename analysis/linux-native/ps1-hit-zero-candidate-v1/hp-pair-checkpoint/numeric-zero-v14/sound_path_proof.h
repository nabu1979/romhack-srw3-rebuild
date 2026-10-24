// Authored read-only attestation of the original finite four-slot SE allocator.
#pragma once
#include "sha256.h"
#include <array>
#include <cstdint>
#include <cstring>
namespace srw3::map_presentation {
class SoundPathProof {
 enum class Phase {empty,scan,query,returned,volume,stop,close,selected,opened,done};
 Phase phase_=Phase::empty;
 const unsigned char* ram_{};
 std::uint64_t epoch_{},receipt_{},calculation_{};
 unsigned sp_{},result_{},selected_=~0u,index_{},next_{},ra_=0x80069af4,cleared_{},bitmap_{};
 std::array<unsigned,4> tags_{},handles_{};
 std::array<unsigned char,8> bank_{};
 static constexpr unsigned base=0x801564b0;
 static unsigned u(const unsigned char*p,unsigned a,unsigned n=4){unsigned v=0;for(unsigned i=0;i<n;++i)v|=unsigned(p[a-0x80000000+i])<<(8*i);return v;}
 static unsigned ptr(unsigned h){return 0x8015bd78+0xb0*h;}
 static bool source(const unsigned char*p){using srw3::native_binding::hash_equal;return
  hash_equal(p+0x56db8,0x20c,"8ee40bebfabb7bede223c213390204ea04e907597df0c8ea8364c28b3d9422c0")&&
  hash_equal(p+0xf1e2c,0x40,"a3f6b7cdc87d211b1d61a30ad959c68cb8eaf02eabf86f433e312cdecfdb54ef")&&
  hash_equal(p+0x5511c,0x14,"4b10d4ad6eee59ca663dd76a0d5f31cca2fe4214a178cc3b8995fbf86788de75")&&
  hash_equal(p+0xf5f5c,0x210,"3816f230725b4238e5a1c1f1c21d3717f6d4202d2f20aa2b373551c10aca441d")&&
  hash_equal(p+0xf1e6c,0x294,"5de6cf79670067dd8f7029a3ea8305d7d2920e993d2500cc81b97d68fa18f141")&&
  hash_equal(p+0xf1808,0x24,"5e869e06601bf6747636dbaaa8ee3eddfcd8aa2345e3371d872dd3d190b6c898")&&
  hash_equal(p+0xf168c,0x17c,"174ae15c0a76ae354f7d5c44f8ab5724c66da4ad32752e2885395aee24198bd5")&&
  hash_equal(p+0xf5dec,0x28,"e2b03b8410c890d769b7aad90f6d97915cd8aa2d5c5798f880b0a6f5c189edcc")&&
  hash_equal(p+0xf635c,0x68,"55972d4ccb05785bd85e9d1a5ae51d124429ccfd750a5adb880f7d6fd0b68489");}
 static bool mapping(const unsigned char*p){
  if(u(p,0x80156a14,2)!=0||u(p,0x80156a10,1)!=57||u(p,0x8015664c)!=0x801ac4e8||u(p,0x80156a2c,2)!=0||u(p,0x8015d6d8,2)!=5||u(p,0x8015d724,2)!=1||(u(p,0x801576a0)&0xffffffe0u)!=0xffffffe0u)return false;
  for(unsigned h=0;h<5;++h)if(u(p,0x8015ce58+4*h)!=ptr(h))return false;
  return true;
 }
 static bool handle(const unsigned char*p,unsigned h){return h<5&&(u(p,0x801576a0)&(1u<<h))&&u(p,ptr(h)+0x14,1)<=1;}
 static bool shape(const unsigned char*p,std::size_t n){
  if(!p||n!=0x200000||!source(p)||!mapping(p))return false;
  unsigned seen=0,free=0;
  for(unsigned i=0;i<4;++i){if(u(p,0x80156a1c+2*i,2)==0xffff){++free;continue;}
   unsigned h=u(p,0x80156a24+2*i,2);if(!handle(p,h)||(seen&(1u<<h)))return false;seen|=1u<<h;}
  return free!=0&&(u(p,0x801576a0)&31)!=31;
 }
 bool identity(const unsigned char*p,std::size_t n,std::uint64_t e,std::uint64_t r,std::uint64_t c)const{return active()&&p==ram_&&n==0x200000&&e==epoch_&&r==receipt_&&c==calculation_&&source(p)&&mapping(p);}
 bool ownership(const unsigned char*p,unsigned changed=~0u)const{
  for(unsigned i=0;i<4;++i){if(i==changed)continue;
   if(u(p,0x80156a1c+2*i,2)!=((cleared_&(1u<<i))?0xffffu:tags_[i])||u(p,0x80156a24+2*i,2)!=handles_[i])return false;
   if(tags_[i]!=0xffff&&!(cleared_&(1u<<i))&&!handle(p,handles_[i]))return false;
  }
  return std::memcmp(bank_.data(),p+0x156a2c,8)==0;
 }
 bool stopped(const unsigned char*p)const{return handle(p,handles_[index_])&&u(p,ptr(handles_[index_])+0x14,1)==0;}
public:
 bool active()const noexcept{return phase_!=Phase::empty&&phase_!=Phase::done;}
 static bool ready(const unsigned char*p,std::size_t n){return shape(p,n);}
 bool begin(const unsigned char*p,std::size_t n,std::uint64_t e,std::uint64_t r,std::uint64_t c,unsigned caller_sp){
  if(phase_!=Phase::empty||!shape(p,n)||!e||!r||!c||caller_sp<0x80000040u||caller_sp>0x80200000u)return false;
  ram_=p;epoch_=e;receipt_=r;calculation_=c;sp_=caller_sp-0x40;bitmap_=u(p,0x801576a0);
  for(unsigned i=0;i<4;++i){tags_[i]=u(p,0x80156a1c+2*i,2);handles_[i]=u(p,0x80156a24+2*i,2);}
  std::memcpy(bank_.data(),p+0x156a2c,8);phase_=Phase::scan;return true;
 }
 // All observations precede the hooked block's instructions; no guest writes.
 bool observe(const unsigned char*p,std::size_t n,std::uint64_t e,std::uint64_t r,std::uint64_t c,const std::uint32_t*g,unsigned pc){
  if(!identity(p,n,e,r,c)||!g||g[29]!=sp_||u(p,sp_+60)!=0x80069af4||g[18]!=0||g[19]!=base||g[20]!=base||g[21]!=15||g[22]!=0xffff||g[23]!=60||g[30]!=124||u(p,sp_+16,2)!=124)return false;
  if(pc==0x80056ed4)return false; // forced reuse is never admitted
  if(pc==0x80056e98){
   if(phase_!=Phase::scan||next_>=4||g[31]!=ra_||g[17]!=next_||g[16]!=base+2*next_||!ownership(p)||u(p,0x801576a0)!=bitmap_||u(p,0x80156a1c+2*next_,2)==0xffff)return false;
   index_=next_;phase_=Phase::query;return true;
  }
  if(pc==0x80056ea4){
   if(phase_!=Phase::query||g[31]!=pc||g[17]!=index_||g[16]!=base+2*index_||g[2]>1||!ownership(p)||u(p,0x801576a0)!=bitmap_)return false;
   result_=g[2];ra_=pc;if(result_){next_=index_+1;phase_=Phase::scan;}else phase_=Phase::returned;return true;
  }
  if(pc==0x80056e40||pc==0x80056e50||pc==0x80056e5c||pc==0x80056e68){
   const Phase wanted=pc==0x80056e40?Phase::returned:pc==0x80056e50?Phase::volume:pc==0x80056e5c?Phase::stop:Phase::close;
   const unsigned ra=pc==0x80056e40?0x80056ea4:pc;
   if(phase_!=wanted||result_!=0||g[31]!=ra||g[17]!=index_||g[16]!=base+2*index_)return false;
   if(pc==0x80056e68){
    // Close may invalidate the pointee; never dereference the closed handle here.
    if(!ownership(p,index_)||u(p,0x80156a1c+2*index_,2)!=tags_[index_]||u(p,0x80156a24+2*index_,2)!=handles_[index_]||u(p,0x801576a0)!=(bitmap_&~(1u<<handles_[index_])))return false;
    bitmap_&=~(1u<<handles_[index_]);cleared_|=1u<<index_;next_=0;ra_=pc;phase_=Phase::scan;return true;
   }
   if(!ownership(p)||u(p,0x801576a0)!=bitmap_||((pc==0x80056e40||pc==0x80056e50)&&!stopped(p)))return false;
   phase_=pc==0x80056e40?Phase::volume:pc==0x80056e50?Phase::stop:Phase::close;return true;
  }
  if(pc==0x80056ec8){
   if(phase_!=Phase::scan||next_>=4||g[31]!=ra_||g[3]!=next_||g[17]!=next_||g[16]!=base+2*next_||!ownership(p)||u(p,0x801576a0)!=bitmap_||u(p,0x80156a1c+2*next_,2)!=0xffff)return false;
   selected_=next_;phase_=Phase::selected;return true;
  }
  if(pc==0x80056f0c){
   if(phase_!=Phase::selected||g[31]!=ra_||g[16]!=selected_||g[17]!=selected_||g[3]!=selected_||!ownership(p)||u(p,0x801576a0)!=bitmap_||u(p,0x80156a1c+2*selected_,2)!=0xffff)return false;
   phase_=Phase::opened;return true;
  }
  return false;
 }
 bool complete(const unsigned char*p,std::size_t n,std::uint64_t e,std::uint64_t r,std::uint64_t c,unsigned caller_sp,unsigned result){
  if(!identity(p,n,e,r,c)||phase_!=Phase::opened||caller_sp!=sp_+64||result!=1||selected_>=4||u(p,0x80156a1c+2*selected_,2)!=15||!ownership(p,selected_))return false;
  unsigned h=u(p,0x80156a24+2*selected_,2);
  if(!handle(p,h)||(bitmap_&(1u<<h))||u(p,0x801576a0)!=(bitmap_|(1u<<h)))return false;
  phase_=Phase::done;return true;
 }
 unsigned selected()const{return selected_;}
};
}
