#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#define CHECK(x) do{if(!(x)){fprintf(stderr,"line %d: %s\n",__LINE__,#x);abort();}}while(0)
#include "cpu_state.h"
#include "srw_cd_wait_api.h"
#define timers_advance srw_test_original_timers_advance
#include "runtime_timers.inc"
#undef timers_advance
void timers_advance(uint32_t n);
#include "runtime_cycles.inc"

uint32_t i_stat=0,i_mask=0;
static uint32_t cd_room=UINT32_MAX;static int sio_quiet=1;
uint32_t srw_cd_wait_cd_distance(uint64_t synced){(void)synced;return cd_room;}
int srw_cd_wait_sio_quiet(void){return sio_quiet;}
uint32_t g_psx_hblank_cycles=2146,g_psx_lines_per_frame=263;
int g_ls_replay_active=0;
static unsigned irq_calls, ring_calls, maintenance_calls, watchdog_calls, sample_calls;
static uint64_t event_cycle=1000000, event_delivered;
static uint64_t sums[6];
static unsigned order;
static int poll_hack_observed;
void event_ring_record_aux(uint16_t a,uint8_t b,uint32_t c){(void)a;(void)b;(void)c;++ring_calls;}
void psx_irq_raise(uint32_t bit,uint32_t detail){(void)detail;i_stat|=1u<<bit;++irq_calls;}
void starvation_watchdog_check(void){++watchdog_calls;}
void starvation_ring_pc_sample(void){++sample_calls;}
int psx_netplay_active(void){return 0;}
static void device(unsigned id,uint32_t n){CHECK(order==id);++order;sums[id]+=n;}
void sio_advance(uint32_t n){device(0,n);}
void cdrom_advance(uint32_t n){device(1,n);if(psx_cycle_count==event_cycle)event_delivered=psx_cycle_count;}
void dma_advance(uint32_t n){device(2,n);}
void timers_advance(uint32_t n){device(3,n);srw_test_original_timers_advance(n);}
void interrupts_advance_cycles(uint32_t n){device(4,n);}
void psx_spu_sample_event_service(void){CHECK(order==5);order=0;}
void interrupts_service_scheduled_events(void){}
uint32_t interrupts_cycles_to_vblank(void){return 1000000u;}
uint32_t cdrom_cycles_to_irq(uint32_t mask){(void)mask;return event_cycle>psx_cycle_count?(uint32_t)(event_cycle-psx_cycle_count):1u;}
uint32_t dma_cycles_to_internal_event(void){return 1000000u;}
uint32_t dma_cycles_to_deliverable_irq(uint32_t mask){(void)mask;return 1000000u;}
uint32_t sio_cycles_to_irq(uint32_t mask){(void)mask;return 1000000u;}
uint32_t psx_spu_sample_event_cycles_to_next(void){return 1000000u;}

#define GPUSTAT_POLL_VBLANK_THRESHOLD 1000u
static uint32_t gpustat_poll_count;
static uint64_t g_pollhack_vblank_count;
static uint32_t texpage_x,texpage_y,semi_transparency,texpage_colors,dither_enabled,
 draw_to_display,set_mask_bit,check_mask_bit,interlace_field,reverse_flag,
 texture_disable,hres2,hres1,vres,video_mode,display_depth,vertical_interlace,
 display_disabled,irq1_flag,dma_direction,vram_read_active,lcf;
#include "gpu_original.inc"
#include "gpu_api.inc"

static int in_exception,s_defer_switch_pending,g_ls_suppress_record;
static uint32_t g_dirty_safe_resume_pc,s_last_interrupt_check_pc,s_fast_maintenance;
static uint64_t s_last_interrupt_check_cycle,s_irq_path_entry,s_irq_path_fast_none;
#define COP0_SR 12
#define COP0_CAUSE 13
#include "irq_api.inc"
static void ordinary_irq_check(void){
 ++s_irq_path_entry;++s_irq_path_fast_none;
 if((++s_fast_maintenance&0x3fff)==0)++maintenance_calls;
}
static void reset(void){
 cd_room=UINT32_MAX;sio_quiet=1;psx_cycle_count=1000;s_devices_synced_cycle=980;psx_next_service_cycle=10000;
 s_next_watchdog=20000;s_next_pc_sample=30000;psx_in_device_service=0;
 s_cycle_replay_active=0;g_psx_cyc_batch=0;g_psx_cyc_local_acc=NULL;
 g_psx_guest_time_frozen=g_psx_render_pass_active=g_event_step_conservative=0;
 psx_cycle_sample_period=0;psx_cycle_sample_hook=NULL;g_psx_gcs_recip_q16=65536;g_psx_gcs_frac=0;
 timers_init();timers[1].mode=0x100;timer_frac[1]=200;
 memset(sums,0,sizeof sums);order=0;event_cycle=1000000;event_delivered=0;
 gpustat_poll_count=10;lcf=0;g_pollhack_vblank_count=0;
 s_fast_maintenance=500;s_last_interrupt_check_cycle=100;s_last_interrupt_check_pc=0x1234;
 s_irq_path_entry=1000;s_irq_path_fast_none=900;in_exception=s_defer_switch_pending=0;
 g_idle_skip_enabled=g_ls_suppress_record=0;g_dirty_safe_resume_pc=0;
 maintenance_calls=watchdog_calls=sample_calls=irq_calls=ring_calls=0;i_stat=i_mask=0;
}
typedef struct Result {
 uint64_t cycle,synced,service,sums[6],entries,fast;
 uint32_t timer_frac[3],timer_modes[3],polls,maintenance,last_pc;
 uint16_t counts[3],targets[3];int32_t lines[3];uint64_t last_cycle;
} Result;
static Result result(void){Result r;memset(&r,0,sizeof r);
 r.cycle=psx_cycle_count;r.synced=s_devices_synced_cycle;r.service=psx_next_service_cycle;
 memcpy(r.sums,sums,sizeof sums);r.entries=s_irq_path_entry;r.fast=s_irq_path_fast_none;
 timers_get_snapshot(r.counts,r.timer_modes,r.targets,r.lines,r.timer_frac);
 r.polls=gpustat_poll_count;r.maintenance=s_fast_maintenance;
 r.last_cycle=s_last_interrupt_check_cycle;r.last_pc=s_last_interrupt_check_pc;return r;}
/* Source-established footprint with representative fixed charge offsets. The
 * real cycle quantum/offsets must still be learned by the unconnected adapter. */
static void original_loop(void){
 psx_advance_cycles(16);psx_devices_mmio_sync();(void)gpu_read_gpustat();
 psx_advance_cycles(22);psx_devices_mmio_sync();uint32_t a=timers_read(0x1f801110);
 psx_advance_cycles(38);psx_devices_mmio_sync();uint32_t b=timers_read(0x1f801110);
 CHECK(a==b);psx_advance_cycles(20);
 for(unsigned j=0;j<19;++j)ordinary_irq_check();
}
int main(void){
 CPUState cpu;memset(&cpu,0,sizeof cpu);SrwCdClock c;SrwCdIrq irq;uint32_t p,room;
 for(unsigned n=1;n<15;++n){reset();for(unsigned j=0;j<n;++j)original_loop();Result old=result();
  reset();CHECK(srw_cd_wait_clock_snapshot(&c));CHECK(srw_cd_wait_irq_snapshot(&cpu,&irq));
  CHECK(srw_cd_wait_gpu_snapshot(&p,&room));CHECK(n<=room&&19*n<=irq.room);
  CHECK(srw_cd_wait_clock_matches(&c)&&srw_cd_wait_irq_matches(&cpu,&irq));
  CHECK(srw_cd_wait_gpu_apply(p,n));CHECK(srw_cd_wait_irq_apply(&cpu,&irq,19*n));
  CHECK(srw_cd_wait_clock_apply(&c,n*96));Result now=result();CHECK(memcmp(&old,&now,sizeof old)==0);
 }
 // No-op snapshot, stale ticket and all exclusive boundaries.
 reset();Result before=result();CHECK(srw_cd_wait_clock_snapshot(&c));
 Result after=result();CHECK(memcmp(&before,&after,sizeof before)==0);
 CHECK(!srw_cd_wait_clock_apply(&c,c.distance));after=result();CHECK(memcmp(&before,&after,sizeof before)==0);
 CHECK(!srw_cd_wait_clock_apply(&c,c.lag));++psx_cycle_count;CHECK(!srw_cd_wait_clock_matches(&c));
 reset();CHECK(srw_cd_wait_clock_snapshot(&c));cd_room=0;CHECK(!srw_cd_wait_clock_apply(&c,96));CHECK(psx_cycle_count==1000);
 reset();CHECK(srw_cd_wait_clock_snapshot(&c));sio_quiet=0;CHECK(!srw_cd_wait_clock_apply(&c,96));CHECK(psx_cycle_count==1000);
 reset();cd_room=0;CHECK(!srw_cd_wait_clock_snapshot(&c));
 reset();sio_quiet=0;CHECK(!srw_cd_wait_clock_snapshot(&c));
 reset();cd_room=96;CHECK(srw_cd_wait_clock_snapshot(&c));CHECK(!srw_cd_wait_clock_apply(&c,96));
 reset();psx_next_service_cycle=0;CHECK(!srw_cd_wait_clock_snapshot(&c));
 reset();s_next_watchdog=psx_cycle_count;CHECK(!srw_cd_wait_clock_snapshot(&c));
 reset();s_next_pc_sample=psx_cycle_count;CHECK(!srw_cd_wait_clock_snapshot(&c));
 reset();psx_cycle_sample_period=1;CHECK(!srw_cd_wait_clock_snapshot(&c));
 reset();g_ls_replay_active=1;CHECK(!srw_cd_wait_clock_snapshot(&c));g_ls_replay_active=0;
 reset();g_psx_guest_time_frozen=1;CHECK(!srw_cd_wait_clock_snapshot(&c));
 reset();g_event_step_conservative=1;CHECK(!srw_cd_wait_clock_snapshot(&c));
 reset();g_psx_cyc_batch=1;CHECK(!srw_cd_wait_clock_snapshot(&c));
 reset();timers[1].mode=0;CHECK(!srw_cd_wait_clock_snapshot(&c));
 reset();timer_frac[1]=g_psx_hblank_cycles;CHECK(!srw_cd_wait_timer1_next_tick());
 // Threshold side effects are performed by the next original read only.
 reset();gpustat_poll_count=998;CHECK(srw_cd_wait_gpu_apply(998,1));CHECK(gpustat_poll_count==999);
 CHECK(!srw_cd_wait_gpu_apply(998,1));CHECK(!srw_cd_wait_gpu_apply(999,0));CHECK(!srw_cd_wait_gpu_apply(999,1));CHECK(gpustat_poll_count==999);(void)gpu_read_gpustat();
 CHECK(gpustat_poll_count==0);poll_hack_observed=getenv("PSX_POLLHACK_VBLANK")&&getenv("PSX_POLLHACK_VBLANK")[0]=='1';
 CHECK(irq_calls==(unsigned)poll_hack_observed);CHECK(lcf==(unsigned)poll_hack_observed);
 // Logical IRQ checks retain the next exact maintenance position and latch.
 reset();s_fast_maintenance=0x3fff-19;CHECK(srw_cd_wait_irq_snapshot(&cpu,&irq));
 CHECK(srw_cd_wait_irq_apply(&cpu,&irq,19));CHECK(!maintenance_calls);ordinary_irq_check();CHECK(maintenance_calls==1);
 reset();CHECK(srw_cd_wait_irq_snapshot(&cpu,&irq));++s_fast_maintenance;CHECK(!srw_cd_wait_irq_apply(&cpu,&irq,1));
 reset();s_last_interrupt_check_cycle=psx_cycle_count;CHECK(!srw_cd_wait_irq_snapshot(&cpu,&irq));
 reset();g_ls_suppress_record=1;CHECK(!srw_cd_wait_irq_snapshot(&cpu,&irq));
 reset();i_stat=i_mask=1;CHECK(!srw_cd_wait_irq_snapshot(&cpu,&irq));
 reset();cpu.cop0[COP0_CAUSE]=cpu.cop0[COP0_SR]=0x100;CHECK(!srw_cd_wait_irq_snapshot(&cpu,&irq));memset(&cpu,0,sizeof cpu);
 // The masked CD event remains in the original service path; no event during batch.
 reset();event_cycle=1600;psx_devices_recompute_deadline();CHECK(srw_cd_wait_clock_snapshot(&c));
 CHECK(!srw_cd_wait_clock_apply(&c,600));CHECK(!event_delivered);CHECK(srw_cd_wait_clock_apply(&c,480));
 CHECK(!event_delivered);psx_advance_cycles(120);CHECK(event_delivered==1600);CHECK(i_mask==0);
 // Timer1's next visible count is excluded even with its IRQ masked/off.
 reset();timer_frac[1]=g_psx_hblank_cycles-140;CHECK(srw_cd_wait_clock_snapshot(&c));CHECK(c.distance==120);
 CHECK(!srw_cd_wait_clock_apply(&c,120));CHECK(srw_cd_wait_clock_apply(&c,96));CHECK(timers[1].counter==0);
 psx_advance_cycles(24);psx_devices_mmio_sync();CHECK(timers[1].counter==1);
 // Both sparse host deadlines are preserved; next original sync executes them.
 for(unsigned k=0;k<2;++k){reset();if(k)s_next_pc_sample=1600;else s_next_watchdog=1600;
  CHECK(srw_cd_wait_clock_snapshot(&c));CHECK(!srw_cd_wait_clock_apply(&c,600));
  CHECK(srw_cd_wait_clock_apply(&c,480));CHECK(!watchdog_calls&&!sample_calls);
  psx_advance_cycles(120);psx_devices_mmio_sync();CHECK(k?sample_calls==1:watchdog_calls==1);
 }
 puts("PASS source-backed API differential: original timer/GPU/sync, event order, strict poll/tick/maintenance, no mutation on refusal");
}
