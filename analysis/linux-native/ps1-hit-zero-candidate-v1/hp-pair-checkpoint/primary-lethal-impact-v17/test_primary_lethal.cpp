#include "ordinary_numeric_context.h"
#include <algorithm>
#include <fstream>
#include <vector>
#include <iostream>
#include <cstdlib>
using namespace srw3::map_presentation;
static unsigned checks;void check(bool v){++checks;if(!v){std::cerr<<"FAIL "<<checks<<'\n';std::exit(1);}}
int main(int argc,char**argv){check(argc==2);std::ifstream f(argv[1],std::ios::binary);std::vector<unsigned char> p((std::istreambuf_iterator<char>(f)),{});check(p.size()==0x200000);auto original=p;
 auto set=[&](unsigned a,unsigned v,unsigned n=2){for(unsigned i=0;i<n;++i)p[a-0x80000000+i]=(v>>(8*i))&255;};
 auto proof=[&](){srw3::native_binding::PublishedCalculation q{};q.valid=true;q.memory_owner=p.data();q.epoch=3;q.root=7;q.token=2;q.confirmed=2;q.calculation=2;q.occurrence=9;std::copy_n(p.data()+0x13c108,16,q.publication.data());return q;};
 auto cap=[&](unsigned count){OrdinaryNumericContext c;return c.capture(p.data(),p.size(),3,2,2,proof())&&c.admit().sides==count;};
 check(cap(2));
 for(unsigned bits:{0u,1u,4u,5u}){p=original;set(0x8013c110,0xau|bits);set(0x8013c112,900);OrdinaryNumericContext c;check(c.capture(p.data(),p.size(),3,2,2,proof())&&c.display_mask()==1&&c.suppressed_impact_mask()==2&&c.zero_mask()==0&&c.admit().sides==2);auto q=proof();check(c.matches(p.data(),p.size(),3,2,2,q));set(0x8013c10a,99);check(!c.matches(p.data(),p.size(),3,2,2,proof()));}
 p=original;set(0x8013c110,0xb);set(0x8013c112,900);auto primary=p;
 for(unsigned flag:{0u,1u,2u,3u,6u,7u}){p=primary;set(0x8013c108,flag);set(0x8013c10a,flag&2?800:0);check(cap(2));}
 for(unsigned flag:{0xau,0xbu,0x10u,0x20u}){p=primary;set(0x8013c108,flag);check(!cap(2));}
 p=primary;set(0x8013c10a,801);check(!cap(2));
 p=primary;set(0x8013c112,899);check(!cap(2));
 p=primary;set(0x8013c112,901);check(!cap(2));
 std::cout<<"PASS "<<checks<<" focused primary-lethal HP-impact suppression checks\n";
}
