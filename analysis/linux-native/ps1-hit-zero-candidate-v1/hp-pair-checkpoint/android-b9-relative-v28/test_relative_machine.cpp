#include "no_animation.h"
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wreturn-type"
#define main existing_machine_suite_not_run
#include "../b9-continuation-v5/test_no_animation.cpp"
#undef main
#pragma GCC diagnostic pop
int main(){
 for(bool player:{true,false})for(unsigned fault=0;fault<6;++fault){
  Fixture f;
  if(!player){f.receipt.route=InputRoute::enemy_51;f.receipt.base_depth=6;f.receipt.prefix={{0x80010101,0x80020202,0x80030303,0x80040404,0x80050505,0x800173b1}};f.view.prefix=f.receipt.prefix;f.view.depth=6;f.receipt.confirmation_return=0x5002;f.receipt.choice_occurrence=13;f.receipt.choice_return=0x5001;}
  f.select();f.join();f.call(0x80016519,0x52,0,0x8006b608,0x8006b64c);f.view.depth=f.receipt.base_depth+4;f.view.return_slot=0x80011e6e;
  ContinuationProof proof{true,DialogueSite::withdrawal_16519};
  if(fault==1)proof.dialogue=DialogueSite::none;
  if(fault==2)++f.view.depth;
  if(fault==3)++f.view.return_slot;
  if(fault==4)proof.verified=false;
  if(fault==5)++f.view.operand;
  check(f.machine.dispatch(f.view,proof)==(fault==0),"only exact base-relative dialogue admitted");
  if(!fault){f.return_state(0x500f);check(f.returned(),"dialogue retains exact return proof");}
 }
 for(unsigned base:{0u,2u,3u,4u,5u,7u}){Fixture f;f.receipt.base_depth=base;check(!f.machine.begin(f.receipt),"unknown base rejected");}
 std::printf("PASS %u focused relative Machine assertions\n",checks);
}
