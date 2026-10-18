// Additive native glue. One borrowed product Lifetime, no bootstrap/reset API.
#include "card_owner_bridge.hpp"
#include "../sfc-profile-rifle-adapter/runtime_bridge.hpp"
#include "cpu_state.h"
#include <atomic>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <memory>
#include <stdexcept>
#if defined(PSX_HAS_OVERLAY_DISPATCH) || defined(PSX_OVERLAY_DLL_BUILD) || defined(PSX_COSIM) || (defined(PSX_PGXP) && PSX_PGXP)
#error Card bridge requires the exact static native VM seam recipe
#endif
extern "C" {
unsigned char* memory_get_ram_ptr(void);
unsigned memory_get_ram_bytes(void);
int dirty_ram_text_image_registered(void);
int dirty_ram_text_native_ok_ranges(const unsigned*,unsigned);
void dirty_ram_span_get(unsigned*,unsigned*);
}
namespace {
namespace c=srw3::card_bridge;namespace l=srw3::profile_session;
std::atomic_flag card_busy=ATOMIC_FLAG_INIT;
std::unique_ptr<c::Bridge> card_bridge;
l::Lifetime* borrowed_lifetime=nullptr;
bool card_outcome_audit=false;
std::uint64_t save_completions=0,load_completions=0,load_cancels=0;
[[noreturn]] void card_stop(const char* reason)noexcept{
 std::fprintf(stderr,"SRW_SFC_CARD rejected reason=%s; no fallback\n",reason);std::fflush(stderr);std::_Exit(86);
}
void card_require(bool ok,const char* reason){if(!ok)throw std::runtime_error(reason);}
struct CardScope {CardScope(){if(card_busy.test_and_set())card_stop("reentrant card callback");}~CardScope(){card_busy.clear();}};
bool card_enabled(){
 const auto option=std::getenv("SRW_SFC_CARD_BRIDGE");if(!card_bridge&&(!option||!*option))return false;
 card_require(option&&std::strcmp(option,"ordinary_sys_v1")==0,"explicit ordinary SYS profile");return true;
}
c::Memory card_memory(){return {memory_get_ram_ptr(),memory_get_ram_bytes()};}
void construct_card_bridge(){
 auto* life=srw_sfc_profile_lifetime();card_require(life&&life->started(),"shared boot Lifetime required");
 if(card_bridge){card_require(life==borrowed_lifetime,"Lifetime identity changed");return;}
 const char* audit=std::getenv("SRW_SFC_RIFLE_OUTCOME_AUDIT");card_require(!audit||!*audit||std::strcmp(audit,"1")==0,"outcome audit option");
 card_outcome_audit=audit&&*audit;
 const char* path=std::getenv("SRW_SFC_OWNED_BOOT");card_require(path&&*path,"BOOT path required");
 std::ifstream f(path,std::ios::binary|std::ios::ate);card_require(bool(f)&&f.tellg()==1232896,"BOOT input size");f.seekg(0);
 std::vector<std::uint8_t> boot(1232896);card_require(bool(f.read(reinterpret_cast<char*>(boot.data()),static_cast<std::streamsize>(boot.size()))),"BOOT input read");
 c::Source source;card_require(c::authenticate(boot,source)==c::Error::none,"BOOT authentication");
 auto next=std::make_unique<c::Bridge>(*life,source);borrowed_lifetime=life;card_bridge=std::move(next);
}
bool card_begin_candidate(c::Memory m){
 if(!m.bytes||m.size!=0x200000)return true;
 const auto* p=m.bytes+0x13bf78;const auto operand=std::uint32_t(p[0])|(std::uint32_t(p[1])<<8)|(std::uint32_t(p[2])<<16)|(std::uint32_t(p[3])<<24);
 return operand==0x80016db1u||operand==0x80010ff2u;
}
void card_backend(CPUState*cpu){
 card_require(srw_sfc_profile_validate_backend(cpu)==1,"shared native backend");
 constexpr unsigned ranges[]={0x69aac,0x4a4,0x6a21c,0x34,0x6a5cc,0x900,0x6b608,0x670,0x6bc78,0x2068,0x6e3cc,0x48,0x57850,0x1d8,0x57f20,0x80};
 unsigned lo=0,hi=0;dirty_ram_span_get(&lo,&hi);
 for(unsigned i=0;i<sizeof(ranges)/sizeof(ranges[0]);i+=2)card_require(!(lo<ranges[i]+ranges[i+1]&&hi>ranges[i]),"card native range interpreter override");
 card_require(dirty_ram_text_image_registered()&&dirty_ram_text_native_ok_ranges(ranges,sizeof(ranges)/sizeof(ranges[0])/2),"card native ranges");
}
void card_outcome(const char* event){
 if(!card_outcome_audit)return;
 std::fprintf(stderr,"SRW_SFC_CARD outcome=%s boot=%u publication=%llu completed=%llu save=%llu load=%llu cancel=%llu ring_unchanged=1\n",event,borrowed_lifetime->started()?1u:0u,
  static_cast<unsigned long long>(borrowed_lifetime->publications()),static_cast<unsigned long long>(borrowed_lifetime->completed_battles()),
  static_cast<unsigned long long>(save_completions),static_cast<unsigned long long>(load_completions),static_cast<unsigned long long>(load_cancels));
 std::fflush(stderr);
}
int card_dispatch(CPUState* cpu,bool pre)noexcept{
 try{
  CardScope scope;if(!card_enabled())return 0;construct_card_bridge();card_require(cpu,"CPU required");
  const auto m=card_memory();if(card_bridge->active()||(pre&&card_begin_candidate(m)))card_backend(cpu);
  const auto before=borrowed_lifetime->rng();const auto boot=borrowed_lifetime->boot_generation();const auto publications=borrowed_lifetime->publications();
  c::Receipt receipt;const auto error=pre?card_bridge->before(m,cpu->gpr,c::before_pc,receipt):card_bridge->after(m,cpu->gpr,c::after_pc,receipt);
  card_require(error==c::Error::none,"functional dispatch sequence/source guard");
  const auto& state=card_bridge->view();
  if(!pre&&state.pending.active==false&&!state.cache_invalidated&&(receipt.event==c::Event::progress_replaced||state.save==c::Save::written)){
   card_require(srw_sfc_profile_invalidate_progress()==1,"progress cache invalidation");
   card_require(card_bridge->acknowledge_cache_invalidation(state.operation)==c::Error::none,"cache acknowledgement");
  }
  card_require(l::same_rng(before,borrowed_lifetime->rng())&&boot==borrowed_lifetime->boot_generation()&&publications==borrowed_lifetime->publications(),"ordinary card changed Session RNG or boot");
  if(receipt.event==c::Event::save_completed){++save_completions;card_outcome("save_completed");}
  if(receipt.event==c::Event::load_completed){++load_completions;card_outcome("load_completed");}
  if(receipt.event==c::Event::load_cancelled){++load_cancels;card_outcome("load_cancelled");}
  return 0;
 }catch(const std::exception&e){card_stop(e.what());}catch(...){card_stop("unknown card failure");}
}
}
extern "C" int srw_sfc_card_before(CPUState*cpu)noexcept{return card_dispatch(cpu,true);}
extern "C" int srw_sfc_card_after(CPUState*cpu)noexcept{return card_dispatch(cpu,false);}
