// Private authored prototype. No new third-party license grant.
#pragma once
#include "sha256.h"
#include <array>
#include <cstring>
namespace srw3::map_presentation {
// Limited equivalent of the original 81/1D metadata restore. Never restores
// the full cache (which overlaps unrelated renderer scratch), nor changes pixels.
class MetadataLease {
 std::array<unsigned char,238+544+544> before_{};
 std::array<unsigned char,238+544> installed_{};
 unsigned char* ram_{};
 bool held_{};
 static unsigned u(const unsigned char* p,unsigned a,unsigned n=4){unsigned v=0;for(unsigned i=0;i<n;++i)v|=unsigned(p[a+i])<<(8*i);return v;}
public:
 bool active()const noexcept{return held_;}
 static bool validate(const unsigned char* ram,std::size_t size,const unsigned char* cache,std::size_t cache_size,const unsigned char* pixels,std::size_t pixels_size) noexcept {
  if(!ram||size!=0x200000||!cache||cache_size!=0xac00||!pixels||pixels_size!=768)return false;
  if(u(ram,0x15336c)!=0x8018e41c||u(ram,0x153370)!=0x8018d41c||u(ram,0x1533b0,2)!=0||u(ram,0x1533f0,2)<0xc6||u(ram,0x153430,2)!=0x60||u(ram,0x13bd24)!=0x8019c000||(u(ram,0x155800)&0x2000))return false;
  using srw3::native_binding::hash_equal;
  if(!hash_equal(cache+0x7de6,238,"c18461800529b782d06aababafc85430a915cafb8ed20bb663bdc1872cf91570")||
     !hash_equal(cache+0x64c0,544,"5dcb6442c4b6c803a9476edd123fb495f4c13bd0969d9c8c00a1f44712a48a80")||
     !hash_equal(pixels,768,"4a5bd2664af23511addd29d82b95bb4345884220f76885a01258dfc8898d900f"))return false;
  return true;
 }
 bool begin(unsigned char* ram,std::size_t size,const unsigned char* cache,std::size_t cache_size,const unsigned char* pixels,std::size_t pixels_size) noexcept {
  if(held_||!validate(ram,size,cache,cache_size,pixels,pixels_size))return false;
  ram_=ram;
  std::memcpy(before_.data(),ram+0x18ee02,238);
  std::memcpy(before_.data()+238,ram+0x18d4dc,544);
  std::memcpy(before_.data()+782,ram+0x19e000,544);
  std::memcpy(installed_.data(),cache+0x7de6,238);
  std::memcpy(installed_.data()+238,cache+0x64c0,544);
  std::memcpy(ram+0x18ee02,installed_.data(),238);
  std::memcpy(ram+0x18d4dc,installed_.data()+238,544);
  // Original 7C/00 palette staging: FD10(30,0), F84C(1000,src,100).
  // Normal main frame uploads this shadow to CLUT; no new GPU upload needed.
  std::memcpy(ram+0x19e000,installed_.data()+238,512);
  held_=true;return true;
 }
 bool unchanged()const noexcept {
  return held_&&std::memcmp(ram_+0x18ee02,installed_.data(),238)==0&&std::memcmp(ram_+0x18d4dc,installed_.data()+238,544)==0;
 }
 bool restore()noexcept {
  if(!unchanged())return false;
  std::memcpy(ram_+0x18ee02,before_.data(),238);
  std::memcpy(ram_+0x18d4dc,before_.data()+238,544);
  std::memcpy(ram_+0x19e000,before_.data()+782,544);
  held_=false;return true;
 }
};
}
