#include "ordinary_numeric_context.h"
#include <algorithm>
#include <fstream>
#include <vector>
#include <iostream>
#include <cstdlib>
using namespace srw3::map_presentation;
static unsigned checks;void check(bool v){++checks;if(!v){std::cerr<<"FAIL "<<checks<<'\n';std::exit(1);}}
int main(int argc,char**argv){check(argc==2);std::ifstream f(argv[1],std::ios::binary);std::vector<unsigned char> p((std::istreambuf_iterator<char>(f)),{});check(p.size()==0x200000);const auto original=p;
 auto set=[&](unsigned a,unsigned v,unsigned n=2){for(unsigned i=0;i<n;++i)p[a-0x80000000+i]=(v>>(8*i))&255;};
 auto proof=[&](){srw3::native_binding::PublishedCalculation q{};q.valid=true;q.memory_owner=p.data();q.epoch=3;q.root=7;q.token=2;q.confirmed=2;q.calculation=2;q.occurrence=9;std::copy_n(p.data()+0x13c108,16,q.publication.data());return q;};
 auto cap=[&](){OrdinaryNumericContext c;return c.capture(p.data(),p.size(),3,2,2,proof());};
 check(cap());
 for(unsigned flags:{0x42u,0x43u,0x46u,0x47u}){p=original;set(0x8013c110,flags);const auto before=p;OrdinaryNumericContext c;auto q=proof();check(c.capture(p.data(),p.size(),3,2,2,q));check(c.display_mask()==3&&c.zero_mask()==0&&c.matches(p.data(),p.size(),3,2,2,q));check(p==before);set(0x8013c110,flags^1);check(!c.matches(p.data(),p.size(),3,2,2,q));}
 p=original;set(0x8013c108,0x47);check(cap());
 for(unsigned flags:{0x40u,0x41u,0x4au,0x4bu,0x4eu,0x4fu,0x62u,0x63u,0x72u,0x73u,0x442u,0x443u,0x1c3u}){p=original;set(0x8013c110,flags);check(!cap());}
 for(unsigned damage:{0u,900u,901u}){p=original;set(0x8013c110,0x43);set(0x8013c112,damage);check(!cap());}
 p=original;set(0x8013c110,0x43);set(0x8013c10a,0);check(!cap());
 p=original;set(0x8013c110,0x43);set(0x8013c108,0xf);set(0x8013c10a,800);check(!cap());
 for(unsigned action:{0xfbu,0xfcu,0xfdu}){p=original;set(0x8013c110,0x43);set(0x8013c0ad,action,1);set(0x8013c108,0);set(0x8013c10a,0);check(!cap());}
 p=original;set(0x8013c110,0x43);set(0x8019a218+16*8+8,8,1);check(!cap()); // linked even if same recipient
 // Representative old numeric classifications are unchanged.
 p=original;set(0x8013c110,0x183);check(cap());
 p=original;set(0x8013c110,0x81);set(0x8013c112,0);check(cap());
 p=original;set(0x8013c112,0);check(cap());
 std::cout<<"PASS "<<checks<<" focused bit40 numeric checks\n";
}
