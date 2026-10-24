#pragma once
#include "sha256.h"
#include <cstddef>
#include <cstdint>
namespace srw3::map_presentation {
struct SlotSourceSpec {
 unsigned unit,slot,encoded,weapon,unit_entry,unit_record,unit_bytes,weapon_entry,weapon_record,weapon_bytes;
 const char* unit_sha;const char* weapon_sha;
};
// A reusable resolver for an explicitly pinned finite source rule. It never
// turns an arbitrary table row or selected slot into an allowed weapon.
inline bool bounded_slot_source(const unsigned char* p,std::size_t n,unsigned unit,unsigned slot,const SlotSourceSpec& s)noexcept {
 if(!p||n!=0x200000||unit!=s.unit||slot!=s.slot||!s.unit_sha||!s.weapon_sha)return false;
 auto bounds=[](unsigned a,unsigned z){return a>=0x80000000u&&a<=0x80200000u&&z<=0x80200000u-a;};
 if(!bounds(s.unit_entry,4)||!bounds(s.unit_record,s.unit_bytes)||!bounds(s.weapon_entry,4)||!bounds(s.weapon_record,s.weapon_bytes)||
    s.unit_bytes<0x30||s.weapon_bytes!=17||std::uint64_t(0x30)+4ull*slot+2>s.unit_bytes)return false;
 auto read=[&](unsigned a,unsigned z=4){unsigned v=0;for(unsigned i=0;i<z;++i)v|=unsigned(p[a-0x80000000+i])<<(8*i);return v;};
 if(read(0x80021458)!=0x8002145cu||read(0x8002bd58)!=0x8002bd5cu||
    0x8002145cull+4ull*unit!=s.unit_entry||0x8002bd5cull+4ull*s.weapon!=s.weapon_entry||
    std::uint64_t(s.unit_entry)+read(s.unit_entry)!=s.unit_record||std::uint64_t(s.weapon_entry)+read(s.weapon_entry)!=s.weapon_record)return false;
 if(!srw3::native_binding::hash_equal(p+s.unit_record-0x80000000,s.unit_bytes,s.unit_sha)||
    !srw3::native_binding::hash_equal(p+s.weapon_record-0x80000000,s.weapon_bytes,s.weapon_sha))return false;
 return slot<read(s.unit_record+0x2e,1)&&read(s.unit_record+0x30+4*slot,2)==s.encoded&&(s.encoded&0x7ffu)==s.weapon;
}
}
