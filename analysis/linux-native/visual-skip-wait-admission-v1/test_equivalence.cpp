#include "wait_plan.h"
#include "old_plan.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <type_traits>
namespace n=srw3::visual_wait;
namespace o=srw3::visual_wait_old;
unsigned checks=0;
void check(bool good){++checks;if(!good){std::fputs("FAIL planner decision-only equivalence\n",stderr);std::exit(1);}}
struct Pair {
 n::Planner current;o::Planner old;
 n::Decision observe(const n::Observation& value){
  static_assert(sizeof(o::Observation)==sizeof(n::Observation));
  static_assert(std::is_trivially_copyable<o::Observation>::value);
  o::Observation ov;std::memcpy(static_cast<void*>(&ov),&value,sizeof ov);
  const auto a=old.observe(ov);n::Decision d=n::Decision::count;const auto b=current.observe(value,&d);
  check(a.scope==b.scope&&a.cycle==b.cycle&&a.stores==b.stores&&a.timeout_address==b.timeout_address&&
        a.old_timeout==b.old_timeout&&a.iterations==b.iterations&&a.cycles==b.cycles);
  check(d!=n::Decision::count);return d;
 }
};
n::Observation initial(){n::Observation v;v.scope=1;v.conditions=n::all_conditions;v.pc=n::anchor;v.distance=700;
 v.cycle=100;v.timeout_address=0x801ff010;v.timeout=10000;v.vsync=10;v.cpu.gpr[2]=1;v.cpu.gpr[3]=0xffffffff;
 v.cpu.gpr[4]=11;v.cpu.gpr[29]=0x801ff000;v.cpu.read_fudge=v.cpu.ld_which=32;return v;}
int main(){
 for(unsigned mode=0;mode<24;++mode){Pair p;auto v=initial();check(p.observe(v)==n::Decision::anchor_armed);
  for(unsigned i=0;i<32;++i){v.pc=n::inner;v.cycle+=15;--v.timeout;++v.stores;v.cpu.gpr[2]=v.timeout;
   p.observe(v);if(mode==1)check(p.observe(v)==n::Decision::bad_inner);
   v.pc=n::anchor;v.cycle+=15;v.cpu.gpr[2]=1;
   const auto save=v;
   switch(mode){case 2:v.scope+=i;break;case 3:v.conditions=0;break;case 4:v.distance=0;break;case 5:v.pc=0;break;
   case 6:++v.timeout;break;case 7:++v.mmio;break;case 8:++v.stores;break;case 9:v.cpu.gpr[5]=i;break;
   case 10:++v.cpu.read_absorb[2];break;case 11:v.cpu.gpr[2]=0;break;case 12:v.vsync=11;break;
   case 13:v.distance=30;break;case 14:v.timeout=1;break;case 15:v.cycle+=300;break;case 16:v.cpu.ld_which=33;break;
   case 17:v.cpu.gte_done++;break;case 18:v.cpu.muldiv_done++;break;case 19:v.cpu.hi++;break;
   case 20:v.cpu.read_fudge=0;break;case 21:v.timeout_address+=4;break;case 22:v.cycle=UINT64_MAX-1;break;
   case 23:v.stores=UINT64_MAX;break;default:break;}
   p.observe(v);v=save;
  }
 }
 // Reproduce native CPS edge + dispatcher duplicate check; no guard is changed.
 {Pair p;auto v=initial();p.observe(v);unsigned applications=0;
  for(unsigned i=0;i<12;++i){v.pc=n::inner;v.cycle+=15;--v.timeout;++v.stores;v.cpu.gpr[2]=v.timeout;
   p.observe(v);check(p.observe(v)==n::Decision::bad_inner);v.pc=n::anchor;v.cycle+=15;v.cpu.gpr[2]=1;
   applications+=p.observe(v)==n::Decision::ready;p.observe(v);}
  check(applications==0);
 }
 std::printf("PASS %u checks; unchanged planner and duplicate-boundary reproduction\n",checks);
}
