// Real bridge with synthetic host API stubs. No game code or source files run.
#include "runtime_bridge.cpp"
#include <array>
#include <cassert>
#include <unistd.h>
static std::vector<unsigned char> mock_ram(0x200000);
static int mock_loader=0,mock_registered=0,mock_depth=0,mock_capture=0,mock_compiler=0,mock_busy=0;
static unsigned mock_progress=0,mock_lo=0,mock_hi=0;
static int mock_native=1,mock_registered_text=1,mock_exception=0,mock_rewind=0,mock_saves=1,mock_rewinds=1;
static unsigned writes=0,range_calls=0;
extern "C" {
int g_psx_precise_slice=0,g_ls_mode=0,g_ls_replay_active=0;
volatile int g_ds_recording=0;
int g_dma_exec_depth=0,g_psx_render_pass_active=0;
void (*g_overlay_flush_pending_cycles)(void)=nullptr;
unsigned char* memory_get_ram_ptr(void){return mock_ram.data();}
unsigned memory_get_ram_bytes(void){return static_cast<unsigned>(mock_ram.size());}
int dirty_ram_text_image_registered(void){return mock_registered_text;}
int dirty_ram_text_native_ok_ranges(const unsigned* spans,unsigned count){
    ++range_calls;bool kill=false,scan=false,pop=false,vm=false,relative_call=false;
    for(unsigned i=0;i<count;++i){const unsigned lo=spans[2*i],hi=lo+spans[2*i+1];
        assert(!(lo<=0x15dd00&&hi>0x15dd00));
        kill|=lo<=0x957a8&&hi>=0x961a0;scan|=lo<=0x8c2d8&&hi>=0x8c3d0;
        pop|=lo<=0x69f18&&hi>=0x69f50;vm|=lo<=0x69aac&&hi>=0x69d60;}
    for(unsigned i=0;i<count;++i)
        relative_call|=spans[2*i]<=0x69de0&&spans[2*i]+spans[2*i+1]>=0x69e40;
    if(count==6)assert(kill&&scan&&pop&&vm&&relative_call);
    return mock_native;
}
void dirty_ram_span_get(unsigned* lo,unsigned* hi){*lo=mock_lo;*hi=mock_hi;}
void psx_write_half(unsigned,unsigned short){++writes;}
int psx_get_in_exception(void){return mock_exception;}
void psx_mod_set_savestate_blocked(int x){mock_saves=x;}
void psx_mod_set_rewind_blocked(int x){mock_rewinds=x;}
int savestate_title_blocked(void){return mock_saves;}
int psx_rewind_title_blocked(void){return mock_rewinds;}
int psx_rewind_is_open(void){return mock_rewind;}
void overlay_loader_get_status(int* active,int* registered,int*,char*,int,char*,int,uint32_t*,int,int*,uint32_t*,int*){
    *active=mock_loader;*registered=mock_registered;
}
void overlay_loader_native_nesting(int* depth,uint32_t* progress){*depth=mock_depth;*progress=mock_progress;}
void overlay_autocapture_get_status(int* enabled,uint32_t*,uint64_t*){*enabled=mock_capture;}
int autocompile_configured(void){return mock_compiler;}
int autocompile_busy(void){return mock_busy;}
}
static unsigned checks=0;
#define CHECK(x) do{++checks;if(!(x)){std::fprintf(stderr,"FAIL %d: %s\n",__LINE__,#x);std::exit(1);}}while(0)
template<class F>void rejected(F f){bool caught=false;try{f();}catch(const std::exception&){caught=true;}CHECK(caught);}
int main(){
    CHECK(profile_policy(profile)==m::Policy::explicit_experimental_mixed_reference);
    CHECK(profile_policy(continuation_profile)==m::Policy::explicit_experimental_post_enemy_reference_once);
    rejected([]{(void)profile_policy(nullptr);});
    rejected([]{(void)profile_policy("automatic-fallback");});
    unsetenv("SRW_SFC_LETHAL_OUTCOME_AUDIT");CHECK(!outcome_option());
    setenv("SRW_SFC_LETHAL_OUTCOME_AUDIT","",1);CHECK(!outcome_option());
    setenv("SRW_SFC_LETHAL_OUTCOME_AUDIT","1",1);CHECK(outcome_option());
    setenv("SRW_SFC_LETHAL_OUTCOME_AUDIT","true",1);rejected([]{(void)outcome_option();});
    unsetenv("SRW_SFC_LETHAL_OUTCOME_AUDIT");
    m::State model{};m::outcome::Summary summary{};
    CHECK(!m::outcome::summarize(model,m::outcome::Event::admitted,m::Route::owned,summary));
    model.phase=m::Phase::admitted;model.last_epoch=1;model.active.route=m::Route::owned;
    CHECK(m::outcome::summarize(model,m::outcome::Event::admitted,m::Route::owned,summary));
    CHECK(summary.owned_completed==0&&summary.reference_completed==0&&summary.cleanup_completed==0);
    CHECK(!m::outcome::summarize(model,m::outcome::Event::cleanup_completed,m::Route::owned,summary));
    model.phase=m::Phase::idle;model.active={};model.owned_completed=1;
    CHECK(m::outcome::summarize(model,m::outcome::Event::cleanup_completed,m::Route::owned,summary));
    CHECK(summary.owned_completed==1&&summary.reference_completed==0&&summary.cleanup_completed==1);
    model.phase=m::Phase::admitted;model.last_epoch=2;model.active.route=m::Route::reference;
    CHECK(m::outcome::summarize(model,m::outcome::Event::admitted,m::Route::reference,summary));
    CHECK(summary.owned_completed==1&&summary.reference_completed==0&&summary.cleanup_completed==1);
    CHECK(!m::outcome::summarize(model,m::outcome::Event::admitted,m::Route::owned,summary));
    model.phase=m::Phase::idle;model.active={};
    CHECK(m::outcome::summarize(model,m::outcome::Event::cleanup_completed,m::Route::reference,summary));
    CHECK(summary.owned_completed==1&&summary.reference_completed==1&&summary.cleanup_completed==2);
    model.phase=m::Phase::terminal;model.last_epoch=3;model.owned_completed=2;
    CHECK(m::outcome::summarize(model,m::outcome::Event::cleanup_completed,m::Route::owned,summary));
    CHECK(summary.owned_completed==2&&summary.reference_completed==1&&summary.cleanup_completed==3);
    for(auto phase:{m::Phase::absent,m::Phase::committing,m::Phase::awaiting_cleanup}){
        model.phase=phase;
        CHECK(!m::outcome::summarize(model,m::outcome::Event::cleanup_completed,m::Route::owned,summary));
    }
    model.phase=m::Phase::idle;model.last_epoch=1;model.owned_completed=2;
    CHECK(!m::outcome::summarize(model,m::outcome::Event::cleanup_completed,m::Route::owned,summary));
    model.last_epoch=3;model.owned_completed=3;
    CHECK(!m::outcome::summarize(model,m::outcome::Event::cleanup_completed,m::Route::owned,summary));
    model.owned_completed=2;
    CHECK(!m::outcome::summarize(model,m::outcome::Event::cleanup_completed,m::Route::none,summary));
    CHECK(!m::outcome::summarize(model,static_cast<m::outcome::Event>(99),m::Route::owned,summary));
    // Exercise the actual formatter/default-off path using synthetic host state.
    // This captures this pure test's stderr only, never a game process or input.
    FILE* captured=std::tmpfile();CHECK(captured!=nullptr);
    std::fflush(stderr);const int previous=dup(fileno(stderr));CHECK(previous>=0);
    CHECK(dup2(fileno(captured),fileno(stderr))>=0);
    outcome_audit=false;report_outcome(m::outcome::Event::admitted,m::Route::none);
    std::fflush(stderr);CHECK(std::ftell(captured)==0);
    outcome_audit=true;state.model=model;
    report_outcome(m::outcome::Event::cleanup_completed,m::Route::owned);
    std::fflush(stderr);std::rewind(captured);char line[256]{};
    const bool read_line=std::fgets(line,sizeof(line),captured)!=nullptr;
    const int restored=dup2(previous,fileno(stderr));close(previous);std::fclose(captured);
    CHECK(restored>=0&&read_line&&std::strcmp(line,"SRW_SFC_LETHAL outcome=cleanup-completed route=owned owned_completed=2 reference_completed=1 cleanup_completed=3\n")==0);
    outcome_audit=false;state={};
    check(r::Error::none,"unused");
    for(auto error:{r::Error::frame,r::Error::commit_identity,r::Error::commit_endpoint,
                    r::Error::model_rejected,r::Error::cleanup_rejected}){
        bool classified=false;
        try{check(error,"original commit endpoint");}
        catch(const std::exception& e){classified=std::strcmp(e.what(),r::error_name(error))==0;}
        CHECK(classified);
    }
    CPUState cpu{};cpu.write_half=psx_write_half;
    boot.assign(1232896,0);state={};backend(&cpu);CHECK(range_calls==2&&writes==0);
    for(int* flag:{&mock_loader,&mock_registered,&mock_depth,&mock_capture,&mock_compiler,&mock_busy,
                   &g_psx_precise_slice,&g_ls_mode,&g_ls_replay_active,&g_dma_exec_depth,&g_psx_render_pass_active,
                   &mock_exception,&mock_rewind}){
        *flag=1;rejected([&]{backend(&cpu);});*flag=0;backend(&cpu);
    }
    mock_progress=1;rejected([&]{backend(&cpu);});mock_progress=0;
    g_ds_recording=1;rejected([&]{backend(&cpu);});g_ds_recording=0;
    mock_native=0;rejected([&]{backend(&cpu);});mock_native=1;
    mock_registered_text=0;rejected([&]{backend(&cpu);});mock_registered_text=1;
    mock_lo=0x8c2d8;mock_hi=0x8c2dc;rejected([&]{backend(&cpu);});mock_lo=mock_hi=0;
    mock_ram[0x15dd00]^=1;rejected([&]{backend(&cpu);});mock_ram[0x15dd00]^=1;
    mock_ram[0x11f50]^=1;rejected([&]{backend(&cpu);});mock_ram[0x11f50]^=1;
    state.model.last_epoch=1;mock_saves=0;rejected([&]{backend(&cpu);});mock_saves=1;
    mock_rewinds=0;rejected([&]{backend(&cpu);});mock_rewinds=1;state={};
    unsetenv("SRW_SFC_OWNED_LETHAL_TRIAL");unsetenv("SRW_SFC_OWNED_TRIAL");ready=false;
    const auto before=mock_ram;const auto gpr=std::array<std::uint32_t,32>{};
    CHECK(srw_sfc_lethal_admit(&cpu)==0);CHECK(srw_sfc_lethal_evasion(&cpu)==0);
    CHECK(srw_sfc_lethal_barrier(&cpu)==0);CHECK(srw_sfc_lethal_publish(&cpu)==0);
    CHECK(srw_sfc_lethal_commit_enter(&cpu)==0);CHECK(srw_sfc_lethal_commit_finish(&cpu,0)==0);
    CHECK(srw_sfc_lethal_cleanup_scan_enter(&cpu)==0);CHECK(srw_sfc_lethal_cleanup_scan_finish(&cpu,0)==0);
    CHECK(srw_sfc_lethal_cleanup_pop_enter(&cpu)==0);CHECK(srw_sfc_lethal_cleanup_pop_finish(&cpu,0)==0);
    CHECK(srw_sfc_lethal_vm_decode_finish(&cpu)==0);
    CHECK(mock_ram==before&&std::memcmp(cpu.gpr,gpr.data(),sizeof(cpu.gpr))==0&&writes==0);
    std::printf("PASS %u real bridge host-stub checks; no guest execution\n",checks);
}
