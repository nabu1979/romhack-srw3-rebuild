#include "profile_admission.h"
#include <cstdio>
#include <cstdlib>
using namespace srw3::map_presentation;
static void ck(bool v){if(!v)std::abort();}
int main(){
 ResultProfile p{{1,2},{3,6},{336,489},{900,800}};
 ck(admit_profile(p).profile==Profile::pair&&admit_profile(p).zero_mask==0);
 p.damage[0]=0;ck(admit_profile(p).profile==Profile::unsupported);ck(admit_profile(p,true).zero_mask==1&&admit_profile(p,true).sides==2);
 p.damage[1]=0;ck(admit_profile(p,true).zero_mask==3);
 for(unsigned side=0;side<2;++side){auto q=p;q.flags[side]&=~2u;ck(admit_profile(q,true).profile==Profile::unsupported);}
 for(unsigned f:{0u,1u,0x82u,0x182u,0x42u,0x22u}){auto q=p;q.flags[1]=f;ck(admit_profile(q,true).profile==Profile::unsupported);}
 for(unsigned a:{0u,0xfbu,0xfcu,0xfdu}){auto q=p;q.actions[1]=a;ck(admit_profile(q,true).profile==Profile::unsupported);}
 for(unsigned i=0;i<2;++i){auto q=p;q.hp[i]=0;ck(admit_profile(q,true).profile==Profile::unsupported);q=p;q.damage[i]=q.hp[i];ck(admit_profile(q,true).profile==Profile::unsupported);}
 ResultProfile g{{1,0xfc},{0x23,0},{168,0},{900,800}};ck(admit_profile(g).profile==Profile::guard&&admit_profile(g).sides==1&&admit_profile(g).zero_mask==0);g.damage[0]=0;ck(admit_profile(g,true).profile==Profile::unsupported);
 ResultProfile l{{3,0xfb},{0x0a,0},{474,0},{474,900}};ck(admit_profile(l).profile==Profile::lethal&&admit_profile(l).sides==1);l.flags[1]=2;ck(admit_profile(l,true).profile==Profile::unsupported);
 // Bounded exhaustive parity with the old positive-profile conditions. Zero
 // readiness is deliberately false, so introducing the classifier cannot
 // silently enable a new class in the existing bridge.
 unsigned checks=0;
 for(unsigned action:{2u,0xfbu,0xfcu,0xfdu})for(unsigned first:{1u,3u})
 for(unsigned f0=0;f0<512;++f0)for(unsigned f1:{0u,1u,2u,3u,6u,0x82u,0x182u})
 for(unsigned d0:{0u,1u,99u,100u,101u})for(unsigned d1:{0u,1u,99u,100u,101u}){
  ResultProfile q{{static_cast<std::uint16_t>(first),static_cast<std::uint16_t>(action)},
   {static_cast<std::uint16_t>(f0),static_cast<std::uint16_t>(f1)},
   {static_cast<std::uint16_t>(d0),static_cast<std::uint16_t>(d1)},{100,100}};
  const bool old_pair=first==1&&action==2&&f0==3&&(f1==2||f1==6)&&d0&&d1&&d0<100&&d1<100;
  const bool old_lethal=first==3&&action==0xfb&&f0==0x0a&&f1==0&&d1==0&&d0==100;
  const bool old_guard=first==1&&action==0xfc&&f0==0x23&&f1==0&&d1==0&&d0&&d0<100;
  ck((admit_profile(q).profile!=Profile::unsupported)==(old_pair||old_lethal||old_guard));++checks;
 }
 std::printf("PASS %u bounded old-profile parity cases\n",checks);
 std::puts("PASS pure profile admission: hit-zero needs explicit readiness; miss/absent/special remain unsupported");
}
