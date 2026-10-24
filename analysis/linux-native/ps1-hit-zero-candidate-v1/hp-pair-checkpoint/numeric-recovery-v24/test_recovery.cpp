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
 for(unsigned flags:{0x402u,0x403u,0x406u,0x407u}){p=original;set(0x8013c110,flags);const auto before=p;OrdinaryNumericContext c;auto q=proof();check(c.capture(p.data(),p.size(),3,2,2,q));check(c.recovery_mask()==1&&c.display_mask()==3&&c.zero_mask()==0&&c.matches(p.data(),p.size(),3,2,2,q));check(p==before);set(0x8013c110,flags^1);check(!c.matches(p.data(),p.size(),3,2,2,q));}
 p=original;set(0x8013c108,0x407);{OrdinaryNumericContext c;check(c.capture(p.data(),p.size(),3,2,2,proof())&&c.recovery_mask()==2);}
 p=original;set(0x8013c110,0x403);set(0x8013c108,0x407);{OrdinaryNumericContext c;check(c.capture(p.data(),p.size(),3,2,2,proof())&&c.recovery_mask()==3);}
 for(unsigned flags:{0x400u,0x401u,0x40au,0x40bu,0x40eu,0x40fu,0x423u,0x433u,0x443u,0x583u}){p=original;set(0x8013c110,flags);check(!cap());}
 for(unsigned damage:{0u,900u,901u}){p=original;set(0x8013c110,0x403);set(0x8013c112,damage);check(!cap());}
 for(unsigned flags:{0u,0xbu,0x43u,0x183u}){p=original;set(0x8013c110,0x403);set(0x8013c108,flags);check(!cap());}
 for(unsigned action:{0xfbu,0xfcu,0xfdu}){p=original;set(0x8013c110,0x403);set(0x8013c0ad,action,1);set(0x8013c108,0);set(0x8013c10a,0);check(!cap());}
 p=original;set(0x8013c110,0x403);set(0x8019a218+16*8+8,8,1);check(!cap());
 for(unsigned flags:{3u,0x43u,0x183u}){p=original;set(0x8013c110,flags);OrdinaryNumericContext c;check(c.capture(p.data(),p.size(),3,2,2,proof())&&c.recovery_mask()==0);}
 std::cout<<"PASS "<<checks<<" focused recovery context checks\n";
}
