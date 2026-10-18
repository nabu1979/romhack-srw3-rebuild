// SPDX-License-Identifier: MIT
// Opt-in one-exchange development fixture. No observers, game RNG calls, saves,
// HP/resource writes, campaign seed policy, or C++ exceptions through the C ABI.
#include "owned_trial.hpp"
#include "backend_ranges.hpp"
#include "../sfc-rng-wire/sfc_rng_wire.hpp"
#include "../sfc-fixed-exchange/sha256.hpp"
#include "cpu_state.h"
#include <atomic>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>
#include <stdexcept>
#if defined(PSX_OVERLAY_DLL_BUILD) || defined(PSX_COSIM) || (defined(PSX_PGXP) && PSX_PGXP)
#error Owned trial requires static native without COSIM/PGXP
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
using namespace srw_owned_trial;
std::atomic_flag busy=ATOMIC_FLAG_INIT;
bool ready=false;
State state{};Source source{};
std::vector<unsigned char> boot;
constexpr const char* boot_sha="2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319";
// Read-only roots/tables and complete selected physical storage intervals.
// The source pin, raw mounts and narrow builder profile establish both weapons
// at admission; prepared-buffer guards are subsequent consistency assertions.
constexpr unsigned static_spans[]={0x21458,0x664,0x27e6c,0x644,0x2bd58,0x14d0,
  0x253dc,58,0x2b3b9,31,0x308e0,17,0x25096,62,0x29fe7,49,0x30627,17,
  0x11de2c,4,0x122770,8,0x11e4f,2,0x11eee,2};
[[noreturn]] void stop(const char* site,const char* why) noexcept {
 std::printf("SRW_SFC_OWNED rejected site=%s reason=%s; no PS1 fallback\n",site,why);
 std::fflush(stdout);std::_Exit(86);
}
void require(bool yes,const char* why){if(!yes)throw std::runtime_error(why);}
std::vector<unsigned char> read_file(const char* variable,std::size_t exact,std::size_t maximum) {
 const char* path=std::getenv(variable);require(path&&*path,"missing explicit input");
 std::ifstream f(path,std::ios::binary|std::ios::ate);require(bool(f),"input open");
 const auto n=f.tellg();require(n>0&&n<=static_cast<std::streamoff>(maximum),"input size");
 const auto size=static_cast<std::size_t>(n);require(exact==0||size==exact,"input exact size");
 f.seekg(0);std::vector<unsigned char> v(size);require(bool(f.read(reinterpret_cast<char*>(v.data()),static_cast<std::streamsize>(size))),"input read");return v;
}
unsigned le(const std::vector<unsigned char>& v,std::size_t p,unsigned n) {
 require(p<=v.size()&&n<=v.size()-p,"source bounds");unsigned x=0;for(unsigned k=0;k<n;++k)x|=unsigned(v[p+k])<<(8*k);return x;
}
bool enabled() {
 const char* p=std::getenv("SRW_SFC_OWNED_TRIAL");
 if(!ready&&(!p||!*p))return false;
 require(p&&std::strcmp(p,"fixture-v1")==0,"profile must be fixture-v1");return true;
}
void load() {
 if(ready)return;
 const auto rom=read_file("SRW_SFC_OWNED_ROM",fixed_exchange::rom_size,fixed_exchange::rom_size);
 source.values=fixed_exchange::verify(rom);
 for(unsigned i=0;i<2;++i){source.capability[i]=le(rom,source.values.actors[i].unit_record+7,1);source.attributes[i]=le(rom,source.values.actors[i].weapon_record,2);}
 boot=read_file("SRW_SFC_OWNED_BOOT",0,0x400000);require(fixed_exchange::sha256(boot)==boot_sha,"UI BOOT identity");
 require(le(boot,0x18,4)==0x80010000u,"UI load base");
 const auto wire=read_file("SRW_SFC_OWNED_RNG_FIXTURE",srw3::sfc_rng_wire::wire_size,srw3::sfc_rng_wire::wire_size);
 resolution::RngState rng{};require(srw3::sfc_rng_wire::decode(wire.data(),wire.size(),rng)==srw3::sfc_rng_wire::Error::none,"fixture wire");
 require(initialize(state,rng)==Error::none,"fixture initialize");ready=true;
 // Explicitly labelled test input; this is never a product first-seed choice.
 std::printf("SRW_SFC_OWNED fixture-v1 rng_sha256=%s profile=%s\n",fixed_exchange::sha256(wire).c_str(),profile);std::fflush(stdout);
}
Memory memory(){return {memory_get_ram_ptr(),memory_get_ram_bytes()};}
void backend(const CPUState* cpu) {
 require(cpu&&cpu->gpr[0]==0&&cpu->write_half==psx_write_half,"CPU/store callback");
 require(!g_psx_precise_slice&&!g_ls_mode&&!g_ls_replay_active&&!g_ds_recording&&!g_dma_exec_depth&&!g_psx_render_pass_active&&!g_overlay_flush_pending_cycles&&!psx_get_in_exception()&&!(cpu->cop0[12]&0x10000u),"backend mode");
 require(!psx_rewind_is_open(),"rewind active");
 if(state.stage)require(savestate_title_blocked()&&psx_rewind_title_blocked(),"state lifetime reset");
 unsigned lo=0,hi=0;dirty_ram_span_get(&lo,&hi);
 require(!forced_native_overlap(lo,hi),"forced interpreter overlap");
 require(dirty_ram_text_image_registered()&&dirty_ram_text_native_ok_ranges(native_ranges,native_range_count),"native registration");
 const auto m=memory();require(m.bytes&&m.size==0x200000u,"RAM extent");
 for(unsigned k=0;k<sizeof(static_spans)/sizeof(static_spans[0]);k+=2){unsigned p=static_spans[k],n=static_spans[k+1];std::size_t f=p-0x10000u+0x800u;
  require(p<=m.size&&n<=m.size-p&&f<=boot.size()&&n<=boot.size()-f,"static bounds");
  require(std::memcmp(m.bytes+p,boot.data()+f,n)==0,"static PS1 source changed");
 }
}
struct Scope { Scope(){if(busy.test_and_set())stop("reentry","callback or concurrent entry");} ~Scope(){busy.clear();} };
template<class F> int call(CPUState* cpu,const char* site,F fn) noexcept {
 try {Scope scope;if(!enabled())return 0;load();backend(cpu);fn();return 1;
 }catch(const std::exception& e){stop(site,e.what());}catch(...){stop(site,"unknown bridge error");}
}
void checked(Error e,const char* site){if(e!=Error::none)stop(site,error_name(e));}
}
extern "C" int srw_sfc_owned_admit(CPUState* cpu) noexcept {
 return call(cpu,"admit",[&]{checked(admit(memory(),cpu->gpr,source,state),"admit");psx_mod_set_savestate_blocked(1);psx_mod_set_rewind_blocked(1);});
}
extern "C" int srw_sfc_owned_evasion(CPUState* cpu) noexcept {
 return call(cpu,"evasion",[&]{checked(evasion(memory(),cpu->gpr,state),"evasion");cpu->gpr[2]=0;});
}
extern "C" int srw_sfc_owned_barrier(CPUState* cpu) noexcept {
 return call(cpu,"barrier",[&]{checked(barrier(memory(),cpu->gpr,state),"barrier");cpu->gpr[2]=0;});
}
extern "C" int srw_sfc_owned_publish(CPUState* cpu) noexcept {
 return call(cpu,"publish",[&]{
  State next{};Publication p{};checked(prepare_publication(memory(),cpu->gpr,state,next,p),"publish");
  // All failure-prone calculations and checks precede the first guest write.
  // Static native barrier has no callback. Exact known RAM write callback is
  // required, and nested/concurrent bridge entry is a fatal error.
  psx_store_cycle_barrier();cpu->write_half(p.result_address,static_cast<unsigned short>(p.flags));
  const auto m=memory();unsigned a=p.result_address-0x80000000u;
  if((unsigned(m.bytes[a])|(unsigned(m.bytes[a+1])<<8))!=p.flags)stop("publish","store failed");
  cpu->gpr[18]=p.damage;state=next;
  std::printf("SRW_SFC_OWNED published direction=%u flags=%u damage=%u; original stores/commit follow\n",p.direction,p.flags,p.damage);std::fflush(stdout);
 });
}
extern "C" int srw_sfc_owned_commit_enter(CPUState* cpu) noexcept {
 return call(cpu,"commit-enter",[&]{checked(commit_enter(memory(),cpu->gpr,state),"commit-enter");});
}
extern "C" int srw_sfc_owned_commit_finish(CPUState* cpu,unsigned latched_return) noexcept {
 return call(cpu,"commit-finish",[&]{checked(commit_finish(memory(),cpu->gpr,latched_return,state),"commit-finish");
  std::puts("SRW_SFC_OWNED original commit tail complete; single-use terminal; save/rewind blocked");std::fflush(stdout);
 });
}
