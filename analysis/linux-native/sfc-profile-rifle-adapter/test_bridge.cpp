// Authored bridge and frozen host fixture only. No game instructions execute.
#include "runtime_bridge.cpp"
#include <algorithm>
#include <iostream>
static unsigned char* host_bytes=nullptr;static unsigned host_size=0;
static int mock_loader=0,mock_registered=0,mock_depth=0,mock_capture=0,mock_compiler=0,mock_busy=0;
static unsigned mock_progress=0,mock_lo=0,mock_hi=0,writes=0,range_calls=0;
static int mock_native=1,mock_registered_text=1,mock_exception=0,mock_rewind=0,mock_saves=0,mock_rewinds=0;
extern "C" {
std::uint64_t psx_cycle_count=1;
int g_psx_precise_slice=0,g_ls_mode=0,g_ls_replay_active=0;
volatile int g_ds_recording=0;
int g_dma_exec_depth=0,g_psx_render_pass_active=0;
void (*g_overlay_flush_pending_cycles)(void)=nullptr;
unsigned char* memory_get_ram_ptr(void){return host_bytes;}
unsigned memory_get_ram_bytes(void){return host_size;}
int dirty_ram_text_image_registered(void){return mock_registered_text;}
int dirty_ram_text_native_ok_ranges(const unsigned*,unsigned){++range_calls;return mock_native;}
void dirty_ram_span_get(unsigned* lo,unsigned* hi){*lo=mock_lo;*hi=mock_hi;}
void psx_write_half(unsigned a,unsigned short v){++writes;if(a<0x80000000u||a-0x80000000u+2>host_size)throw std::runtime_error("store bounds");host_bytes[a-0x80000000u]=static_cast<unsigned char>(v);host_bytes[a-0x80000000u+1]=static_cast<unsigned char>(v>>8);}
int psx_get_in_exception(void){return mock_exception;}
void psx_mod_set_savestate_blocked(int x){mock_saves=x;}
void psx_mod_set_rewind_blocked(int x){mock_rewinds=x;}
int savestate_title_blocked(void){return mock_saves;}
int psx_rewind_title_blocked(void){return mock_rewinds;}
int psx_rewind_is_open(void){return mock_rewind;}
void overlay_loader_get_status(int* active,int* registered,int*,char*,int,char*,int,uint32_t*,int,int*,uint32_t*,int*){*active=mock_loader;*registered=mock_registered;}
void overlay_loader_native_nesting(int* depth,uint32_t* progress){*depth=mock_depth;*progress=mock_progress;}
void overlay_autocapture_get_status(int* e,uint32_t*,uint64_t*){*e=mock_capture;}
int autocompile_configured(void){return mock_compiler;}
int autocompile_busy(void){return mock_busy;}
}

static CPUState host_cpu{};static unsigned shared_checks=0;static a::PendingPublication first_pending;
static void verify(bool x){if(!x)throw std::runtime_error("shared bridge check "+std::to_string(shared_checks));++shared_checks;}
static void bind_input(r::Memory mem,const unsigned* g,const r::Authority& at){host_bytes=const_cast<unsigned char*>(mem.bytes);host_size=static_cast<unsigned>(mem.size);std::copy(g,g+32,host_cpu.gpr);host_cpu.write_half=psx_write_half;psx_cycle_count=at.tick;}
static void matches(const r::State& old){verify(state.phase()==old.owner.phase());verify(state.inspection().capture==old.capture);verify(l::same_rng(state.inspection().owner.rng(),old.owner.rng()));verify(l::same_rng(session.rng(),old.owner.rng()));verify(session.phase()==(old.owner.phase()==m::Phase::terminal?l::Phase::idle:l::Phase::battle));verify(session.completed_battles()==(old.owner.phase()==m::Phase::terminal?1u:0u));}
static r::Error dual_admit(r::Memory mem,const unsigned* g,const r::Authority& at,const r::SourceProof& source,const std::vector<unsigned char>& image,const std::vector<unsigned char>& exe,r::State& old){
 auto e=r::admit(mem,g,at,source,image,exe,old);bind_input(mem,g,at);verify(e==r::Error::none);verify(srw_sfc_rifle_admit(&host_cpu)==1);matches(old);return e;
}
static r::Error dual_evasion(r::Memory mem,const unsigned* g,const r::Authority& at,r::State& old){
 auto e=r::evasion(mem,g,at,old);bind_input(mem,g,at);const auto before=session.rng();const auto capture=state.inspection().capture;
 if(e==r::Error::none){verify(srw_sfc_rifle_evasion(&host_cpu)==1);matches(old);}
 else {auto failure=state.evasion(mem,g,authority());verify(!failure);verify(state.inspection().capture==capture&&l::same_rng(session.rng(),before));}
 return e;
}
static r::Error dual_barrier(r::Memory mem,const unsigned* g,const r::Authority& at,r::State& old){
 auto e=r::barrier(mem,g,at,old);bind_input(mem,g,at);const auto before=session.rng();const auto capture=state.inspection().capture;
 if(e==r::Error::none){verify(srw_sfc_rifle_barrier(&host_cpu)==1);matches(old);}
 else {auto failure=state.barrier(mem,g,authority());verify(!failure);verify(state.inspection().capture==capture&&l::same_rng(session.rng(),before));}
 return e;
}
static r::Error dual_commit_enter(r::Memory mem,const unsigned* g,const r::Authority& at,r::State& old){
 auto e=r::commit_enter(mem,g,at,old);bind_input(mem,g,at);const auto before=session.rng();const auto capture=state.inspection().capture;
 if(e==r::Error::none){verify(srw_sfc_rifle_commit_enter(&host_cpu)==0);matches(old);}
 else {auto failure=state.commit_enter(mem,g,authority());verify(!failure);verify(state.inspection().capture==capture&&l::same_rng(session.rng(),before));}
 return e;
}
static r::Error dual_scan_enter(r::Memory mem,const unsigned* g,const r::Authority& at,r::State& old){
 auto e=r::scan_enter(mem,g,at,old);bind_input(mem,g,at);const auto before=session.rng();const auto capture=state.inspection().capture;
 if(e==r::Error::none){verify(srw_sfc_rifle_cleanup_scan_enter(&host_cpu)==0);matches(old);}
 else {auto failure=state.scan_enter(mem,g,authority());verify(!failure);verify(state.inspection().capture==capture&&l::same_rng(session.rng(),before));}
 return e;
}
static r::Error dual_pop_enter(r::Memory mem,const unsigned* g,const r::Authority& at,r::State& old){
 auto e=r::pop_enter(mem,g,at,old);bind_input(mem,g,at);const auto before=session.rng();const auto capture=state.inspection().capture;
 if(e==r::Error::none){verify(srw_sfc_rifle_cleanup_pop_enter(&host_cpu)==0);matches(old);}
 else {auto failure=state.pop_enter(mem,g,authority());verify(!failure);verify(state.inspection().capture==capture&&l::same_rng(session.rng(),before));}
 return e;
}
static r::Error dual_vm_decoded(r::Memory mem,const unsigned* g,const r::Authority& at,r::State& old){
 auto e=r::vm_decoded(mem,g,at,old);bind_input(mem,g,at);const auto before=session.rng();const auto capture=state.inspection().capture;
 if(e==r::Error::none){verify(srw_sfc_rifle_vm_decode_finish(&host_cpu)==0);matches(old);}
 else {auto failure=state.vm_decoded(mem,g,authority());verify(!failure);verify(state.inspection().capture==capture&&l::same_rng(session.rng(),before));}
 return e;
}
static r::Error dual_producer_finish(r::Memory mem,const unsigned* g,unsigned ret,const r::Authority& at,r::State& old){
 auto e=r::producer_finish(mem,g,ret,at,old);bind_input(mem,g,at);verify(e==r::Error::none);verify(srw_sfc_rifle_producer_finish(&host_cpu,ret)==0);matches(old);return e;
}
static r::Error dual_commit_finish(r::Memory mem,const unsigned* g,unsigned ret,const r::Authority& at,r::State& old){
 auto e=r::commit_finish(mem,g,ret,at,old);bind_input(mem,g,at);verify(e==r::Error::none);verify(srw_sfc_rifle_commit_finish(&host_cpu,ret)==0);matches(old);return e;
}
static r::Error dual_scan_finish(r::Memory mem,const unsigned* g,unsigned ret,const r::Authority& at,r::State& old){
 auto e=r::scan_finish(mem,g,ret,at,old);bind_input(mem,g,at);verify(e==r::Error::none);verify(srw_sfc_rifle_cleanup_scan_finish(&host_cpu,ret)==0);matches(old);return e;
}
static r::Error dual_pop_finish(r::Memory mem,const unsigned* g,unsigned ret,const r::Authority& at,r::State& old){
 auto e=r::pop_finish(mem,g,ret,at,old);bind_input(mem,g,at);verify(e==r::Error::none);verify(srw_sfc_rifle_cleanup_pop_finish(&host_cpu,ret)==0);matches(old);return e;
}
static r::Error dual_publication(r::Memory mem,const unsigned* g,const r::Authority& at,const r::State& old,r::State& next,m::Publication& output){
 auto e=r::publication(mem,g,at,old,next,output);bind_input(mem,g,at);verify(e==r::Error::none);
 a::PendingPublication invalid;const auto before=session.rng();verify(!state.accept_publication(invalid));verify(l::same_rng(before,session.rng()));
 a::PendingPublication duplicate;verify(bool(state.prepare_publication(mem,g,authority(),duplicate)));first_pending=duplicate;verify(l::same_rng(before,session.rng()));
 verify(srw_sfc_rifle_publish(&host_cpu)==1);verify(host_cpu.gpr[18]==output.s2_damage);verify(session.publications()==1);matches(next);
 verify(!state.accept_publication(duplicate));verify(l::same_rng(next.owner.rng(),session.rng()));return e;
}

#define main frozen_reader_main
#define admit dual_admit
#define evasion dual_evasion
#define barrier dual_barrier
#define publication dual_publication
#define producer_finish dual_producer_finish
#define commit_enter dual_commit_enter
#define commit_finish dual_commit_finish
#define scan_enter dual_scan_enter
#define scan_finish dual_scan_finish
#define pop_enter dual_pop_enter
#define pop_finish dual_pop_finish
#define vm_decoded dual_vm_decoded
#include "../sfc-gundam-rifle-runtime/test_reader.cpp"
#undef admit
#undef evasion
#undef barrier
#undef publication
#undef producer_finish
#undef commit_enter
#undef commit_finish
#undef scan_enter
#undef scan_finish
#undef pop_enter
#undef pop_finish
#undef vm_decoded
#undef main
template<class F>void rejects(F f){bool caught=false;try{f();}catch(const std::exception&){caught=true;}verify(caught);}
int main(int argc,char**argv){if(argc!=5)return 2;try{
 const auto save=file(argv[3]);auto initial=ram(save);host_bytes=initial.data();host_size=static_cast<unsigned>(initial.size());host_cpu.write_half=psx_write_half;
 unsetenv("SRW_SFC_GUNDAM_RIFLE_TRIAL");for(const char* p:{"SRW_SFC_OWNED_TRIAL","SRW_SFC_OWNED_LETHAL_TRIAL","SRW_SFC_GM_SABER_TRIAL"})unsetenv(p);
 srw_sfc_profile_test_bootstrap();srw_sfc_rifle_reset();verify(!session.started()&&!ready);verify(srw_sfc_rifle_admit(&host_cpu)==0);
 setenv("SRW_SFC_GUNDAM_RIFLE_TRIAL",profile,1);setenv("SRW_SFC_OWNED_ROM",argv[1],1);setenv("SRW_SFC_OWNED_BOOT",argv[2],1);setenv("SRW_SFC_OWNED_RNG_FIXTURE",argv[4],1);setenv("SRW_SFC_PROFILE_TEST_BOOTSTRAP","explicit_ring_once_v1",1);unsetenv("SRW_SFC_RIFLE_OUTCOME_AUDIT");
 srw_sfc_rifle_reset();verify(!session.started());srw_sfc_profile_test_bootstrap();verify(ready&&session.started()&&session.phase()==l::Phase::idle);verify(srw_sfc_profile_lifetime()==&session);
 const auto first=session.rng();rejects([]{load();});verify(l::same_rng(first,session.rng()));
 srw_sfc_rifle_restore_request();srw_sfc_rifle_restore_buffer_begin();srw_sfc_rifle_restore_buffer_applied(save.data(),save.size(),&host_cpu);srw_sfc_rifle_restore_commit(&host_cpu);
 verify(fixture.phase()==r::FixturePhase::waiting&&l::same_rng(first,session.rng()));host_cpu.gpr[31]=0x8006b63c;host_cpu.gpr[2]=0x5003;verify(srw_sfc_rifle_original_decision(&host_cpu,host_cpu.gpr[31])==0);verify(fixture.starting());
 verify(srw_sfc_profile_validate_backend(&host_cpu)==1);backend(&host_cpu);for(int* flag:{&mock_loader,&mock_registered,&mock_depth,&mock_capture,&mock_compiler,&mock_busy,&g_psx_precise_slice,&g_ls_mode,&g_ls_replay_active,&g_dma_exec_depth,&g_psx_render_pass_active,&mock_exception,&mock_rewind}){*flag=1;rejects([&]{backend(&host_cpu);});*flag=0;backend(&host_cpu);}
 for(unsigned address: {0x11dcbu,0x21af2u,0x12273cu,0x15dd00u}){initial[address]^=1;rejects([&]{backend(&host_cpu);});initial[address]^=1;}
 verify(frozen_reader_main(argc,argv)==0);verify(!state.active()&&state.phase()==m::Phase::terminal&&session.phase()==l::Phase::idle);verify(session.encounter_epoch()==1&&session.publications()==1&&session.completed_battles()==1&&writes==1);verify(ever_admitted&&mock_saves&&mock_rewinds);
 const auto after=session.rng();verify(!l::same_rng(first,after));rejects([]{invalidate_progress();});verify(state.phase()==m::Phase::terminal);l::CardTicket card;verify(session.begin_card(srw3::card_rng::CardOperation::load,card)==l::Error::none);verify(srw_sfc_profile_invalidate_progress()==1);const auto generation=fixture.generation();verify(state.phase()==m::Phase::absent&&state.inspection().capture==0&&fixture.phase()==r::FixturePhase::invalid);verify(srw_sfc_profile_invalidate_progress()==1&&fixture.generation()==generation);verify(l::same_rng(after,session.rng()));verify(session.finish_card(card,true)==l::Error::none);verify(l::same_rng(after,session.rng())&&session.progress_generation()==2);rejects([]{load();});
 // A second independently qualified synthetic encounter proves that an old
 // pending capability cannot be replayed at the same local barrier phase.
 // This does not rearm any runtime fixture receipt or perform a PST load.
 auto fresh=ram(save);r::Memory fresh_mem{fresh.data(),fresh.size()};std::array<unsigned,32> g{};
 g[28]=0x8013bcf0;g[29]=0x801ff000;g[31]=0x80093528;g[2]=0x8009426c;
 for(unsigned i=0;i<8;++i){g[16+i]=10+i;}g[30]=20;const auto entry=g;const auto c=g[29]-0x7c0;
 put(fresh,g[29]+0x10,0x80069af4,4);put(fresh,0x8013bf78,0x80011e50,4);
 r::Authority declared{fixture.generation()+1,psx_cycle_count+1,true,true};
 verify(bool(state.admit(fresh_mem,g.data(),declared,proof,rom,boot,binding)));verify(session.encounter_epoch()==2&&session.publications()==1);
 put(fresh,c+0x7bc,0x80093528,4);for(unsigned i=0;i<4;++i)put(fresh,c+0x778+4*i,get(fresh,0x80052818+4*i,4),4);
 for(unsigned i=0;i<2;++i){put(fresh,c+0x770+4*i,i?0x8013c108:0x8013c110,4);put(fresh,c+0x788+i,255);
  const auto rob=c+(i?0x380:0x1d0),pil=c+(i?0x710:0x6e0);put(fresh,rob+0x16,i?800:1500,2);put(fresh,rob+0x1a,i?800:1500,2);put(fresh,rob+0x18,i?96:100,2);put(fresh,rob+0x1c,100,2);put(fresh,pil+9,100);put(fresh,rob+0x1a4,0,4);if(!i)write_rifle(fresh,rob+20,boot);}
 g=entry;g[29]=c;g[31]=0x80094624;g[19]=0;g[20]=1;g[4]=c+0x380;g[5]=c+0x710;++declared.tick;verify(bool(state.evasion(fresh_mem,g.data(),declared)));
 g=entry;g[29]=c-0x38;g[31]=0x80094d40;g[20]=0;g[18]=0x8015a428;g[4]=c+0x1d0;g[5]=1;g[6]=c+0x10;g[7]=0xfb;put(fresh,g[29]+0x30,0x800947dc,4);put(fresh,g[29]+0x10,0,4);++declared.tick;verify(bool(state.barrier(fresh_mem,g.data(),declared)));
 verify(state.phase()==m::Phase::barrier0);verify(!state.accept_publication(first_pending));verify(l::same_rng(after,session.rng())&&session.publications()==1&&session.completed_battles()==1);
 verify(!state.invalidate_progress());verify(state.phase()==m::Phase::barrier0&&l::same_rng(after,session.rng()));
 std::cout<<"shared_checks="<<shared_checks<<" actual_bridge=true frozen_reader_sequence=true one_boot_one_publication=true guest_execution=false\n";
}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}
