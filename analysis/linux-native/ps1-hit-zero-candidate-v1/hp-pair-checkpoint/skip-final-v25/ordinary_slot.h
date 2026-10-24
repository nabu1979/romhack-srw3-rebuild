#pragma once
#include <cstddef>
#include <cstdint>
namespace srw3::map_presentation {
struct OrdinarySlot {
 unsigned unit{},slot{},encoded{},weapon{},unit_record{},weapon_record{},slot_count{},entry_index{},entry_address{},entry_word{};
 bool operator==(const OrdinarySlot& b)const noexcept{return unit==b.unit&&slot==b.slot&&encoded==b.encoded&&weapon==b.weapon&&unit_record==b.unit_record&&weapon_record==b.weapon_record&&slot_count==b.slot_count&&entry_index==b.entry_index&&entry_address==b.entry_address&&entry_word==b.entry_word;}
};
// Fixed input-format layout, not a list of approved individual weapons.
inline bool resolve_ordinary_slot(const unsigned char* p,std::size_t n,unsigned unit,unsigned slot,OrdinarySlot& out)noexcept {
 out={};if(!p||n!=0x200000||slot>=32)return false;
 auto u=[&](unsigned a,unsigned z=4){unsigned v=0;for(unsigned i=0;i<z;++i)v|=unsigned(p[a-0x80000000+i])<<(8*i);return v;};
 constexpr unsigned ub=0x8002145c,wb=0x8002bd5c,end=0x80054830;
 if(u(ub-4)!=ub||u(wb-4)!=wb)return false;
 const auto uoff=u(ub),woff=u(wb);
 if(uoff!=0x660u||woff!=0x14ccu||unit>=408u)return false;
 const unsigned ue=ub+4*unit;const std::uint64_t ur64=std::uint64_t(ue)+u(ue);
 if(ur64<ub+uoff||ur64+0x30>wb-4)return false;
 const auto ur=static_cast<unsigned>(ur64),count=u(ur+0x2e,1);
 if(std::uint64_t(ur)+0x30+4ull*count>wb-4)return false;
 // Original B8288/B828C extracts effective index from encoded high five bits;
 // list position is not the action index. Reject ambiguity, including conditional entries.
 unsigned matches=0,index=0,entry=0,word=0;
 for(unsigned i=0;i<count;++i){const unsigned a=ur+0x30+4*i,w=u(a);
  if(((w&0xffffu)>>11)==slot){++matches;index=i;entry=a;word=w;}
 }
 if(matches!=1||(u(entry+2,1)&0xc0u))return false;
 const auto encoded=word&0xffffu,weapon=encoded&0x7ffu;
 if(weapon>=1331u)return false;
 const unsigned we=wb+4*weapon;const std::uint64_t wr64=std::uint64_t(we)+u(we);
 if(wr64<wb+woff||wr64+17>end)return false;
 out={unit,slot,encoded,weapon,ur,static_cast<unsigned>(wr64),count,index,entry,word};return true;
}
}
