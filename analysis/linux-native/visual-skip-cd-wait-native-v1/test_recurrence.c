/* Pure synthetic RAM/MMIO fixture. Original generated functions and timing
 * bodies are source-extracted privately; no game process or saved state. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "cpu_state.h"
#include "psx_icache.h"
#define CHECK(x) do{if(!(x)){fprintf(stderr,"line %d: %s\n",__LINE__,#x);abort();}}while(0)
uint64_t psx_cycle_count,psx_next_service_cycle=UINT64_MAX;
int psx_in_device_service,g_event_step_conservative,g_ls_replay_active,g_psx_gcs_batch,g_psx_cyc_bb_defer;
uint32_t g_psx_cyc_batch,g_psx_cyc_batch_limit,*g_psx_cyc_local_acc;
uint32_t g_psx_gcs_recip_q16=65536,g_psx_gcs_frac,g_psx_ram_size=0x200000,g_psx_ram_mask=0x1fffff;
int g_ls_mode,g_psx_load_delay=1,g_psx_precise_slice;
volatile int g_ds_recording;
static unsigned char ram[0x200000];uint8_t*g_psx_ram=ram;
uint32_t g_debug_last_store_pc;
static uint64_t synced,stores,mmios,irq_count,fetch_count;
static uint64_t mmio_at[3];static unsigned mmio_i,edge_i,fetch_i,ends;
static const uint32_t edges[]={0x800fce70,0x800fce70,0x800fceb4,0x800fced0,0x800fcfd4,0x800fcfd4,0x800fea24,0x800fea24,0x800fea3c,0x800fead0,0x800feadc,0x800fd1d4,0x800fd1d4,0x800feae4,0x800feae4,0x800feb8c,0x800feba0,0x800febe4,0x800fea1c};
static const uint32_t fetches[]={0x800fea1c,0x800fea20,0x800fce70,0x800fce80,0x800fce90,0x800fce94,0x800fce9c,0x800fcea0,0x800fcea8,0x800fceb0,0x800fceb4,0x800fcec0,0x800fced0,0x800fcfd4,0x800fcfe0,0x800fea24,0x800fea30,0x800fea3c,0x800fea40,0x800fea50,0x800fea60,0x800fead0,0x800fead4,0x800feadc,0x800feae0,0x800fd1d4,0x800fd1e0,0x800feae4,0x800feb8c,0x800feb90,0x800feba0,0x800febe4};
struct Snapshot{CPUState cpu;uint64_t cycle,sync,stores,mmios,irqs,fetches;uint32_t counter,stack[4];};
static struct Snapshot snap,previous;
static int armed;
static struct Snapshot base;
static unsigned char base_ram[sizeof ram];
void psx_devices_service_to_now(void){CHECK(0);}
void psx_advance_cycles_slow(uint32_t n){(void)n;CHECK(0);}
void psx_devices_mmio_sync(void){psx_cyc_batch_flush();synced=psx_cycle_count;}
static uint32_t word(uint32_t a){uint32_t v;CHECK((a&0x1fffffff)<sizeof ram-3);memcpy(&v,ram+(a&0x1fffffff),4);return v;}
uint32_t psx_read_word(uint32_t a){
 uint32_t p=a&0x1fffffff;if(p<sizeof ram)return word(a);
 CHECK(p==0x1f801814||p==0x1f801110);psx_devices_mmio_sync();++mmios;
 CHECK(mmio_i<3);mmio_at[mmio_i++]=synced;
 return p==0x1f801814?0x14802000u:400u;
}
uint16_t psx_read_half(uint32_t a){uint16_t v;CHECK((a&0x1fffffff)<sizeof ram-1);memcpy(&v,ram+(a&0x1fffffff),2);return v;}
uint8_t psx_read_byte(uint32_t a){CHECK((a&0x1fffffff)<sizeof ram);return ram[a&0x1fffffff];}
static void write_word(uint32_t a,uint32_t v){CHECK((a&0x1fffffff)<sizeof ram-3);memcpy(ram+(a&0x1fffffff),&v,4);++stores;}
static void write_byte(uint32_t a,uint8_t v){(void)a;(void)v;CHECK(0);}
void debug_server_log_call_entry(uint32_t a){(void)a;}
void debug_server_cyc_observe(uint32_t a){(void)a;}
int psx_game_text_native_ok(uint32_t a){(void)a;return 1;}
int psx_slice_block_impl(CPUState*c,uint32_t a,uint32_t n,int e){(void)c;(void)a;(void)n;(void)e;CHECK(0);return 0;}
#include "recurrence_timing.inc"
#define psx_icache_fetch recurrence_real_fetch
#include "recurrence_icache.inc"
#undef psx_icache_fetch
void psx_icache_fetch(CPUState*c,uint32_t a){
 CHECK(fetch_i<32&&a==fetches[fetch_i++]);++fetch_count;
 uint64_t before=psx_cycle_count;uint32_t batch=g_psx_cyc_batch;
 recurrence_real_fetch(c,a);CHECK(before==psx_cycle_count&&batch==g_psx_cyc_batch);
}
static void capture(CPUState*c){
 snap.cpu=*c;snap.cycle=psx_cycle_count;snap.sync=synced;snap.stores=stores;snap.mmios=mmios;snap.irqs=irq_count;snap.fetches=fetch_count;
 snap.counter=word(0x8013d134);const unsigned offs[]={8,12,16,24};for(unsigned i=0;i<4;++i)snap.stack[i]=word(c->gpr[29]-offs[i]);
 CHECK(edge_i==19&&fetch_i==32&&mmio_i==3);edge_i=fetch_i=mmio_i=0;++ends;
 if(armed){
  CHECK(snap.cycle-previous.cycle==151&&snap.cycle-snap.sync==109);
  CHECK(snap.stores-previous.stores==5&&snap.mmios-previous.mmios==3&&snap.irqs-previous.irqs==19&&snap.fetches-previous.fetches==32);
  CHECK(mmio_at[0]-previous.cycle==25&&mmio_at[1]-previous.cycle==29&&mmio_at[2]-previous.cycle==42);
  CHECK(snap.counter==previous.counter+1&&snap.cpu.gpr[3]==snap.counter-1);
  CPUState a=snap.cpu,b=previous.cpu;a.gpr[3]=b.gpr[3];a.pc=b.pc;CHECK(!memcmp(&a,&b,sizeof a));
  CHECK(!memcmp(snap.stack,previous.stack,sizeof snap.stack));
 }
 previous=snap;if(ends==3){armed=1;base=snap;memcpy(base_ram,ram,sizeof ram);}
}
void psx_check_interrupts_at(CPUState*c,uint32_t p){psx_cyc_batch_flush();CHECK(edge_i<19&&p==edges[edge_i++]);++irq_count;if(p==0x800fea1c)capture(c);}
int psx_interrupts_checked_at_current_cycle(uint32_t p){(void)p;return 0;}
#include "recurrence_dispatch_entry.inc"
#include "recurrence_generated.inc"
void func_800FCF0C(CPUState*c){(void)c;CHECK(0);}
static void put(uint32_t a,uint32_t v){memcpy(ram+(a&0x1fffffff),&v,4);}
static void dispatch(CPUState*c){
 uint32_t p=c->pc;psx_check_interrupts_dispatch_entry(c,p);
 switch(p){
 case 0x800fce70:c->pc=0;func_800FCE70(c);break;
 case 0x800fcfd4:c->pc=0;func_800FCFD4(c);break;
 case 0x800fd1d4:c->pc=0;func_800FD1D4(c);break;
 case 0x800fea24:case 0x800feae4:func_800FEA00(c);break;
 default:CHECK(0);
 }
}
int main(void){
 CPUState c={0};for(unsigned i=1;i<32;++i)c.gpr[i]=0x60000000u+i;
 c.gpr[0]=0;c.gpr[18]=0x80125924;c.gpr[19]=2;c.gpr[22]=0;c.gpr[29]=0x801fe000;
 c.read_word=psx_read_word;c.read_half=psx_read_half;c.read_byte=psx_read_byte;c.write_word=write_word;c.write_byte=write_byte;c.ld_which_t=32;
 put(0x80124418,0x1f801814);put(0x8012441c,0x1f801110);put(0x80124420,100);put(0x80125550,30);put(0x8013d130,50);put(0x8013d134,10);
 g_psx_icache_active=1;for(unsigned i=0;i<32;++i)g_psx_icache_tv[(fetches[i]&0xffc)>>2]=fetches[i];
 c.pc=0x800fea1c;func_800FEA00(&c);
 for(unsigned guard=0;ends<40&&guard<500;++guard)dispatch(&c);
 CHECK(ends==40&&armed&&g_psx_cyc_bb_defer==0&&!g_psx_cyc_batch);
 CHECK(snap.cpu.read_absorb[32]==5&&snap.cpu.read_absorb_which==2&&snap.cpu.read_fudge==32&&snap.cpu.ld_which_t==32&&snap.cpu.ld_absorb==5);
 for(unsigned i=0;i<32;++i)CHECK(snap.cpu.read_absorb[i]==0);
 struct Snapshot predicted=base;const uint32_t n=ends-3;
 predicted.cpu.gpr[3]+=n;predicted.counter+=n;predicted.cycle+=151*n;predicted.sync+=151*n;
 predicted.stores+=5*n;predicted.mmios+=3*n;predicted.irqs+=19*n;predicted.fetches+=32*n;
 CHECK(!memcmp(&predicted,&snap,sizeof snap));
 memcpy(base_ram+0x13d134,&predicted.counter,4);CHECK(!memcmp(base_ram,ram,sizeof ram));
 puts("PASS compiled original recurrence: 72 instructions, warm cache, 151-cycle fixed point, exact MMIO/IRQ/store recurrence and complete CPU state");
}
