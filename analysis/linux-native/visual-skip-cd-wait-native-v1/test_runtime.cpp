#include <array>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#define CHECK(x) do{if(!(x)){std::fprintf(stderr,"line %d: %s\n",__LINE__,#x);std::abort();}}while(0)
#include "cd_wait_runtime.cpp"
static std::array<unsigned char,0x200000> ram;
static bool host_on=true,registered=true,ranges_ok=true,plain=true,hle=false,observer=false,parity=false;
static unsigned writes=0,clock_reads=0,fail_clock_at=0,polls=10,maint=500;
static std::uint64_t entries=1000,fast=900;
extern "C" {
std::uint64_t psx_cycle_count=1000,psx_next_service_cycle=10000;
int psx_in_device_service=0,g_event_step_conservative=0;
std::uint32_t g_psx_gcs_recip_q16=65536,g_psx_gcs_frac=0,g_psx_cyc_batch=0,g_psx_cyc_batch_limit=0;
std::uint32_t*g_psx_cyc_local_acc=nullptr;
int g_psx_call_bail=0,g_psx_precise_slice=0,g_precise_mode=0;
int g_ls_mode=0,g_ls_replay_active=0,g_psx_guest_time_frozen=0,g_psx_render_pass_active=0;
volatile int g_ds_recording=0;
int g_ram_read_watch_active=0,g_shadow_mmio_watch=0,g_idle_skip_enabled=0,g_psx_icache_active=0;
std::uint32_t g_psx_ram_size=0x200000,g_psx_ram_mask=0x1fffff,g_psx_icache_tv[1024]={};
std::uint64_t g_guest_store_count=0,g_mmio_access_count=0;
std::uint32_t g_debug_last_store_pc=0;
void(*g_overlay_flush_pending_cycles)(void)=nullptr;
int srw_visual_wait_plain_word(const CPUState*,std::uint32_t){return plain;}
unsigned char*memory_get_ram_ptr(void){return ram.data();}
int dirty_ram_text_image_registered(void){return registered;}
int dirty_ram_text_native_ok_ranges(const unsigned*r,unsigned n){CHECK(n==2&&r[0]==0xfce70&&r[1]==0x374&&r[2]==0xfea1c&&r[3]==0x1d0);return ranges_ok;}
void dirty_ram_span_get(unsigned*lo,unsigned*hi){*lo=*hi=0;}
int psx_netplay_active(void){return 0;}int psx_selfcheck_enabled(void){return 0;}
int srw_visual_skip_host_active(void){return host_on;}
int srw_cd_wait_vsync_hle_configured(void){return hle;}
int parity_trace_is_armed(void){return parity;}
int srw_cd_wait_debug_observers_quiet(const std::uint32_t*a,std::uint32_t n){CHECK(n==5&&a[4]==0x8013d134);return !observer;}
std::uint32_t psx_read_word(std::uint32_t a){std::uint32_t v;std::memcpy(&v,ram.data()+(a&0x1fffff),4);return v;}
std::uint16_t psx_read_half(std::uint32_t a){std::uint16_t v;std::memcpy(&v,ram.data()+(a&0x1fffff),2);return v;}
std::uint8_t psx_read_byte(std::uint32_t a){return ram[a&0x1fffff];}
void psx_write_word(std::uint32_t a,std::uint32_t v){++writes;++g_guest_store_count;std::memcpy(ram.data()+(a&0x1fffff),&v,4);}
int srw_cd_wait_clock_snapshot(SrwCdClock*out){++clock_reads;if(clock_reads==fail_clock_at)return 0;
 auto tick=static_cast<unsigned>(2000-(psx_cycle_count-1000));*out={psx_cycle_count,psx_cycle_count-20,10000,20000,30000,tick,tick-20,20};return 1;}
int srw_cd_wait_irq_snapshot(const CPUState*,SrwCdIrq*out){*out={psx_cycle_count,100,entries,fast,0x80010000,maint,0x3fff-(maint&0x3fff)};return 1;}
int srw_cd_wait_gpu_snapshot(std::uint32_t*p,std::uint32_t*r){*p=polls;*r=999-polls;return 1;}
void srw_cd_wait_gpu_commit_validated(std::uint32_t n){polls+=n;}
void srw_cd_wait_irq_commit_validated(std::uint32_t n){entries+=n;fast+=n;maint+=n;}
void srw_cd_wait_clock_commit_validated(const SrwCdClock*t,std::uint32_t n){CHECK(t->cycle==psx_cycle_count);psx_cycle_count+=n;}
}
static CPUState cpu;
static void put(unsigned a,unsigned v){std::memcpy(ram.data()+(a&0x1fffff),&v,4);}
static void ready(){
 srw_cd_wait_boundary(0);host_on=registered=ranges_ok=plain=true;hle=observer=parity=false;
 writes=clock_reads=fail_clock_at=0;polls=10;maint=500;entries=1000;fast=900;
 psx_cycle_count=1000;g_guest_store_count=g_mmio_access_count=0;
 g_psx_call_bail=g_psx_precise_slice=g_precise_mode=g_ls_mode=g_ls_replay_active=0;
 g_ds_recording=g_psx_guest_time_frozen=g_psx_render_pass_active=g_event_step_conservative=0;
 g_idle_skip_enabled=g_ram_read_watch_active=g_shadow_mmio_watch=0;
 g_psx_gcs_recip_q16=65536;g_psx_cyc_batch=0;g_psx_cyc_local_acc=nullptr;
 g_psx_icache_active=0;g_overlay_flush_pending_cycles=nullptr;
 std::memcpy(ram.data()+0xfce70,srw_cd_wait_vsync_expected,0x374);
 std::memcpy(ram.data()+0xfea1c,srw_cd_wait_retry_expected,0x1d0);
 cpu={};auto&g=cpu.gpr;g[1]=0x80140000;g[3]=9;g[4]=0xffffffff;g[5]=0x1f801110;
 g[18]=0x80125924;g[19]=2;g[29]=0x801fe000;g[31]=0x800feae4;
 cpu.read_word=psx_read_word;cpu.read_half=psx_read_half;cpu.read_byte=psx_read_byte;cpu.write_word=psx_write_word;
 put(0x80124418,0x1f801814);put(0x8012441c,0x1f801110);put(0x80125550,30);put(0x8013d130,50);
 put(0x8013d134,10);put(0x80124488,0);ram[0x125924]=0;
 put(g[29]-8,0x800fea24);put(g[29]-12,0);put(g[29]-16,0);put(g[29]-24,400);
 srw_cd_wait_boundary(1);
}
static void loop(bool bad_sequence=false){
 psx_cycle_count+=96;g_guest_store_count+=5;g_mmio_access_count+=3;++polls;
 entries+=19;fast+=19;maint+=19;put(0x8013d134,psx_read_word(0x8013d134)+1);++cpu.gpr[3];
 for(unsigned i=0;i<19;++i)srw_cd_wait_irq_note(&cpu,bad_sequence&&i==5?0:edges[i],1);
 srw_cd_wait_native_backedge(&cpu);
}
int main(){
 ready();srw_cd_wait_native_backedge(&cpu);for(unsigned i=0;i<4;++i)loop();
 CHECK(applications==1&&writes==1&&planned==1);CHECK(psx_cycle_count==2920);
 CHECK(psx_read_word(0x8013d134)==30&&cpu.gpr[3]==29&&g_guest_store_count==100&&g_mmio_access_count==60);
 CHECK(polls==30&&maint==880&&g_debug_last_store_pc==0x800fea54);
 srw_cd_wait_boundary(0);loop();CHECK(writes==1&&!active);
 for(unsigned k=0;k<14;++k){ready();
  if(k==0)hle=true;if(k==1)host_on=false;if(k==2)registered=false;if(k==3)plain=false;
  if(k==4)g_psx_precise_slice=1;if(k==5)g_ram_read_watch_active=1;if(k==6)g_shadow_mmio_watch=1;
  if(k==7)ram[0xfce70]^=1;if(k==8)cpu.read_half=nullptr;if(k==9)g_psx_icache_active=1;
  if(k==10)g_overlay_flush_pending_cycles=[](){CHECK(false);};if(k==11)fail_clock_at=6;if(k==12)observer=true;if(k==13)parity=true;
  srw_cd_wait_native_backedge(&cpu);for(unsigned i=0;i<4;++i)loop();CHECK(!applications&&!writes);
 }
 ready();srw_cd_wait_native_backedge(&cpu);for(unsigned i=0;i<4;++i)loop(true);CHECK(!applications&&!writes);
 ready();srw_cd_wait_native_backedge(&cpu);for(unsigned i=0;i<3;++i)loop();
 srw_cd_wait_irq_note(&cpu,0,0);loop();CHECK(!applications&&!writes);
 ready();srw_cd_wait_native_backedge(&cpu);for(unsigned i=0;i<3;++i)loop();
 srw_cd_wait_boundary(0);srw_cd_wait_boundary(1);loop();CHECK(!applications&&!writes);
 ready();srw_cd_wait_native_backedge(&cpu);for(unsigned i=0;i<3;++i)loop();
 CPUState other=cpu;srw_cd_wait_irq_note(&other,edges[0],1);loop();CHECK(!applications&&!writes);
 ready();for(unsigned i=0;i<100;++i)for(auto pc:edges)srw_cd_wait_irq_note(&cpu,pc,1);CHECK(!applications&&!writes);
 srw_cd_wait_boundary(0);
 std::puts("PASS native adapter fake-host: exact sequence, 4 loops, source/owner/epoch/capability refusal, fresh-guard atomicity, counts/affine state");
}
