#include "wait_plan.h"
#include "wait_runtime.h"
#include "srw_visual_skip_host.h"
#include "srw_visual_wait_expected.h" // Private, generated only from pinned BOOT.
#include "cpu_state.h"
#include "psx_memory.h"
#include "psx_cycle_freeze.h"
#include <cstring>
#include <cstdio>
#include <cstdlib>
#include <limits>

#if defined(PSX_OVERLAY_DLL_BUILD) || defined(PSX_COSIM) || (defined(PSX_PGXP) && PSX_PGXP)
#error Scoped VSync compression requires ordinary static native execution
#endif
extern "C" {
int g_srw_visual_wait_active = 0;
extern int g_precise_mode, g_dirty_interp_active;
extern uint64_t g_guest_store_count, g_mmio_access_count;
extern uint32_t g_debug_last_store_pc;
extern void (*g_overlay_flush_pending_cycles)(void);
int srw_visual_wait_plain_word(const CPUState*,uint32_t);
unsigned char* memory_get_ram_ptr(void);
uint32_t psx_read_word(uint32_t);
void psx_write_word(uint32_t,uint32_t);
int dirty_ram_text_image_registered(void);
int dirty_ram_text_native_ok_ranges(const unsigned*,unsigned);
void dirty_ram_span_get(unsigned*,unsigned*);
int psx_netplay_active(void);
int psx_selfcheck_enabled(void);
}
namespace {
using namespace srw3::visual_wait;
Planner planner;
std::uint64_t generation=0;
std::uint64_t applications=0;
bool busy=false;
std::uint32_t word(const unsigned char* ram,std::uint32_t address) noexcept {
    std::uint32_t value=0;
    std::memcpy(&value,ram+(address-0x80000000u),sizeof value);
    return value;
}
bool native_wait(const unsigned char* ram) noexcept {
    constexpr unsigned ranges[]={0x000fcfe8u,0x98u};
    unsigned lo=0,hi=0;dirty_ram_span_get(&lo,&hi);
    if(lo<ranges[0]+ranges[1]&&hi>ranges[0])return false;
    return dirty_ram_text_image_registered()&&dirty_ram_text_native_ok_ranges(ranges,1)&&
        std::memcmp(ram+ranges[0],srw_visual_wait_expected,ranges[1])==0;
}
bool cache_warm() noexcept {
    if(g_psx_icache_active==0)return true;
    if(g_psx_icache_active!=1)return false;
    constexpr unsigned pcs[]={0x800fd010u,0x800fd020u,0x800fd058u,0x800fd060u};
    for(auto pc:pcs)if(g_psx_icache_tv[(pc&0xffcu)>>2]!=pc)return false;
    return true;
}
Cpu snapshot(const CPUState& c) noexcept {
    Cpu out;
    for(unsigned i=0;i<32;++i)out.gpr[i]=c.gpr[i];
    out.hi=c.hi;out.lo=c.lo;
    for(unsigned i=0;i<33;++i)out.read_absorb[i]=c.read_absorb[i];
    out.read_absorb_which=c.read_absorb_which;out.read_fudge=c.read_fudge;
    out.ld_which=c.ld_which_t;out.ld_absorb=c.ld_absorb;
    out.muldiv_done=c.muldiv_ts_done;out.gte_done=c.gte_ts_done;
    return out;
}
bool usable(CPUState* cpu,int safe) noexcept {
    return safe&&cpu&&g_srw_visual_wait_active&&generation&&srw_visual_skip_host_active()&&
        !g_psx_call_bail&&!g_psx_precise_slice&&!g_precise_mode&&!g_dirty_interp_active&&
        !g_ls_mode&&!g_ls_replay_active&&!g_ds_recording&&!g_psx_guest_time_frozen&&
        !g_psx_render_pass_active&&!g_event_step_conservative&&g_idle_skip_enabled==0&&
        !psx_netplay_active()&&!psx_selfcheck_enabled()&&
        g_psx_gcs_recip_q16==65536u&&!g_psx_cyc_batch&&!g_psx_cyc_local_acc&&
        !psx_in_device_service&&!g_overlay_flush_pending_cycles&&
        g_psx_ram_size==0x200000u&&g_psx_ram_mask==0x1fffffu&&
        !(cpu->cop0[12]&(1u<<16))&&cpu->read_word==psx_read_word&&cpu->write_word==psx_write_word;
}
}
extern "C" void srw_visual_wait_reset(void) {planner.reset();}
extern "C" void srw_visual_wait_boundary(int active) {
    if(g_srw_visual_wait_active&&!active) {
        const char* audit=std::getenv("PSX_SRW_VISUAL_SCOPE_AUDIT");
        if(audit&&std::strcmp(audit,"1")==0) {
            std::fprintf(stderr,"[srw-visual-wait] applications=%llu\n",static_cast<unsigned long long>(applications));
            std::fflush(stderr);
        }
    }
    planner.reset();
    applications=0;
    if(generation<std::numeric_limits<std::uint64_t>::max())++generation;
    g_srw_visual_wait_active=active&&generation<std::numeric_limits<std::uint64_t>::max();
}
extern "C" void srw_visual_wait_note(CPUState* cpu,uint32_t pc,int safe) {
    using namespace srw3::visual_wait;
    if(busy){planner.reset();return;}
    if((pc!=anchor&&pc!=inner)||!usable(cpu,safe)){planner.reset();return;}
    const auto sp=cpu->gpr[29];
    if((sp&3u)||sp<0x8013c800u||sp>0x801fffe0u||!srw_visual_wait_plain_word(cpu,sp+16u)){planner.reset();return;}
    auto* ram=memory_get_ram_ptr();
    if(!ram||!native_wait(ram)||!cache_warm()){planner.reset();return;}
    Observation observation;
    observation.scope=generation;observation.conditions=all_conditions;observation.pc=pc;
    observation.cycle=psx_cycle_count;observation.stores=g_guest_store_count;observation.mmio=g_mmio_access_count;
    observation.timeout_address=sp+16u;observation.timeout=word(ram,sp+16u);
    observation.vsync=word(ram,counter_address);observation.cpu=snapshot(*cpu);
    observation.distance=srw_visual_wait_internal_distance();
    const auto plan=planner.observe(observation);
    if(!plan)return;
    // Revalidate immediately before the only mutation. No guest re-entry,
    // callbacks, time advance, or asynchronous worker occurs between these.
    if(!usable(cpu,safe)||!native_wait(ram)||!cache_warm()||generation!=plan.scope||
       psx_cycle_count!=plan.cycle||g_guest_store_count!=plan.stores||
       !srw_visual_wait_plain_word(cpu,plan.timeout_address)||word(ram,plan.timeout_address)!=plan.old_timeout||
       srw_visual_wait_internal_distance()<=plan.cycles)return;
    busy=true;
    // The original isolated-cache path is excluded above. Preserve the normal
    // RAM write hooks and the equivalent number of guest stores. No event or
    // guest observer can run within this strictly event-free quiet prefix.
    g_debug_last_store_pc=0x800fd01cu;
    cpu->write_word(plan.timeout_address,plan.old_timeout-plan.iterations);
    g_guest_store_count+=plan.iterations-1u;
    psx_advance_cycles(plan.cycles);
    if(applications<std::numeric_limits<std::uint64_t>::max())++applications;
    busy=false;
}
