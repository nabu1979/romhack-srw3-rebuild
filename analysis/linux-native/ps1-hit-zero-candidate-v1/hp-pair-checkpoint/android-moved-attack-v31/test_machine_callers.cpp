#include "no_animation.h"
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wreturn-type"
#define main original_suite_not_run
#include "../b9-continuation-v5/test_no_animation.cpp"
#undef main
#pragma GCC diagnostic pop
int main(){
 for(unsigned a:{0x80011375u,0x8001128du,0x8001128cu,0x80011376u,0x80012000u}){
  Fixture f;f.receipt.prefix[0]=a;f.view.prefix=f.receipt.prefix;
  check(f.machine.begin(f.receipt)==(a==0x80011375u||a==0x8001128du),"Machine same finite caller set");
 }
 for(unsigned depth:{0u,2u,6u}){Fixture f;f.receipt.prefix[0]=0x8001128du;f.receipt.base_depth=depth;check(!f.machine.begin(f.receipt),"moved caller does not authorize other depths");}
 std::printf("PASS %u focused Machine caller assertions\n",checks);
}
