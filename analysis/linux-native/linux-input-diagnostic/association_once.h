// SPDX-License-Identifier: MIT
// Explicitly approved single-shot Linux diagnostic. Host reads only.
// Does not install callbacks, call guest helpers, write guest state or execute Redux.
#include <stdio.h>
extern unsigned char *memory_get_ram_ptr(void);
static unsigned srw_diag_u(const unsigned char *r, unsigned a, unsigned n) {
 unsigned p=a&0x1fffffffU,v=0;
 if(p>0x200000U-n)return 0xffffffffU;
 for(unsigned k=0;k<n;k++)v|=(unsigned)r[p+k]<<(8*k);
 return v;
}
static void srw_association_once(CPUState *cpu) {
 static int done;
 if(done)return;
 done=1;
 const unsigned char *r=memory_get_ram_ptr();
 const unsigned sp=cpu->gpr[29];
 fprintf(stderr,"SRW_ASSOC_ONCE caller=800949F8 a0=%08x a1=%08x i=%u j=%u sp=%08x\n",
 cpu->gpr[4],cpu->gpr[5],cpu->gpr[6],cpu->gpr[7],sp);
 unsigned units=srw_diag_u(r,0x8013bd28U,4),robots=srw_diag_u(r,0x8013bd34U,4),pilots=srw_diag_u(r,0x8013bd38U,4);
 for(unsigned side=0;side<2;side++){
 unsigned slot=srw_diag_u(r,0x8013bffcU+side,1);
 unsigned wslot=srw_diag_u(r,0x8013c0acU+side,1);
 if(slot>=128){fprintf(stderr,"SRW_ASSOC side=%u invalid_slot=%u\n",side,slot);continue;}
 unsigned u=units+slot*16U,row=srw_diag_u(r,u+2,1),rob=robots+row*30U;
 unsigned prow=srw_diag_u(r,rob+16,1),pilot=pilots+prow*12U;
 fprintf(stderr,"SRW_ASSOC side=%u slot=%u xy=%u,%u unit_flags=%08x linked=%u robot_row=%u robot_id=%u pilot_row=%u pilot_id=%u level=%u morale=%u weapon_slot=%u\n",
 side,slot,srw_diag_u(r,u,1),srw_diag_u(r,u+1,1),srw_diag_u(r,u,4),srw_diag_u(r,u+8,1),row,srw_diag_u(r,rob,2),prow,srw_diag_u(r,pilot,2),srw_diag_u(r,pilot+2,1),srw_diag_u(r,pilot+9,1),wslot);
 }
 for(unsigned k=0;k<5;k++)fprintf(stderr,"SRW_ASSOC stack_arg%u=%08x\n",k+4,srw_diag_u(r,sp+16+k*4,4));
 for(unsigned actor=0;actor<2;actor++){
 unsigned rob=srw_diag_u(r,sp+16+actor*8,4);
 unsigned side=actor?cpu->gpr[7]:cpu->gpr[6];
 if(side<2){unsigned wslot=srw_diag_u(r,0x8013c0acU+side,1);
 if(wslot<16)fprintf(stderr,"SRW_ASSOC effective_actor=%u side=%u weapon_id=%u power=%u\n",actor,side,srw_diag_u(r,rob+44+wslot*20,2),srw_diag_u(r,rob+48+wslot*20,2));}
 }
 fflush(stderr);
}
