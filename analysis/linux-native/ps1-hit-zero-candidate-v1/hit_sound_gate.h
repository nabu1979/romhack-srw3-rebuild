// Private authored candidate. Request acceptance is not audible-output proof.
#pragma once
#include <cstdint>
#include <cstddef>
namespace srw3::map_presentation {
class HitSoundGate {
 bool pending_{},requested_{};
 static unsigned u(const unsigned char*p,unsigned a,unsigned n){unsigned v=0;for(unsigned i=0;i<n;++i)v|=unsigned(p[a+i])<<(8*i);return v;}
public:
 static bool ready(const unsigned char*p,std::size_t n)noexcept {
  return p&&n==0x200000&&u(p,0x156a14,2)==0&&u(p,0x156a10,1)==57&&
   u(p,0x15664c,4)==0x801ac4e8&&u(p,0x156a2c,2)==0&&u(p,0x156a1c,2)==0xffff;
 }
 bool begin(const unsigned char*p,std::size_t n)noexcept {
  if(pending_||requested_||!ready(p,n))return false;
  pending_=true;requested_=true;return true;
 }
 bool complete(const unsigned char*p,std::size_t n,unsigned result)noexcept {
  if(!pending_)return false;
  pending_=false;
  return p&&n==0x200000&&result==1&&u(p,0x156a1c,2)==15;
 }
 bool requested()const noexcept{return requested_;}
};
}
