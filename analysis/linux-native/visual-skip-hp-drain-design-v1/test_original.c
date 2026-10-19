/* Synthetic-memory tests of the separately supplied, untouched original leaf.
   This is not a runtime adapter or a game-session observer. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <setjmp.h>
#define CHECK(x) do { if(!(x)){fprintf(stderr,"pure check failed at line %d\n",__LINE__);exit(1);} } while(0)
#define PSX_NO_DEBUG_TOOLS 1
#define PSX_ENABLE_BLOCK_CYCLES 1
#define PGXP_ALU(...) ((void)0)
#define PGXP_LOAD(...) ((void)0)
#define PGXP_STORE(...) ((void)0)
typedef struct CPUState {uint32_t gpr[32],pc,hi,lo;void (*write_half)(uint32_t,uint16_t);} CPUState;
static unsigned char memory[0x200000], expected[0x200000], initial[0x200000];
static uint32_t g_debug_last_store_pc;
static const uint32_t scene=0x80156cb8u, mode=0x80151450u;
static const uint32_t descriptors[]={0x801557c0u,0x8015a428u,0x80156278u,0x8015d948u};
static unsigned checks, stores, irq_checks, stage_calls, full_diffs;
static uint64_t sequence_hash;
static jmp_buf resume_point;
static unsigned inject_at, injection_seen, interrupted_diffs;
static unsigned off(uint32_t a) {CHECK(a>=0x80000000u && a<0x80200000u);return a-0x80000000u;}
static uint16_t get16(const unsigned char *m,uint32_t a){unsigned p=off(a);return m[p]|((uint16_t)m[p+1]<<8);}
static uint32_t get32(const unsigned char *m,uint32_t a){return get16(m,a)|((uint32_t)get16(m,a+2)<<16);}
static void put16(unsigned char *m,uint32_t a,uint16_t v){unsigned p=off(a);m[p]=v;m[p+1]=v>>8;}
static void put32(unsigned char *m,uint32_t a,uint32_t v){put16(m,a,v);put16(m,a+2,v>>16);}
static void tick(uint64_t v){sequence_hash=(sequence_hash^v)*UINT64_C(1099511628211);}
static int permitted(uint32_t a){if(a>=scene+1904 && a<=scene+1908 && !(a&1))return 1;for(unsigned i=0;i<4;++i)if(a==descriptors[i]+14||a==descriptors[i]+18)return 1;return 0;}
static void store_half(uint32_t a,uint16_t v){CHECK(permitted(a));++stores;put16(memory,a,v);tick(((uint64_t)a<<16)|v);}
static uint32_t psx_cyc_load_half(CPUState*c,uint32_t a,unsigned d,unsigned flags){(void)c;(void)d;tick(0x100000000u|flags);return get16(memory,a);}
static uint32_t psx_cyc_load_word(CPUState*c,uint32_t a,unsigned d,unsigned flags){(void)c;(void)d;tick(0x200000000u|flags);return get32(memory,a);}
static void psx_cyc_bb_defer_begin(void){tick(1);}
static void psx_cyc_bb_defer_cleanup(int *p){(void)p;tick(2);}
static void psx_cyc_bb_defer_flush(void){tick(3);}
static void psx_store_cycle_barrier(void){tick(4);}
static void psx_icache_fetch(CPUState*c,uint32_t p){(void)c;tick(0x300000000u|p);}
static void psx_cyc_step(CPUState*c,unsigned flags){(void)c;++stage_calls;tick(0x400000000u|flags);}
static int psx_slice_block(CPUState*c,unsigned p,unsigned n,int x){(void)c;(void)x;tick(0x500000000u|p);tick(n);return 0;}
static void psx_check_interrupts_at(CPUState*c,uint32_t target){++irq_checks;tick(0x600000000u|target);if(inject_at&&++injection_seen==inject_at){c->pc=target;longjmp(resume_point,1);}}
static void debug_server_log_call_entry(uint32_t p){(void)p;}
#include "original_leaf.inc"
static void reset_cpu(CPUState*c){memset(c,0,sizeof(*c));for(unsigned i=1;i<32;++i)c->gpr[i]=0x13570000u+i;c->gpr[31]=0x800cc7ccu;c->hi=17;c->lo=31;c->write_half=store_half;}
static void invoke(CPUState*c){uint32_t before[32];memcpy(before,c->gpr,sizeof(before));func_800D0B98(c);CHECK(c->pc==0x800cc7ccu);for(unsigned i=0;i<32;++i)if(i<2||i>7)CHECK(before[i]==c->gpr[i]);CHECK(c->hi==17&&c->lo==31);c->pc=0;++checks;}
/* Simulate an IRQ dispatcher escape after original flush, then resume the
   exact original CPS target. No event writes are permitted by this fixture. */
static void run_with_resume(CPUState*c){
 (void)setjmp(resume_point);
 if(c->pc==0x800cc7ccu)return;
 func_800D0B98(c);CHECK(c->pc==0x800cc7ccu);
}
static unsigned delta(unsigned q,unsigned shift){return q?(q>>shift?q>>shift:1):0;}
static void model(unsigned char*m){
 unsigned p=get32(m,mode), side=p&2;
 uint32_t attacker=side?(p&16?descriptors[2]:descriptors[3]):(p&8?descriptors[0]:descriptors[1]);
 uint32_t recipient=side?(p&8?descriptors[0]:descriptors[1]):(p&16?descriptors[2]:descriptors[3]);
 unsigned flags=get16(m,side?0x8013c108u:0x8013c110u), q=get16(m,scene+1904),d=delta(q,2);
 if(q){put16(m,scene+1904,q-d);unsigned hp=get16(m,recipient+14),max=get16(m,recipient+16);put16(m,recipient+14,flags&0x400?((int32_t)d<(int32_t)max-(int32_t)hp?hp+d:max):(d<hp?hp-d:0));}
 const uint32_t ds[]={attacker,recipient};
 for(unsigned i=0;i<2;++i){q=get16(m,scene+1906+2*i);d=delta(q,i?3:2);if(q){put16(m,scene+1906+2*i,q-d);unsigned en=get16(m,ds[i]+18);if(en!=999)put16(m,ds[i]+18,d<en?en-d:0);}}
}
static void setup(unsigned p,unsigned flags,unsigned q,unsigned ae,unsigned re,unsigned hp,unsigned max,unsigned en){
 put32(memory,mode,p);put16(memory,0x8013c108u,flags);put16(memory,0x8013c110u,flags);
 for(unsigned i=0;i<4;++i){put16(memory,descriptors[i]+14,hp);put16(memory,descriptors[i]+16,max);put16(memory,descriptors[i]+18,en);}
 put16(memory,scene+1904,q);put16(memory,scene+1906,ae);put16(memory,scene+1908,re);
}
static void compare_touched(void){for(unsigned i=0;i<3;++i)CHECK(get16(memory,scene+1904+2*i)==get16(expected,scene+1904+2*i));for(unsigned i=0;i<4;++i)for(unsigned n=14;n<=18;n+=2)CHECK(get16(memory,descriptors[i]+n)==get16(expected,descriptors[i]+n));}
static void sync_expected(void){put32(expected,mode,get32(memory,mode));put16(expected,0x8013c108u,get16(memory,0x8013c108u));put16(expected,0x8013c110u,get16(memory,0x8013c110u));for(unsigned i=0;i<3;++i)put16(expected,scene+1904+2*i,get16(memory,scene+1904+2*i));for(unsigned i=0;i<4;++i)for(unsigned n=14;n<=18;n+=2)put16(expected,descriptors[i]+n,get16(memory,descriptors[i]+n));}
static unsigned until_zero(CPUState*c){unsigned n=0;while(get16(memory,scene+1904)||get16(memory,scene+1906)||get16(memory,scene+1908)){CHECK(n<79);model(expected);invoke(c);compare_touched();++n;}return n;}
int main(void){
 memset(memory,0xa5,sizeof(memory));memcpy(expected,memory,sizeof(memory));CPUState c;reset_cpu(&c);
 /* Exhaustive unsigned queue input, exact original output per completed call. */
 for(unsigned q=0;q<65536;++q){setup((q&7)*2,0,q,q,q,60000,65535,q%1001);sync_expected();model(expected);invoke(&c);compare_touched();}
 /* Cross-product side/alternate descriptors, zero/clamp/heal/999 sentinel. */
 const unsigned qs[]={0,1,2,3,4,7,8,325,357,65535},hps[]={0,1,100,60000,65535},ens[]={0,1,80,999,1000};
 for(unsigned p=0;p<32;p+=2)for(unsigned f=0;f<2;++f)for(unsigned q=0;q<10;++q)for(unsigned h=0;h<5;++h)for(unsigned e=0;e<5;++e){setup(p,f?0x400:0,qs[q],qs[9-q],qs[q],hps[h],60000,ens[e]);sync_expected();model(expected);invoke(&c);compare_touched();}
 /* Every byte, including raw results/counts/completion bytes and unrelated RAM. */
 for(unsigned p=0;p<32;p+=2)for(unsigned f=0;f<2;++f){setup(p,f?0x400:0,325,357,65535,500,900,999);sync_expected();until_zero(&c);CHECK(memcmp(memory,expected,sizeof(memory))==0);++full_diffs;}
 unsigned fixed[2];for(unsigned i=0;i<2;++i){setup(i?2:0,0,i?357:325,0,0,i?800:900,i?800:900,i?91:80);sync_expected();fixed[i]=until_zero(&c);CHECK(fixed[i]==21);CHECK(get16(memory,(i?descriptors[1]:descriptors[3])+14)==(i?443:575));CHECK(memcmp(memory,expected,sizeof(memory))==0);++full_diffs;}
 /* Bounded recurrence independent of candidate timing, all 16-bit queues. */
 unsigned bound2[65536]={0},bound3[65536]={0},max2=0,max3=0;
 for(unsigned q=1;q<65536;++q){bound2[q]=1+bound2[q-delta(q,2)];bound3[q]=1+bound3[q-delta(q,3)];if(bound2[q]>max2)max2=bound2[q];if(bound3[q]>max3)max3=bound3[q];}
 CHECK(max2==40&&max3==79);
 /* Break and resume at every reached original IRQ boundary. Both sides and
    healing/clamp/EN sentinel branches use full RAM and every GPR comparison. */
 for(unsigned p=0;p<32;p+=2)for(unsigned f=0;f<2;++f){
  setup(p,f?0x400:0,325,357,65535,500,900,p&2?999:80);memcpy(initial,memory,sizeof(memory));
  reset_cpu(&c);unsigned old_checks=irq_checks;func_800D0B98(&c);unsigned reached=irq_checks-old_checks;
  CPUState final=c;memcpy(expected,memory,sizeof(memory));
  for(unsigned k=1;k<=reached;++k){memcpy(memory,initial,sizeof(memory));reset_cpu(&c);inject_at=k;injection_seen=0;run_with_resume(&c);inject_at=0;
   CHECK(injection_seen>=k);CHECK(c.pc==final.pc&&c.hi==final.hi&&c.lo==final.lo);
   CHECK(memcmp(c.gpr,final.gpr,sizeof(c.gpr))==0);CHECK(memcmp(memory,expected,sizeof(memory))==0);++interrupted_diffs;
  }
 }
 /* Synthetic counterexamples: an unqualified between-call writer is unsafe. */
 setup(0,0,325,0,0,800,900,80);sync_expected();model(expected);invoke(&c);put16(memory,scene+1904,get16(memory,scene+1904)+1);CHECK(memcmp(memory,expected,sizeof(memory))!=0);
 setup(0,0,325,0,0,800,900,80);sync_expected();model(expected);invoke(&c);put16(memory,descriptors[2]+14,get16(memory,descriptors[2]+14)+1);CHECK(memcmp(memory,expected,sizeof(memory))!=0);
 printf("{\"completed_calls\":%u,\"full_ram_differentials\":%u,\"fixed_calls\":[%u,%u],\"u16_max_calls\":[%u,%u],\"source_store_calls\":%u,\"source_irq_check_calls\":%u,\"source_cycle_step_calls\":%u,\"interrupted_full_ram_and_gpr_differentials\":%u,\"foreign_writer_counterexamples\":2}\n",checks,full_diffs,fixed[0],fixed[1],max2,max3,stores,irq_checks,stage_calls,interrupted_diffs);
 return 0;
}
