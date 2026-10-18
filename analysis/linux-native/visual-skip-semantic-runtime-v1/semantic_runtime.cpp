#include "semantic_runtime.h"
#include "script_owner.hpp"
#include "audio_guard.hpp"
#include "task_guard.hpp"
#include "field_guard.hpp"
#include "expected_asset_data.hpp"
#include "expected_metadata.hpp"
#include "expected_bios.hpp"
#include "resource_catalog.hpp"
#include "cpu_state.h"
#include "game_notifications.h"
#include "srw_visual_skip_host.h"
#include "dma.h"
#include "overlay_loader.h"
#include <array>
#include <cstdio>
#include <cstdlib>
#include <cstring>
extern "C" {
unsigned char* memory_get_ram_ptr(void);
unsigned memory_get_ram_bytes(void);
int dirty_ram_text_image_registered(void);
int dirty_ram_text_native_ok_ranges(const unsigned*,unsigned);
void dirty_ram_span_get(unsigned*,unsigned*);
extern int g_psx_precise_slice,g_ls_mode,g_ls_replay_active,g_dma_exec_depth,g_psx_render_pass_active;
extern volatile int g_ds_recording;
extern void (*g_overlay_flush_pending_cycles)(void);
int psx_get_in_exception(void);
unsigned memory_get_bios_checksum(void);
int srw_visual_wait_plain_word(const CPUState*,unsigned);
void psx_write_byte(unsigned,unsigned char);
void psx_host_write_byte(unsigned,unsigned char);
int srw_sfc_owned_semantic_ready(void) noexcept;
int srw_semantic_no_frame_hooks(void);
}
namespace {
using namespace srw::semantic_skip;
namespace a=srw::semantic_skip::assets;
Owner owner(0);
struct Context {unsigned char* ram{};const CPUState* cpu{};} context;
std::uint64_t battle=0;
const char* refused_gate="unqualified";
std::array<std::uint32_t,6> prefix{};
std::uint32_t cfg=0,cfg20=0,cfg162=0;
bool busy=false,terminal=false,second_ready=false;
bool enabled() noexcept {static const bool value=[](){const auto p=std::getenv("PSX_SRW_SEMANTIC_SKIP");return p&&std::strcmp(p,"fixture-v1")==0;}();return value;}
void event(const char* label) noexcept {std::fprintf(stderr,"[srw-semantic] %s\n",label);std::fflush(stderr);}
[[noreturn]] void stop() noexcept {event("ownership-failure");std::_Exit(78);}
bool rawread(const void* v,std::uint32_t addr,std::uint8_t* out,std::size_t n) noexcept {
 const auto* c=static_cast<const Context*>(v);
 if(!c||!c->ram||!out||!n||n>0x200000||addr<0x80000000||addr>0x80200000u-n)return false;
 std::memcpy(out,c->ram+(addr-0x80000000u),n);return true;
}
std::uint32_t u(std::uint32_t addr,unsigned n=4) noexcept {std::uint8_t b[4]{};if(n>4||!rawread(&context,addr,b,n))stop();std::uint32_t v=0;for(unsigned i=0;i<n;++i)v|=std::uint32_t(b[i])<<(8*i);return v;}
bool equals(std::uint32_t addr,const std::uint8_t* b,std::size_t n) noexcept {return context.ram&&n<=0x200000&&addr>=0x80000000&&addr<=0x80200000u-n&&std::memcmp(context.ram+addr-0x80000000u,b,n)==0;}
bool protected_pointer(std::uint32_t p) noexcept {return (p>=a::kMain154Address&&p<a::kMain154Address+a::kOriginalMain154.size())||(p>=a::kMain57Address&&p<a::kMain57Address+a::kOriginalMain57.size());}
bool read_pair(void* v,const std::array<ReadSpan,2>& s) noexcept {for(const auto& r:s)if(r.address>UINT32_MAX||!rawread(v,static_cast<std::uint32_t>(r.address),r.bytes,r.size))return false;return true;}
bool plain() noexcept {
 if(!context.cpu||context.cpu->write_byte!=psx_write_byte||g_overlay_flush_pending_cycles||g_dma_exec_depth||g_psx_render_pass_active||g_ls_mode||g_ls_replay_active||g_ds_recording||g_psx_precise_slice||psx_get_in_exception()||!srw_semantic_no_frame_hooks())return false;
 for(auto r:std::array<std::array<unsigned,2>,2>{{{{a::kMain154Address,280}},{{a::kMain57Address,322}}}})
  for(unsigned p=r[0]&~3u;p<((r[0]+r[1]+3u)&~3u);p+=4)if(!srw_visual_wait_plain_word(context.cpu,p))return false;
 return memory_get_ram_ptr()==context.ram&&memory_get_ram_bytes()==0x200000;
}
bool write_pair(void*,const std::array<WriteSpan,2>& spans) noexcept {
 if(!plain())return false;
 // No callbacks, allocation, IRQ, cycle advance or guest call is possible in
 // admitted ordinary RAM stores. Preflight covers BOTH ranges before writing.
 for(const auto& r:spans)for(std::size_t i=0;i<r.size;++i)psx_host_write_byte(static_cast<unsigned>(r.address+i),r.bytes[i]);
 return true;
}
Memory memory()noexcept{return {&context,0x80000000,0x200000,read_pair,write_pair};}
constexpr unsigned native_ranges[]={0x54000,0x22000,0xcc274,0x14000,0xf0000,0x1c304};
bool native() noexcept {
 refused_gate="refused-native-source";
 int active=0,registered=0,depth=0;unsigned inprogress=0;
 overlay_loader_get_status(&active,&registered,nullptr,nullptr,0,nullptr,0,nullptr,0,nullptr,nullptr,nullptr);
 overlay_loader_native_nesting(&depth,&inprogress);
 if(active||registered||depth||inprogress){refused_gate="refused-native-overlay-owner";return false;}
 unsigned lo=0,hi=0;dirty_ram_span_get(&lo,&hi);
 for(unsigned i=0;i<6;i+=2)if(lo<native_ranges[i]+native_ranges[i+1]&&hi>native_ranges[i]){refused_gate="refused-native-forced-span";return false;}
 if(g_psx_precise_slice){refused_gate="refused-native-precise";return false;}
 if(!dirty_ram_text_image_registered()){refused_gate="refused-native-registration";return false;}
 constexpr const char* labels[]={"refused-native-game-code","refused-native-scene-code"};
 for(unsigned i=0;i<2;++i)if(!dirty_ram_text_native_ok_ranges(native_ranges+2*i,1)){refused_gate=labels[i];return false;}
 // OpenBIOS recognizes three ORIGINAL PsyQ return-site patterns and patches
 // their four-word slices. Authenticate those exact source-derived transforms;
 // every other SDK byte still requires the original registered reference.
 // This does not bless the modified routines for native execution. Their
 // existing dirty-code interpreter fallback remains unchanged.
 constexpr unsigned sdk_original[]={0xf0000,0x10a61c-0xf0000,
   0x10a62c,0x10be28-0x10a62c,0x10be38,0x10bea0-0x10be38,
   0x10beb0,0x10c304-0x10beb0};
 if(!dirty_ram_text_native_ok_ranges(sdk_original,4)){refused_gate="refused-native-sdk-code";return false;}
 if(!semantic_metadata::sdk_patches_match(context.ram)){refused_gate="refused-native-sdk-compatibility";return false;}
 return true;
}
bool static_data() noexcept {
 for(const auto& r:a::kImmutableRegions)if(!equals(r.address,r.bytes,r.size))return false;
 return semantic_metadata::dispatch_matches(context.ram)&&semantic_metadata::copied_helper_matches(context.ram)&&semantic_metadata::matches(context.ram,0x8011d1b8,128)&&semantic_metadata::matches(context.ram,0x8012a808,64);
}
bool metadata()noexcept {
 for(unsigned stream=0;stream<4;++stream){const auto base=0x80182a1cu+128*stream;for(unsigned off=0;off+2<=128;){const auto cmd=u(base+off,2);if(cmd==0xffff)break;if(cmd==15){off+=4;continue;}if((cmd!=16&&cmd!=17)||off+10>128)return false;
  const auto cell=0x8010c304u+2*(u(base+off+4,2)>>7);const auto row=0x8010c610u+5*u(cell,2);
  if(!semantic_metadata::matches(context.ram,cell,2)||!semantic_metadata::matches(context.ram,row,5))return false;off+=10;
 }}return true;
}
bool original_assets()noexcept {for(const auto& r:a::kLoadedAssetRegions)if(!equals(r.address,r.bytes,r.size))return false;return true;}
bool held_assets()noexcept {
 for(const auto& r:a::kLoadedAssetRegions){if(r.address==0x8015e6ac){if(!equals(r.address,r.bytes,r.size))return false;continue;}
  const std::size_t n=(r.address==0x801606ac)?280:322;
  if(!equals(r.address,r.bytes,0x2e)||!equals(r.address+0x2eu+n,r.bytes+0x2eu+n,r.size-0x2eu-n))return false;
 }
 return equals(a::kMain154Address,a::kReplacementMain154.data(),280)&&equals(a::kMain57Address,a::kReplacementMain57.data(),322);
}
bool binding_refusal(const char* label)noexcept {refused_gate=label;return false;}
bool callbacks()noexcept {
 constexpr unsigned frames[]={0x80054e30,0x800554fc,0x8005ab54,0x8005be78,0x800d45c4,0x800cc748,0,0,0,0,0,0,0,0,0,0};
 // Slot4 is registered only by the separate VM7F/02 setup. The admitted
 // 11E5C -> 183EC path does not invoke it. Retain either original absence or
 // that exact classified leaf; task/scene callbacks and all other slots stay
 // exact. This is not permission for an unknown frame callback.
 for(unsigned i=0;i<16;++i){const auto value=u(0x8015bd30+4*i);if(value!=frames[i]&&(i!=4||value!=0))return binding_refusal("refused-callback-frame-table");}
 if(u(0x8012a978)>=64||u(0x8012a978)!=u(0x8012a97c)||u(0x8012a858)>1||u(0x8012a85c)!=0x800696f4||u(0x8012a848)!=0x8012a808)return binding_refusal("refused-callback-gpu-queue");
 constexpr unsigned mmio[]={0x1f801810,0x1f801814,0x1f8010a0,0x1f8010a4,0x1f8010a8,0x1f8010e0,0x1f8010e4,0x1f8010e8,0x1f8010f0};
 for(unsigned i=0;i<9;++i)if(u(0x8012a954+4*i)!=mmio[i])return binding_refusal("refused-callback-gpu-mmio");
 if(u(0x8012a852,1)!=0||u(0x8012a84c)!=0x8010a810||u(0x80125510)!=0x801254f0||u(0x80125518)!=0x1f801074||u(0x80124418)!=0x1f801814||u(0x8012441c)!=0x1f801110)return binding_refusal("refused-callback-sdk-bindings");
 constexpr std::array<std::array<unsigned,2>,5> irq_mmio{{
  {{0x80125514,0x1f801070}},{{0x8012551c,0x1f8010f0}},
  {{0x80125554,0x1f801114}},{{0x80125560,0x1f8010f4}},{{0x80125584,0x1f801080}}}};
 for(const auto& binding:irq_mmio)if(u(binding[0])!=binding[1])return binding_refusal("refused-callback-irq-mmio");
 constexpr unsigned sdk[]={0x800fda2c,0x800fd4bc,0x800fd214,0x800fd604,0x800fd804,0x800fd6a4,0x80124488};
 for(unsigned i=0;i<7;++i)if(u(0x801254f4+4*i)!=sdk[i])return binding_refusal("refused-callback-sdk-dispatch");
 for(unsigned i=0;i<7;++i){const auto c=u(0x80125564+4*i);if(i==2){if(c&&c!=0x80106bf0)return binding_refusal("refused-callback-dma-target");}else if(c!=(i==4?0x800f0c5cu:0u))return binding_refusal("refused-callback-dma-target");}
 return true;
}
bool bios_events()noexcept {
 if(memory_get_bios_checksum()!=semantic_bios::checksum||!semantic_bios::matches(context.ram))return binding_refusal("refused-bios-bindings");
 const auto alias=u(0x80000120),n=u(0x80000124);
 const auto segment=alias&0xe0000000u;
 if(segment!=0&&segment!=0x80000000u&&segment!=0xa0000000u)return binding_refusal("refused-bios-event-alias");
 const auto phys=alias&0x1fffffffu;
 // A bounded fixture policy, not a claimed BIOS allocator maximum.
 if((phys&3)||phys<0xa000||phys>=0x10000||!n||n%28||n>64*28||n>0x10000-phys)return binding_refusal("refused-bios-event-extent");
 const auto base=0x80000000u+phys;
 for(unsigned i=0;i<n/28;++i){const auto r=base+28*i,st=u(r+4);if(u(r+16)!=0)return binding_refusal("refused-bios-event-callback");if(st!=0&&(st!=0x1000&&st!=0x2000&&st!=0x4000))return binding_refusal("refused-bios-event-status");if(st&&u(r+12)!=0x2000)return binding_refusal("refused-bios-event-mode");}
 const auto handle=u(0x801239f0);if((handle>>16)!=0xf100||(handle&0xffff)>=n/28)return binding_refusal("refused-bios-audio-handle");
 const auto r=base+28*(handle&0xffff),st=u(r+4);
 if(!(u(r)==0xf0000009&&u(r+8)==0x20&&u(r+12)==0x2000&&u(r+16)==0&&(st==0x2000||st==0x4000)))return binding_refusal("refused-bios-audio-event");
 return true;
}
bool no_live_references()noexcept {
 const auto count=u(0x80153352,2),records=u(0x80153360);if(count!=64||records!=0x8018201c)return false;
 for(unsigned i=0;i<64;++i)if(protected_pointer(u(records+40*i+16))||protected_pointer(u(records+40*i+20)))return false;
 for(unsigned i=0;i<32;++i){const auto p=0x80153350+520+16*i;if(u(p+1,1)!=255&&protected_pointer(u(p+4)))return false;}
 const auto d=u(0x8013bf98);if(d>32)return false;
 for(unsigned i=0;i<d;++i)if(protected_pointer(u(0x80150d08+4*i)))return false;
 return !protected_pointer(u(0x8013bf78));
}
bool same_prefix()noexcept {if(u(0x8013bf98)!=7||u(0x80150d20)!=0x80011e61)return false;for(unsigned i=0;i<6;++i)if(u(0x80150d08+4*i)!=prefix[i])return false;return true;}
bool queues_quiet()noexcept {
 constexpr unsigned B=0x801564b0;
 const auto wr=u(B+16),rd=u(B+20);
 if(u(B+329,1)||wr!=rd||wr<B+24||wr>=B+280||((wr-B-24)&3))return false;
 if(u(0x80150d50)!=2||u(0x80150d54)||u(0x80150d5c)>1||u(0x80150d64)>7)return false;
 const auto cur=u(0x80150d58);if(cur!=UINT32_MAX&&cur>7)return false;
 for(unsigned i=0;i<8;++i){const auto v=u(0x801562a0+36*i);if(v!=0x80&&v!=0x81&&v!=0x8a)return false;}
 return true;
}
bool second_audio()noexcept {
 constexpr unsigned B=0x801564b0,Pool=0x8015bd78;
 if(!queues_quiet()||u(0x80151450)&0x19cu||!(u(0x80151450)&2)||u(0x8013bf98)!=10||u(0x8013bf7c)!=a::kOriginalMain57[0]||u(0x801636ac,2)!=0x2e)return false;
 for(unsigned i=0;i<6;++i)if(u(0x80150d08+4*i)!=prefix[i])return false;
 constexpr unsigned returns[]={0x80011e61,0x80018460,0x8016075b,0x80018c08};
 for(unsigned i=0;i<4;++i)if(u(0x80150d20+4*i)!=returns[i])return false;
 if(u(0x8015d6d8,2)!=5||u(0x8015d724,2)!=1)return false;
 for(unsigned i=0;i<5;++i)if(u(0x8015ce58+4*i)!=Pool+176*i||u(0x8015ced8+64*i))return false;
 const auto bs=u(B+331,1),bh=u(B+332,2),bv=u(B+334,2);
 const bool on=bs==0x81&&u(B+330,1)==0&&bh<5&&bv<16;
 if(!on&&!(bs==0x80&&!u(B+330,1)&&bh==0xffff&&bv==0xffff))return false;
 unsigned owners=on?1u<<bh:0,banks=on?1u<<bv:0;
 if(on&&(u(0x80157740+bv,1)!=1||u(Pool+176*bh+38,1)!=bv))return false;
 std::array<unsigned,4> ids{},counts{},handles{};
 for(unsigned i=0;i<4;++i){
  ids[i]=u(B+1380+2*i,2);counts[i]=u(B+1376+i,1);handles[i]=u(B+1404+2*i,2);
  if(ids[i]!=(i==0?0u:i==1?19u:0xffffu))return false;
  if(i>=2){if(counts[i])return false;continue;}
  if(counts[i]!=(i==0?57u:1u)||handles[i]>=16||(banks&(1u<<handles[i]))||u(0x80157740+handles[i],1)!=1)return false;
  banks|=1u<<handles[i];
 }
 for(unsigned i=0;i<4;++i){const auto tag=u(B+1388+2*i,2),h=u(B+1396+2*i,2);if(tag==0xffff)continue;
  if(h>=5||(owners&(1u<<h)))return false;unsigned slot=0;while(slot<2&&ids[slot]!=(tag>>6))++slot;
  if(slot==2||(tag&63)>=counts[slot]||u(Pool+176*h+38,1)!=handles[slot])return false;owners|=1u<<h;
 }
 return u(0x801576a0)==(0xffffffe0u|owners)&&bool(srw_audio_v1::qualify_resources({&context,rawread},srw_audio_private_v1::catalog()));
}
bool terminal_audio()noexcept {
 constexpr unsigned B=0x801564b0;
 if(!queues_quiet())return false;
 for(unsigned i=0;i<4;++i)if(u(B+1388+2*i,2)!=0xffff)return false;
 for(unsigned i=1;i<4;++i)if(u(B+1380+2*i,2)!=0xffff||u(B+1376+i,1))return false;
 // Original sound update owns key-off and any valid ADSR release tail.
 // This condition excludes queued future starts; it does not reset the SPU.
 return true;
}
const char* task_refusal(srw_tasks_v1::Reject reason)noexcept {
 switch(reason){
 case srw_tasks_v1::Reject::none:return "refused-task-none";
 case srw_tasks_v1::Reject::unreadable:return "refused-task-unreadable";
 case srw_tasks_v1::Reject::allocation_mode:return "refused-task-allocation-mode";
 case srw_tasks_v1::Reject::task_array:return "refused-task-task-array";
 case srw_tasks_v1::Reject::private_signal:return "refused-task-private-signal";
 case srw_tasks_v1::Reject::secondary_stream:return "refused-task-secondary-stream";
 case srw_tasks_v1::Reject::relation:return "refused-task-relation";
 case srw_tasks_v1::Reject::unknown_task:return "refused-task-unknown-task";
 case srw_tasks_v1::Reject::pending_count:return "refused-task-pending-count";
 case srw_tasks_v1::Reject::pending_task:return "refused-task-pending-task";
 case srw_tasks_v1::Reject::pending_duplicate:return "refused-task-pending-duplicate";
 case srw_tasks_v1::Reject::pending_replacement:return "refused-task-pending-replacement";
 case srw_tasks_v1::Reject::setup_buffers:return "refused-task-setup-buffers";
 case srw_tasks_v1::Reject::pool_identity:return "refused-task-pool-identity";
 case srw_tasks_v1::Reject::pool_total:return "refused-task-pool-total";
 case srw_tasks_v1::Reject::pool_absent_count:return "refused-task-pool-absent-count";
 case srw_tasks_v1::Reject::pool_interval:return "refused-task-pool-interval";
 case srw_tasks_v1::Reject::pool_overlap_or_gap:return "refused-task-pool-overlap-or-gap";
 case srw_tasks_v1::Reject::palette_extent:return "refused-task-palette-extent";
 }
 return "refused-task-invalid-category";
}
const char* audio_refusal(srw_audio_v1::Reject reason)noexcept {
 switch(reason){
 case srw_audio_v1::Reject::none:return "refused-audio-none";
 case srw_audio_v1::Reject::missing_proof:return "refused-audio-missing-proof";
 case srw_audio_v1::Reject::unreadable:return "refused-audio-unreadable";
 case srw_audio_v1::Reject::expected_table:return "refused-audio-expected-table";
 case srw_audio_v1::Reject::ring:return "refused-audio-ring";
 case srw_audio_v1::Reject::cd:return "refused-audio-cd";
 case srw_audio_v1::Reject::callbacks:return "refused-audio-callbacks";
 case srw_audio_v1::Reject::text_mode:return "refused-audio-text-mode";
 case srw_audio_v1::Reject::text_stream:return "refused-audio-text-stream";
 case srw_audio_v1::Reject::future_voice:return "refused-audio-future-voice";
 case srw_audio_v1::Reject::pool_shape:return "refused-audio-pool-shape";
 case srw_audio_v1::Reject::bgm_owner:return "refused-audio-bgm-owner";
 case srw_audio_v1::Reject::sfx_owner:return "refused-audio-sfx-owner";
 case srw_audio_v1::Reject::allocation_mask:return "refused-audio-allocation-mask";
 case srw_audio_v1::Reject::bank_owner:return "refused-audio-bank-owner";
 case srw_audio_v1::Reject::selected_sound:return "refused-audio-selected-sound";
 case srw_audio_v1::Reject::sequence_bank:return "refused-audio-sequence-bank";
 case srw_audio_v1::Reject::voice_hook:return "refused-audio-voice-hook";
 case srw_audio_v1::Reject::resource_catalog:return "refused-audio-resource-catalog";
 case srw_audio_v1::Reject::resource_range:return "refused-audio-resource-range";
 case srw_audio_v1::Reject::resource_bytes:return "refused-audio-resource-bytes";
 case srw_audio_v1::Reject::sequence_cursor:return "refused-audio-sequence-cursor";
 }
 return "refused-audio-invalid-category";
}
bool certificate()noexcept {
 // Required closures are runtime conditions; no saved preconfirmation state
 // is used as evidence for the current D5660 occurrence. Every label is fixed
 // source text, never a guest value, address, input or argument.
#define GATE(check,label) do {if(!(check)){refused_gate=label;return false;}}while(false)
 GATE(srw_sfc_owned_semantic_ready(),"refused-sfc-owner");
 GATE(plain(),"refused-host-store"); if(!native())return false;
 DMADebugState dma{};dma_debug_get_state(&dma);
 for(const auto& channel:dma.channels)GATE(!channel.active&&!(channel.chcr&0x01000000u),"refused-device-transfer");
 GATE(static_data(),"refused-static-tables"); GATE(original_assets(),"refused-loaded-assets");
 GATE(srw_semantic_fields::qualify({&context,rawread},context.cpu->gpr),"refused-entry-fields");
 GATE(metadata(),"refused-text-metadata");
 const auto tasks=srw_tasks_v1::qualify_entry({&context,rawread});
 if(!tasks){refused_gate=task_refusal(tasks.reason);return false;}
 if(!callbacks())return false;
 if(!bios_events())return false;
 GATE(u(0x801564b0+1380,2)==0&&u(0x801564b0+1382,2)==3&&u(0x801564b0+1384,2)==0xffff&&u(0x801564b0+1386,2)==0xffff,"refused-sound-bank-profile");
 // Obligations bind the fixed original-origin fixture, finite retained task
 // graph and original loader/consumer route, not arbitrary corrupted saves.
 // The implementation contract maps each field to its source and live gate.
 const srw_audio_v1::Proofs proof{true,true,true,true,true,true,true,true,true,true,true};
 const auto audio=srw_audio_v1::qualify({&context,rawread},srw_audio_v1::kOriginalSequenceDispatch,proof,srw_audio_private_v1::catalog());
 if(!audio){refused_gate=audio_refusal(audio.reason);return false;}
#undef GATE
 return true;
}
void synchronize(std::uint64_t e)noexcept {if(!e)stop();if(owner.timeline()!=e){if(e<owner.timeline())stop();const auto r=owner.change_timeline(e);if(r.disposition==Disposition::stop_dispatch)stop();battle=0;terminal=false;second_ready=false;}}
}
extern "C" int srw_semantic_health(void) {
 if(!enabled())return 1;
 const auto e=static_cast<std::uint64_t>(srw_visual_skip_host_timeline_serial());synchronize(e);
 if(owner.state()!=State::installed)return 1;
 if(busy||!native()||!static_data()||!held_assets()||u(0x8013bd3c)!=cfg||u(cfg+20)!=cfg20||u(cfg+162,1)!=cfg162)return 0;
 return 1;
}
extern "C" void srw_semantic_host_cancel(int new_timeline) {
 if(!enabled())return;
 if(new_timeline){synchronize(srw_visual_skip_host_timeline_serial());return;}
 if(owner.state()==State::installed){event("failed-same-timeline-cancel");stop();}
}
extern "C" void srw_semantic_host_end(void) {
 if(!enabled())return;
 synchronize(srw_visual_skip_host_timeline_serial());
 if(owner.state()==State::installed){event("failed-unrestored-end");stop();}
 if(owner.state()==State::completed){if(!second_ready||!terminal_audio()){event("failed-terminal-audio");stop();}event("audio-cleanup");}
}
extern "C" void srw_semantic_reentered(void) {if(enabled()&&owner.state()==State::installed)stop();}
extern "C" void srw_semantic_note(const CPUState* cpu,std::uint32_t ev,std::uint64_t e,std::uint64_t b,int active,int normal_terminal) {
 if(!enabled())return;
 if(busy)stop();busy=true;synchronize(e);
 if(owner.state()==State::installed){
  context.cpu=cpu;if(!active||b!=battle||!cpu||!held_assets()){event("failed-active-binding");stop();}
  if(ev==SRW_VISUAL_VM_DISPATCH&&u(0x8013bf78)==0x801636db){
   if(second_ready||!second_audio()){event("failed-second-resource");stop();}second_ready=true;event("second-resource-ready");
  }
  if(ev==SRW_VISUAL_VM_DISPATCH&&u(0x8013bf78)==0x80018461&&u(0x8013bf7c)==0x70){
   const bool valid=second_ready&&same_prefix()&&no_live_references()&&queues_quiet()&&plain();
   PhaseProof p{valid,valid,valid,valid,valid,valid,true};const auto r=owner.phase({e,b},p,memory());
   if(r.outcome!=Outcome::restored){event("failed-restoration");stop();}event("restored");
  }
 }else if(owner.state()==State::completed){if(normal_terminal&&!terminal){terminal=true;event("normal-terminal");}}
 else if(ev==SRW_VISUAL_ANIMATION_BEGIN&&active){
  context={memory_get_ram_ptr(),cpu};
  if(memory_get_ram_bytes()!=0x200000||!context.ram||!cpu||!certificate()){event(refused_gate);busy=false;return;}
  for(unsigned i=0;i<6;++i)prefix[i]=u(0x80150d08+4*i);
  cfg=u(0x8013bd3c);cfg20=u(cfg+20);cfg162=u(cfg+162,1);battle=b;
  InstallRequest r;r.token={e,b};r.addresses={a::kMain154Address,a::kMain57Address};r.original={a::kOriginalMain154,a::kOriginalMain57};r.replacement={a::kReplacementMain154,a::kReplacementMain57};
  r.proof={true,true,true,true,true,true,true,true};const auto result=owner.install(r,memory());
  if(result.outcome!=Outcome::installed) {if(result.disposition==Disposition::stop_dispatch)stop();event("refused-before-write");}else event("installed");
 }
 busy=false;
}
