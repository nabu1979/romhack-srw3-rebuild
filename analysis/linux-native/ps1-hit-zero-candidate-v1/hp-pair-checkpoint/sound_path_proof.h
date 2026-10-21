// Authored candidate-only proof of one ORIGINAL SE allocator call. No guest writes.
#pragma once
#include "sha256.h"
#include <array>
#include <cstdint>
#include <cstring>
namespace srw3::map_presentation {
class SoundPathProof {
 enum class Phase {empty,begin,query,returned,volume,stop,close,cleared,selected,opened,done};
 Phase phase_=Phase::empty;
 const unsigned char* ram_{};
 std::uint64_t epoch_{},receipt_{},calculation_{};
 unsigned sp_{},result_{},selected_=~0u;
 std::array<unsigned,4> tags_{},handles_{};
 static constexpr unsigned base=0x801564b0, pointer=0x8015be28;
 static unsigned u(const unsigned char*p,unsigned a,unsigned n=4){unsigned v=0;for(unsigned i=0;i<n;++i)v|=unsigned(p[a-0x80000000+i])<<(8*i);return v;}
 static bool source(const unsigned char*p){using srw3::native_binding::hash_equal;return
  hash_equal(p+0x56db8,0x20c,"8ee40bebfabb7bede223c213390204ea04e907597df0c8ea8364c28b3d9422c0")&&
  hash_equal(p+0xf1e2c,0x40,"a3f6b7cdc87d211b1d61a30ad959c68cb8eaf02eabf86f433e312cdecfdb54ef");}
 static bool mapping(const unsigned char*p){return u(p,0x80156a14,2)==0&&u(p,0x80156a10,1)==57&&u(p,0x8015664c)==0x801ac4e8&&u(p,0x80156a2c,2)==0;}
 static bool shape(const unsigned char*p,std::size_t n){return p&&n==0x200000&&source(p)&&mapping(p)&&u(p,0x80156a1c,2)==1&&u(p,0x80156a1e,2)==0xffff&&u(p,0x80156a24,2)==1&&u(p,0x8015ce5c)==pointer;}
 bool identity(const unsigned char*p,std::size_t n,std::uint64_t e,std::uint64_t r,std::uint64_t c)const{return active()&&p==ram_&&n==0x200000&&e==epoch_&&r==receipt_&&c==calculation_&&source(p)&&mapping(p);}
 bool ownership(const unsigned char*p,unsigned changed=~0u,bool cleared=false)const{
  for(unsigned i=0;i<4;++i){if(i==changed)continue;if(u(p,0x80156a1c+2*i,2)!=(cleared&&i==0?0xffffu:tags_[i])||u(p,0x80156a24+2*i,2)!=handles_[i])return false;}
  return std::memcmp(bank_.data(),p+0x156a2c,8)==0;
 }
 bool stopped(const unsigned char*p)const{return u(p,0x80156a24,2)==1&&u(p,0x8015ce5c)==pointer&&u(p,pointer+0x14,1)==0;}
 std::array<unsigned char,8> bank_{};
public:
 bool active()const noexcept{return phase_!=Phase::empty&&phase_!=Phase::done;}
 static bool ready(const unsigned char*p,std::size_t n){return shape(p,n)&&u(p,pointer+0x14,1)==1;}
 bool begin(const unsigned char*p,std::size_t n,std::uint64_t e,std::uint64_t r,std::uint64_t c,unsigned caller_sp){
  if(phase_!=Phase::empty||!shape(p,n)||u(p,pointer+0x14,1)>1||!e||!r||!c||caller_sp<0x80000040u||caller_sp>0x80200000u)return false;
  ram_=p;epoch_=e;receipt_=r;calculation_=c;sp_=caller_sp-0x40;
  for(unsigned i=0;i<4;++i){tags_[i]=u(p,0x80156a1c+2*i,2);handles_[i]=u(p,0x80156a24+2*i,2);}
  std::memcpy(bank_.data(),p+0x156a2c,8);phase_=Phase::begin;return true;
 }
 // Called after original slice-yield, before original block instruction/effect.
 bool observe(const unsigned char*p,std::size_t n,std::uint64_t e,std::uint64_t r,std::uint64_t c,const std::uint32_t*g,unsigned pc){
  if(!identity(p,n,e,r,c)||!g||g[29]!=sp_||u(p,sp_+60)!=0x80069af4||g[18]!=0||g[19]!=base||g[20]!=base||g[21]!=15||g[22]!=0xffff||g[23]!=60||g[30]!=124||u(p,sp_+16,2)!=124)return false;
  if(pc==0x80056ed4)return false; // never execute forced reuse, even malformed routes
  if(pc==0x80056e98){
   if(phase_!=Phase::begin||g[31]!=0x80069af4||g[17]!=0||g[16]!=base||!ownership(p)||u(p,0x8015ce5c)!=pointer)return false;
   phase_=Phase::query;return true;
  }
  if(pc==0x80056ea4){
   if(phase_!=Phase::query||g[31]!=pc||g[17]!=0||g[16]!=base||g[2]>1||!ownership(p))return false;
   result_=g[2];phase_=Phase::returned;return true;
  }
  if(pc==0x80056e40||pc==0x80056e50||pc==0x80056e5c||pc==0x80056e68){
   const Phase wanted=pc==0x80056e40?Phase::returned:pc==0x80056e50?Phase::volume:pc==0x80056e5c?Phase::stop:Phase::close;
   const unsigned ra=pc==0x80056e40?0x80056ea4:pc;
   if(phase_!=wanted||result_!=0||g[31]!=ra||g[17]!=0||g[16]!=base||!ownership(p))return false;
   if((pc==0x80056e40||pc==0x80056e50)&&!stopped(p))return false;
   phase_=pc==0x80056e40?Phase::volume:pc==0x80056e50?Phase::stop:pc==0x80056e5c?Phase::close:Phase::cleared;return true;
  }
  if(pc==0x80056ec8){
   const bool cleaned=phase_==Phase::cleared&&result_==0;
   const bool skipped=phase_==Phase::returned&&result_==1;
   const unsigned i=cleaned?0:1;
   if((!cleaned&&!skipped)||g[31]!=(cleaned?0x80056e68u:0x80056ea4u)||g[3]!=i||g[17]!=i||g[16]!=base+2*i||!ownership(p,~0u,cleaned)||u(p,0x80156a1c+2*i,2)!=0xffff)return false;
   selected_=i;phase_=Phase::selected;return true;
  }
  if(pc==0x80056f0c){
   if(phase_!=Phase::selected||g[31]!=(selected_==0?0x80056e68u:0x80056ea4u)||g[16]!=selected_||g[17]!=selected_||g[3]!=selected_||!ownership(p,~0u,selected_==0)||u(p,0x80156a1c+2*selected_,2)!=0xffff)return false;
   phase_=Phase::opened;return true;
  }
  return false;
 }
 bool complete(const unsigned char*p,std::size_t n,std::uint64_t e,std::uint64_t r,std::uint64_t c,unsigned caller_sp,unsigned result){
  if(!identity(p,n,e,r,c)||phase_!=Phase::opened||caller_sp!=sp_+64||result!=1||selected_>1||u(p,0x80156a1c+2*selected_,2)!=15||!ownership(p,selected_))return false;
  phase_=Phase::done;return true;
 }
 unsigned selected()const{return selected_;}
};
}
