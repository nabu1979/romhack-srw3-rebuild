// Authored bounded source-identity context. Never reads transient effective stack
// data, writes guest memory, or broadens the old profile classifier.
#pragma once
#include "profile_admission.h"
#include "sha256.h"
#include <array>
#include <cstring>
namespace srw3::map_presentation {
class PairSourceContext {
 struct Pin { unsigned address,size;const char* hash; };
 static constexpr Pin pins_[]={
  {0x80021458,4,"b2f77a7df33e9221b0a5b374618b7fcc4743ed34b3cef52e61da28792da8298f"},
  {0x80021804,4,"6f380bf3635599fb72c943badba4c1eea79db5be1bbac36593512aaf1858d7c3"},
  {0x80021684,4,"c605a915ee253975d3599e092be1f1128ad377f01162e04cd3babbf2c3d84eee"},
  {0x80025654,66,"e94d907a5c1025c8e7b7e88fe0f843fa1a421bb99e2c51d4ffbf87ce9bcb17db"},
  {0x80023df4,62,"2d630d446ac092b2752a8f0adb70e00ea0791c5f38c369be499f719f06227ea7"},
  {0x8002bd58,4,"b947bc6a10ab21131e63b856ad5f9055fe69e729e7dd0b0f5540ba2cd4c5536d"},
  {0x8002cae8,4,"067d2f62ccfb88e7f7b2d22bb6b14fece2b89b5055be5e21529304cedfcd11e4"},
  {0x8002c5a4,4,"f1e0d8e62ba4d538e47f0d004828e92ba530b852b92eae3a280ba712aa5bba46"},
  {0x80030baa,17,"711cd91a6b189d64579911ccb8b1cf97c9f8362c353b264852f4af4db0d9a312"},
  {0x8002f549,17,"ad043700583d58bf0c910524406836af7ddfa23231f57a2f22a99826adbb109a"}
 };
 const unsigned char* ram_{};
 std::uint64_t epoch_{},receipt_{},calculation_{};
 std::array<unsigned,2> actors_{},rows_{},raw_{};
 std::array<unsigned char,92> rows_snapshot_{}; // two actor16 + raw30
 std::array<unsigned char,16> result_snapshot_{};
 ResultProfile profile_{};
 bool held_{};
 static unsigned read(const unsigned char* p,unsigned a,unsigned n=4)noexcept {
  unsigned v=0;for(unsigned i=0;i<n;++i)v|=unsigned(p[a-0x80000000+i])<<(8*i);return v;
 }
 static bool sources(const unsigned char* p)noexcept {
  for(auto x:pins_)if(!srw3::native_binding::hash_equal(p+x.address-0x80000000,x.size,x.hash))return false;
  return true;
 }
public:
 bool active()const noexcept{return held_;}
 void reset()noexcept{*this=PairSourceContext{};}
 bool capture(const unsigned char* p,std::size_t n,std::uint64_t epoch,std::uint64_t receipt,std::uint64_t calculation)noexcept {
  reset();
  if(!p||n!=0x200000||!epoch||!receipt||!calculation||!sources(p))return false;
  // Deliberately pin this observed table layout as well as source records.
  // This is not a universal actor/raw-table resolver.
  if(read(p,0x8013bd28)!=0x8019a218||read(p,0x8013bd34)!=0x8019ac28||
     read(p,0x8013c0ac,1)!=1||read(p,0x8013c0ad,1)!=0)return false;
  for(unsigned i=0;i<2;++i){
   actors_[i]=read(p,0x8013bffc+i,1);if(actors_[i]>=74)return false;
   rows_[i]=0x8019a218+16*actors_[i];const auto index=read(p,rows_[i]+2,1);
   if(index>=74||read(p,rows_[i]+8,1)!=0xff||(read(p,rows_[i]+4)&4))return false;
   raw_[i]=0x8019ac28+30*index;
   if(read(p,raw_[i],2)!=(i?138u:234u))return false;
  }
  if(actors_[0]==actors_[1]||raw_[0]==raw_[1])return false;
  // Pinned source records explicitly resolve selected slots1/0 to867/530.
  if(read(p,0x80025654+0x2e,1)!=4||read(p,0x80025654+0x34,2)!=(1u<<11|867u)||
     read(p,0x80023df4+0x2e,1)!=3||read(p,0x80023df4+0x30,2)!=530u)return false;
  profile_={{1,0},{static_cast<std::uint16_t>(read(p,0x8013c110,2)),static_cast<std::uint16_t>(read(p,0x8013c108,2))},
   {static_cast<std::uint16_t>(read(p,0x8013c112,2)),static_cast<std::uint16_t>(read(p,0x8013c10a,2))},
   {static_cast<std::uint16_t>(read(p,raw_[1]+22,2)),static_cast<std::uint16_t>(read(p,raw_[0]+22,2))}};
  if(profile_.flags[0]!=3||profile_.flags[1]!=3||!profile_.hp[0]||!profile_.hp[1]||
     profile_.damage[0]>=profile_.hp[0]||!profile_.damage[1]||profile_.damage[1]>=profile_.hp[1])return false;
  for(unsigned i=0;i<2;++i){std::memcpy(rows_snapshot_.data()+46*i,p+rows_[i]-0x80000000,16);std::memcpy(rows_snapshot_.data()+46*i+16,p+raw_[i]-0x80000000,30);}
  std::memcpy(result_snapshot_.data(),p+0x13c108,16);
  ram_=p;epoch_=epoch;receipt_=receipt;calculation_=calculation;held_=true;return true;
 }
 bool matches(const unsigned char* p,std::size_t n,std::uint64_t epoch,std::uint64_t receipt,std::uint64_t calculation)const noexcept {
  if(!held_||p!=ram_||n!=0x200000||epoch!=epoch_||receipt!=receipt_||calculation!=calculation_||!sources(p))return false;
  if(read(p,0x8013bd28)!=0x8019a218||read(p,0x8013bd34)!=0x8019ac28||read(p,0x8013c0ac,1)!=1||read(p,0x8013c0ad,1)!=0||
     std::memcmp(result_snapshot_.data(),p+0x13c108,16))return false;
  for(unsigned i=0;i<2;++i)if(read(p,0x8013bffc+i,1)!=actors_[i]||
    std::memcmp(rows_snapshot_.data()+46*i,p+rows_[i]-0x80000000,16)||std::memcmp(rows_snapshot_.data()+46*i+16,p+raw_[i]-0x80000000,30))return false;
  return true;
 }
 Admission admit(bool zero_ready)const noexcept {
  if(!held_||(!profile_.damage[0]&&!zero_ready))return {};
  return {Profile::pair,2,profile_.damage[0]?0u:1u};
 }
};
}
