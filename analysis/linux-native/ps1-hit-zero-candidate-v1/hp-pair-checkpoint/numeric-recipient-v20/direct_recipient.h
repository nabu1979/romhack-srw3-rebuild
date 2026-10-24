// Authored read-only bounded direct-link HP recipient resolution.
#pragma once
#include <array>
#include <cstddef>
#include <cstdint>
#include <cstring>
namespace srw3::map_presentation {
class DirectRecipientResolution {
 const unsigned char* owner_{};
 std::array<unsigned,2> original_{},resolved_{},raw_{};
 std::array<unsigned char,124> snapshot_{}; // original16 + resolved16 + raw30 per side
 std::array<unsigned,2> unit_records_{};
 std::array<unsigned char,96> unit_prefix_{}; // linked gauge builder HP/EN source prefix
 bool held_{},referenced_{};
 static unsigned u(const unsigned char*p,unsigned a,unsigned n=4)noexcept{unsigned v=0;for(unsigned i=0;i<n;++i)v|=unsigned(p[a-0x80000000+i])<<(8*i);return v;}
 static bool actor(const unsigned char*p,unsigned id,unsigned& row,unsigned& raw)noexcept{
  if(id>=74)return false;
  row=0x8019a218+16*id;
  if(u(p,row,1)==0xff||(u(p,row+4)&0x10000004u)||u(p,row+2,1)>=74)return false;
  raw=0x8019ac28+30*u(p,row+2,1);return u(p,raw+22,2)!=0;
 }
 bool alias_free(const unsigned char*p)const noexcept{
  for(unsigned side=0;side<2;++side)for(unsigned a=0;a<74;++a){const auto row=0x8019a218+16*a;
   if(a!=resolved_[side]&&u(p,row,1)!=0xff&&0x8019ac28+30*u(p,row+2,1)==raw_[side])return false;
  }return true;
 }
public:
 void reset()noexcept{*this=DirectRecipientResolution{};}
 bool capture(const unsigned char*p,std::size_t n,const std::array<unsigned,2>& originals)noexcept{
  reset();if(!p||n!=0x200000||u(p,0x8013bd28)!=0x8019a218||u(p,0x8013bd34)!=0x8019ac28)return false;
  original_=originals;
  for(unsigned i=0;i<2;++i){unsigned row{},original_raw{},target_row{};
   if(!actor(p,original_[i],row,original_raw))return false;
   const auto link=u(p,row+8,1);referenced_|=link!=0xff;
   // 817EC returns the direct link unchanged when target bit4 is clear.
   // 95828..78 uses original on FF; bit4 paths remain unsupported here.
   resolved_[i]=link==0xff?original_[i]:link;
   if(!actor(p,resolved_[i],target_row,raw_[i]))return false;
   if(resolved_[i]==original_[1-i])return false;
   if(resolved_[i]!=original_[i]&&u(p,target_row+8,1)!=0xff)return false; // no chains in this initial contract
   std::memcpy(snapshot_.data()+62*i,p+row-0x80000000,16);
   std::memcpy(snapshot_.data()+62*i+16,p+target_row-0x80000000,16);
   std::memcpy(snapshot_.data()+62*i+32,p+raw_[i]-0x80000000,30);
  }
  if(resolved_[0]==resolved_[1]||raw_[0]==raw_[1]||!alias_free(p))return false;
  if(referenced_){
   constexpr unsigned ub=0x8002145c,limit=0x8002bd58;
   if(u(p,ub-4)!=ub||u(p,ub)!=0x660u)return false;
   for(unsigned i=0;i<2;++i){const auto unit=u(p,raw_[i],2);if(unit>=408)return false;
    const auto entry=ub+4*unit;const std::uint64_t record=std::uint64_t(entry)+u(p,entry);
    if(record<ub+0x660u||record+0x30>limit)return false;
    const auto count=u(p,static_cast<unsigned>(record)+0x2e,1);
    if(record+0x30+4ull*count>limit)return false;
    unit_records_[i]=static_cast<unsigned>(record);
    std::memcpy(unit_prefix_.data()+48*i,p+unit_records_[i]-0x80000000,48);
   }
  }
  owner_=p;held_=true;return true;
 }
 bool matches(const unsigned char*p,std::size_t n)const noexcept{
  if(!held_||p!=owner_)return false;
  DirectRecipientResolution now;
  return now.capture(p,n,original_)&&now.resolved_==resolved_&&now.raw_==raw_&&now.snapshot_==snapshot_&&now.referenced_==referenced_&&now.unit_records_==unit_records_&&now.unit_prefix_==unit_prefix_;
 }
 bool referenced()const noexcept{return held_&&referenced_;}
 unsigned recipient_actor(unsigned side)const noexcept{return held_&&side<2?resolved_[1-side]:0xff;}
 unsigned recipient_raw(unsigned side)const noexcept{return held_&&side<2?raw_[1-side]:0;}
};
}
