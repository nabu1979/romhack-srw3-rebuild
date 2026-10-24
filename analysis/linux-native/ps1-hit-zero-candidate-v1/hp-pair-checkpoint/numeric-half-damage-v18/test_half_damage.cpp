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
 for(unsigned side:{0u,1u})for(unsigned bits:{0u,1u,4u,5u}){p=original;const unsigned result=side?0x8013c108:0x8013c110;set(result,0x182|bits);set(result+2,123);OrdinaryNumericContext c;check(c.capture(p.data(),p.size(),3,2,2,proof())&&c.display_mask()==3&&c.zero_mask()==0&&c.admit().sides==2);auto q=proof();check(c.matches(p.data(),p.size(),3,2,2,q));set(result+2,124);check(!c.matches(p.data(),p.size(),3,2,2,proof()));}
 for(unsigned flags:{0x82u,0x102u,0x180u,0x181u,0x18au,0x18bu,0x1a2u,0x1b2u,0x382u}){p=original;set(0x8013c110,flags);set(0x8013c112,123);check(!cap());}
 for(unsigned damage:{0u,900u,901u}){p=original;set(0x8013c110,0x183);set(0x8013c112,damage);check(!cap());}
 p=original;set(0x8013c110,0x183);set(0x8013c112,123);auto q=proof();q.token=0;OrdinaryNumericContext c;check(!c.capture(p.data(),p.size(),3,2,2,q));
 std::cout<<"PASS "<<checks<<" focused final half-damage numeric checks\n";
}
