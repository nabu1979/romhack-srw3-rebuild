#include "ordinary_numeric_context.h"
#include <algorithm>
#include <fstream>
#include <vector>
#include <iostream>
#include <cstdlib>
using namespace srw3::map_presentation;
static unsigned checks;void check(bool v){++checks;if(!v){std::cerr<<"FAIL "<<checks<<'\n';std::exit(1);}}
int main(int argc,char**argv){check(argc==2);std::ifstream f(argv[1],std::ios::binary);std::vector<unsigned char> p((std::istreambuf_iterator<char>(f)),{});check(p.size()==0x200000);const auto original=p;
 auto set=[&](unsigned a,unsigned v,unsigned n=4){for(unsigned i=0;i<n;++i)p[a-0x80000000+i]=(v>>(8*i))&255;};
 auto proof=[&](){srw3::native_binding::PublishedCalculation q{};q.valid=true;q.memory_owner=p.data();q.epoch=3;q.root=7;q.token=2;q.confirmed=2;q.calculation=2;q.occurrence=9;std::copy_n(p.data()+0x13c108,16,q.publication.data());return q;};
 constexpr unsigned first=0x800253dc+0x30;
 OrdinarySlot known;check(resolve_ordinary_slot(p.data(),p.size(),224,1,known));check(known.weapon==825&&known.entry_index==1&&known.slot==1&&known.entry_address==first+4);
 {OrdinaryNumericContext c;check(c.capture(p.data(),p.size(),3,2,2,proof()));}
 // Synthetic host-only reorder: effective slot remains 1 but list position is 0.
 std::swap_ranges(p.begin()+first-0x80000000,p.begin()+first-0x80000000+4,p.begin()+first-0x80000000+4);
 OrdinarySlot moved;check(resolve_ordinary_slot(p.data(),p.size(),224,1,moved));check(moved.weapon==825&&moved.entry_index==0&&moved.slot==1&&!(moved==known));
 {OrdinaryNumericContext c;check(c.capture(p.data(),p.size(),3,2,2,proof()));}
 // Multiple source entries claiming the action are never disambiguated by choosing first.
 for(unsigned condition:{0u,0x40u,0x80u,0xc0u}){p=original;set(first,0x0b3a,2);set(first+2,condition,1);const unsigned e=0x8002bd5c+4*826;unsigned off=0;for(unsigned j=0;j<4;++j)off|=unsigned(p[e-0x80000000+j])<<(8*j);p[e+off+1-0x80000000]|=0x80;OrdinarySlot slot;check(!resolve_ordinary_slot(p.data(),p.size(),224,1,slot));}
 p=original;set(first+4+2,0x40,1);{OrdinarySlot slot;check(!resolve_ordinary_slot(p.data(),p.size(),224,1,slot));}
 p=original;{OrdinaryNumericContext c;auto q=proof();check(c.capture(p.data(),p.size(),3,2,2,q));set(first,0x0b3a,2);check(!c.matches(p.data(),p.size(),3,2,2,q));}
 p=original;{OrdinaryNumericContext c;auto q=proof();check(c.capture(p.data(),p.size(),3,2,2,q));p[first+7-0x80000000]^=1;check(!c.matches(p.data(),p.size(),3,2,2,q));} // full selected four-byte identity
 p=original;{OrdinarySlot slot;check(!resolve_ordinary_slot(p.data(),p.size(),224,32,slot));}
 // Effective slot may exceed list count: encoded source owns it, not array position.
 p=original;set(first+4,0xfb39,2);{OrdinarySlot slot;check(resolve_ordinary_slot(p.data(),p.size(),224,31,slot)&&slot.weapon==825&&slot.entry_index==1);}
 std::cout<<"PASS "<<checks<<" focused effective-slot checks (four core cases plus bounds)\n";
}
