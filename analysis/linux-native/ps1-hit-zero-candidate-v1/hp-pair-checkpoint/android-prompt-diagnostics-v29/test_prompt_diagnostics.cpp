#include <array>
#include <cstddef>
#include <cstdint>
#define private public
#include "native_binding.h"
#undef private
#include "native_notifications.h"
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wreturn-type"
#define main retained_terminal_tests_main
#include "terminal_fixture.h"
#undef main
#pragma GCC diagnostic pop
using namespace srw3::native_binding;
void profile(Fixture& f,Profile p){
 f.profile=p;f.put(0x8013c12c,p==Profile::player52?10:11,1);f.put(0x8013bf98,p==Profile::player52?1:6);
 for(unsigned i=0;i<6;++i)f.put(0x80150d08+4*i,p==Profile::player52?(i?0:0x80011375):(i==5?0x800173b1:0x80011100+4*i));
}
int main(){
 setenv("PSX_SRW_NATIVE_SKIP_AUDIT","1",1);
 for(auto old:{Profile::player52,Profile::enemy51})for(auto next:{Profile::player52,Profile::enemy51}){
  Fixture f(old);terminal(f);
  // Common 52 menu callback: must neither consume completion nor authorize input.
  f.put(0x80012000,0x52,1);f.put(0x80012001,0,1);f.dispatch(0x80012001,0x52,0x8006b608);
  f.publish(f.packet(0x80,0x80));f.profile=Profile::player52;f.callback_frame();check(!f.allow(),"menu Square rejected");
  check(f.adapter.snapshot().phase==Phase::await_next_prompt&&f.adapter.exited(),"menu Square retains terminal proof");f.ret(0x5007);
  profile(f,next);f.release();check(f.press(),"real later prompt plus release rearms across profiles");f.finish_input();
 }
 for(unsigned variant=0;variant<4;++variant){
  Fixture f(Profile::player52);terminal(f);profile(f,Profile::player52);
  const unsigned a=variant==1?0x80012001:0x80011dcb;
  f.put(a-1,0x52,1);f.put(a,0,1);f.put(0x8013bf78,a);f.put(0x8013bf7c,0x52);
  if(variant==2)f.put(0x80156172,1,1);
  f.g[29]=Fixture::sp;f.g[31]=0x80069af4;f.g[2]=0x8006b608;
  Binding& b=f.binding;b.epoch_=1;b.root_=1;b.occurrence_=f.occurrence;
  Proof p{true,true,true,true,Failure::none,variant==3?LiveScript::external:LiveScript::pinned};
  Frame frame{f.g.data(),{f.ram.data(),f.ram.size()},1,p};
  const auto bytes=f.ram;const auto counts=b.counters();
  b.note(frame,SRW_VISUAL_VM_DISPATCH,0x8006b608,0);
  auto obs=b.last_prompt_observation_;
  check(obs.valid,"dispatch captured");
  if(variant==0){check(obs.forwarded&&obs.player_fail==0,"real prompt recognized forwarded");check(!b.input_status().locked&&b.input_status().phase==Phase::prompt,"genuine prompt rearms");}
  if(variant==1){check(obs.player_fail&1,"nonprompt operand distinguished");check(b.input_status().phase==Phase::await_next_prompt,"nonprompt unchanged");}
  if(variant==2){check(obs.player_fail==(1u<<8),"menu closed predicate isolated");check(b.input_status().phase==Phase::await_next_prompt,"bad menu unchanged");}
  if(variant==3){check(!obs.forwarded&&obs.player_fail==0,"provenance gate distinct from valid prompt identity");check(b.input_status().phase==Phase::await_next_prompt,"external not forwarded");}
  const auto state=b.input_status();const auto after=b.counters();
  f.put(0x801557e4,0x80,2);f.put(0x801557f4,0x80,2);const auto edgebytes=f.ram;
  b.diagnose_prompt_square(frame,false,true);b.diagnose_prompt_square(frame,false,true);
  check(b.input_status().phase==state.phase&&b.input_status().locked==state.locked&&b.counters()==after&&f.ram==edgebytes,"diagnostic preserves authorization and guest");
  (void)bytes;(void)counts;
 }
 // Audit disabled: even diagnostic snapshot storage is inert.
 unsetenv("PSX_SRW_NATIVE_SKIP_AUDIT");{Binding b;Frame f{};b.diagnose_prompt_dispatch(f,0);check(!b.last_prompt_observation_.valid,"audit off inert");}
 std::printf("PASS %u focused prompt diagnostics and lifecycle assertions\n",checks);
}
