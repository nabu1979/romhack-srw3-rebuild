#include "fixture_support.hpp"
#include "cpu_state.h"
#include "dma.h"
#include "expected_asset_data.hpp"
#include "audio_guard.hpp"
#include "semantic_runtime.h"
#include <algorithm>
#include <array>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <new>
#include <sys/mman.h>
#include <sys/wait.h>
#include <unistd.h>

// All RAM and assets below are synthetic. This process never loads a game.
namespace adapter_fixture {
bool allow_certificate=true,metadata_ok=true,sdk_ok=true;
bool allow_second_audio=true,allow_terminal_audio=true;
unsigned certificate_calls=0,second_audio_calls=0,terminal_audio_calls=0;
}
namespace srw_audio_v1 {
Result qualify_resources(const Reader&,const ResourceCatalog&) noexcept {return {Reject::resource_catalog};}
Result qualify(const Reader&,const std::array<std::uint32_t,37>&,const Proofs&,const ResourceCatalog&) noexcept {return {Reject::missing_proof};}
}
namespace fixture {
struct Shared {std::array<unsigned char,0x200000> ram;unsigned writes,release_calls,ram_queries;};
Shared* shared{};
std::array<unsigned char,0x200000> snapshot{};
CPUState cpu{};
std::uint64_t epoch=1;
bool native_ok=true,plain_ok=true,ram_present=true;
int overlay_active=0,overlay_registered=0,overlay_depth=0;
unsigned overlay_inprogress=0;
int sfc_ready=0;
unsigned dma_active=0,dma_chcr=0;
unsigned ram_size=0x200000,trigger_reentry=0,trigger_corruption=0;
unsigned checks=0,cases=0;
#define CHECK(x) do{++fixture::checks;if(!(x)){std::fprintf(stderr,"CHECK failed %s:%d: %s\n",__func__,__LINE__,#x);std::_Exit(99);}}while(false)
void put(unsigned a,unsigned value,unsigned size=4) {
 CHECK(a>=0x80000000u&&a<=0x80200000u-size);
 for(unsigned i=0;i<size;++i)shared->ram[a-0x80000000u+i]=static_cast<unsigned char>(value>>(8*i));
}
void setup() {
 std::memset(shared,0,sizeof(*shared));
 for(const auto& r:srw::semantic_skip::assets::kLoadedAssetRegions)
  std::copy_n(r.bytes,r.size,shared->ram.data()+r.address-0x80000000u);
 for(const auto& r:srw::semantic_skip::assets::kImmutableRegions)
  std::copy_n(r.bytes,r.size,shared->ram.data()+r.address-0x80000000u);
 put(0x8013BD3C,0x8013D000);put(0x8013D014,0x1234);put(0x8013D0A2,7,1);
 put(0x8013BF78,0x8001845F);put(0x8013BF98,7);
 for(unsigned i=0;i<6;++i)put(0x80150D08+4*i,0x80011000+i);
 put(0x80150D20,0x80011E61);put(0x80153352,64,2);put(0x80153360,0x8018201C);
 put(0x801564B0+16,0x801564B0+24);put(0x801564B0+20,0x801564B0+24);
 put(0x80150D50,2);put(0x80150D58,UINT32_MAX);
 for(unsigned i=0;i<8;++i)put(0x801562A0+36*i,0x80);
 for(unsigned i=0;i<32;++i)put(0x80153350+520+16*i+1,255,1);
 cpu={};cpu.write_byte=nullptr;
}
void phase_fields(){put(0x8013BF78,0x80018461);put(0x8013BF7C,0x70);}
void compare_except_spans() {
 namespace a=srw::semantic_skip::assets;
 for(std::size_t i=0;i<snapshot.size();++i){const auto address=0x80000000u+i;
  if((address>=a::kMain154Address&&address<a::kMain154Address+280)||
     (address>=a::kMain57Address&&address<a::kMain57Address+322))continue;
  CHECK(snapshot[i]==shared->ram[i]);
 }
}
template<std::size_t N> void equal_bytes(unsigned address,const std::array<std::uint8_t,N>& bytes) {
 CHECK(std::equal(bytes.begin(),bytes.end(),shared->ram.begin()+(address-0x80000000u)));
}
}
extern "C" {
int g_psx_precise_slice=0,g_ls_mode=0,g_ls_replay_active=0,g_dma_exec_depth=0,g_psx_render_pass_active=0;
volatile int g_ds_recording=0;
void (*g_overlay_flush_pending_cycles)(void)=nullptr;
unsigned char* memory_get_ram_ptr(void){++fixture::shared->ram_queries;return fixture::ram_present?fixture::shared->ram.data():nullptr;}
unsigned memory_get_ram_bytes(void){return fixture::ram_size;}
int dirty_ram_text_image_registered(void){return fixture::native_ok;}
int dirty_ram_text_native_ok_ranges(const unsigned*,unsigned){return fixture::native_ok;}
void dirty_ram_span_get(unsigned* lo,unsigned* hi){*lo=0;*hi=0;}
void overlay_loader_get_status(int* active,int* registered,int*,char*,int,char*,int,std::uint32_t*,int,int*,std::uint32_t*,int*){*active=fixture::overlay_active;*registered=fixture::overlay_registered;}
void overlay_loader_native_nesting(int* depth,std::uint32_t* inprogress){*depth=fixture::overlay_depth;*inprogress=fixture::overlay_inprogress;}
int psx_get_in_exception(void){return 0;}
unsigned memory_get_bios_checksum(void){return 0xABCD;}
int srw_visual_wait_plain_word(const CPUState*,unsigned){return fixture::plain_ok;}
void psx_write_byte(unsigned,unsigned char){std::_Exit(98);} // Never guest dispatch.
void psx_host_write_byte(unsigned address,unsigned char value){
 namespace a=srw::semantic_skip::assets;
 CHECK((address>=a::kMain154Address&&address<a::kMain154Address+280)||
       (address>=a::kMain57Address&&address<a::kMain57Address+322));
 auto* s=fixture::shared;s->ram[address-0x80000000u]=value;++s->writes;
 if(s->writes==fixture::trigger_reentry)srw_semantic_reentered();
 if(s->writes==fixture::trigger_corruption)s->ram[a::kMain154Address-0x80000000u]^=1;
}
int srw_sfc_owned_semantic_ready(void)noexcept{return fixture::sfc_ready;}
int srw_semantic_no_frame_hooks(void){return 1;}
std::uint64_t srw_visual_skip_host_timeline_serial(void){return fixture::epoch;}
void dma_debug_get_state(DMADebugState* out){*out={};out->channels[0].active=fixture::dma_active;out->channels[0].chcr=fixture::dma_chcr;}
}

// Captured production source, unchanged in real-certificate mode. In injected
// mode the runner replaces ONLY certificate(), second_audio(), terminal_audio().
// Owner, lifecycle, actual writes and failstop are never substituted.
#include "adapter_under_test.cpp"

namespace fixture {
void begin(std::uint64_t ticket=1,int active=1){srw_semantic_note(&cpu,SRW_VISUAL_ANIMATION_BEGIN,epoch,ticket,active,0);}
void installed(){cpu.write_byte=psx_write_byte;snapshot=shared->ram;begin();CHECK(owner.state()==State::installed);CHECK(shared->writes==602);compare_except_spans();equal_bytes(a::kMain154Address,a::kReplacementMain154);equal_bytes(a::kMain57Address,a::kReplacementMain57);}
void phase(){srw_semantic_note(&cpu,SRW_VISUAL_VM_DISPATCH,epoch,1,1,0);}
void second(){put(0x8013BF78,0x801636DB);phase();CHECK(second_ready);CHECK(shared->writes==602);}
void normal_restore(){
 installed();second();phase_fields();snapshot=shared->ram;
 CHECK(same_prefix());CHECK(no_live_references());CHECK(plain());CHECK(held_assets());CHECK(second_ready);CHECK(!busy);CHECK(battle==1);CHECK(queues_quiet());
 phase();
 CHECK(owner.state()==State::completed&&shared->writes==1204);compare_except_spans();
 equal_bytes(a::kMain154Address,a::kOriginalMain154);equal_bytes(a::kMain57Address,a::kOriginalMain57);
}
void disabled(){
 CHECK(srw_semantic_health()==1);srw_semantic_note(nullptr,11,0,0,0,0);
 srw_semantic_host_cancel(0);srw_semantic_host_cancel(1);srw_semantic_host_end();srw_semantic_reentered();
 CHECK(owner.state()==State::empty&&owner.timeline()==0&&shared->writes==0&&shared->ram_queries==0);
}
void refused(){cpu.write_byte=psx_write_byte;CHECK(srw_semantic_health()==1);snapshot=shared->ram;adapter_fixture::allow_certificate=false;begin();CHECK(owner.state()==State::empty&&owner.timeline()==1&&battle==0&&!terminal&&!busy&&shared->writes==0&&snapshot==shared->ram);}
void inactive(){cpu.write_byte=psx_write_byte;snapshot=shared->ram;begin(1,0);CHECK(owner.state()==State::empty&&shared->writes==0&&snapshot==shared->ram&&adapter_fixture::certificate_calls==0);}
void null_cpu(){snapshot=shared->ram;srw_semantic_note(nullptr,11,1,1,1,0);CHECK(owner.state()==State::empty&&shared->writes==0&&snapshot==shared->ram);}
void wrong_ram(){ram_size=0x100000;snapshot=shared->ram;begin();CHECK(owner.state()==State::empty&&shared->writes==0&&snapshot==shared->ram);}
void missing_ram(){ram_present=false;snapshot=shared->ram;begin();CHECK(owner.state()==State::empty&&shared->writes==0&&snapshot==shared->ram);}
void real_audio_refusals(){context={shared->ram.data(),&cpu};snapshot=shared->ram;CHECK(!second_audio());CHECK(!terminal_audio());CHECK(shared->writes==0&&shared->ram==snapshot&&owner.state()==State::empty);}
void callback_bindings() {
 context={shared->ram.data(),&cpu};
 constexpr unsigned frames[]={0x80054e30,0x800554fc,0x8005ab54,0x8005be78,0x800d45c4,0x800cc748,0,0,0,0,0,0,0,0,0,0};
 for(unsigned i=0;i<16;++i)put(0x8015bd30+4*i,frames[i]);
 put(0x8012a978,7);put(0x8012a97c,7);put(0x8012a858,1);put(0x8012a85c,0x800696f4);put(0x8012a848,0x8012a808);
 constexpr unsigned mmio[]={0x1f801810,0x1f801814,0x1f8010a0,0x1f8010a4,0x1f8010a8,0x1f8010e0,0x1f8010e4,0x1f8010e8,0x1f8010f0};
 for(unsigned i=0;i<9;++i)put(0x8012a954+4*i,mmio[i]);
 put(0x8012a852,0,1);put(0x8012a84c,0x8010a810);put(0x80125510,0x801254f0);put(0x80125518,0x1f801074);put(0x80124418,0x1f801814);put(0x8012441c,0x1f801110);
 constexpr std::array<std::array<unsigned,2>,5> irq{{{{0x80125514,0x1f801070}},{{0x8012551c,0x1f8010f0}},{{0x80125554,0x1f801114}},{{0x80125560,0x1f8010f4}},{{0x80125584,0x1f801080}}}};
 for(const auto& r:irq)put(r[0],r[1]);
 constexpr unsigned sdk[]={0x800fda2c,0x800fd4bc,0x800fd214,0x800fd604,0x800fd804,0x800fd6a4,0x80124488};
 for(unsigned i=0;i<7;++i)put(0x801254f4+4*i,sdk[i]);
 put(0x80125574,0x800f0c5c);
 snapshot=shared->ram;CHECK(callbacks());CHECK(shared->ram==snapshot);
 // Both source-backed slot4 states, and no third target. For every other
 // slot, zero/known cross-substitution still rejects before any write.
 put(0x8015bd40,0);snapshot=shared->ram;CHECK(callbacks());CHECK(shared->ram==snapshot);
 for(unsigned i=0;i<16;++i){const auto address=0x8015bd30+4*i;const auto old=u(address);put(address,frames[i]?0x80012340:0x800d45c4);snapshot=shared->ram;
  CHECK(!callbacks());CHECK(std::strcmp(refused_gate,"refused-callback-frame-table")==0);CHECK(shared->ram==snapshot&&shared->writes==0);put(address,old);
 }
 for(unsigned i=0;i<6;++i)if(i!=4){const auto address=0x8015bd30+4*i;put(address,0);CHECK(!callbacks());put(address,frames[i]);}
 struct Mutation{unsigned address,value;const char* label;};
 const Mutation mutations[]={
  {0x8012a978,64,"refused-callback-gpu-queue"},{0x8012a97c,8,"refused-callback-gpu-queue"},{0x8012a858,2,"refused-callback-gpu-queue"},
  {0x8012a85c,0,"refused-callback-gpu-queue"},{0x8012a848,0,"refused-callback-gpu-queue"},
  {0x8012a954,0,"refused-callback-gpu-mmio"},{0x8012a84c,0,"refused-callback-sdk-bindings"},
  {0x80125514,0,"refused-callback-irq-mmio"},{0x801254f4,0,"refused-callback-sdk-dispatch"},
  {0x80125564,0x80012340,"refused-callback-dma-target"},{0x8012556c,0x80012340,"refused-callback-dma-target"},{0x80125574,0,"refused-callback-dma-target"}};
 for(const auto& m:mutations){const auto old=u(m.address);put(m.address,m.value);snapshot=shared->ram;CHECK(!callbacks());CHECK(std::strcmp(refused_gate,m.label)==0);CHECK(shared->ram==snapshot&&shared->writes==0);put(m.address,old);}
 put(0x8012556c,0x80106bf0);CHECK(callbacks());CHECK(shared->writes==0);
}
void actual_refusal(){snapshot=shared->ram;begin();CHECK(owner.state()==State::empty&&battle==0&&!busy&&!terminal&&!second_ready&&shared->writes==0&&shared->ram==snapshot);}
void host_store_refusal(){sfc_ready=1;actual_refusal();}
void native_refusal(){sfc_ready=1;cpu.write_byte=psx_write_byte;native_ok=false;actual_refusal();}
void sdk_refusal(){sfc_ready=1;cpu.write_byte=psx_write_byte;adapter_fixture::sdk_ok=false;actual_refusal();}
void overlay_refusal(){sfc_ready=1;cpu.write_byte=psx_write_byte;overlay_registered=1;actual_refusal();}
void dma_refusal(){sfc_ready=1;cpu.write_byte=psx_write_byte;dma_active=1;actual_refusal();}
void dma_busy_refusal(){sfc_ready=1;cpu.write_byte=psx_write_byte;dma_chcr=0x01000000;actual_refusal();}
void immutable_refusal(){sfc_ready=1;cpu.write_byte=psx_write_byte;shared->ram[0x110000]^=1;actual_refusal();}
void asset_refusal(){sfc_ready=1;cpu.write_byte=psx_write_byte;shared->ram[a::kMain57Address-0x80000000u]^=1;actual_refusal();}
void field_refusal(){sfc_ready=1;cpu.write_byte=psx_write_byte;actual_refusal();}
void zero_battle(){cpu.write_byte=psx_write_byte;snapshot=shared->ram;begin(0);CHECK(owner.state()==State::empty&&shared->writes==0&&snapshot==shared->ram);}
void mismatching_original(){cpu.write_byte=psx_write_byte;shared->ram[a::kMain57Address-0x80000000u]^=1;snapshot=shared->ram;begin();CHECK(owner.state()==State::empty&&shared->writes==0&&snapshot==shared->ram);}
void repeated_begin(){installed();begin();CHECK(shared->writes==602&&owner.state()==State::installed);}
void wrong_seam(){installed();phase_fields();put(0x8013BF78,0x80018462);phase();CHECK(shared->writes==602&&owner.state()==State::installed);put(0x8013BF78,0x80018461);put(0x8013BF7C,0x71);phase();CHECK(shared->writes==602&&owner.state()==State::installed);}
void completed(){normal_restore();phase();CHECK(shared->writes==1204);srw_semantic_host_end();++shared->release_calls;srw_semantic_note(&cpu,13,epoch,1,0,1);CHECK(terminal);srw_semantic_note(&cpu,13,epoch,1,0,1);begin(2);CHECK(shared->writes==1204&&owner.state()==State::completed);srw_semantic_host_cancel(0);srw_semantic_reentered();CHECK(shared->release_calls==1);}
void discard(){installed();shared->ram.fill(0xCC);snapshot=shared->ram;epoch=2;srw_semantic_host_cancel(1);CHECK(shared->writes==602&&snapshot==shared->ram&&owner.state()==State::empty&&owner.timeline()==2&&battle==0&&!terminal);}
void discard_health(){installed();shared->ram.fill(0xDD);snapshot=shared->ram;epoch=2;CHECK(srw_semantic_health()==1);CHECK(shared->writes==602&&snapshot==shared->ram&&owner.state()==State::empty);}
void discard_note(){installed();shared->ram.fill(0xEE);snapshot=shared->ram;epoch=2;srw_semantic_note(nullptr,8,2,0,0,0);CHECK(shared->writes==602&&snapshot==shared->ram&&owner.state()==State::empty);}
void cancel_stop(){installed();srw_semantic_host_cancel(0);++shared->release_calls;}
void end_stop(){installed();srw_semantic_host_end();++shared->release_calls;}
void reentry_stop(){installed();srw_semantic_reentered();++shared->release_calls;}
void busy_stop(){installed();busy=true;phase();++shared->release_calls;}
void inactive_stop(){installed();srw_semantic_note(&cpu,8,epoch,1,0,0);++shared->release_calls;}
void battle_stop(){installed();srw_semantic_note(&cpu,8,epoch,2,1,0);++shared->release_calls;}
void foreign_stop(){installed();shared->ram[a::kMain57Address-0x80000000u+321]^=1;phase_fields();phase();++shared->release_calls;}
void prefix_stop(){installed();second();phase_fields();put(0x80150D08,0x80011111);phase();++shared->release_calls;}
void depth_stop(){installed();second();phase_fields();put(0x8013BF98,8);phase();++shared->release_calls;}
void task_primary_stop(){installed();second();phase_fields();put(0x8018201C+63*40+16,a::kMain154Address);phase();++shared->release_calls;}
void task_secondary_stop(){installed();second();phase_fields();put(0x8018201C+20,a::kMain57Address+321);phase();++shared->release_calls;}
void pending_stop(){installed();second();phase_fields();put(0x80153350+520+31*16+1,8,1);put(0x80153350+520+31*16+4,a::kMain154Address+279);phase();++shared->release_calls;}
void missing_array_stop(){installed();second();phase_fields();put(0x80153352,63,2);phase();++shared->release_calls;}
void plain_stop(){installed();second();phase_fields();plain_ok=false;phase();++shared->release_calls;}
void health_cancel_stop(){installed();native_ok=false;CHECK(srw_semantic_health()==0);srw_semantic_host_cancel(0);++shared->release_calls;}
void metadata_cancel_stop(){installed();adapter_fixture::metadata_ok=false;CHECK(srw_semantic_health()==0);srw_semantic_host_cancel(0);++shared->release_calls;}
void config_cancel_stop(){installed();put(0x8013D014,0);CHECK(srw_semantic_health()==0);srw_semantic_host_cancel(0);++shared->release_calls;}
void overlay_active_stop(){installed();overlay_active=1;CHECK(srw_semantic_health()==0);srw_semantic_host_cancel(0);++shared->release_calls;}
void overlay_registered_stop(){installed();overlay_registered=1;CHECK(srw_semantic_health()==0);srw_semantic_host_cancel(0);++shared->release_calls;}
void overlay_depth_stop(){installed();overlay_depth=1;CHECK(srw_semantic_health()==0);srw_semantic_host_cancel(0);++shared->release_calls;}
void overlay_inprogress_stop(){installed();overlay_inprogress=1;CHECK(srw_semantic_health()==0);srw_semantic_host_cancel(0);++shared->release_calls;}
void missing_second_stop(){installed();phase_fields();phase();++shared->release_calls;}
void rejected_second_stop(){installed();adapter_fixture::allow_second_audio=false;put(0x8013BF78,0x801636DB);phase();++shared->release_calls;}
void duplicate_second_stop(){installed();second();phase();++shared->release_calls;}
void terminal_audio_stop(){normal_restore();adapter_fixture::allow_terminal_audio=false;srw_semantic_host_end();++shared->release_calls;}
void busy_queue_stop(){installed();second();phase_fields();put(0x801564B0+20,0x801564B0+28);phase();++shared->release_calls;}
void nonterminal_cd_stop(){installed();second();phase_fields();put(0x801562A0+36*7,0x82);phase();++shared->release_calls;}
void partial_restore_stop(){installed();second();phase_fields();trigger_reentry=603;phase();++shared->release_calls;}
void postrestore_stop(){installed();second();phase_fields();trigger_corruption=1204;phase();++shared->release_calls;}
void partial_stop(){cpu.write_byte=psx_write_byte;trigger_reentry=1;begin();++shared->release_calls;}
void postwrite_stop(){cpu.write_byte=psx_write_byte;trigger_corruption=602;begin();++shared->release_calls;}

void run(const char* name,void(*test)(),bool enabled_test=true,int expected=0,unsigned expected_writes=0,unsigned normal_events=0,const char* expected_label=nullptr){
 setup();int pipefd[2];CHECK(pipe(pipefd)==0);const auto child=fork();CHECK(child>=0);
 if(child==0){close(pipefd[0]);CHECK(dup2(pipefd[1],STDERR_FILENO)>=0);close(pipefd[1]);
  CHECK(setenv("PSX_SRW_SEMANTIC_SKIP",enabled_test?"fixture-v1":"disabled",1)==0);test();std::_Exit(0);
 }
 close(pipefd[1]);std::array<char,8192> output{};std::size_t used=0;
 while(used+1<output.size()){const auto n=read(pipefd[0],output.data()+used,output.size()-1-used);if(n==0)break;CHECK(n>0);used+=static_cast<std::size_t>(n);}
 close(pipefd[0]);int status=0;CHECK(waitpid(child,&status,0)==child);
 if(!WIFEXITED(status)||WEXITSTATUS(status)!=expected){std::fprintf(stderr,"CASE %s expected %d, status %d, writes %u\n%s",name,expected,status,shared->writes,output.data());std::exit(1);}
 CHECK(shared->writes==expected_writes);
 if(expected_label)CHECK(std::strstr(output.data(),expected_label)!=nullptr);
 if(expected==78){CHECK(shared->release_calls==0);CHECK(std::strstr(output.data(),"[srw-semantic] ownership-failure\n")!=nullptr);}
 unsigned found=0;const char* cursor=output.data();while((cursor=std::strstr(cursor,"[srw-semantic] normal-terminal\n"))){++found;++cursor;}CHECK(found==normal_events);
 ++cases;
}
}
int main(){
 using namespace fixture;
 shared=static_cast<Shared*>(mmap(nullptr,sizeof(Shared),PROT_READ|PROT_WRITE,MAP_SHARED|MAP_ANONYMOUS,-1,0));CHECK(shared!=MAP_FAILED);
 run("callback binding guard",callback_bindings);
 run("disabled",disabled,false);run("refusal",refused);run("inactive",inactive);run("null cpu",null_cpu);run("short RAM",wrong_ram);run("missing RAM",missing_ram);
#ifndef ADAPTER_CERTIFICATE_INJECTED
 run("real audio seam refusal",real_audio_refusals);
 run("real host store refusal",host_store_refusal,true,0,0,0,"refused-host-store");
 run("real native refusal",native_refusal,true,0,0,0,"refused-native-registration");
 run("real SDK compatibility refusal",sdk_refusal,true,0,0,0,"refused-native-sdk-compatibility");
 run("real overlay refusal",overlay_refusal,true,0,0,0,"refused-native-overlay-owner");
 run("real DMA refusal",dma_refusal,true,0,0,0,"refused-device-transfer");
 run("real DMA busy refusal",dma_busy_refusal,true,0,0,0,"refused-device-transfer");
 run("real immutable refusal",immutable_refusal,true,0,0,0,"refused-static-tables");
 run("real loaded asset refusal",asset_refusal,true,0,0,0,"refused-loaded-assets");
 run("real field gate refusal",field_refusal,true,0,0,0,"refused-entry-fields");
#endif
#ifdef ADAPTER_CERTIFICATE_INJECTED
 run("zero battle",zero_battle);run("original mismatch",mismatching_original);
 run("duplicate begin",repeated_begin,true,0,602);run("wrong seam",wrong_seam,true,0,602);
 run("normal restore",normal_restore,true,0,1204);run("terminal once",completed,true,0,1204,1);
 run("new timeline discard",discard,true,0,602);run("health timeline discard",discard_health,true,0,602);run("note timeline discard",discard_note,true,0,602);
 for(auto test:{cancel_stop,end_stop,reentry_stop,busy_stop,inactive_stop,battle_stop,foreign_stop,prefix_stop,depth_stop,task_primary_stop,task_secondary_stop,pending_stop,missing_array_stop,plain_stop,health_cancel_stop,metadata_cancel_stop,config_cancel_stop})run("failstop",test,true,78,602);
 for(auto test:{overlay_active_stop,overlay_registered_stop,overlay_depth_stop,overlay_inprogress_stop,missing_second_stop,rejected_second_stop,duplicate_second_stop,busy_queue_stop,nonterminal_cd_stop})run("seam failstop",test,true,78,602);
 run("terminal cleanup refusal",terminal_audio_stop,true,78,1204);
 run("partial write reentry",partial_stop,true,78,1);run("postwrite mismatch",postwrite_stop,true,78,602);
 run("partial restore reentry",partial_restore_stop,true,78,603);run("postrestore mismatch",postrestore_stop,true,78,1204);
#endif
 CHECK(munmap(shared,sizeof(Shared))==0);
 std::printf("PASS %u isolated synthetic adapter cases (%s); real Owner and _Exit(78)\n",cases,
#ifdef ADAPTER_CERTIFICATE_INJECTED
 "test-only admission and audio-seam injection"
#else
 "unchanged certificate"
#endif
 );
}
