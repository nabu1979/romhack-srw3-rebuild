// Dedicated experimental bridge. Original game HP/resource/death writes remain
// in guest code. No guest observer, new diagnostic logger or per-battle RNG reset.
#include "runtime_owner.hpp"
#include "lifecycle_outcome.hpp"
#include "../sfc-owned-trial/backend_ranges.hpp"
#include "../sfc-rng-wire/sfc_rng_wire.hpp"
#include "../sfc-fixed-exchange/sha256.hpp"
#include "cpu_state.h"
#include "overlay_loader.h"
#include "overlay_capture.h"
#include "autocompile.h"
#include <atomic>
#include <cinttypes>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <stdexcept>
#include <vector>
#if defined(PSX_HAS_OVERLAY_DISPATCH) || defined(PSX_OVERLAY_DLL_BUILD) || defined(PSX_COSIM) || (defined(PSX_PGXP) && PSX_PGXP)
#error Dedicated lethal trial requires static generated dispatch without overlays/COSIM/PGXP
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
void psx_mod_set_savestate_blocked(int);
void psx_mod_set_rewind_blocked(int);
int savestate_title_blocked(void);
int psx_rewind_title_blocked(void);
int psx_rewind_is_open(void);
}
namespace {
namespace m=srw3::sfc_owned_lethal_trial;
namespace c=m::cleanup;
namespace r=srw_lethal_runtime;
std::atomic_flag busy=ATOMIC_FLAG_INIT;
bool ready=false;
bool outcome_audit=false;
r::State state{};
r::Source source{};
std::vector<unsigned char> boot;
constexpr const char* profile="experimental-two-owned-enemy-v1";
constexpr const char* continuation_profile="experimental-two-owned-enemy-reference-once-v1";
constexpr const char* boot_sha="2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319";
constexpr unsigned extra_native_ranges[]={
    0x957a8,0x9f8, // complete original commit and lethal helper
    0x69aac,0x2b4, // original VM dispatcher/continuations through69D5C
    0x69de0,0x60,  // original05 relative call and split continuation
    0x69f18,0x38,  // original08 pop handler
    0x8b718,0x44,  // original90 subdispatcher
    0x8c2d8,0xf8,  // original dead-enemy removal scan
};
constexpr unsigned static_spans[]={
    0x21458,0x664,0x27e6c,0x644,0x2bd58,0x14d0,
    0x253dc,58,0x2b3b9,31,0x308e0,17,0x25096,62,0x29fe7,49,0x30627,17,
    0x11de2c,4,0x122770,12,0x11e4f,2,0x11ee9,0x68,
    0x11e85,0x10, // nested cleanup call, its return and later outer08
    0x121f4,0x44,0x173b1,1,
};
[[noreturn]] void stop(const char* site,const char* why) noexcept {
    // Failure report only; no recurring trace, telemetry or guest logger.
    std::fprintf(stderr,"SRW_SFC_LETHAL rejected site=%s reason=%s; no fallback\n",site,why);
    std::fflush(stderr);std::_Exit(86);
}
void require(bool yes,const char* why){if(!yes)throw std::runtime_error(why);}
template<class E>void check(E e,const char* why){require(static_cast<unsigned>(e)==0,why);}
// Existing fatal report uses the adapter's bounded error classification only.
// Optional successful-boundary output below contains only host outcome counts.
void check(r::Error e,const char*){require(e==r::Error::none,r::error_name(e));}
std::vector<unsigned char> read_file(const char* variable,std::size_t exact,std::size_t maximum){
    const char* path=std::getenv(variable);require(path&&*path,"missing explicit source/fixture input");
    std::ifstream file(path,std::ios::binary|std::ios::ate);require(bool(file),"input open");
    const auto n=file.tellg();require(n>0&&n<=static_cast<std::streamoff>(maximum),"input size");
    const auto size=static_cast<std::size_t>(n);require(!exact||size==exact,"input exact size");
    file.seekg(0);std::vector<unsigned char> value(size);
    require(bool(file.read(reinterpret_cast<char*>(value.data()),static_cast<std::streamsize>(size))),"input read");return value;
}
unsigned le(const std::vector<unsigned char>& value,std::size_t p,unsigned n){
    require(p<=value.size()&&n<=value.size()-p,"source bounds");unsigned result=0;
    for(unsigned i=0;i<n;++i)result|=unsigned(value[p+i])<<(8*i);
    return result;
}
m::Digest digest(const std::vector<unsigned char>& bytes){
    const auto hex=fixed_exchange::sha256(bytes);m::Digest d{};
    auto nib=[](char c){return unsigned(c>='a'?c-'a'+10:c-'0');};
    for(unsigned i=0;i<32;++i)d[i]=static_cast<unsigned char>((nib(hex[2*i])<<4)|nib(hex[2*i+1]));
    return d;
}
m::Digest text_digest(const char* text){return digest(std::vector<unsigned char>(text,text+std::strlen(text)));}
m::Policy profile_policy(const char* value){
    if(value&&std::strcmp(value,profile)==0)return m::Policy::explicit_experimental_mixed_reference;
    if(value&&std::strcmp(value,continuation_profile)==0)return m::Policy::explicit_experimental_post_enemy_reference_once;
    throw std::runtime_error("explicit experimental profile required");
}
bool enabled(){
    const char* value=std::getenv("SRW_SFC_OWNED_LETHAL_TRIAL");
    if(!ready&&(!value||!*value))return false;
    const auto policy=profile_policy(value);
    if(ready)require(state.model.policy==policy,"experimental profile changed after initialization");
    const char* old=std::getenv("SRW_SFC_OWNED_TRIAL");require(!old||!*old,"v1 and lethal profile conflict");return true;
}
bool outcome_option(){
    const char* value=std::getenv("SRW_SFC_LETHAL_OUTCOME_AUDIT");
    require(!value||!*value||std::strcmp(value,"1")==0,"outcome audit option");
    return value&&*value;
}
void report_outcome(m::outcome::Event event,m::Route route){
    if(!outcome_audit)return;
    m::outcome::Summary summary{};
    require(m::outcome::summarize(state.model,event,route,summary),"host outcome state");
    // Only route and completed host-model counts. No guest read, actor ID,
    // arithmetic/RNG value, PC, or success claim before causal cleanup.
    std::fprintf(stderr,"SRW_SFC_LETHAL outcome=%s route=%s owned_completed=%u reference_completed=%" PRIu64 " cleanup_completed=%" PRIu64 "\n",
        event==m::outcome::Event::admitted?"admitted":"cleanup-completed",
        summary.route==m::Route::owned?"owned":"reference",summary.owned_completed,
        summary.reference_completed,summary.cleanup_completed);
    std::fflush(stderr);
}
void load(){
    if(ready)return;
    const auto policy=profile_policy(std::getenv("SRW_SFC_OWNED_LETHAL_TRIAL"));
    outcome_audit=outcome_option();
    const auto rom=read_file("SRW_SFC_OWNED_ROM",fixed_exchange::rom_size,fixed_exchange::rom_size);
    source.values=fixed_exchange::verify(rom);source.verified_source=digest(rom);
    for(unsigned i=0;i<2;++i){source.capability[i]=le(rom,source.values.actors[i].unit_record+7,1);
        source.attributes[i]=le(rom,source.values.actors[i].weapon_record,2);}
    boot=read_file("SRW_SFC_OWNED_BOOT",0,0x400000);
    require(fixed_exchange::sha256(boot)==boot_sha&&le(boot,0x18,4)==0x80010000u,"pinned UI BOOT");
    const auto wire=read_file("SRW_SFC_OWNED_RNG_FIXTURE",srw3::sfc_rng_wire::wire_size,srw3::sfc_rng_wire::wire_size);
    m::resolution::RngState rng{};
    check(srw3::sfc_rng_wire::decode(wire.data(),wire.size(),rng),"explicit RNG fixture wire");
    const m::Binding binding{source.verified_source,text_digest(policy==m::Policy::explicit_experimental_mixed_reference?profile:continuation_profile),
        text_digest("fixed-ordered-slot62-row22-224-322-to-slot7-row9-211-170;fresh-live-current-morale-ammo;EN1=91/80;EN2=91|96/80;no-carrier2;second-header26-only"),
        text_digest("BOOT2c8fb04e:11E87>11EE9;95DA4>11EF0>8C2D8/8C3C8>11F50/69F18/69F48>11E8B>11E94/69F18/69F48>69D38:173B2;enemy-only")};
    check(r::initialize(state,binding,rng,policy),"owner initialize");ready=true;
}
r::Memory memory(){return {memory_get_ram_ptr(),memory_get_ram_bytes()};}
bool overlap(unsigned lo,unsigned hi,const unsigned* spans,unsigned count){
    for(unsigned i=0;i<count;++i)if(lo<spans[2*i]+spans[2*i+1]&&hi>spans[2*i])return true;
    return false;
}
void backend(const CPUState* cpu){
    require(cpu&&cpu->gpr[0]==0&&cpu->write_half==psx_write_half,"CPU/store callback");
    require(!g_psx_precise_slice&&!g_ls_mode&&!g_ls_replay_active&&!g_ds_recording&&
        !g_dma_exec_depth&&!g_psx_render_pass_active&&!g_overlay_flush_pending_cycles&&
        !psx_get_in_exception()&&!(cpu->cop0[12]&0x10000u)&&!psx_rewind_is_open(),"backend mode");
    if(state.model.last_epoch)require(savestate_title_blocked()&&psx_rewind_title_blocked(),"lifetime reset");
    int active=1,registered=1,depth=1,capture=1;std::uint32_t progress=1;
    overlay_loader_get_status(&active,&registered,nullptr,nullptr,0,nullptr,0,nullptr,0,nullptr,nullptr,nullptr);
    overlay_loader_native_nesting(&depth,&progress);
    overlay_autocapture_get_status(&capture,nullptr,nullptr);
    require(!active&&!registered&&!depth&&!progress&&!capture&&!autocompile_configured()&&!autocompile_busy(),"overlay/capture/compiler must be disabled");
    unsigned lo=0,hi=0;dirty_ram_span_get(&lo,&hi);
    constexpr unsigned extra_count=sizeof(extra_native_ranges)/sizeof(extra_native_ranges[0])/2;
    require(!srw_owned_trial::forced_native_overlap(lo,hi)&&!overlap(lo,hi,extra_native_ranges,extra_count),"forced interpreter overlaps semantic hooks");
    require(dirty_ram_text_image_registered()&&
        dirty_ram_text_native_ok_ranges(srw_owned_trial::native_ranges,srw_owned_trial::native_range_count)&&
        dirty_ram_text_native_ok_ranges(extra_native_ranges,extra_count),"clean native semantic ranges");
    const auto mem=memory();require(mem.bytes&&mem.size==0x200000u,"RAM geometry");
    for(unsigned i=0;i<sizeof(static_spans)/sizeof(static_spans[0]);i+=2){
        const unsigned p=static_spans[i],n=static_spans[i+1];const std::size_t file=p-0x10000u+0x800u;
        require(p<=mem.size&&n<=mem.size-p&&file<=boot.size()&&n<=boot.size()-file,"static bounds");
        require(std::memcmp(mem.bytes+p,boot.data()+file,n)==0,"static PS1 code/data changed");}
    // Only the copied scope code is immutable; nested death scripts may update
    // title-cache metadata elsewhere. This is an explicit interpreter interval.
    require(std::memcmp(mem.bytes+0x15dd00,boot.data()+0x12cbcc,0xf4)==0,"copied title scope code changed");
}
struct Scope{Scope(){if(busy.test_and_set())stop("reentry","concurrent/nested bridge");}~Scope(){busy.clear();}};
template<class F>int call(CPUState* cpu,const char* site,F fn,bool admission=false)noexcept{
    try{Scope scope;if(!enabled())return 0;if(!ready&&!admission)return 0;load();backend(cpu);return fn();}
    catch(const std::exception& e){stop(site,e.what());}catch(...){stop(site,"unknown bridge failure");}
}
bool waiting(){return state.model.phase==m::Phase::awaiting_cleanup;}
template<class F>int cleanup_call(CPUState* cpu,const char* site,F fn)noexcept{
    // Hooks are present in ordinary VM functions too. No owner exists before
    // admission or after a completed epoch; those unrelated calls stay original.
    if(!ready||!waiting())return 0;
    return call(cpu,site,[&]{check(fn(),"causal cleanup guard");return 0;});
}
}
extern "C" int srw_sfc_lethal_admit(CPUState* cpu)noexcept{
    return call(cpu,"admit",[&]{check(r::admit(memory(),cpu->gpr,source,state),"admission/eligibility");
        psx_mod_set_savestate_blocked(1);psx_mod_set_rewind_blocked(1);
        report_outcome(m::outcome::Event::admitted,state.model.active.route);return 1;},true);
}
extern "C" int srw_sfc_lethal_evasion(CPUState* cpu)noexcept{
    return call(cpu,"evasion",[&]{check(r::evasion(memory(),cpu->gpr,state),"evasion boundary");
        if(state.model.active.route==m::Route::reference)return 0;
        cpu->gpr[2]=0;return 1;});
}
extern "C" int srw_sfc_lethal_barrier(CPUState* cpu)noexcept{
    return call(cpu,"barrier",[&]{check(r::barrier(memory(),cpu->gpr,state),"barrier boundary");
        if(state.model.active.route==m::Route::reference)return 0;
        cpu->gpr[2]=0;return 1;});
}
extern "C" int srw_sfc_lethal_publish(CPUState* cpu)noexcept{
    return call(cpu,"publish",[&]{
        if(state.model.active.route==m::Route::reference){m::Route route=m::Route::none;
            check(m::hook_route(state.model,state.model.active,route),"latched reference route");return 0;}
        r::State next{};r::Publication publication{};
        check(r::prepare_publication(memory(),cpu->gpr,state,next,publication),"publication boundary");
        psx_store_cycle_barrier();cpu->write_half(publication.result_address,static_cast<unsigned short>(publication.flags));
        const auto mem=memory();const unsigned p=publication.result_address-0x80000000u;
        require((unsigned(mem.bytes[p])|(unsigned(mem.bytes[p+1])<<8))==publication.flags,"publication store");
        cpu->gpr[18]=publication.damage;state=next;return 1;});
}
extern "C" int srw_sfc_lethal_commit_enter(CPUState* cpu)noexcept{
    return call(cpu,"commit-enter",[&]{check(r::commit_enter(memory(),cpu->gpr,state),"original commit admission");return 0;});
}
extern "C" int srw_sfc_lethal_commit_finish(CPUState* cpu,unsigned ret)noexcept{
    return call(cpu,"commit-finish",[&]{check(r::commit_finish(memory(),cpu->gpr,ret,state),"original commit endpoint");return 0;});
}
extern "C" int srw_sfc_lethal_cleanup_scan_enter(CPUState* cpu)noexcept{
    return cleanup_call(cpu,"scan-enter",[&]{return c::scan_enter(memory(),cpu->gpr,state.model,state.cleanup);});
}
extern "C" int srw_sfc_lethal_cleanup_scan_finish(CPUState* cpu,unsigned ret)noexcept{
    return cleanup_call(cpu,"scan-finish",[&]{return c::scan_finish(memory(),cpu->gpr,ret,state.model,state.cleanup);});
}
extern "C" int srw_sfc_lethal_cleanup_pop_enter(CPUState* cpu)noexcept{
    return cleanup_call(cpu,"pop-enter",[&]{return c::pop_enter(memory(),cpu->gpr,state.model,state.cleanup);});
}
extern "C" int srw_sfc_lethal_cleanup_pop_finish(CPUState* cpu,unsigned ret)noexcept{
    return cleanup_call(cpu,"pop-finish",[&]{return c::pop_finish(memory(),cpu->gpr,ret,state.model,state.cleanup);});
}
extern "C" int srw_sfc_lethal_vm_decode_finish(CPUState* cpu)noexcept{
    if(!ready||!waiting())return 0;
    return call(cpu,"vm-decode",[&]{m::CleanupWitness witness{};bool produced=false;
        check(c::decoded(memory(),cpu->gpr,state.model,state.cleanup,witness,produced),"original VM return");
        if(produced){const auto route=state.model.active.route;
            check(r::complete_cleanup(witness,state),"owner cleanup completion");
            report_outcome(m::outcome::Event::cleanup_completed,route);}
        return 0;});
}
