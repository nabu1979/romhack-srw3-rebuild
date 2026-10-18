#include "cd_wait_runtime.h"
#include "cd_wait_plan.hpp"
#include "srw_visual_skip_host.h"
#include "srw_cd_wait_expected.h"
#include "cpu_state.h"
#include "psx_memory.h"
#include "psx_cycle_freeze.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <limits>
#include <cerrno>
#if !defined(PSX_ENABLE_BLOCK_CYCLES) || defined(PSX_COSIM) || defined(PSX_OVERLAY_DLL_BUILD) || (defined(PSX_PGXP) && PSX_PGXP)
#error CD retry compression requires ordinary static native execution
#endif
extern "C" {
extern int g_precise_mode,g_ram_read_watch_active,g_shadow_mmio_watch;
extern std::uint64_t g_guest_store_count,g_mmio_access_count;
extern std::uint32_t g_debug_last_store_pc;
extern void (*g_overlay_flush_pending_cycles)(void);
int srw_visual_wait_plain_word(const CPUState*,std::uint32_t);
unsigned char* memory_get_ram_ptr(void);
std::uint32_t psx_read_word(std::uint32_t);
std::uint16_t psx_read_half(std::uint32_t);
std::uint8_t psx_read_byte(std::uint32_t);
void psx_write_word(std::uint32_t,std::uint32_t);
int dirty_ram_text_image_registered(void);
int dirty_ram_text_native_ok_ranges(const unsigned*,unsigned);
void dirty_ram_span_get(unsigned*,unsigned*);
int psx_netplay_active(void);
int psx_selfcheck_enabled(void);
int parity_trace_is_armed(void);
int srw_cd_wait_debug_observers_quiet(const std::uint32_t*,std::uint32_t);
}
namespace {
using namespace srw3::cd_wait;
Planner planner;
std::uint64_t epoch=0,backedges=0,admissible=0,planned=0,applications=0,refused=0;
bool active=false,busy=false,sequence_armed=false;
unsigned sequence=0;
CPUState* owner=nullptr;
constexpr std::uint32_t edges[]={
 0x800fce70,0x800fce70,0x800fceb4,0x800fced0,0x800fcfd4,0x800fcfd4,
 0x800fea24,0x800fea24,0x800fea3c,0x800fead0,0x800feadc,0x800fd1d4,
 0x800fd1d4,0x800feae4,0x800feae4,0x800feb8c,0x800feba0,0x800febe4,0x800fea1c};
void increment(std::uint64_t&v){if(v!=UINT64_MAX)++v;}
void reset(){planner.reset();sequence_armed=false;sequence=0;owner=nullptr;}
std::uint32_t word(const unsigned char*r,std::uint32_t a){std::uint32_t v;std::memcpy(&v,r+(a&0x1fffffffu),4);return v;}
bool native(const unsigned char*r){
 unsigned lo=0,hi=0;dirty_ram_span_get(&lo,&hi);
 constexpr unsigned ranges[]={0xfce70,0x374,0xfea1c,0x1d0};
 for(unsigned i=0;i<2;++i)if(lo<ranges[2*i]+ranges[2*i+1]&&hi>ranges[2*i])return false;
 return dirty_ram_text_image_registered()&&dirty_ram_text_native_ok_ranges(ranges,2)&&
  !std::memcmp(r+0xfce70,srw_cd_wait_vsync_expected,0x374)&&
  !std::memcmp(r+0xfea1c,srw_cd_wait_retry_expected,0x1d0);
}
bool cache(){
 if(!g_psx_icache_active)return true;
 if(g_psx_icache_active!=1)return false;
 constexpr unsigned pcs[]={0x800fea1c,0x800fea20,0x800fce70,0x800fce80,0x800fce90,
 0x800fce94,0x800fce9c,0x800fcea0,0x800fcea8,0x800fceb0,0x800fceb4,0x800fcec0,
 0x800fced0,0x800fcfd4,0x800fcfe0,0x800fea24,0x800fea30,0x800fea3c,0x800fea40,
 0x800fea50,0x800fea60,0x800fead0,0x800fead4,0x800feadc,0x800feae0,0x800fd1d4,
 0x800fd1e0,0x800feae4,0x800feb8c,0x800feb90,0x800feba0,0x800febe4};
 for(auto p:pcs)if(g_psx_icache_tv[(p&0xffcu)>>2]!=p)return false;
 return true;
}
bool observe(CPUState*c,Observation&o){
 if(!c||!active||!epoch||!srw_visual_skip_host_active()||g_psx_call_bail||
  g_psx_precise_slice||g_precise_mode||g_ls_mode||g_ls_replay_active||g_ds_recording||
  g_psx_guest_time_frozen||g_psx_render_pass_active||g_event_step_conservative||
  g_idle_skip_enabled!=0||psx_netplay_active()||psx_selfcheck_enabled()||
  g_psx_gcs_recip_q16!=65536u||g_psx_cyc_batch||g_psx_cyc_local_acc||
  psx_in_device_service||g_overlay_flush_pending_cycles||g_ram_read_watch_active||
  g_shadow_mmio_watch||g_psx_ram_size!=0x200000u||g_psx_ram_mask!=0x1fffffu||
  (c->cop0[12]&0x10000u)||c->read_word!=psx_read_word||c->read_half!=psx_read_half||
  c->read_byte!=psx_read_byte||c->write_word!=psx_write_word||
  srw_cd_wait_vsync_hle_configured()||parity_trace_is_armed())return false;
 const auto sp=c->gpr[29];if((sp&3)||sp<0x8013c828u||sp>0x801ffff0u)return false;
 constexpr std::uint32_t count=0x8013d134u;
 const std::uint32_t stores[]={sp-8,sp-12,sp-16,sp-24,count};
 if(!srw_cd_wait_debug_observers_quiet(stores,5))return false;
 for(auto a:stores)if(a==0x8013d130u||!srw_visual_wait_plain_word(c,a))return false;
 for(unsigned i=0;i<4;++i)if(stores[i]==count)return false;
 auto*r=memory_get_ram_ptr();if(!r||!native(r)||!cache())return false;
 if(!srw_cd_wait_clock_snapshot(&o.clock)||!srw_cd_wait_irq_snapshot(c,&o.irq)||
  !srw_cd_wait_gpu_snapshot(&o.gpu_polls,&o.gpu_room))return false;
 o.epoch=epoch;o.proofs=all_proofs;o.stores=g_guest_store_count;o.mmio=g_mmio_access_count;
 o.counter=word(r,count);auto&w=o.witness;
 w.gpu_pointer=word(r,0x80124418);w.timer_pointer=word(r,0x8012441c);
 w.vsync=word(r,0x80125550);w.deadline=word(r,0x8013d130);
 std::uint16_t getter;std::memcpy(&getter,r+0x12448a,2);w.getter=getter;
 w.status=r[0x125924];w.timer_sample=word(r,sp-24);
 for(unsigned i=0;i<4;++i)w.stack_words[i]=word(r,stores[i]);
 for(unsigned i=0;i<32;++i){o.cpu.gpr[i]=c->gpr[i];o.cpu.cop0[i]=c->cop0[i];}
 o.cpu.hi=c->hi;o.cpu.lo=c->lo;
 for(unsigned i=0;i<33;++i)o.cpu.absorb[i]=c->read_absorb[i];
 o.cpu.absorb_which=c->read_absorb_which;o.cpu.read_fudge=c->read_fudge;
 o.cpu.ld_which=c->ld_which_t;o.cpu.ld_absorb=c->ld_absorb;
 o.cpu.muldiv_done=c->muldiv_ts_done;o.cpu.gte_done=c->gte_ts_done;
 return true;
}
}
extern "C" void srw_cd_wait_reset(void){reset();}
extern "C" void srw_cd_wait_boundary(int value){
 const int saved_errno=errno;
 if(active){const char*e=std::getenv("PSX_SRW_VISUAL_SCOPE_AUDIT");if(e&&!std::strcmp(e,"1")){
  std::fprintf(stderr,"[srw-visual-cd-wait] backedges=%llu admissible=%llu planned=%llu applications=%llu refused=%llu\n",
   (unsigned long long)backedges,(unsigned long long)admissible,(unsigned long long)planned,
   (unsigned long long)applications,(unsigned long long)refused);std::fflush(stderr);}}
 reset();backedges=admissible=planned=applications=refused=0;
 if(epoch!=UINT64_MAX)++epoch;active=value&&epoch!=UINT64_MAX;
 errno=saved_errno;
}
extern "C" void srw_cd_wait_irq_note(CPUState*c,std::uint32_t pc,int safe){
 if(!active)return;
 if(busy||!safe){reset();return;}
 if(!sequence_armed)return;
 if(c!=owner||sequence>=19||pc!=edges[sequence]){reset();return;}
 ++sequence;
}
extern "C" void srw_cd_wait_native_backedge(CPUState*c){
 if(!active)return;
 increment(backedges);
 if(busy){reset();increment(refused);return;}
 if(sequence_armed&&(owner!=c||sequence!=19))reset();
 Observation o;
 if(!observe(c,o)){reset();increment(refused);return;}
 increment(admissible);
 const auto p=planner.observe(o);owner=c;sequence=0;sequence_armed=true;
 if(!p)return;
 increment(planned);
 Observation fresh;
 if(!observe(c,fresh)||!same_observation(p.before,fresh)||
    !p.loops||p.loops>o.gpu_room||p.loops>o.irq.room/checks_per_loop||
    p.cycles<=o.clock.lag||p.cycles>=o.clock.distance||UINT64_MAX-o.clock.cycle<p.cycles||
    p.loops>counter_limit+1u-o.counter||
    (UINT64_MAX-o.irq.entry)/checks_per_loop<p.loops||
    (UINT64_MAX-o.irq.fast_none)/checks_per_loop<p.loops||
    (UINT64_MAX-o.stores)/stores_per_loop<p.loops||
    (UINT64_MAX-o.mmio)/mmio_per_loop<p.loops){reset();increment(refused);return;}
 // All tickets, RAM, source and lifetime revalidated before the first mutation.
 // No guest callback, hardware event, host maintenance or thread switch can run
 // inside this strictly bounded prefix. Apply order keeps IRQ clock ticket live.
 busy=true;
 srw_cd_wait_gpu_commit_validated(p.loops);
 srw_cd_wait_irq_commit_validated(p.loops*checks_per_loop);
 g_debug_last_store_pc=0x800fea54u;
 c->write_word(0x8013d134u,o.counter+p.loops);
 g_guest_store_count+=std::uint64_t(p.loops)*stores_per_loop-1;
 g_mmio_access_count+=std::uint64_t(p.loops)*mmio_per_loop;
 c->gpr[3]=o.counter+p.loops-1;
 srw_cd_wait_clock_commit_validated(&o.clock,p.cycles);
 increment(applications);busy=false;
}
