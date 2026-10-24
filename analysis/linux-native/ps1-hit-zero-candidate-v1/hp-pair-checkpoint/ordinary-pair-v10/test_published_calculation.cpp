// Small accessor boundary tests reuse existing synthetic Fixture, not game data.
#include "native_binding.h"
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wreturn-type"
#define main existing_binding_suite_not_run
#include "../lethal-defense-v8/test_binding.cpp"
#undef main
#pragma GCC diagnostic pop
int main(){
 for(bool player:{false,true}){
  Fixture f(player);check(!f.owner.published_calculation(f.f()).valid,"no owner invalid");
  f.release();check(f.press(),"fresh confirmed owner setup");
  check(!f.owner.published_calculation(f.f()).valid,"unconfirmed invalid");f.confirm_input();
  check(!f.owner.published_calculation(f.f()).valid,"uncalculated invalid");f.calculate();
  check(!f.owner.published_calculation(f.f()).valid,"await test excluded");f.predicate();
  auto receipt=f.owner.published_calculation(f.f());check(receipt.valid,"testing publication available");
  check(receipt.memory_owner==f.ram.data()&&receipt.occurrence&&receipt.confirmed&&receipt.calculation,"receipt provenance exposed");
  const auto before=f.ram;const auto counters=f.owner.counters();
  auto frame=f.f();frame.epoch++;check(!f.owner.published_calculation(frame).valid,"old epoch invalid");
  frame=f.f();frame.proof.fixed_tables=false;check(!f.owner.published_calculation(frame).valid,"missing source proof invalid");
  frame=f.f();frame.memory={};check(!f.owner.published_calculation(frame).valid,"missing memory invalid");
  frame=f.f();frame.proof.live=LiveScript::not_checked;check(!f.owner.published_calculation(frame).valid,"unchecked script invalid");
  for(unsigned i=0;i<16;++i){const auto value=f.read(0x8013c108+i,1);f.put(0x8013c108+i,value^1,1);check(!f.owner.published_calculation(f.f()).valid,"changed publication byte invalid");f.put(0x8013c108+i,value,1);}
  check(f.ram==before&&f.owner.counters()==counters,"accessor failures leave owner and RAM unchanged");
  check(f.choose(),"choose candidate");check(f.owner.published_calculation(f.f()).valid,"selected publication");f.join();
  check(f.owner.published_calculation(f.f()).valid,"shared continuation publication");f.commit();
  check(!f.owner.published_calculation(f.f()).valid,"postcommit publication invalid");
 }
 {Fixture f(true);f.release();check(f.press(),"original route owner");f.confirm_input();f.calculate();f.predicate();check(!f.owner.branch(f.f(),false)&&f.owner.branch_status().original_decision,"original route preserves predicate");check(!f.owner.published_calculation(f.f()).valid,"original selected invalid");}
 {Fixture f(true);f.release();check(f.press(),"cancel owner");f.confirm_input();f.calculate();f.predicate();f.owner.cancel();check(!f.owner.published_calculation(f.f()).valid,"cancel invalid");}
 std::printf("PASS %u focused accessor and fixture assertions; synthetic O2, no guest execution\n",checks);
}
