#include "ordinary_pair_context.h"
#include <fstream>
#include <algorithm>
#include <vector>
#include <iostream>
#include <cstdlib>
using namespace srw3::map_presentation;
using srw3::native_binding::PublishedCalculation;
static unsigned checks;
void check(bool v){++checks;if(!v){std::cerr<<"FAIL "<<checks<<'\n';std::exit(1);}}
int main(int argc,char**argv){check(argc==2);std::ifstream f(argv[1],std::ios::binary);std::vector<unsigned char> original((std::istreambuf_iterator<char>(f)),{});check(original.size()==0x200000);auto p=original;
 auto set=[&](unsigned a,unsigned v,unsigned n=2){for(unsigned i=0;i<n;++i)p[a-0x80000000+i]=(v>>(8*i))&255;};
 auto proof=[&](){PublishedCalculation q{};q.valid=true;q.memory_owner=p.data();q.epoch=3;q.root=7;q.token=2;q.confirmed=2;q.calculation=2;q.occurrence=9;std::copy_n(p.data()+0x13c108,16,q.publication.data());return q;};
 auto capture=[&](){OrdinaryPairContext c;return c.capture(p.data(),p.size(),3,2,2,proof());};
 check(capture());set(0x8013c110,7);check(capture());set(0x8013c108,6);check(capture());
 for(unsigned flags:{0u,1u,8u,0x23u,0x2bu,0xffffu}){p=original;set(0x8013c110,flags);check(!capture());}
 p=original;set(0x8013c112,0);check(!capture());p=original;set(0x8013c112,900);check(!capture());
 for(unsigned action:{0xfbu,0xfcu,0xfdu,0xfeu,0xffu}){p=original;set(0x8013c0ad,action,1);check(!capture());}
 p=original;set(0x8013bffd,63,1);check(!capture());p=original;set(0x8013bd34,0xffffffff,4);check(!capture());
 p=original;OrdinaryPairContext c;auto q=proof();check(c.capture(p.data(),p.size(),3,2,2,q));check(c.matches(p.data(),p.size(),3,2,2,q));auto bad=q;bad.occurrence++;check(!c.matches(p.data(),p.size(),3,2,2,bad));bad=q;bad.token++;check(!c.matches(p.data(),p.size(),3,2,2,bad));bad=q;bad.valid=false;check(!c.matches(p.data(),p.size(),3,2,2,bad));set(0x8013c112,272);check(!c.matches(p.data(),p.size(),3,2,2,proof()));
 p=original;check(c.capture(p.data(),p.size(),3,2,2,proof()));set(0x8002bd58,0xffffffff,4);check(!c.matches(p.data(),p.size(),3,2,2,proof()));
 p=original;OrdinarySlot slot;check(resolve_ordinary_slot(p.data(),p.size(),224,1,slot)&&slot.weapon==825);check(resolve_ordinary_slot(p.data(),p.size(),211,1,slot)&&slot.weapon==783);check(resolve_ordinary_slot(p.data(),p.size(),211,0,slot)&&slot.weapon==782);check(resolve_ordinary_slot(p.data(),p.size(),211,2,slot)&&slot.weapon==784);check(!resolve_ordinary_slot(p.data(),p.size(),211,3,slot));check(!resolve_ordinary_slot(p.data(),p.size(),65535,1,slot));
 check(p==original);std::cout<<"PASS "<<checks<<" focused ordinary-pair checks; no game writes\n";
}
