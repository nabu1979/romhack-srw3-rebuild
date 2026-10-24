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
 check(cap(2));set(0x8013c0ad,0xfc,1);set(0x8013c108,0);set(0x8013c10a,0);set(0x8013c10c,0);
 for(unsigned flags:{0x22u,0x23u,0x26u,0x27u}){set(0x8013c110,flags);check(cap(1));}
 auto guard=p;for(unsigned flags:{0u,2u,3u,0x20u,0x2bu,0x30u}){p=guard;set(0x8013c110,flags);check(!cap(1));}
 p=guard;set(0x8013c10a,1);check(!cap(1));p=guard;set(0x8013c108,2);check(!cap(1));p=guard;set(0x8013c112,0);check(!cap(1));p=guard;set(0x8013c112,900);check(!cap(1));for(unsigned action:{0xfbu,0xfcu,0xfdu})for(unsigned bits:{0u,1u,4u,5u}){p=guard;set(0x8013c0ad,action,1);set(0x8013c110,(action==0xfc?0x22u:(action==0xfd?0x32u:2u))|bits);check(cap(1));}
 for(unsigned action:{0xfbu,0xfcu,0xfdu}){p=guard;set(0x8013c0ad,action,1);set(0x8013c110,(action==0xfc?2u:0x22u));check(!cap(1));}
 for(unsigned action:{0xfeu,0xffu}){p=guard;set(0x8013c0ad,action,1);check(!cap(1));}
 p=guard;set(0x8013c0ad,0xfb,1);set(0x8013c110,0x13);check(!cap(1));p=guard;OrdinaryNumericContext c;auto q=proof();check(c.capture(p.data(),p.size(),3,2,2,q));check(c.matches(p.data(),p.size(),3,2,2,q));set(0x8013c0ad,0,1);check(!c.matches(p.data(),p.size(),3,2,2,proof()));
 std::cout<<"PASS "<<checks<<" focused pair/single action-specific boundaries; no guest execution\n";
}
