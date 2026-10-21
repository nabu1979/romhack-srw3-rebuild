// Private authored prototype. No new third-party license grant.
#pragma once
#include "sha256.h"
#include <array>
#include <cstring>
namespace srw3::map_presentation {
// Supplements the existing bank3 palette lease. Pixels are authenticated only,
// never uploaded or rewritten. Four exact rectangles exclude unused padding.
class HitMetadataLease {
 std::array<unsigned char,56> before_{},installed_{};
 unsigned char* ram_{};bool held_{};
public:
 bool active()const noexcept{return held_;}
 static bool validate(const unsigned char* ram,std::size_t size,const unsigned char* cache,
            std::size_t cache_size,const unsigned char* pixels,std::size_t pixel_size)noexcept {
  using srw3::native_binding::hash_equal;
  if(!ram||size!=0x200000||!cache||cache_size!=0xac00||!pixels||pixel_size!=1696)return false;
  auto u=[&](unsigned a,unsigned n){unsigned v=0;for(unsigned i=0;i<n;++i)v|=unsigned(ram[a+i])<<(8*i);return v;};
  if(u(0x15336c,4)!=0x8018e41c||u(0x1533b0,2)!=0||u(0x1533f0,2)<0xc7)return false;
  if(!hash_equal(cache+0x740e,56,"01187c928ba3ef1731f32db2459b4ae8efe70ec24c5f440210130c13898118fa")||
     !hash_equal(pixels,160,"f255a16397cfd42929d509dcff10206382a5bc25e4602953b9c86b348c3cb840")||
     !hash_equal(pixels+160,512,"4c320298c1fc28cc790913f9f710f854ed6a2f05101f4bc35d8001b4bac647fc")||
     !hash_equal(pixels+672,512,"afcf3a617d41ba4b99358fa95777ac2819594a3d611274f3e79823e5c5ce11b3")||
     !hash_equal(pixels+1184,512,"45679081c8faac19d33167bf738a7d22b45d57daf418ac82b20b7a1a58b1d109"))return false;
  return true;
 }
 bool begin(unsigned char* ram,std::size_t size,const unsigned char* cache,
            std::size_t cache_size,const unsigned char* pixels,std::size_t pixel_size)noexcept {
  if(held_||!validate(ram,size,cache,cache_size,pixels,pixel_size))return false;
  ram_=ram;std::memcpy(before_.data(),ram+0x18e42a,56);
  std::memcpy(installed_.data(),cache+0x740e,56);
  std::memcpy(ram+0x18e42a,installed_.data(),56);held_=true;return true;
 }
 bool unchanged()const noexcept{return held_&&std::memcmp(ram_+0x18e42a,installed_.data(),56)==0;}
 bool restore()noexcept {
  if(!unchanged())return false;
  std::memcpy(ram_+0x18e42a,before_.data(),56);held_=false;return true;
 }
};
}
