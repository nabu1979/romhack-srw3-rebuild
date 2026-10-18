#include <atomic>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
#include "srw_visual_skip_host.h"
#include "host_output_scope.h"
#include "drc_output_reset.h"
#define RECOMP_AUDIO_DRC_IMPL
#include "recomp_audio_drc.h"

using Uint8=unsigned char;
constexpr int SDL_NUM_SCANCODES=512;
constexpr int GR_BACKEND_SOFTWARE=0;
constexpr int AUDIO_GATE_NORMAL=0;
constexpr int HOST_KEYMAP_TURBO=0,PSX_ASSIST_BIND_FAST_FORWARD=0;
constexpr int SDL_WINDOWEVENT=1,SDL_CONTROLLERDEVICEREMOVED=2,SDL_QUIT=3;
constexpr int SDL_WINDOWEVENT_EXPOSED=4,SDL_WINDOWEVENT_RESIZED=5,SDL_WINDOWEVENT_SIZE_CHANGED=6;
struct SDL_Event { int type{}; struct {int event{};} window; };
struct FramePacer { std::uint64_t next_deadline{}; };
struct Rect {int x{},y{},w{},h{};};
static std::uint64_t checks{};
static void check(bool ok,const char* label) {++checks;if(!ok){std::fprintf(stderr,"FAIL %s\n",label);std::exit(1);}}
static int fake_window, fake_renderer, fake_texture;
static int* sdl_window=&fake_window;
static int* sdl_renderer=&fake_renderer;
static int* sdl_texture=&fake_texture;
static int sdl_audio_device=1;
static int s_sw_hold_valid=1;
static Rect s_sw_hold_src{},s_sw_hold_dst{};
static bool g_gl_active=false,g_vk_active=false;
static int g_video_aspect_num=4,g_video_aspect_den=3;
static int g_psx_render_pass_active=0,savestate_menu_open=0,g_video_dynres=0;
static bool s_force_present_after_load=false,s_disabled_frame_presented=false;
static std::atomic<int> g_smooth_60fps{0};
static int g_frame_interpolation=0,g_render_thread=0,g_present_thread=0,g_frame_generation=0;
static int g_headless=0,g_manual_turbo_latched=0,g_turbo_loads_enabled=0,g_auto_skip_fmv=0;
static int g_mod_native_vblank_rate=0,g_hotkey_pad_fast_forward=0;
static int s_audio_gate=0,g_turbo_audio_sink_active=0;
static int sdl_audio_fadein_left=0,g_audio_unmute_resync=0;
static const int sdl_audio_fade_samples=1764;
static FramePacer s_frame_pacer{12345};
static std::uint64_t s_fps_last_time=7,s_fps_last_frame=8;
static bool s_drc_ready=false;
static rab_bridge s_drc;
static bool fake_legacy=false;
static int fake_backend=0,fake_netplay=0,fake_rewind=0,fake_pause=0,fake_ui=0;
static std::uint32_t g_savestate_input_guard_min_until=0,g_savestate_input_guard_max_until=0;
static int consuming_getter_calls=0;
static int fake_xr=0,fake_resim=0,fake_locked=0,fake_turbo=0,fake_override=-1;
static int fake_audio_lock=0,fake_clear=0,fake_present=0,fake_copy=0,fake_smooth_reset=0;
static std::uint64_t guest_clock=100,canonical_samples=0,host_samples=0;
static std::vector<int> events;
static bool audio_legacy_mode(){return fake_legacy;}
static void spu_catch_up(){events.push_back(1);host_samples+=guest_clock-canonical_samples;canonical_samples=guest_clock;}
static void spu_output_flush(){events.push_back(2);host_samples=0;}
static void psx_sdl_audio_clear(int){check(fake_audio_lock==0,"no nested SDL queue lock");++fake_clear;events.push_back(3);}
static void psx_sdl_audio_lock(int){check(fake_audio_lock==0,"lock once");fake_audio_lock=1;events.push_back(4);}
static void psx_sdl_audio_unlock(int){check(fake_audio_lock==1,"unlock paired");fake_audio_lock=0;events.push_back(5);}
static void smooth_60_reset(){++fake_smooth_reset;events.push_back(6);}
static int gr_backend(){return fake_backend;}
static int psx_rewind_is_open(){return fake_rewind;}
static int psx_host_pause_depth(){return fake_pause;}
static int psx_host_ui_capture_active(){return fake_ui;}
[[maybe_unused]] static int savestate_input_guard_active(){++consuming_getter_calls;g_savestate_input_guard_max_until=0;return 0;}
static int psx_openxr_session_active(){return fake_xr;}
static int psx_netplay_active(){return fake_netplay;}
static int psx_netplay_is_resimulating(){return fake_resim;}
static int psx_selfcheck_resim_active(){return fake_resim;}
static int psx_selfcheck_input_locked(){return fake_locked;}
static const Uint8* SDL_GetKeyboardState(void*){static Uint8 a[512]{};return a;}
static void psx_keybinds_host_keys(const Uint8* a,std::uint8_t* b){std::memcpy(b,a,512);}
static int host_hotkey_input_focused(){return 1;}
static int SDL_GetModState(){return 0;}
static int host_keymap_down(int,const std::uint8_t*,int){return fake_turbo;}
static int hotkey_shortcut_down(int,int){return fake_turbo;}
static int debug_server_turbo_enabled(){return fake_turbo;}
static int debug_server_input_override_pending(){return fake_override>=0;}
[[maybe_unused]] static int debug_server_get_input_override(){++consuming_getter_calls;return fake_override--;}
[[maybe_unused]] static int debug_server_get_input_override_port2(){++consuming_getter_calls;return -1;}
[[maybe_unused]] static int debug_server_get_axis_override(std::uint8_t*){++consuming_getter_calls;return 0;}
static void SDL_SetRenderDrawColor(int*,int,int,int,int){}
static void SDL_RenderClear(int*){}
static void SDL_RenderCopy(int*,int* texture,Rect*,Rect*){check(texture==&fake_texture,"only retained texture");++fake_copy;}
static void host_osd_draw_sdl(int*){}
static void SDL_RenderPresent(int*){++fake_present;}
#include "runtime_host.inc"

static int health_mode=1,health_calls=0;
static int fake_title_health(){
    ++health_calls;
    if(health_mode==2){
        check(!srw_visual_skip_host_begin(srw_visual_skip_host_timeline_serial(),99,99,99),"health cannot reenter begin");
        return 1;
    }
    return health_mode;
}
static int other_title_health(){return 1;}
static void ready(){s_force_present_after_load=false;}
static void drc_test() {
    rab_config cfg;rab_config_defaults(&cfg);cfg.channels=2;cfg.source_rate=44100;cfg.host_rate=48000;
    check(rab_init(&s_drc,&cfg)==0,"real DRC init");s_drc_ready=true;
    std::vector<int16_t> pcm(44100*2,12345);rab_push(&s_drc,pcm.data(),44100);
    int16_t out[512]{};rab_pull(&s_drc,out,256);
    auto* ring=s_drc.ring;auto* coeff=s_drc.coeffs;const auto cap=s_drc.cap;
    const auto stats=s_drc.stats;const auto config=s_drc.cfg;
    check(srw3::visual_skip::reset_drc_output(s_drc),"reset valid DRC");
    check(s_drc.ring==ring&&s_drc.coeffs==coeff&&s_drc.cap==cap,"buffers preserved");
    check(std::memcmp(&s_drc.cfg,&config,sizeof(config))==0,"config preserved");
    check(s_drc.in_count==0&&s_drc.out_pos==s_drc.half-1&&s_drc.gain==0&&!s_drc.primed,"stream reset");
    check(s_drc.err_lp==0&&s_drc.corr==0&&s_drc.corr_i==0&&s_drc.last_out[0]==0&&s_drc.last_out[1]==0,"controller reset");
    check(s_drc.stats.pushed_frames==stats.pushed_frames&&s_drc.stats.pulled_frames==stats.pulled_frames&&
          s_drc.stats.underrun_events==stats.underrun_events&&s_drc.stats.overflow_drops==stats.overflow_drops,"cumulative stats kept");
    for(std::int64_t i=0;i<cap*2;++i)check(ring[i]==0,"all queued PCM dropped");
    std::memset(out,0x7f,sizeof(out));rab_pull(&s_drc,out,256);
    for(auto x:out)check(x==0,"no old PCM after reset");
    rab_bridge invalid{};const auto before=invalid;
    check(!srw3::visual_skip::reset_drc_output(invalid),"invalid DRC rejected");
    check(std::memcmp(&invalid,&before,sizeof(invalid))==0,"invalid DRC unmodified");
}
static void host_test() {
    using namespace srw3::visual_skip;
    Coordinator coordinator;check(coordinator.restore(1)==Result::ok,"coordinator epoch");
    check(coordinator.open_prompt({1,1,1})==Result::ok,"coordinator prompt");
    Sample sample;sample.context={1,1,1};sample.raw_generation=sample.mapped_generation=1;
    sample.packet_valid=sample.eligible=sample.identity_mapping=true;
    check(coordinator.sample(sample)==Result::ok,"release");
    sample.raw_generation=sample.mapped_generation=2;sample.raw_active_low=sample.mapped_active_low=0x7fff;
    check(coordinator.sample(sample)==Result::request_created,"edge");
    auto l=coordinator.pending_lease();const auto cap=srw_visual_skip_capability();
    const auto unregistered_events=events.size();
    check(!srw_visual_skip_host_begin(1,1,1,l.serial),"no health registration means no begin");
    check(events.size()==unregistered_events&&health_calls==0,"missing health no output effects");
    check(!srw_visual_skip_host_register_title_health(nullptr),"null registration refused");
    check(srw_visual_skip_host_register_title_health(fake_title_health),"static title health registration");
    check(srw_visual_skip_host_register_title_health(fake_title_health),"same static registration idempotent");
    check(!srw_visual_skip_host_register_title_health(other_title_health),"static health owner cannot be replaced");
    check(srw_visual_skip_host_timeline_serial()==1,"C ABI initial timeline");
    check(coordinator.can_begin(l,cap,true,true)==Result::ok,"preflight");
    const auto before=events.size();fake_backend=1;
    check(!srw_visual_skip_host_begin(1,1,1,l.serial),"actual backend refusal");
    check(events.size()==before&&!srw_visual_skip_host_active(),"refusal no effects");fake_backend=0;
    for (int i=0;i<100;++i) {
        fake_override=0x7fff;
        check(!srw_visual_skip_host_begin(1,1,1,l.serial),"pending override refused");
        check(fake_override==0x7fff&&consuming_getter_calls==0&&events.size()==before,"override refusal no consuming calls");
        fake_override=-1;
        g_savestate_input_guard_min_until=90;g_savestate_input_guard_max_until=700;
        check(!srw_visual_skip_host_begin(1,1,1,l.serial),"pending guard refused");
        check(g_savestate_input_guard_min_until==90&&g_savestate_input_guard_max_until==700&&
              consuming_getter_calls==0&&events.size()==before,"guard refusal no clearing/polling");
        g_savestate_input_guard_min_until=g_savestate_input_guard_max_until=0;
    }
    check(srw_visual_skip_host_begin(1,1,1,l.serial)==1,"host begin");
    check(coordinator.begin(l,cap,{true,true,true})==Result::ok,"coordinator accept");
    check(canonical_samples==guest_clock&&host_samples==0&&srw_visual_skip_audio_quiet(),"canonical catchup plus host drop");
    check(srw_visual_skip_host_active()&&sdl_audio_fadein_left==0,"active no mute hangover");
    const auto active_events=events.size();
    check(!srw_visual_skip_host_begin(1,1,1,l.serial),"duplicate begin");
    check(!srw_visual_skip_host_end(1,2,1,l.serial),"wrong end token");
    check(events.size()==active_events,"wrong operations no output effects");
    srw_visual_skip_present_held_if_needed();check(fake_present==0,"no regular presents");
    SDL_Event expose;expose.type=SDL_WINDOWEVENT;expose.window.event=SDL_WINDOWEVENT_EXPOSED;
    srw_visual_skip_note_event(expose);srw_visual_skip_present_held_if_needed();
    check(fake_present==1&&fake_copy==1,"expose presents held texture once");
    srw_visual_skip_present_held_if_needed();check(fake_present==1,"no continuous swap wait");
    guest_clock+=1000;check(srw_visual_skip_host_end(1,1,1,l.serial)==1,"host finish");
    check(canonical_samples==guest_clock&&host_samples==0,"end catches up hidden samples");
    check(!srw_visual_skip_host_active()&&!srw_visual_skip_audio_quiet(),"immediate normal output");
    check(s_frame_pacer.next_deadline==0&&sdl_audio_fadein_left==1764,"host reanchor fade");
    ready();const auto endevents=events.size();
    check(!srw_visual_skip_host_begin(1,1,1,l.serial),"same token cannot reopen");
    check(events.size()==endevents,"reused token no effects");
    check(srw_visual_skip_host_begin(1,2,1,l.serial+1)==1,"new lease");
    guest_clock+=200;const auto samples=canonical_samples;
    srw_visual_skip_cancel_host(true);
    check(canonical_samples==samples,"restore cancel never advances guest");
    check(srw_visual_skip_host_timeline_serial()==2,"C ABI restore timeline");
    check(!srw_visual_skip_host_active()&&!srw_visual_skip_audio_quiet(),"restore releases");
    ready();check(!srw_visual_skip_host_begin(1,3,1,l.serial+2),"restore epoch barrier");
    check(srw_visual_skip_host_begin(2,1,1,1)==1,"new epoch accepted");
    fake_netplay=1;srw_visual_skip_check_capability();fake_netplay=0;
    check(!srw_visual_skip_host_active(),"capability change cancels");
    ready();fake_legacy=true;const auto clear=fake_clear;
    check(srw_visual_skip_host_begin(2,2,1,2)==1,"legacy begin");
    check(fake_clear==clear+1,"legacy queue clear");
    check(srw_visual_skip_host_end(2,2,1,2)==1&&fake_clear==clear+2,"legacy end clears");
    fake_legacy=false;ready();
    check(srw_visual_skip_host_begin(2,3,1,3)==1,"disconnect fixture");
    guest_clock+=777;
    SDL_Event unplug;unplug.type=SDL_CONTROLLERDEVICEREMOVED;srw_visual_skip_note_event(unplug);
    check(canonical_samples==guest_clock&&host_samples==0,"same timeline cancel consumes hidden interval");
    check(!srw_visual_skip_host_active(),"disconnect fail-open");
    check(fake_audio_lock==0,"no host audio lock leaked");
}
static void health_test() {
    ready();const auto epoch=srw_visual_skip_host_timeline_serial();
    const auto counters_before=s_srw_visual_counters;
    const int calls=health_calls;const auto unchanged=events.size();
    for(int i=0;i<100;++i){srw_visual_skip_check_title_health();srw_visual_skip_check_capability();}
    check(health_calls==calls&&events.size()==unchanged,"inactive boundaries never call title health");
    check(!srw_visual_skip_host_begin(epoch-1,4,4,4)&&health_calls==calls,"invalid lease never calls health");
    health_mode=0;
    check(!srw_visual_skip_host_begin(epoch,4,4,4),"unhealthy native title cannot begin");
    check(events.size()==unchanged&&!srw_visual_skip_host_active(),"health refusal leaves output scope unchanged");
    health_mode=1;check(srw_visual_skip_host_begin(epoch,4,4,4),"same refused token remains usable");
    check(!srw_visual_skip_host_register_title_health(other_title_health),"active replacement refused");
    check(srw_visual_skip_host_register_title_health(fake_title_health),"active same callback pure idempotence");
    guest_clock+=1234;health_mode=0;const auto hidden_clock=guest_clock;
    // No title notification occurs here. This is the runtime-owned boundary.
    srw_visual_skip_check_title_health();
    check(!srw_visual_skip_host_active()&&!srw_visual_skip_audio_quiet(),"notification loss with failed health releases output");
    check(canonical_samples==hidden_clock&&host_samples==0&&guest_clock==hidden_clock,"health cancellation catches up and drops hidden samples without guest advance");
    check(srw_visual_skip_host_timeline_serial()==epoch,"health cancel remains on same timeline");
    ready();health_mode=1;check(!srw_visual_skip_host_begin(epoch,4,4,4),"health cancelled token stays consumed");
    check(srw_visual_skip_host_begin(epoch,5,5,5),"new owned fixture");
    guest_clock+=77;health_mode=2;srw_visual_skip_check_capability();
    check(!srw_visual_skip_host_active()&&host_samples==0,"reentrant health rejected and cancelled once");
    ready();health_mode=3;const auto before=events.size();
    check(!srw_visual_skip_host_begin(epoch,6,6,6)&&events.size()==before,"health return requires exact one");
    health_mode=1;check(srw_visual_skip_host_begin(epoch,6,6,6),"reset fixture begins");
    const auto canonical=canonical_samples;guest_clock+=20;srw_visual_skip_cancel_host(true);
    check(canonical_samples==canonical&&!srw_visual_skip_host_active(),"restore does not call health catchup");
    check(s_srw_visual_title_health==fake_title_health,"static callback survives timeline replacement");
    ready();check(srw_visual_skip_host_begin(epoch+1,1,1,1),"retained callback permits fresh timeline");
    check(srw_visual_skip_host_end(epoch+1,1,1,1),"normal end still works");
    check(s_srw_visual_counters.begin==counters_before.begin+4&&
          s_srw_visual_counters.normal_end==counters_before.normal_end+1&&
          s_srw_visual_counters.cancel==counters_before.cancel+3,
          "health, reentry and restore count cancel; only normal tail API counts normal end");
}
static void audit_test() {
    ready();const auto before=s_srw_visual_counters;const auto epoch=srw_visual_skip_host_timeline_serial();
    check(!srw_visual_skip_host_cancel(epoch,2,2,2),"inactive cancel refuses without counting");
    check(srw_visual_skip_host_begin(epoch,2,2,2),"explicit title cancellation fixture");
    const auto accepted=s_srw_visual_counters;
    check(!srw_visual_skip_host_end(epoch,3,2,2)&&!srw_visual_skip_host_cancel(epoch,3,2,2),"wrong end and cancel token refuse");
    check(s_srw_visual_counters.begin==accepted.begin&&s_srw_visual_counters.normal_end==accepted.normal_end&&
          s_srw_visual_counters.cancel==accepted.cancel,"invalid operations add no counts");
    guest_clock+=456;check(srw_visual_skip_host_cancel(epoch,2,2,2),"exact title cancel accepted");
    check(!srw_visual_skip_host_cancel(epoch,2,2,2),"duplicate title cancel adds no counts");
    check(s_srw_visual_counters.begin==before.begin+1&&s_srw_visual_counters.normal_end==before.normal_end&&
          s_srw_visual_counters.cancel==before.cancel+1,"explicit invalid title path counts cancel only");
    check(!srw_visual_skip_host_active()&&canonical_samples==guest_clock&&host_samples==0,"title cancel catchup/drop immediate");
    check(s_srw_visual_counters.begin==s_srw_visual_counters.normal_end+s_srw_visual_counters.cancel,"all accepted scopes accounted for exactly once");
    std::uint64_t counter=UINT64_MAX-1;srw_visual_skip_counter_inc(counter);srw_visual_skip_counter_inc(counter);
    check(counter==UINT64_MAX,"audit counters saturate without wrap");
}
static void timeline_test() {
    using namespace srw3::visual_skip;
    struct Host {
        int catches=0,drops=0,flushes=0,anchors=0;bool silent=false;
        void catch_up() noexcept {++catches;}
        void drop_output() noexcept {++drops;}
        void flush_host() noexcept {++flushes;}
        void reanchor() noexcept {++anchors;}
        void quiet(bool b) noexcept {silent=b;}
    } host;
    HostOutputScope scope;
    Capability cap;cap.renderer=Renderer::software_sdl2;cap.aspect_4_3=cap.input_supported=true;
    for(int i=0;i<100;++i)check(scope.timeline_serial()==1,"timeline query pure and stable");
    scope.cancel(host,true);
    check(scope.timeline_serial()==2&&host.catches==0&&host.drops==0,"inactive restore advances only host timeline");
    check(!scope.begin({{1,1,1},1},cap,host),"pre-begin restore rejects stale pending lease");
    check(!scope.begin({{3,1,1},1},cap,host),"future caller epoch cannot preempt timeline");
    check(host.catches==0&&host.drops==0,"epoch rejects no output effects");
    check(scope.begin({{2,1,1},1},cap,host),"matching fresh epoch admitted");
    scope.cancel(host,false);
    check(scope.timeline_serial()==2&&host.catches==2&&!host.silent,"same timeline cancellation no epoch bump");
    for(std::uint64_t e=3;e<=102;++e){scope.cancel(host,true);check(scope.timeline_serial()==e,"repeated inactive loads advance");}
    check(host.catches==2,"inactive loads never advance guest");
    const auto max=std::numeric_limits<std::uint64_t>::max();
    check(next_host_timeline(max-1)==max&&next_host_timeline(max)==max,"timeline saturates never wraps");
}
int main(){timeline_test();drc_test();host_test();health_test();audit_test();rab_free(&s_drc);std::printf("PASS %llu checks; fake SDL/guest host boundary with real pinned DRC\n",(unsigned long long)checks);}
