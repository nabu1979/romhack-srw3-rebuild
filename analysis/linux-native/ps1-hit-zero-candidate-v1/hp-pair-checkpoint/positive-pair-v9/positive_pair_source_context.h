// Authored bounded source-identity context. Never reads transient effective stack
// data, writes guest memory, or broadens the old profile classifier.
#pragma once
#include "profile_admission.h"
#include "bounded_slot_source.h"
#include <array>
#include <cstring>
namespace srw3::map_presentation {
class OrdinaryPositivePairSourceContext {
 static constexpr SlotSourceSpec rules_[]={
  {224,1,0x0b39,825,0x800217dc,0x800253dc,58,0x8002ca40,0x800308e0,17,
   "ce79c8e14aa7b57beb018131e5882117e55f175fdb7c626ed5ed9d2e86701d1f","6fc716f72c527760f146c916d0dcca2e6283930c197e35fd8146823156f09acb"},
  {211,1,0x0b0f,783,0x800217a8,0x80025096,62,0x8002c998,0x80030616,17,
   "e6acf48be2619831e06f5f0f869f539006190ca5e618bece2301b824d2f21a41","6fc716f72c527760f146c916d0dcca2e6283930c197e35fd8146823156f09acb"}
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
  return bounded_slot_source(p,0x200000,224,1,rules_[0])&&bounded_slot_source(p,0x200000,211,1,rules_[1]);
 }
 // Conservative selected-row mapping check, not a universal raw capacity claim.
 bool unique_selected(const unsigned char* p)const noexcept {
  for(unsigned a=0;a<74;++a){
   const unsigned row=0x8019a218+16*a;
   if(read(p,row,1)==0xff)continue;
   const unsigned raw=0x8019ac28+30*read(p,row+2,1);
   for(unsigned i=0;i<2;++i)if(a!=actors_[i]&&raw==raw_[i])return false;
  }
  return true;
 }
public:
 bool active()const noexcept{return held_;}
 void reset()noexcept{*this=OrdinaryPositivePairSourceContext{};}
 bool capture(const unsigned char* p,std::size_t n,std::uint64_t epoch,std::uint64_t receipt,std::uint64_t calculation)noexcept {
  reset();
  if(!p||n!=0x200000||!epoch||!receipt||!calculation||!sources(p))return false;
  // Deliberately pin this observed table layout as well as source records.
  // This is not a universal actor/raw-table resolver.
  if(read(p,0x8013bd28)!=0x8019a218||read(p,0x8013bd34)!=0x8019ac28||
     read(p,0x8013c0ac,1)!=1||read(p,0x8013c0ad,1)!=1)return false;
  for(unsigned i=0;i<2;++i){
   actors_[i]=read(p,0x8013bffc+i,1);if(actors_[i]>=74)return false;
   rows_[i]=0x8019a218+16*actors_[i];const auto index=read(p,rows_[i]+2,1);
   if(index>=74||read(p,rows_[i],1)==0xff||
      read(p,rows_[i]+8,1)!=0xff||(read(p,rows_[i]+4)&0x10000004u))return false;
   raw_[i]=0x8019ac28+30*index;
   if(read(p,raw_[i],2)!=(i?211u:224u))return false;
  }
  if(actors_[0]==actors_[1]||raw_[0]==raw_[1]||!unique_selected(p))return false;
  // Selected slots resolve through exact pinned rules, not slot-number roles.
  for(unsigned i=0;i<2;++i)if(!bounded_slot_source(p,n,read(p,raw_[i],2),read(p,0x8013c0ac+i,1),rules_[i]))return false;
  profile_={{1,1},{static_cast<std::uint16_t>(read(p,0x8013c110,2)),static_cast<std::uint16_t>(read(p,0x8013c108,2))},
   {static_cast<std::uint16_t>(read(p,0x8013c112,2)),static_cast<std::uint16_t>(read(p,0x8013c10a,2))},
   {static_cast<std::uint16_t>(read(p,raw_[1]+22,2)),static_cast<std::uint16_t>(read(p,raw_[0]+22,2))}};
  if(profile_.flags[0]!=3||profile_.flags[1]!=3||!profile_.hp[0]||!profile_.hp[1]||
     !profile_.damage[0]||!profile_.damage[1]||profile_.damage[0]>=profile_.hp[0]||profile_.damage[1]>=profile_.hp[1])return false;
  for(unsigned i=0;i<2;++i){std::memcpy(rows_snapshot_.data()+46*i,p+rows_[i]-0x80000000,16);std::memcpy(rows_snapshot_.data()+46*i+16,p+raw_[i]-0x80000000,30);}
  std::memcpy(result_snapshot_.data(),p+0x13c108,16);
  ram_=p;epoch_=epoch;receipt_=receipt;calculation_=calculation;held_=true;return true;
 }
 bool matches(const unsigned char* p,std::size_t n,std::uint64_t epoch,std::uint64_t receipt,std::uint64_t calculation)const noexcept {
  if(!held_||p!=ram_||n!=0x200000||epoch!=epoch_||receipt!=receipt_||calculation!=calculation_||!sources(p)||!unique_selected(p))return false;
  if(read(p,0x8013bd28)!=0x8019a218||read(p,0x8013bd34)!=0x8019ac28||read(p,0x8013c0ac,1)!=1||read(p,0x8013c0ad,1)!=1||
     std::memcmp(result_snapshot_.data(),p+0x13c108,16))return false;
  for(unsigned i=0;i<2;++i)if(read(p,0x8013bffc+i,1)!=actors_[i]||
    std::memcmp(rows_snapshot_.data()+46*i,p+rows_[i]-0x80000000,16)||std::memcmp(rows_snapshot_.data()+46*i+16,p+raw_[i]-0x80000000,30))return false;
  return true;
 }
 Admission admit()const noexcept {
  if(!held_)return {};
  return {Profile::pair,2,0};
 }
};
}
