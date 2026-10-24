// Authored bounded source-identity context. Never reads transient effective stack
// data, writes guest memory, or broadens the old profile classifier.
#pragma once
#include "profile_admission.h"
#include "ordinary_slot.h"
#include "recipient_resolution.h"
#include "native_binding.h"
#include <array>
#include <cstring>
namespace srw3::map_presentation {
class OrdinaryNumericContext {
 const unsigned char* ram_{};
 std::uint64_t epoch_{},receipt_{},calculation_{};
 std::array<unsigned,2> actors_{},rows_{},raw_{};
 std::array<unsigned char,92> rows_snapshot_{}; // two actor16 + raw30
 std::array<unsigned char,16> result_snapshot_{};
 ResultProfile profile_{};
 RecipientResolution recipients_{};
 std::array<OrdinarySlot,2> slots_{};
 srw3::native_binding::PublishedCalculation proof_{};
 bool held_{},single_{}; unsigned display_mask_{},zero_mask_{},suppressed_impact_mask_{},recovery_mask_{};
 static unsigned read(const unsigned char* p,unsigned a,unsigned n=4)noexcept {
  unsigned v=0;for(unsigned i=0;i<n;++i)v|=unsigned(p[a-0x80000000+i])<<(8*i);return v;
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
 bool same_receipt(const srw3::native_binding::PublishedCalculation& q)const noexcept {
  return q.valid&&proof_.valid&&q.memory_owner==proof_.memory_owner&&q.epoch==proof_.epoch&&q.root==proof_.root&&q.token==proof_.token&&q.confirmed==proof_.confirmed&&q.calculation==proof_.calculation&&q.occurrence==proof_.occurrence&&q.publication==proof_.publication;
 }
public:
 bool active()const noexcept{return held_;}
 void reset()noexcept{*this=OrdinaryNumericContext{};}
 bool capture(const unsigned char* p,std::size_t n,std::uint64_t epoch,std::uint64_t receipt,std::uint64_t calculation,const srw3::native_binding::PublishedCalculation& q)noexcept {
  reset();
  if(!p||n!=0x200000||!epoch||!receipt||!calculation||!q.valid||q.memory_owner!=p||q.epoch!=epoch||q.confirmed!=receipt||q.calculation!=calculation||!q.token||!q.root||!q.occurrence||std::memcmp(q.publication.data(),p+0x13c108,16))return false;
  // Retain the observed actor/raw layout; weapon identity is not an allowlist.
  // This is not a universal actor/raw-table resolver.
  if(read(p,0x8013bd28)!=0x8019a218||read(p,0x8013bd34)!=0x8019ac28||
     read(p,0x8013c0ac,1)>=0xfb||read(p,0x8013c0ad,1)>0xfd)return false;
  for(unsigned i=0;i<2;++i){
   actors_[i]=read(p,0x8013bffc+i,1);if(actors_[i]>=74)return false;
   rows_[i]=0x8019a218+16*actors_[i];const auto index=read(p,rows_[i]+2,1);
   if(index>=74||read(p,rows_[i],1)==0xff||
      (read(p,rows_[i]+4)&0x10000000u))return false;
   raw_[i]=0x8019ac28+30*index;
  }
  if(actors_[0]==actors_[1]||raw_[0]==raw_[1]||!unique_selected(p))return false;
  if(!recipients_.capture(p,n,actors_))return false;
  single_=read(p,0x8013c0ad,1)>=0xfb;
  // The original selected slots resolve within the fixed input format, without individual weapon allowlists.
  for(unsigned i=0;i<(single_?1u:2u);++i)if(!resolve_ordinary_slot(p,n,read(p,raw_[i],2),read(p,0x8013c0ac+i,1),slots_[i]))return false;
  profile_={{static_cast<std::uint16_t>(read(p,0x8013c0ac,1)),static_cast<std::uint16_t>(read(p,0x8013c0ad,1))},{static_cast<std::uint16_t>(read(p,0x8013c110,2)),static_cast<std::uint16_t>(read(p,0x8013c108,2))},
   {static_cast<std::uint16_t>(read(p,0x8013c112,2)),static_cast<std::uint16_t>(read(p,0x8013c10a,2))},
   {static_cast<std::uint16_t>(read(p,recipients_.recipient_raw(0)+22,2)),static_cast<std::uint16_t>(read(p,recipients_.recipient_raw(1)+22,2))}};
  if(!profile_.hp[0]||!profile_.hp[1])return false;
  if(single_&&(profile_.flags[1]||profile_.damage[1]))return false;
  if(recipients_.referenced()){
   // Resolved-recipient contract: ordinary nonlethal hit/zero/miss pair only.
   if(single_)return false;
   // Producer may inspect resolved opponent while commit rebuilds original opponent.
   // Original weapon master+1 bit7 maps to effective bit9. Clear on both
   // selected sources proves the commit cannot flip damage into HP recovery.
   for(unsigned i=0;i<2;++i)if(read(p,slots_[i].weapon_record+1,1)&0x80u)return false;
   for(unsigned i=0;i<2;++i){
    const unsigned flags=profile_.flags[i],damage=profile_.damage[i];
    if((flags&~1u)==0u){if(damage)return false;} // original miss: no impact
    else if((flags&~5u)==2u){if(damage>=profile_.hp[i]||damage>=recipients_.calculation_hp(i))return false;}
    else return false;
   }
  }
  for(unsigned i=0;i<2;++i)if((profile_.flags[i]&~5u)==0x402u)recovery_mask_|=1u<<i;
  if(recovery_mask_){
   // Original MAP feedback carries requested recovery amount. Original commit
   // and gauge independently clamp; do not synthesize a host max-HP mirror.
   if(single_||recipients_.referenced())return false;
   for(unsigned i=0;i<2;++i){
    if(!profile_.damage[i]||profile_.damage[i]>=profile_.hp[i])return false;
    if(recovery_mask_&(1u<<i)){if((profile_.flags[i]&~5u)!=0x402u)return false;}
    else if((profile_.flags[i]&~5u)!=2u||profile_.damage[i]>=profile_.hp[i])return false;
   }
  }
  const bool modifier40=(profile_.flags[0]&~5u)==0x42u||(profile_.flags[1]&~5u)==0x42u;
  if(modifier40){
   // Numeric-only support for this source-derived modifier, not a general bit mask.
   // Keep initial integration to unlinked ordinary positive/nonlethal pairs.
   if(single_||recipients_.referenced())return false;
   for(unsigned i=0;i<2;++i)if(!profile_.damage[i]||profile_.damage[i]>=profile_.hp[i])return false;
  }
  const auto logical_flags=[&](unsigned flags,unsigned category)noexcept{
    // Original producer already adjusted damage; retain the raw publication.
    if(category==0u&&(flags&~5u)==0x42u)return flags&~0x40u;
    // Class 3 is an original half-damage decision. Publication stays untouched.
    // It proceeds through the same zero/clamp/lethal result producer.
    if(category==0u&&((flags&~5u)==0x182u||(flags&~5u)==0x18au))return flags&~0x180u;
    // Original cancellation clears hit only and may retain critical. It has no
    // MAP impact root; preserve raw flags in the receipt, classify display only.
    if(category==0u&&((flags&~5u)==0x80u||(flags&~5u)==0x100u))return flags&1u;
    return flags;
  };
  const bool primary_lethal=!single_&&(logical_flags(profile_.flags[0],0u)&~5u)==0xau&&profile_.damage[0]==profile_.hp[0];
  for(unsigned i=0;i<(single_?1u:2u);++i){
   if(recovery_mask_&(1u<<i)){display_mask_|=1u<<i;continue;}
   if(primary_lethal&&i==1){
    // Original canonical commit applies primary lethal first, then suppresses
    // HP impact by the now-dead unlinked counter actor; later resources still commit.
    const unsigned flags=logical_flags(profile_.flags[1],0u),damage=profile_.damage[1];
    if((flags&~1u)==0u){if(damage)return false;}
    else if((flags&~5u)==2u){if(damage>profile_.hp[1])return false;}
    else return false;
    suppressed_impact_mask_=2;continue;
   }
   const unsigned category=single_?(profile_.actions[1]==0xfc?0x20u:(profile_.actions[1]==0xfd?0x30u:0u)):0u;
   const unsigned flags=logical_flags(profile_.flags[i],category),damage=profile_.damage[i];
   if((flags&~1u)==category){if(damage)return false;} // original miss: no impact effect
   else if((flags&~5u)==(category|2u)){
    if(damage>=profile_.hp[i])return false; // lethal remains separate
    if(!damage)zero_mask_|=1u<<i;
    display_mask_|=1u<<i;
   }else if((single_||i==1||primary_lethal)&&(flags&~5u)==(category|0xau)&&damage==profile_.hp[i]){
    // Authenticated lethal result: single side or counter after nonlethal primary. Presentation begins only
    // after Binding has completed the original shared postlude, before commit.
    display_mask_|=1u<<i;
   }else return false;
  }
  for(unsigned i=0;i<2;++i){std::memcpy(rows_snapshot_.data()+46*i,p+rows_[i]-0x80000000,16);std::memcpy(rows_snapshot_.data()+46*i+16,p+raw_[i]-0x80000000,30);}
  std::memcpy(result_snapshot_.data(),p+0x13c108,16);
  proof_=q;ram_=p;epoch_=epoch;receipt_=receipt;calculation_=calculation;held_=true;return true;
 }
 bool matches(const unsigned char* p,std::size_t n,std::uint64_t epoch,std::uint64_t receipt,std::uint64_t calculation,const srw3::native_binding::PublishedCalculation& q)const noexcept {
  if(!held_||p!=ram_||n!=0x200000||epoch!=epoch_||receipt!=receipt_||calculation!=calculation_||!same_receipt(q)||!unique_selected(p)||!recipients_.matches(p,n))return false;
  if(read(p,0x8013bd28)!=0x8019a218||read(p,0x8013bd34)!=0x8019ac28||read(p,0x8013c0ac,1)!=profile_.actions[0]||read(p,0x8013c0ad,1)!=profile_.actions[1]||
     std::memcmp(result_snapshot_.data(),p+0x13c108,16))return false;
  for(unsigned i=0;i<2;++i)if(read(p,0x8013bffc+i,1)!=actors_[i]||
    std::memcmp(rows_snapshot_.data()+46*i,p+rows_[i]-0x80000000,16)||std::memcmp(rows_snapshot_.data()+46*i+16,p+raw_[i]-0x80000000,30))return false;
  for(unsigned i=0;i<(single_?1u:2u);++i){OrdinarySlot slot;if(!resolve_ordinary_slot(p,n,read(p,raw_[i],2),read(p,0x8013c0ac+i,1),slot)||!(slot==slots_[i]))return false;}
  if(recipients_.referenced())for(unsigned i=0;i<2;++i)if(read(p,slots_[i].weapon_record+1,1)&0x80u)return false;
  return true;
 }
 unsigned feedback_actor(unsigned side)const noexcept{return held_&&side<2?((zero_mask_&(1u<<side))?actors_[1-side]:recipients_.recipient_actor(side)):0xff;}
 unsigned feedback_raw(unsigned side)const noexcept{return held_&&side<2?((zero_mask_&(1u<<side))?raw_[1-side]:recipients_.recipient_raw(side)):0;}
 unsigned recipient_actor(unsigned side)const noexcept{return held_?recipients_.recipient_actor(side):0xff;}
 unsigned recipient_raw(unsigned side)const noexcept{return held_?recipients_.recipient_raw(side):0;}
 unsigned recovery_mask()const noexcept{return held_?recovery_mask_:0;}
 unsigned suppressed_impact_mask()const noexcept{return held_?suppressed_impact_mask_:0;}
 unsigned zero_mask()const noexcept{return held_?zero_mask_:0;}
 unsigned display_mask()const noexcept{return held_?display_mask_:0;}
 Admission admit()const noexcept {
  if(!held_)return {};
  // Legacy guard enum is only the single-positive numeric shape; no reaction semantics consumed.
  return {single_?(profile_.damage[0]==profile_.hp[0]?Profile::lethal:Profile::guard):Profile::pair,single_?1u:2u,zero_mask_};
 }
};
}
