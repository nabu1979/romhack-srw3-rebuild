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
 linked();{OrdinaryNumericContext c;auto q=proof();check(c.capture(p.data(),p.size(),3,2,2,q));check(c.recipient_actor(0)==70&&c.recipient_raw(0)==rawbase+30*70&&c.recipient_actor(1)==63);check(c.matches(p.data(),p.size(),3,2,2,q));set(actors+16*70+1,77,1);check(!c.matches(p.data(),p.size(),3,2,2,q));}
 for(unsigned off:{0u,2u,4u,8u}){linked();OrdinaryNumericContext c;auto q=proof();check(c.capture(p.data(),p.size(),3,2,2,q));set(actors+16*8+off,0xff,1);check(!c.matches(p.data(),p.size(),3,2,2,q));}
 linked();{OrdinaryNumericContext c;auto q=proof();check(c.capture(p.data(),p.size(),3,2,2,q));set(rawbase+30*70+22,601);check(!c.matches(p.data(),p.size(),3,2,2,q));}
 linked();{OrdinaryNumericContext c;auto q=proof();check(c.capture(p.data(),p.size(),3,2,2,q));set(actors+16*71,1,1);set(actors+16*71+2,70,1);check(!c.matches(p.data(),p.size(),3,2,2,q));}
 linked();{OrdinaryNumericContext c;auto q=proof();check(c.capture(p.data(),p.size(),3,2,2,q));set(actors+16*71+1,88,1);check(c.matches(p.data(),p.size(),3,2,2,q));}
 for(unsigned target:{74u,254u}){linked();set(actors+16*8+8,target,1);check(!cap());}
 for(unsigned id:{8u,70u}){linked();if(id==8)set(actors+16*8+8,0xff,1);set(actors+16*id+4,4,4);set(actors+16*id+6,74,1);check(!cap());}
 linked();set(actors+16*70,0xff,1);check(!cap());
 linked();set(actors+16*70+2,74,1);check(!cap());
 linked();set(actors+16*70+2,21,1);check(!cap());
 linked();set(actors+16*63+8,70,1);check(!cap());
 linked();set(actors+16*8+8,63,1);check(!cap());
 linked();set(actors+16*70+8,8,1);check(!cap());
 linked();set(rawbase+30*70+22,0);check(!cap());
 linked();set(rawbase+30*70,408);check(!cap());
 linked();{OrdinaryNumericContext c;auto q=proof();check(c.capture(p.data(),p.size(),3,2,2,q));const unsigned e=0x8002145c+4*211;unsigned off=0;for(unsigned j=0;j<4;++j)off|=unsigned(p[e-0x80000000+j])<<(8*j);p[e+off+0x10-0x80000000]^=1;check(!c.matches(p.data(),p.size(),3,2,2,q));}
 linked();set(0x8002145c+4*211,0xfffffff0u,4);check(!cap());
 linked();set(0x8013c112,600);set(0x8013c110,0xb);check(!cap());
 linked();set(0x8013c112,0);check(!cap());
 linked();set(0x8013c110,0);set(0x8013c112,0);check(!cap());
 linked();set(0x8013c110,0x183);check(!cap());
 linked();set(0x8013c0ad,0xfc,1);set(0x8013c108,0);set(0x8013c10a,0);check(!cap());
 linked();set(actors+16*8+8,8,1);{OrdinaryNumericContext c;check(c.capture(p.data(),p.size(),3,2,2,proof())&&c.recipient_actor(0)==8);}
 auto redirected=[&](){linked();
  std::copy_n(p.data()+actors+16*8-0x80000000,16,p.data()+actors+16*71-0x80000000);set(actors+16*71+2,71,1);set(actors+16*71+8,0xff,1);
  std::copy_n(p.data()+rawbase+30*10-0x80000000,30,p.data()+rawbase+30*71-0x80000000);set(rawbase+30*71+22,650);set(actors+16*70+4,4,4);set(actors+16*70+6,71,1);
 };
 redirected();{OrdinaryNumericContext c;auto q=proof();check(c.capture(p.data(),p.size(),3,2,2,q)&&c.recipient_actor(0)==71&&c.recipient_raw(0)==rawbase+30*71);check(c.matches(p.data(),p.size(),3,2,2,q));set(actors+16*70+6,8,1);check(!c.matches(p.data(),p.size(),3,2,2,q));}
 redirected();{OrdinaryNumericContext c;auto q=proof();check(c.capture(p.data(),p.size(),3,2,2,q));set(rawbase+30*70+22,0);check(c.matches(p.data(),p.size(),3,2,2,q));} // intermediate raw not consumed
 redirected();set(actors+16*70+6,8,1);{OrdinaryNumericContext c;check(c.capture(p.data(),p.size(),3,2,2,proof())&&c.recipient_actor(0)==8);}
 redirected();set(actors+16*70+6,0xff,1);{OrdinaryNumericContext c;check(c.capture(p.data(),p.size(),3,2,2,proof())&&c.recipient_actor(0)==8);}
 redirected();set(actors+16*71+4,4,4);set(actors+16*71+6,8,1);check(cap()); // original commit recipient differs, positive bounds hold
 redirected();set(actors+16*70+6,63,1);check(!cap());
 redirected();set(actors+16*70+6,74,1);check(!cap());
 redirected();set(actors+16*70,0xff,1);check(!cap());
 redirected();{OrdinaryNumericContext c;auto q=proof();check(c.capture(p.data(),p.size(),3,2,2,q));set(actors+16*72,1,1);set(actors+16*72+2,71,1);check(!c.matches(p.data(),p.size(),3,2,2,q));}
 for(unsigned weapon_record:{0x800308e0u,0x80030616u}){linked();p[weapon_record+1-0x80000000]|=0x80;check(!cap());}
 linked();{OrdinaryNumericContext c;auto q=proof();check(c.capture(p.data(),p.size(),3,2,2,q));p[0x800308e1-0x80000000]|=0x80;check(!c.matches(p.data(),p.size(),3,2,2,q));}
 p=original;p[0x800308e1-0x80000000]|=0x80;check(cap()); // no-link direction remains proved by original flags400 exclusion
 // New positive/nonlethal mismatch contract, synthetic host memory only.
 auto mismatch=[&](){linked();set(actors+16*8+8,0xff,1);set(actors+16*8+4,4,4);set(actors+16*8+6,70,1);};
 mismatch();{OrdinaryNumericContext c;auto q=proof();check(c.capture(p.data(),p.size(),3,2,2,q));check(c.recipient_actor(0)==70&&c.recipient_raw(0)==rawbase+30*70);check(c.matches(p.data(),p.size(),3,2,2,q));set(rawbase+30*10+22,899);check(!c.matches(p.data(),p.size(),3,2,2,q));}
 for(unsigned hp:{0u,270u,271u}){mismatch();set(rawbase+30*10+22,hp);check(!cap());mismatch();set(rawbase+30*70+22,hp);check(!cap());}
 mismatch();set(rawbase+30*10+22,272);set(rawbase+30*70+22,272);check(cap());
 mismatch();set(actors+16*70+4,4,4);set(actors+16*70+6,71,1);check(!cap()); // no recursive commit chain
 mismatch();set(actors+16*8+6,63,1);check(!cap()); // other side's actor
 mismatch();set(actors+16*70+2,10,1);check(!cap()); // different actors share raw
 mismatch();set(actors+16*71,1,1);set(actors+16*71+2,10,1);check(!cap()); // third-party aliases calc/original raw
 mismatch();{OrdinaryNumericContext c;auto q=proof();check(c.capture(p.data(),p.size(),3,2,2,q));set(actors+16*71,1,1);set(actors+16*71+2,70,1);check(!c.matches(p.data(),p.size(),3,2,2,q));}
 for(unsigned record:{0x800308e0u,0x80030616u}){mismatch();p[record+1-0x80000000]|=0x80;check(!cap());}
 mismatch();set(0x8013c110,0xb);set(0x8013c112,600);check(!cap()); // no lethal expansion
 mismatch();set(0x8013c112,0);check(!cap()); // no zero expansion
 mismatch();set(0x8013c110,0x403);check(!cap()); // no recovery expansion
 std::cout<<"PASS "<<checks<<" focused recipient calculation/commit checks\n";
}
