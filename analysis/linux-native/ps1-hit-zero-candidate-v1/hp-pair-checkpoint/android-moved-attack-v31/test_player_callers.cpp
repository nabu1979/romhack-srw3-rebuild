#include <array>
#include <cstdint>
#include <cstddef>
#define private public
#include "native_binding.h"
#undef private
#include "binding_fixture.h"
static void battle(Fixture& f){
 f.release();check(f.press(),"eligible caller Square accepted");f.confirm_input();f.calculate();
 check(f.owner.counters()[calculation]>0,"Machine accepts exact player caller");
 f.predicate();check(f.choose(),"branch");f.join();f.commit();f.outer_exit();
 check(f.owner.token_failure()==Failure::none,"normal shared/commit/outer return");
 check(f.owner.input_status().phase==srw3::ps1_input::Phase::await_next_prompt,"await independently authenticated next prompt");
}
int main(){
 for(unsigned first:{0x80011375u,0x8001128du})for(unsigned second:{0x80011375u,0x8001128du}){
  Fixture f(true,first);battle(f);check(f.owner.counters()[commit_complete]==1&&f.owner.counters()[completed]==1,"first completed once");
  check(f.owner.input_status().token.prefix[0]==first,"exact caller sealed in terminal token");
  // Intervening non-battle 52 callback cannot consume terminal receipt or Square.
  f.dispatch(0x80012001,0x52,0);f.packet(0x80,0x80);f.callback();check(!f.allow(),"menu Square cannot start");f.ret(0x5007);
  check(f.owner.input_status().phase==srw3::ps1_input::Phase::await_next_prompt,"menu keeps completion receipt");
  f.put(0x8013bf98,1);f.put(0x80150d08,second);
  battle(f);check(f.owner.counters()[commit_complete]==2&&f.owner.counters()[completed]==2,"next normal/moved battle complete once");
  check(f.owner.counters()[sequence_reject]==0,"no sequence relaxation required");
 }
 {Fixture f(false);battle(f);check(f.owner.counters()[completed]==1,"enemy route unchanged");}
 for(unsigned bad:{0x8001128cu,0x8001128eu,0x80011374u,0x80011376u,0x80012000u}){
  Fixture f(true,bad);f.release();check(!f.press(),"unlisted caller rejected at Input");
  check(f.owner.counters()[input_accept]==0&&f.owner.counters()[calculation]==0,"no unauthorized calculation");
 }
 for(unsigned a:{0x80011375u,0x8001128du}){
  Fixture f(true,a);f.release();check(f.press(),"seal setup");f.confirm_input();f.put(0x80150d08,a==0x80011375u?0x8001128du:0x80011375u);f.calculate();
  check(f.owner.counters()[sequence_reject]>0&&f.owner.input_status().locked,"even allowed caller cannot replace active sealed prefix");
 }
 for(unsigned a:{0x80011375u,0x8001128du,0x80012000u}){
  Fixture f(true,a);f.prompt();const auto obs=f.owner.observe_prompt(f.f(),0x8006b608);
  check(bool(obs.player_fail&(1u<<5))==(a==0x80012000u),"diagnostic mask uses identical two-caller contract");
 }
 std::printf("PASS %u focused two-caller lifecycle assertions\n",checks);
}
