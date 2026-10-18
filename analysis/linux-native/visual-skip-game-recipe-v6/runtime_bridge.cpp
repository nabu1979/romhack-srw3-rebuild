/* Build-selected, read-only title decoder binding. No loggers or guest calls. */
#include "title_decoder.h"
#include "srw_visual_skip_host.h"
#include "cpu_state.h"
#if defined(PSX_OVERLAY_DLL_BUILD) || defined(PSX_COSIM) || (defined(PSX_PGXP) && PSX_PGXP)
#error Visual title bridge requires static native without COSIM or PGXP
#endif
extern "C" {
unsigned char* memory_get_ram_ptr(void);
unsigned memory_get_ram_bytes(void);
int dirty_ram_text_image_registered(void);
int dirty_ram_text_native_ok_ranges(const unsigned*,unsigned);
void dirty_ram_span_get(unsigned*,unsigned*);
extern int g_psx_precise_slice;
}
namespace {
using namespace srw3::visual_game;
struct RuntimeHost final:Host {
    std::uint64_t timeline() noexcept override {return srw_visual_skip_host_timeline_serial();}
    bool active() noexcept override {return srw_visual_skip_host_active()!=0;}
    bool begin(Lease l) noexcept override {return srw_visual_skip_host_begin(l.context.epoch,l.context.battle,l.context.prompt,l.serial)!=0;}
    bool end(Lease l) noexcept override {return srw_visual_skip_host_end(l.context.epoch,l.context.battle,l.context.prompt,l.serial)!=0;}
    bool cancel(Lease l) noexcept override {return srw_visual_skip_host_cancel(l.context.epoch,l.context.battle,l.context.prompt,l.serial)!=0;}
};
Decoder decoder;
RuntimeHost host;
bool busy=false,reentered=false;
// Hook-bearing parser/VM/input and original subdispatcher/admission/commit spans.
// A broader contiguous VM/input interval is deliberate; all must remain native.
constexpr unsigned ranges[]={0x5499c,0x254,0x69850,0x16b8,0x934f4,0x44,
                             0x957a8,0x604,0xd46d4,0x44,0xd5638,0x8c};
bool native_ok() noexcept {
    // Precise slices bypass additive native semantic notifications.
    // Reject the capability, never change the guest execution setting.
    if (g_psx_precise_slice != 0) return false;
    unsigned lo=0,hi=0;dirty_ram_span_get(&lo,&hi);
    for(unsigned i=0;i<12;i+=2)if(lo<ranges[i]+ranges[i+1]&&hi>ranges[i])return false;
    return dirty_ram_text_image_registered()&&dirty_ram_text_native_ok_ranges(ranges,6);
}
int title_health() {return native_ok()?1:0;}
Memory memory() noexcept {return {memory_get_ram_ptr(),memory_get_ram_bytes()};}
}
extern "C" void srw_visual_game_note(const CPUState* cpu,uint32_t event,uint32_t a,uint32_t b) {
    if(busy){reentered=true;return;}
    busy=true;
    decoder.note({cpu?cpu->gpr:nullptr},memory(),event,a,b,srw_visual_skip_host_register_title_health(title_health)==1&&native_ok(),host);
    busy=false;
    if(reentered){reentered=false;decoder.cancel(host);}
}
extern "C" int srw_visual_game_confirm(const CPUState* cpu,uint32_t synthetic) {
    if(busy){reentered=true;return 0;}
    busy=true;
    const bool accept=decoder.confirm({cpu?cpu->gpr:nullptr},memory(),synthetic,srw_visual_skip_host_register_title_health(title_health)==1&&native_ok(),host);
    busy=false;
    if(reentered){reentered=false;decoder.cancel(host);return 0;}
    return accept?1:0;
}
