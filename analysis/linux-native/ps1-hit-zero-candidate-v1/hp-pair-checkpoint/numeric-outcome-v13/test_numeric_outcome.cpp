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
 auto mask=[&](unsigned want){OrdinaryNumericContext c;return c.capture(p.data(),p.size(),3,2,2,proof())&&c.display_mask()==want;};
 for(unsigned flags:{0u,1u}){p=original;set(0x8013c110,flags);set(0x8013c112,0);check(mask(2));}
 p=original;set(0x8013c108,1);set(0x8013c10a,0);check(mask(1));
 p=original;set(0x8013c110,1);set(0x8013c112,0);set(0x8013c108,0);set(0x8013c10a,0);check(mask(0));
 for(unsigned action:{0xfbu,0xfcu,0xfdu})for(unsigned bit:{0u,1u}){
  p=original;set(0x8013c0ad,action,1);set(0x8013c108,0);set(0x8013c10a,0);set(0x8013c110,(action==0xfc?0x20u:(action==0xfd?0x30u:0u))|bit);set(0x8013c112,0);check(mask(0));
 }
 p=original;set(0x8013c112,0);check(!cap(2)); // hit-zero is not a miss
 p=original;set(0x8013c110,1);check(!cap(2)); // miss cannot carry damage
 p=original;set(0x8013c110,5);set(0x8013c112,0);check(!cap(2)); // unknown critical-miss
 p=original;set(0x8013c108,5);set(0x8013c10a,0);check(!cap(2));
 std::cout<<"PASS "<<checks<<" focused outcome mask checks; no guest execution\n";
}
