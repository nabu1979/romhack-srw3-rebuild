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
 for(unsigned side:{0u,1u})for(unsigned bits:{0u,1u,4u,5u}){
  const unsigned result=side?0x8013c108:0x8013c110;
  for(unsigned damage:{0u,123u,side?800u:900u}){p=original;set(result,(damage==(side?800u:900u)?0x18au:0x182u)|bits);set(result+2,damage);OrdinaryNumericContext c;check(c.capture(p.data(),p.size(),3,2,2,proof()));check(c.zero_mask()==(damage?0u:1u<<side));check(c.suppressed_impact_mask()==(!side&&damage==900u?2u:0u));auto q=proof();set(result+2,damage+1);check(!c.matches(p.data(),p.size(),3,2,2,q));}
  for(unsigned base:{0x80u,0x100u}){p=original;set(result,base|bits);set(result+2,0);OrdinaryNumericContext c;check(c.capture(p.data(),p.size(),3,2,2,proof())&&c.display_mask()==(3u^(1u<<side))&&c.zero_mask()==0);set(result+2,1);check(!cap());}
 }
 p=original;set(0x8013c110,0x85);set(0x8013c112,0);set(0x8013c108,0x104);set(0x8013c10a,0);{OrdinaryNumericContext c;check(c.capture(p.data(),p.size(),3,2,2,proof())&&c.display_mask()==0&&c.zero_mask()==0);}
 for(unsigned flags:{0x82u,0x102u,0x180u,0x181u,0x188u,0x18cu,0x1a2u,0x1b2u,0x382u}){p=original;set(0x8013c110,flags);set(0x8013c112,0);check(!cap());}
 p=original;set(0x8013c110,0x18b);set(0x8013c112,900);set(0x8013c108,0x18b);set(0x8013c10a,800);check(!cap());
 std::cout<<"PASS "<<checks<<" focused mitigation classification checks\n";
}
