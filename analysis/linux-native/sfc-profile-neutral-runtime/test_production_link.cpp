// Actual production components link target with host device stubs only.
// No generated game C, CPU instruction or save/card file is read/executed.
#include "runtime_bridge.hpp"
#include "../sfc-profile-rifle-neutral/rifle_endpoint.hpp"
#include "../sfc-profile-saber-neutral/saber_endpoint.hpp"
#include "cpu_state.h"
#include <cstdlib>
#include <cstring>
#include <iostream>
#include <stdexcept>
#include <sys/wait.h>
#include <unistd.h>
unsigned char* host_bytes=nullptr;unsigned host_size=0;
int mock_loader=0,mock_registered=0,mock_depth=0,mock_capture=0,mock_compiler=0,mock_busy=0;
unsigned mock_progress=0,mock_lo=0,mock_hi=0,writes=0,range_calls=0;
int mock_native=1,mock_registered_text=1,mock_exception=0,mock_rewind=0,mock_saves=0,mock_rewinds=0;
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


int main(int argc,char**argv){try{
 if(argc!=5)return 2;
 for(const char* key:{"SRW_SFC_GUNDAM_RIFLE_TRIAL","SRW_SFC_OWNED_TRIAL","SRW_SFC_OWNED_LETHAL_TRIAL","SRW_SFC_GM_SABER_TRIAL","SRW_SFC_PROFILE","SRW_SFC_CARD_BRIDGE"})unsetenv(key);
 srw_sfc_profile_test_bootstrap();if(srw_sfc_profile_lifetime())return 3;
 srw3::profile_session::Lifetime local;
 srw3::profile_rifle_neutral::Endpoint r(local);srw3::profile_saber_neutral::Endpoint s(local);
 bool rejected=false;try{r.prepare_source({},{});}catch(...){rejected=true;}
 if(!rejected||r.source_ready()||s.prepare_source({},{} )||s.source_ready()||local.started())return 4;
 setenv("SRW_SFC_PROFILE",argv[1],1);setenv("SRW_SFC_OWNED_ROM",argv[2],1);setenv("SRW_SFC_OWNED_BOOT",argv[3],1);setenv("SRW_SFC_OWNED_RNG_FIXTURE",argv[4],1);setenv("SRW_SFC_PROFILE_TEST_BOOTSTRAP","explicit_ring_once_v1",1);
 srw_sfc_profile_test_bootstrap();const auto* life=srw_sfc_profile_lifetime();
 if(!life||life->phase()!=srw3::profile_session::Phase::idle||life->boot_generation()!=1||life->progress_generation()!=1||life->publications()!=0||life->completed_battles()!=0)return 5;
 const auto before=life->rng();auto p=fork();if(p<0)return 6;if(!p){srw_sfc_profile_test_bootstrap();::_Exit(99);}int status=0;if(waitpid(p,&status,0)!=p||!WIFEXITED(status)||WEXITSTATUS(status)!=86)return 7;
 if(!srw3::profile_session::same_rng(before,life->rng())||life!=srw_sfc_profile_lifetime())return 8;
 std::cout<<"PASS actual production host link/source-auth/fixed-bootstrap/duplicate-reject: "<<argv[1]<<"; no game execution or save/card read\n";return 0;
 }catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}
