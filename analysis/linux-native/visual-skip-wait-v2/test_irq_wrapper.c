#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <setjmp.h>
typedef struct CPUState { unsigned token; } CPUState;
static uint32_t s_compiled_interrupt_resume_pc,g_psx_cyc_batch;
static uint32_t *g_psx_cyc_local_acc;
static unsigned checks,calls;static int origins[16],nested,jump_out;
static jmp_buf escape;
void psx_check_interrupts(CPUState*);
static void srw_check_interrupts_impl(CPUState* cpu,int origin){
    (void)cpu;origins[calls++]=origin;
    if(nested){nested=0;psx_check_interrupts(cpu);}
    if(jump_out){jump_out=0;longjmp(escape,1);}
}
#include "native_irq.inc"
static void check(int ok){++checks;if(!ok){fputs("FAIL local native IRQ authority\n",stderr);exit(1);}}
int main(void){CPUState cpu={1};
 s_compiled_interrupt_resume_pc=123;srw_visual_wait_check_native(&cpu,0x800FD010u);
 check(calls==1&&origins[0]==1&&s_compiled_interrupt_resume_pc==123);
 nested=1;srw_visual_wait_check_native(&cpu,0x800FD058u);
 check(calls==3&&origins[1]==1&&origins[2]==0&&s_compiled_interrupt_resume_pc==123);
 srw_visual_wait_check_native(&cpu,0x800FD030u);check(origins[3]==0);
 g_psx_cyc_batch=1;srw_visual_wait_check_native(&cpu,0x800FD010u);check(origins[4]==0);g_psx_cyc_batch=0;
 uint32_t pending=0;g_psx_cyc_local_acc=&pending;srw_visual_wait_check_native(&cpu,0x800FD010u);check(origins[5]==0);g_psx_cyc_local_acc=0;
 if(!setjmp(escape)){jump_out=1;srw_visual_wait_check_native(&cpu,0x800FD010u);abort();}
 psx_check_interrupts(&cpu);check(calls==8&&origins[6]==1&&origins[7]==0);
 printf("PASS %u checks; nested and longjmp paths cannot inherit native authority\n",checks);
 return 0;
}
