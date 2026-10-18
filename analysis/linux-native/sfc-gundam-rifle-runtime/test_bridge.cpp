// Authored bridge plus synthetic host API stubs; no original executable runs.
#include "runtime_bridge.cpp"
#define main reader_sequence_main
#include "test_reader.cpp"
#undef main
static std::vector<unsigned char> mock_ram(0x200000);
static int mock_loader=0,mock_registered=0,mock_depth=0,mock_capture=0,mock_compiler=0,mock_busy=0;
static unsigned mock_progress=0,mock_lo=0,mock_hi=0,writes=0,range_calls=0;
static int mock_native=1,mock_registered_text=1,mock_exception=0,mock_rewind=0,mock_saves=0,mock_rewinds=0;
extern "C" {
std::uint64_t psx_cycle_count=1;
int g_psx_precise_slice=0,g_ls_mode=0,g_ls_replay_active=0;
volatile int g_ds_recording=0;
int g_dma_exec_depth=0,g_psx_render_pass_active=0;
void (*g_overlay_flush_pending_cycles)(void)=nullptr;
unsigned char* memory_get_ram_ptr(void){return mock_ram.data();}
unsigned memory_get_ram_bytes(void){return static_cast<unsigned>(mock_ram.size());}
int dirty_ram_text_image_registered(void){return mock_registered_text;}
int dirty_ram_text_native_ok_ranges(const unsigned*,unsigned){++range_calls;return mock_native;}
void dirty_ram_span_get(unsigned* lo,unsigned* hi){*lo=mock_lo;*hi=mock_hi;}
void psx_write_half(unsigned a,unsigned short v){++writes;put(mock_ram,a,v,2);}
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
template<class F>void rejects(F f){bool caught=false;try{f();}catch(const std::exception&){caught=true;}ck(caught);}
int main(int argc,char**argv){if(argc!=4)return 2;try{
 const char* labels[]={"none","memory","source","fixture","frame","script","identity","neutral","graph","alias","sequence","prepared","model","cleanup"};
 for(unsigned i=0;i<sizeof(labels)/sizeof(labels[0]);++i){const auto e=static_cast<r::Error>(i);ck(std::strcmp(error_name(e),labels[i])==0);if(i){try{check(e,"synthetic boundary");ck(false);}catch(const std::runtime_error& x){ck(std::string(x.what())==std::string("synthetic boundary/")+labels[i]);}}}
 ck(std::strcmp(error_name(static_cast<r::Error>(999)),"unknown")==0);check(r::Error::none,"unused");
 const auto save=file(argv[3]);mock_ram=ram(save);CPUState cpu{};cpu.write_half=psx_write_half;
 unsetenv("SRW_SFC_GUNDAM_RIFLE_TRIAL");for(const char* p:{"SRW_SFC_OWNED_TRIAL","SRW_SFC_OWNED_LETHAL_TRIAL","SRW_SFC_GM_SABER_TRIAL"})unsetenv(p);
 const auto pristine=mock_ram;ck(srw_sfc_rifle_admit(&cpu)==0);ck(srw_sfc_rifle_publish(&cpu)==0);srw_sfc_rifle_restore_request();srw_sfc_rifle_restore_buffer_begin();srw_sfc_rifle_restore_buffer_applied(save.data(),save.size(),&cpu);srw_sfc_rifle_restore_commit(&cpu);ck(!ready&&writes==0&&mock_ram==pristine);
 srw3::sfc_rng_wire::Bytes wire{};m::resolution::RngState rng{};for(unsigned i=0;i<64;++i)rng.words[i]=static_cast<std::uint16_t>(991u+17u*i);ck(srw3::sfc_rng_wire::encode(rng,wire)==srw3::sfc_rng_wire::Error::none);
 const char* wire_path=".build/bridge-synthetic-rng.bin";{std::ofstream f(wire_path,std::ios::binary);ck(bool(f.write(reinterpret_cast<const char*>(wire.data()),wire.size())));}
 setenv("SRW_SFC_OWNED_ROM",argv[1],1);setenv("SRW_SFC_OWNED_BOOT",argv[2],1);setenv("SRW_SFC_OWNED_RNG_FIXTURE",wire_path,1);setenv("SRW_SFC_GUNDAM_RIFLE_TRIAL",profile,1);unsetenv("SRW_SFC_RIFLE_OUTCOME_AUDIT");
 srw_sfc_rifle_restore_request();ck(ready&&state.owner.phase()==m::Phase::idle);srw_sfc_rifle_restore_buffer_begin();srw_sfc_rifle_restore_buffer_applied(save.data(),save.size(),&cpu);ck(fixture.phase()==r::FixturePhase::applied);srw_sfc_rifle_restore_commit(&cpu);ck(fixture.phase()==r::FixturePhase::waiting);
 const auto first=fixture.generation();cpu.gpr[31]=0x8006b63c;cpu.gpr[2]=0x5007;ck(srw_sfc_rifle_original_decision(&cpu,cpu.gpr[31])==0&&fixture.phase()==r::FixturePhase::waiting);
 cpu.gpr[2]=0x5003;ck(srw_sfc_rifle_original_decision(&cpu,cpu.gpr[31])==0&&fixture.starting());cpu.gpr[2]=0x5007;ck(srw_sfc_rifle_original_decision(&cpu,cpu.gpr[31])==0&&fixture.phase()==r::FixturePhase::invalid);ck(!fixture.consume(first));
 auto restore=[&](){srw_sfc_rifle_restore_request();srw_sfc_rifle_restore_buffer_begin();srw_sfc_rifle_restore_buffer_applied(save.data(),save.size(),&cpu);srw_sfc_rifle_restore_commit(&cpu);ck(fixture.phase()==r::FixturePhase::waiting);};
 restore();ck(fixture.generation()>first);cpu.gpr[2]=0x5005;ck(srw_sfc_rifle_original_decision(&cpu,cpu.gpr[31])==0&&fixture.phase()==r::FixturePhase::invalid);
 restore();cpu.gpr[2]=0x5003;ck(srw_sfc_rifle_original_decision(&cpu,0)==0&&fixture.phase()==r::FixturePhase::invalid);
 restore();srw_sfc_rifle_restore_request();srw_sfc_rifle_restore_abort();ck(fixture.phase()==r::FixturePhase::invalid);
 restore();srw_sfc_rifle_restore_buffer_begin();srw_sfc_rifle_restore_buffer_applied(save.data(),save.size()-1,&cpu);srw_sfc_rifle_restore_commit(&cpu);ck(fixture.phase()==r::FixturePhase::invalid);
 restore();srw_sfc_rifle_reset();ck(fixture.phase()==r::FixturePhase::invalid);
 backend(&cpu);for(int* flag:{&mock_loader,&mock_registered,&mock_depth,&mock_capture,&mock_compiler,&mock_busy,&g_psx_precise_slice,&g_ls_mode,&g_ls_replay_active,&g_dma_exec_depth,&g_psx_render_pass_active,&mock_exception,&mock_rewind}){*flag=1;rejects([&]{backend(&cpu);});*flag=0;backend(&cpu);}
 g_ds_recording=1;rejects([&]{backend(&cpu);});g_ds_recording=0;mock_native=0;rejects([&]{backend(&cpu);});mock_native=1;mock_registered_text=0;rejects([&]{backend(&cpu);});mock_registered_text=1;mock_progress=1;rejects([&]{backend(&cpu);});mock_progress=0;
 for(unsigned a:{0x10000u,0x11dcbu,0x52818u,0x11de2cu,0x15dd00u,0x21af2u,0x21b37u,0x253dcu,0x25415u,0x2a1b8u,0x2a1f4u,0x2b3b9u,0x2b3d7u,0x2d228u,0x2d239u,0x2d27cu,0x308e0u,0x30901u,0x11de10u,0x11de28u,0x1225a0u,0x12273cu,0x122743u,0x525fcu,0x11de1cu,0x11dd4cu,0x11dc4cu,0x122598u,0x12278cu,0x122794u,0x122640u,0x12264cu}){mock_ram[a]^=1;rejects([&]{backend(&cpu);});mock_ram[a]^=1;}
 for(unsigned address:{0x6b7ccu,0x88168u,0x88574u,0x93444u,0x93498u,0x7bed8u,0x7c0f4u,0x883f8u,0x6a610u,0x97a74u,0x97b5cu,0x8a308u,0x8a3d8u,0x6a21cu}){mock_lo=address;mock_hi=mock_lo+4;rejects([&]{backend(&cpu);});}mock_lo=mock_hi=0;
 ck(writes==0&&mock_ram==pristine);ck(fixed_exchange::sha256(file(argv[3]))==fixed_exchange::sha256(save));
 std::cout<<"checks="<<checks<<" actual_bridge=true real_checkpoint_readonly=true synthetic_host=true guest_execution=false\n";
}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}
