// Private prototype additions; no new license grant.
// Backend conditions extracted from frozen neutral bridge; no fixture semantics.
#include "card_backend.hpp"
#include "cpu_state.h"
#include "../sfc-owned-trial/backend_ranges.hpp"
#include "../sfc-ordinary-saber-owner-v2/saber_endpoint.hpp"
#include "overlay_loader.h"
#include "overlay_capture.h"
#include "autocompile.h"
#if defined(PSX_HAS_OVERLAY_DISPATCH) || defined(PSX_OVERLAY_DLL_BUILD) || defined(PSX_COSIM) || (defined(PSX_PGXP) && PSX_PGXP)
#error Card runtime requires the pinned static native VM seam recipe
#endif
extern "C" {
extern int g_psx_precise_slice,g_ls_mode,g_ls_replay_active;
extern volatile int g_ds_recording;
extern int g_dma_exec_depth,g_psx_render_pass_active;
extern void (*g_overlay_flush_pending_cycles)(void);
unsigned char* memory_get_ram_ptr(void);
unsigned memory_get_ram_bytes(void);
int dirty_ram_text_image_registered(void);
int dirty_ram_text_native_ok_ranges(const unsigned*,unsigned);
void dirty_ram_span_get(unsigned*,unsigned*);
void psx_write_half(unsigned,unsigned short);
int psx_get_in_exception(void);
int savestate_title_blocked(void);
int psx_rewind_title_blocked(void);
int psx_rewind_is_open(void);
}
namespace srw3::production_card_native {
const char* error_name(BackendError e) noexcept {
 switch(e){case BackendError::none:return "none";case BackendError::cpu:return "cpu";case BackendError::mode:return "backend-mode";case BackendError::snapshot:return "snapshot-blocks";case BackendError::overlay:return "overlay-capture-compiler";case BackendError::forced_interpreter:return "forced-interpreter";case BackendError::native_ranges:return "native-ranges";case BackendError::memory:return "memory-geometry";}return "unknown-backend";
}
unsigned char* memory_bytes() noexcept {return memory_get_ram_ptr();}
unsigned memory_size() noexcept {return memory_get_ram_bytes();}
BackendError validate_backend(const CPUState* cpu) noexcept {
 if(!cpu||cpu->gpr[0]!=0||cpu->write_half!=psx_write_half)return BackendError::cpu;
 if(g_psx_precise_slice||g_ls_mode||g_ls_replay_active||g_ds_recording||g_dma_exec_depth||g_psx_render_pass_active||g_overlay_flush_pending_cycles||psx_get_in_exception()||(cpu->cop0[12]&0x10000u)||psx_rewind_is_open())return BackendError::mode;
 if(!savestate_title_blocked()||!psx_rewind_title_blocked())return BackendError::snapshot;
 int active=1,registered=1,depth=1,capture=1;unsigned progress=1;
 overlay_loader_get_status(&active,&registered,nullptr,nullptr,0,nullptr,0,nullptr,0,nullptr,nullptr,nullptr);
 overlay_loader_native_nesting(&depth,&progress);overlay_autocapture_get_status(&capture,nullptr,nullptr);
 if(active||registered||depth||progress||capture||autocompile_configured()||autocompile_busy())return BackendError::overlay;
 // Exactly the frozen ordinary-card executable ranges. Immutable scripts and
 // dispatch tables are separately compared by the unchanged core source guard.
 constexpr unsigned ranges[]={0x69aac,0x4a4,0x6a21c,0x34,0x6a5cc,0x900,0x6b608,0x670,0x6bc78,0x2068,0x6e3cc,0x48,0x57850,0x1d8,0x57f20,0x80};
 unsigned lo=0,hi=0;dirty_ram_span_get(&lo,&hi);
 for(unsigned i=0;i<sizeof(ranges)/sizeof(ranges[0]);i+=2)if(lo<ranges[i]+ranges[i+1]&&hi>ranges[i])return BackendError::forced_interpreter;
 if(!dirty_ram_text_image_registered()||!dirty_ram_text_native_ok_ranges(ranges,sizeof(ranges)/sizeof(ranges[0])/2))return BackendError::native_ranges;
 if(!memory_bytes()||memory_size()!=0x200000u)return BackendError::memory;
 return BackendError::none;
}
namespace {
BackendError ranges(const unsigned* values,unsigned count)noexcept{
 unsigned lo=0,hi=0;dirty_ram_span_get(&lo,&hi);
 for(unsigned i=0;i<count;++i)if(lo<values[2*i]+values[2*i+1]&&hi>values[2*i])return BackendError::forced_interpreter;
 if(!dirty_ram_text_native_ok_ranges(values,count))return BackendError::native_ranges;
 return BackendError::none;
}
}
BackendError validate_battle_backend(const CPUState* cpu)noexcept{
 auto e=validate_backend(cpu);if(e!=BackendError::none)return e;
 e=ranges(srw_owned_trial::native_ranges,srw_owned_trial::native_range_count);if(e!=BackendError::none)return e;
 return ranges(ordinary_saber_endpoint_v2::extra_native_ranges,ordinary_saber_endpoint_v2::extra_native_range_count);
}
BackendError validate_selection_backend(const CPUState* cpu)noexcept{
 auto e=validate_backend(cpu);if(e!=BackendError::none)return e;
 // Executable subsets of the frozen producer receipt source spans. Script,
 // table and loaded scene bytes are authenticated by the functional Gate.
 constexpr unsigned executable[]={0x69aac,0x2120,0x87300,0x200,0x934f4,0xd78,
  0x9b248,0x714,0xc02a8,0x3bc,0xc1f00,0x300,0xc1a58,0x110,
  0x89000,0x1500,0x697bc,0x54,0xdcce8,0x370,0xb9e28,0x120,0xbe3e8,0x1740,0xc06ac,0x1e0,0xc1d34,0x38,0xc8c9c,0x2e4,0xb4b78,0x54,0xb48d8,0x9c};
 return ranges(executable,sizeof(executable)/sizeof(executable[0])/2);
}
}
