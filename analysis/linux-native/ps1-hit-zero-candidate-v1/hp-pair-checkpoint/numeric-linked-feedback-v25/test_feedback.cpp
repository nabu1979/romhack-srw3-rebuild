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
 // Synthetic host memory only; never imported into gameplay or claimed as live link evidence.
 const unsigned actors=0x8019a218,rawbase=0x8019ac28;
 auto linked=[&](){p=original;for(unsigned a=0;a<74;++a)if(a!=63&&a!=8)set(actors+16*a,0xff,1);
  std::copy_n(p.data()+actors+16*8-0x80000000,16,p.data()+actors+16*70-0x80000000);set(actors+16*70+2,70,1);set(actors+16*70+8,0xff,1);
  std::copy_n(p.data()+rawbase+30*10-0x80000000,30,p.data()+rawbase+30*70-0x80000000);set(rawbase+30*70+22,600);set(actors+16*8+8,70,1);
 };
 linked();{OrdinaryNumericContext c;auto q=proof();check(c.capture(p.data(),p.size(),3,2,2,q));check(c.recipient_actor(0)==70&&c.feedback_actor(0)==70&&c.feedback_raw(0)==rawbase+30*70);}
 for(unsigned miss:{0u,1u}){linked();set(0x8013c110,miss);set(0x8013c112,0);OrdinaryNumericContext c;auto q=proof();const auto before=p;check(c.capture(p.data(),p.size(),3,2,2,q));check(c.display_mask()==2&&c.zero_mask()==0&&c.matches(p.data(),p.size(),3,2,2,q));check(p==before);}
 linked();set(0x8013c110,1);set(0x8013c112,0);set(0x8013c108,0);set(0x8013c10a,0);{OrdinaryNumericContext c;check(c.capture(p.data(),p.size(),3,2,2,proof())&&c.display_mask()==0&&c.zero_mask()==0);}
 for(unsigned flags:{2u,3u,6u,7u}){linked();set(0x8013c110,flags);set(0x8013c112,0);OrdinaryNumericContext c;auto q=proof();check(c.capture(p.data(),p.size(),3,2,2,q));check(c.display_mask()==3&&c.zero_mask()==1&&c.recipient_actor(0)==70&&c.feedback_actor(0)==8&&c.feedback_raw(0)==rawbase+30*10);check(c.matches(p.data(),p.size(),3,2,2,q));set(actors+16*8+1,77,1);check(!c.matches(p.data(),p.size(),3,2,2,q));}
 linked();set(0x8013c112,0);set(0x8013c10a,0);{OrdinaryNumericContext c;check(c.capture(p.data(),p.size(),3,2,2,proof())&&c.zero_mask()==3&&c.feedback_actor(0)==8&&c.feedback_actor(1)==63);}
 linked();set(0x8013c112,0);{OrdinaryNumericContext c;auto q=proof();check(c.capture(p.data(),p.size(),3,2,2,q));set(rawbase+30*70+22,599);check(!c.matches(p.data(),p.size(),3,2,2,q));}
 for(unsigned flags:{4u,5u,0xbu,0x23u,0x43u,0x183u,0x403u}){linked();set(0x8013c110,flags);set(0x8013c112,0);check(!cap());}
 linked();set(0x8013c110,1);check(!cap());
 for(unsigned record:{0x800308e0u,0x80030616u}){linked();set(0x8013c112,0);p[record+1-0x80000000]|=0x80;check(!cap());}
 p=original;set(0x8013c112,0);{OrdinaryNumericContext c;check(c.capture(p.data(),p.size(),3,2,2,proof())&&c.feedback_actor(0)==8&&c.recipient_actor(0)==8);}
 std::cout<<"PASS "<<checks<<" focused linked feedback checks\n";
}
