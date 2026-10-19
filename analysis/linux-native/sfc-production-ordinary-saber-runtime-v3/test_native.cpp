// Private prototype additions; no new license grant.
#include "runtime_bridge.hpp"
#include "card_backend.hpp"
#include "production_host.hpp"
#include "cpu_state.h"
#include <algorithm>
#include <array>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
#include <sys/wait.h>
#include <sys/stat.h>
#include <unistd.h>

#include "synthetic_owner_helpers.hpp"
extern "C" const srw3::ordinary_saber_endpoint_v3::Endpoint* srw_sfc_saber_test_endpoint()noexcept;
extern "C" const l::Lifetime* srw_sfc_saber_test_lifetime()noexcept;
namespace native_test {
namespace c=srw3::production_card_bridge;namespace cb=srw3::production_card_native;
unsigned checks=0;
#define CHECK(x) do{++checks;if(!(x))throw std::runtime_error(std::to_string(__LINE__)+": " #x);}while(0)
#include "../sfc-production-host/synthetic_vm_fixture.hpp"
unsigned char* host_bytes=nullptr;unsigned host_size=0,range_calls=0,writes=0;
int mock_loader=0,mock_registered=0,mock_depth=0,mock_capture=0,mock_compiler=0,mock_busy=0;
unsigned mock_progress=0,mock_lo=0,mock_hi=0;bool recursive=false,drop_store=false;unsigned mutate_at_range_call=0;
int mock_native=1,mock_registered_text=1,mock_exception=0,mock_rewind=0,mock_saves=0,mock_rewinds=0;
extern "C" {
int g_psx_precise_slice=0,g_ls_mode=0,g_ls_replay_active=0;
volatile int g_ds_recording=0;
int g_dma_exec_depth=0,g_psx_render_pass_active=0;
void (*g_overlay_flush_pending_cycles)(void)=nullptr;
unsigned char* memory_get_ram_ptr(void){return host_bytes;}
unsigned memory_get_ram_bytes(void){return host_size;}
int dirty_ram_text_image_registered(void){return mock_registered_text;}
int dirty_ram_text_native_ok_ranges(const unsigned*,unsigned count){++range_calls;if(mutate_at_range_call&&range_calls==mutate_at_range_call){CHECK(host_bytes&&host_size==0x200000u);host_bytes[0x181000+22*30+24]^=1;}return count?mock_native:0;}
void dirty_ram_span_get(unsigned* lo,unsigned* hi){*lo=mock_lo;*hi=mock_hi;}
void psx_write_half(unsigned address,unsigned short value){++writes;if(drop_store)return;CHECK(address>=0x80000000u&&address-0x80000000u+2<=host_size);host_bytes[address-0x80000000u]=static_cast<unsigned char>(value);host_bytes[address-0x80000000u+1]=static_cast<unsigned char>(value>>8);}
int psx_get_in_exception(void){return mock_exception;}
void psx_mod_set_savestate_blocked(int value){mock_saves=value;}
void psx_mod_set_rewind_blocked(int value){mock_rewinds=value;}
int savestate_title_blocked(void){return mock_saves;}
int psx_rewind_title_blocked(void){return mock_rewinds;}
int psx_rewind_is_open(void){return mock_rewind;}
void overlay_loader_get_status(int* active,int* registered,int*,char*,int,char*,int,uint32_t*,int,int*,uint32_t*,int*){if(recursive)srw_sfc_card_before(nullptr);*active=mock_loader;*registered=mock_registered;}
void overlay_loader_native_nesting(int* depth,uint32_t* progress){*depth=mock_depth;*progress=mock_progress;}
void overlay_autocapture_get_status(int* enabled,uint32_t*,uint64_t*){*enabled=mock_capture;}
int autocompile_configured(void){return mock_compiler;}
int autocompile_busy(void){return mock_busy;}
}
std::vector<std::uint8_t> bytes(const std::string& path){std::ifstream stream(path,std::ios::binary);return {std::istreambuf_iterator<char>(stream),{}};}
struct Directory{
 std::string path;
 Directory(){char name[]="/tmp/srw-ordinary-native-test.XXXXXX";const auto*p=mkdtemp(name);CHECK(p);path=std::filesystem::absolute(p).string();}
 ~Directory(){std::filesystem::remove_all(path);}
};
void configure(const std::string& root,const char* rom,const char* boot){
 const std::pair<const char*,const char*> env[]={{"SRW_SFC_RUNTIME_MODE","ordinary_saber_counter_once_v3"},{"SRW_SFC_BOOT_POLICY","reserve_warmup_plus_one_v1"},{"SRW_SFC_STATE_ROOT",root.c_str()},{"SRW_SFC_OWNED_ROM",rom},{"SRW_SFC_OWNED_BOOT",boot},{"SRW_SFC_CARD_RUNTIME","ordinary_sys_only_v1"},{"SRW_SFC_PROFILE_OUTCOME_AUDIT","1"}};
 for(const auto& entry:env)CHECK(setenv(entry.first,entry.second,1)==0);
}
void sync(CPUState& cpu,Fixture& f){std::copy(f.g.begin(),f.g.end(),cpu.gpr);host_bytes=f.ram.data();host_size=static_cast<unsigned>(f.ram.size());}
void before(CPUState& cpu,Fixture& f,unsigned pc){f.prepare(pc);sync(cpu,f);CHECK(srw_sfc_card_before(&cpu)==0);}
void step(CPUState& cpu,Fixture& f,unsigned pc,unsigned result=0x6001){before(cpu,f,pc);CHECK(srw_sfc_rifle_vm_decode_finish(&cpu)==0);f.model_return(pc,result);sync(cpu,f);CHECK(srw_sfc_card_after(&cpu)==0);CHECK(srw_sfc_rifle_vm_decode_finish(&cpu)==0);}
void save(CPUState& cpu,Fixture& f){
 step(cpu,f,0x80010ff1);step(cpu,f,0x80016ece,0x6006);step(cpu,f,0x80016ed5,0x5001);step(cpu,f,0x80016edb,0x6003);step(cpu,f,0x80016ee0,0x6002);step(cpu,f,0x80016eea,0x6006);step(cpu,f,0x80016ef1);step(cpu,f,0x80016ef3);before(cpu,f,0x80010ff6);
}
void begin_load(CPUState& cpu,Fixture& f){step(cpu,f,0x80016db0);step(cpu,f,0x80016a0f,0x6006);step(cpu,f,0x80016a16,0x6004);}
void complete_load(CPUState& cpu,Fixture& f){
 step(cpu,f,0x80016a1b);step(cpu,f,0x80016a1d);step(cpu,f,0x80016db3,0x5002);step(cpu,f,0x80016dbd);step(cpu,f,0x80016e09);step(cpu,f,0x80016dc2);step(cpu,f,0x80016dc5);step(cpu,f,0x80016e09);step(cpu,f,0x80016dc8);step(cpu,f,0x80010b8d);step(cpu,f,0x80010bb9,0x5002);step(cpu,f,0x80010cf9);step(cpu,f,0x80016e09);step(cpu,f,0x80010cfc);before(cpu,f,0x80010d04);
}
void cancel(CPUState& cpu,Fixture& f){
 step(cpu,f,0x80016db0);step(cpu,f,0x80016a0f,0x5002);step(cpu,f,0x80016a23);step(cpu,f,0x80016bd2,0x5004);step(cpu,f,0x80016bfb);step(cpu,f,0x80016c00);step(cpu,f,0x80016a26);step(cpu,f,0x800169c3);step(cpu,f,0x800169c5);before(cpu,f,0x80016db3);
}
void owned_flow(CPUState&,const char*,const std::string&,const std::string&);
void selection_discard_twice(CPUState&,const char*);
void child(const std::string& mode,const std::string& root,const char* rom,const char* boot){
 configure(root,rom,boot);
 if(mode=="old-title")setenv("SRW_SFC_TITLE_PROBE","title_exit_only_v1",1);
 if(mode=="old-profile")setenv("SRW_SFC_PROFILE","rifle_fixture_v3",1);
 if(mode=="before-boot"){srw_sfc_card_before(nullptr);std::_Exit(90);}
 srw_sfc_production_prepare_and_start();srw_sfc_production_before_guest_reset();
 if(mode=="reentry")srw_sfc_production_before_guest_reset();
 if(mode=="repeat-start")srw_sfc_production_prepare_and_start();
 if(mode=="null-cpu")srw_sfc_card_before(nullptr);
 if(mode=="snapshot-loss"){mock_saves=0;srw_sfc_rifle_vm_decode_finish(nullptr);}
 CPUState cpu{};cpu.write_half=psx_write_half;Fixture f(bytes(boot),2);sync(cpu,f);
 step(cpu,f,0x80010d9e,0x6002);
 const auto record=bytes(root+"/"+srw3::card_rng::record_name);
 if(mode=="source")f.ram[0x10000]^=1;
 if(mode=="cpu")cpu.write_half=nullptr;
 if(mode=="backend")g_dma_exec_depth=1;
 if(mode=="recursive")recursive=true;
 if(mode=="native")mock_native=0;
 if(mode=="interpreter"){mock_lo=0x69aac;mock_hi=0x69ab0;}
 if(mode=="geometry")host_size=0;
 if(mode=="source"||mode=="cpu"||mode=="backend"||mode=="native"||mode=="interpreter"||mode=="recursive"){before(cpu,f,0x80016db0);std::_Exit(91);}
 if(mode=="geometry"){f.prepare(0x80016db0);std::copy(f.g.begin(),f.g.end(),cpu.gpr);srw_sfc_card_before(&cpu);std::_Exit(92);}
 if(mode=="selection-discard-twice"){selection_discard_twice(cpu,boot);std::exit(0);}
 if(mode=="owned"||mode=="owned-barrier-failure"||mode=="owned-store-failure"||mode=="owned-replay"){owned_flow(cpu,boot,root,mode);std::exit(0);}
 if(mode=="battle-idle")srw_sfc_rifle_admit(&cpu);
 if(mode=="restore-idle")srw_sfc_rifle_restore_request();
 if(mode=="unknown-progress"){before(cpu,f,0x80016a16);std::_Exit(93);}
 if(mode=="bad-return"){before(cpu,f,0x80016db0);f.model_return(0x80016db0,0x6001);f.g[31]=0;sync(cpu,f);srw_sfc_card_after(&cpu);std::_Exit(94);}
 if(mode=="battle-active"||mode=="exit-active"){step(cpu,f,0x80016db0);if(mode=="battle-active")srw_sfc_rifle_admit(&cpu);std::exit(0);}
 if(mode=="after-apply-error"){begin_load(cpu,f);before(cpu,f,0x80016a23);std::_Exit(95);}
 if(mode=="restore-applied"){begin_load(cpu,f);srw_sfc_rifle_restore_request();std::_Exit(96);}
 if(mode=="cold-card"){
  begin_load(cpu,f);complete_load(cpu,f);save(cpu,f);step(cpu,f,0x8001100b);step(cpu,f,0x8001062c);
  CHECK(record==bytes(root+"/"+srw3::card_rng::record_name));CHECK(writes==0&&range_calls>0);std::exit(0);
 }
 save(cpu,f);
 // Source-proven guest title route after Save-No, before CONTINUE.
 step(cpu,f,0x8001100b);step(cpu,f,0x8001062c);begin_load(cpu,f);complete_load(cpu,f);
 Fixture cancellation(bytes(boot),2);cancel(cpu,cancellation);
 Fixture repeat(bytes(boot),2);begin_load(cpu,repeat);complete_load(cpu,repeat);
 CHECK(record==bytes(root+"/"+srw3::card_rng::record_name));CHECK(writes==0&&range_calls>0);
 CHECK(srw_sfc_rifle_original_decision(&cpu,0)==0);CHECK(srw_sfc_rifle_cleanup_scan_enter(&cpu)==0);CHECK(srw_sfc_rifle_cleanup_scan_finish(&cpu,0)==0);CHECK(srw_sfc_rifle_cleanup_pop_enter(&cpu)==0);CHECK(srw_sfc_rifle_cleanup_pop_finish(&cpu,0)==0);
 std::exit(0);
}
std::string run(const std::string& mode,const std::string& root,const char* rom,const char* boot,int expected){
 int pipefd[2];CHECK(pipe(pipefd)==0);std::cout.flush();const auto pid=fork();CHECK(pid>=0);
 if(!pid){close(pipefd[0]);if(dup2(pipefd[1],2)<0)std::_Exit(97);close(pipefd[1]);try{child(mode,root,rom,boot);}catch(...){std::_Exit(98);}std::_Exit(99);}
 close(pipefd[1]);std::string out;char buffer[2048];ssize_t n=0;while((n=read(pipefd[0],buffer,sizeof(buffer)))>0)out.append(buffer,static_cast<std::size_t>(n));CHECK(n==0);close(pipefd[0]);int status=0;CHECK(waitpid(pid,&status,0)==pid);CHECK(WIFEXITED(status));if(WEXITSTATUS(status)!=expected)std::cerr<<out;CHECK(WEXITSTATUS(status)==expected);return out;
}
void dummy_flush(){}
void backend_tests(){
 CPUState cpu{};cpu.write_half=psx_write_half;std::vector<unsigned char> memory(0x200000);host_bytes=memory.data();host_size=static_cast<unsigned>(memory.size());mock_saves=mock_rewinds=1;
 CHECK(cb::validate_backend(&cpu)==cb::BackendError::none);const auto original=memory;
 CHECK(cb::validate_backend(nullptr)==cb::BackendError::cpu);cpu.gpr[0]=1;CHECK(cb::validate_backend(&cpu)==cb::BackendError::cpu);cpu.gpr[0]=0;cpu.write_half=nullptr;CHECK(cb::validate_backend(&cpu)==cb::BackendError::cpu);cpu.write_half=psx_write_half;
 for(auto*p:{&g_psx_precise_slice,&g_ls_mode,&g_ls_replay_active,&g_dma_exec_depth,&g_psx_render_pass_active,&mock_exception,&mock_rewind}){*p=1;CHECK(cb::validate_backend(&cpu)==cb::BackendError::mode);*p=0;}
 g_ds_recording=1;CHECK(cb::validate_backend(&cpu)==cb::BackendError::mode);g_ds_recording=0;g_overlay_flush_pending_cycles=dummy_flush;CHECK(cb::validate_backend(&cpu)==cb::BackendError::mode);g_overlay_flush_pending_cycles=nullptr;cpu.cop0[12]=0x10000;CHECK(cb::validate_backend(&cpu)==cb::BackendError::mode);cpu.cop0[12]=0;
 for(auto*p:{&mock_saves,&mock_rewinds}){*p=0;CHECK(cb::validate_backend(&cpu)==cb::BackendError::snapshot);*p=1;}
 for(auto*p:{&mock_loader,&mock_registered,&mock_depth,&mock_capture,&mock_compiler,&mock_busy}){*p=1;CHECK(cb::validate_backend(&cpu)==cb::BackendError::overlay);*p=0;}
 mock_progress=1;CHECK(cb::validate_backend(&cpu)==cb::BackendError::overlay);mock_progress=0;
 for(auto*p:{&mock_native,&mock_registered_text}){*p=0;CHECK(cb::validate_backend(&cpu)==cb::BackendError::native_ranges);*p=1;}
 const unsigned starts[]={0x69aac,0x6a21c,0x6a5cc,0x6b608,0x6bc78,0x6e3cc,0x57850,0x57f20};
 for(auto start:starts){mock_lo=start;mock_hi=start+4;CHECK(cb::validate_backend(&cpu)==cb::BackendError::forced_interpreter);}mock_lo=mock_hi=0;
 host_bytes=nullptr;CHECK(cb::validate_backend(&cpu)==cb::BackendError::memory);host_bytes=memory.data();host_size=0;CHECK(cb::validate_backend(&cpu)==cb::BackendError::memory);host_size=static_cast<unsigned>(memory.size());CHECK(cb::validate_backend(&cpu)==cb::BackendError::none);CHECK(memory==original&&writes==0);mock_saves=mock_rewinds=0;host_bytes=nullptr;host_size=0;
}
int card_tests(int argc,char**argv){try{
 CHECK(argc==3);const auto mask=umask(0);std::vector<std::string> names;for(char**p=::environ;*p;++p){const std::string text(*p);const auto key=text.substr(0,text.find('='));if(key.rfind("SRW_SFC_",0)==0||key=="PSX_LOAD_SLOT"||key.rfind("PSX_SRW_VISUAL_",0)==0)names.push_back(key);}for(const auto& name:names)unsetenv(name.c_str());backend_tests();
 {Directory d;for(unsigned generation=1;generation<=2;++generation){const auto out=run("normal",d.path,argv[1],argv[2],0);CHECK(out.find("generation="+std::to_string(generation))!=std::string::npos);CHECK(out.find("entropy_requests="+std::to_string(generation==1?1:0))!=std::string::npos);CHECK(out.find("outcome=save_completed")!=std::string::npos);CHECK(out.find("outcome=load_completed")!=std::string::npos);CHECK(out.find("save=1 load=2 cancel=1 ring_unchanged=1")!=std::string::npos);CHECK(out.find("outcome=process-exit")!=std::string::npos);}}
 {Directory d;const auto out=run("cold-card",d.path,argv[1],argv[2],0);CHECK(out.find("save=0 load=1 cancel=0 ring_unchanged=1")!=std::string::npos);CHECK(out.find("save=1 load=1 cancel=0 ring_unchanged=1")!=std::string::npos);CHECK(out.find("outcome=process-exit")!=std::string::npos);}
 for(const char* mode:{"old-title","old-profile","before-boot","reentry","repeat-start","null-cpu","snapshot-loss","source","cpu","backend","recursive","native","interpreter","geometry","battle-idle","restore-idle","unknown-progress","bad-return","battle-active","exit-active","after-apply-error","restore-applied","owned-barrier-failure","owned-store-failure","owned-replay"}){Directory d;const auto out=run(mode,d.path,argv[1],argv[2],86);CHECK(out.find("rejected")!=std::string::npos);CHECK(out.find("outcome=load_cancelled")==std::string::npos);CHECK(out.find("outcome=process-exit")==std::string::npos);}
 {Directory d;const auto out=run("owned",d.path,argv[1],argv[2],0);CHECK(out.find("outcome=publication")!=std::string::npos);CHECK(out.find("outcome=completed")!=std::string::npos);CHECK(out.find("publication=1 completed=1 save=1 load=1 cancel=0 ring_unchanged=1")!=std::string::npos);CHECK(out.find("first_discard_reason=")==std::string::npos);}
 {Directory d;const auto out=run("selection-discard-twice",d.path,argv[1],argv[2],0);const std::string reason="first_discard_reason=action-kind";auto pos=out.find(reason);CHECK(pos!=std::string::npos&&out.find("first_discard_reason=",pos+reason.size())==std::string::npos);CHECK(out.find("selected=2 start_pending=2 producer_pending=0 discarded=2")!=std::string::npos);CHECK(out.find("outcome=publication")==std::string::npos);CHECK(out.find("outcome=process-exit")!=std::string::npos);}
 umask(mask);std::cout<<"PASS "<<checks<<" ordinary saber/card native C-ABI host/stub assertions (child assertions also executed); synthetic VM only; no game/save payload\n";return 0;
 }catch(const std::exception& error){std::cerr<<error.what()<<'\n';return 1;}}

void sync_owned(CPUState&cpu,::Fixture&f){std::copy(f.g.begin(),f.g.end(),cpu.gpr);host_bytes=f.ram.data();host_size=static_cast<unsigned>(f.ram.size());}
struct NativeOwner {
 CPUState&cpu;::Fixture&f;
 const reader::State& inspection()const{return srw_sfc_saber_test_endpoint()->inspection();}
 bool active()const{return srw_sfc_saber_test_endpoint()->active();}
 bool consumed()const{return srw_sfc_saber_test_endpoint()->consumed();}
 bool invoke(int (*fn)(CPUState*)noexcept){sync_owned(cpu,f);CHECK(fn(&cpu)==0);std::copy(std::begin(cpu.gpr),std::end(cpu.gpr),f.g.begin());return true;}
 bool invoke(int (*fn)(CPUState*,unsigned)noexcept,unsigned ret){sync_owned(cpu,f);CHECK(fn(&cpu,ret)==0);std::copy(std::begin(cpu.gpr),std::end(cpu.gpr),f.g.begin());return true;}
 bool commit_enter(reader::Memory,const unsigned*){return invoke(srw_sfc_rifle_commit_enter);}
 bool commit_finish(reader::Memory,const unsigned*,unsigned ret){return invoke(srw_sfc_rifle_commit_finish,ret);}
 bool scan_enter(reader::Memory,const unsigned*){return invoke(srw_sfc_rifle_cleanup_scan_enter);}
 bool scan_finish(reader::Memory,const unsigned*,unsigned ret){return invoke(srw_sfc_rifle_cleanup_scan_finish,ret);}
 bool pop_enter(reader::Memory,const unsigned*){return invoke(srw_sfc_rifle_cleanup_pop_enter);}
 bool pop_finish(reader::Memory,const unsigned*,unsigned ret){return invoke(srw_sfc_rifle_cleanup_pop_finish,ret);}
 bool vm_decoded(reader::Memory,const unsigned*){return invoke(srw_sfc_rifle_vm_decode_finish);}
};
void selection_discard_twice(CPUState&cpu,const char*boot){
 const auto ring=srw_sfc_saber_test_lifetime()->rng();
 for(unsigned attempt=0;attempt<2;++attempt){::Fixture f(bytes(boot));::profile(f);
  for(const auto&x:cases){if(!x.raw||(x.pc==0x80012779&&x.raw!=0x5001))continue;
   f.pre(x.pc);if(x.pc==0x80012779)f.put(0x8013c048,2);sync_owned(cpu,f);const auto before_ram=f.ram;
   CHECK(srw_sfc_card_before(&cpu)==0&&f.ram==before_ram);
   if(x.pc==0x80012779)break;
   f.post(x.pc,x.raw);sync_owned(cpu,f);const auto after_ram=f.ram;CHECK(srw_sfc_card_after(&cpu)==0&&f.ram==after_ram);
  }
  CHECK(l::same_rng(ring,srw_sfc_saber_test_lifetime()->rng())&&srw_sfc_saber_test_lifetime()->publications()==0);
 }
}
void owned_flow(CPUState& cpu,const char*boot,const std::string&root,const std::string&mode){
 const auto initial_record=bytes(root+"/"+srw3::card_rng::record_name);
 Fixture card(bytes(boot),2);begin_load(cpu,card);complete_load(cpu,card);
 const auto&life=*srw_sfc_saber_test_lifetime();const auto initial=life.rng();
 ::Fixture f(bytes(boot),44,31,2,27,3);::profile(f);NativeOwner owner{cpu,f};
 for(const auto& x:cases){if(!x.raw||(x.pc==0x80012779&&x.raw!=0x5001))continue;f.pre(x.pc);if(x.pc==0x80012779)f.put(0x8013c048,7);sync_owned(cpu,f);CHECK(srw_sfc_card_before(&cpu)==0);f.post(x.pc,x.pc==0x80012779?0x500f:x.raw);sync_owned(cpu,f);CHECK(srw_sfc_card_after(&cpu)==0);}
 ::producer(f);sync_owned(cpu,f);CHECK(srw_sfc_rifle_admit(&cpu)==1);CHECK(owner.active()&&l::same_rng(initial,life.rng()));
 // Generic card VM notifications during ownership do not call receipt.after.
 f.g[29]=0x801ff000;f.g[16]=0x80010490;f.g[17]=0x8011dc08;f.g[31]=a::after_pc;f.g[2]=0x6001;sync_owned(cpu,f);CHECK(srw_sfc_card_after(&cpu)==0);
 for(unsigned i=0;i<2;++i){::prepared(f,owner,i);sync_owned(cpu,f);CHECK(srw_sfc_rifle_evasion(&cpu)==1&&cpu.gpr[2]==0);
  ::at_barrier(f,i);sync_owned(cpu,f);CHECK(srw_sfc_rifle_barrier(&cpu)==1&&cpu.gpr[2]==0);::at_publication(f,i);sync_owned(cpu,f);
  if(mode=="owned-barrier-failure")mutate_at_range_call=range_calls+4; // backend recheck after first prospective preparation
  if(mode=="owned-store-failure")drop_store=true;
  const auto before=life.rng();CHECK(srw_sfc_rifle_publish(&cpu)==1);f.g[18]=cpu.gpr[18];f.put(results[i]+2,cpu.gpr[18],2);f.put(results[i]+4,cpu.gpr[18],2);
  CHECK(life.publications()==1);if(i)CHECK(l::same_rng(before,life.rng()));else CHECK(!l::same_rng(before,life.rng()));
  if(mode=="owned-replay"){CHECK(srw_sfc_rifle_publish(&cpu)==1);std::_Exit(89);}
 }
 ::commit_cleanup(f,owner,life);CHECK(life.completed_battles()==1&&life.phase()==l::Phase::idle&&writes==2);
 Fixture saving(bytes(boot),2);save(cpu,saving);CHECK(owner.consumed());CHECK(initial_record==bytes(root+"/"+srw3::card_rng::record_name));
}
}
int main(int argc,char**argv){try{
 CHECK(argc==3);scene.resize(10880);std::cin.read(reinterpret_cast<char*>(scene.data()),scene.size());CHECK(std::cin.gcount()==10880);
 const auto n=input();CHECK(n==48);for(unsigned i=0;i<n;++i)cases.push_back({input(),input(),input()});CHECK(std::cin.get()==std::char_traits<char>::eof());
 return native_test::card_tests(argc,argv);
 }catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}
