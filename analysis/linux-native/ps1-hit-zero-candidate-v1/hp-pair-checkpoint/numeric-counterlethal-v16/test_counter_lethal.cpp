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
 for(unsigned action:{0xfbu,0xfcu,0xfdu})for(unsigned bits:{0u,1u,4u,5u}){
  p=original;set(0x8013c0ad,action,1);set(0x8013c108,0);set(0x8013c10a,0);set(0x8013c110,(action==0xfc?0x2au:(action==0xfd?0x3au:0xau))|bits);set(0x8013c112,900);
  OrdinaryNumericContext c;check(c.capture(p.data(),p.size(),3,2,2,proof())&&c.admit().profile==Profile::lethal&&c.display_mask()==1&&c.zero_mask()==0);
 }
 auto lethal=p;
 for(unsigned hp:{0u,899u,901u}){p=lethal;set(0x8013c112,hp);check(!cap(1));}
 p=lethal;set(0x8013c10a,1);check(!cap(1));
 p=lethal;set(0x8013c110,0x33);check(!cap(1));
 p=original;set(0x8013c112,900);check(!cap(2));
 p=original;set(0x8013c110,0x0b);set(0x8013c112,900);check(!cap(2)); // primary lethal with executed counter not yet allowed
 for(unsigned bits:{0u,1u,4u,5u}){p=original;set(0x8013c108,0xau|bits);set(0x8013c10a,800);check(cap(2));}
 p=original;set(0x8013c108,0xa);set(0x8013c10a,800);auto counter=p;
 for(unsigned damage:{0u,799u,801u}){p=counter;set(0x8013c10a,damage);check(!cap(2));}
 p=counter;set(0x8013c110,0xb);set(0x8013c112,900);check(!cap(2));
 p=counter;set(0x8013c110,1);set(0x8013c112,0);check(cap(2));
 p=counter;set(0x8013c110,3);set(0x8013c112,0);check(cap(2));
 std::cout<<"PASS "<<checks<<" focused single-lethal/outcome boundaries; no guest execution\n";
}
