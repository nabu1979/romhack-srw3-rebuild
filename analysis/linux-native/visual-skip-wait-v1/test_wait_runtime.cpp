#include <array>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include "wait_runtime.cpp"

static std::array<unsigned char,0x200000> ram;
static bool host_active=true,native_registered=true,native_ranges=true;
static bool plain_word=true;
static unsigned dirty_lo=0,dirty_hi=0;
static unsigned distance=700;
static unsigned writes=0,services=0;
static std::uint64_t checks=0;
static void check(bool good,const char* label){++checks;if(!good){std::fprintf(stderr,"FAIL %s\n",label);std::exit(1);}}
extern "C" {
uint64_t psx_cycle_count=100,psx_next_service_cycle=100000;
int psx_in_device_service=0,g_event_step_conservative=0;
uint32_t g_psx_gcs_recip_q16=65536,g_psx_gcs_frac=0,g_psx_cyc_batch=0,g_psx_cyc_batch_limit=0;
uint32_t* g_psx_cyc_local_acc=nullptr;
int g_psx_call_bail=0,g_psx_precise_slice=0,g_precise_mode=0,g_dirty_interp_active=0;
int g_ls_mode=0,g_ls_replay_active=0,g_psx_guest_time_frozen=0,g_psx_render_pass_active=0;
volatile int g_ds_recording=0;
uint32_t g_psx_ram_size=0x200000,g_psx_ram_mask=0x1fffff;
uint64_t g_guest_store_count=0,g_mmio_access_count=0;
uint32_t g_debug_last_store_pc=0;
void (*g_overlay_flush_pending_cycles)(void)=nullptr;
int srw_visual_wait_plain_word(const CPUState*,uint32_t){return plain_word;}
int g_idle_skip_enabled=0,g_psx_icache_active=0;
uint32_t g_psx_icache_tv[1024]={};
unsigned char* memory_get_ram_ptr(void){return ram.data();}
int dirty_ram_text_image_registered(void){return native_registered;}
int dirty_ram_text_native_ok_ranges(const unsigned* ranges,unsigned n){check(n==1&&ranges[0]==0xfcfe8&&ranges[1]==0x98,"native range is fixed");return native_ranges;}
void dirty_ram_span_get(unsigned* lo,unsigned* hi){*lo=dirty_lo;*hi=dirty_hi;}
int psx_netplay_active(void){return 0;}
int psx_selfcheck_enabled(void){return 0;}
int srw_visual_skip_host_active(void){return host_active;}
uint32_t srw_visual_wait_internal_distance(void){return distance;}
uint32_t psx_read_word(uint32_t a){uint32_t value=0;std::memcpy(&value,ram.data()+(a&0x1fffff),4);return value;}
void psx_write_word(uint32_t a,uint32_t value){++writes;++g_guest_store_count;std::memcpy(ram.data()+(a&0x1fffff),&value,4);}
void psx_devices_service_to_now(void){++services;}
void psx_advance_cycles_slow(uint32_t){check(false,"no slow advance");}
}
static void put(unsigned a,unsigned value){std::memcpy(ram.data()+(a&0x1fffff),&value,4);}
static CPUState cpu;
static void ready(){
    srw_visual_wait_boundary(0);host_active=true;native_registered=native_ranges=plain_word=true;dirty_lo=dirty_hi=0;
    g_overlay_flush_pending_cycles=nullptr;
    distance=700;writes=services=0;g_guest_store_count=0;g_mmio_access_count=0;psx_cycle_count=100;
    psx_next_service_cycle=100000;g_psx_gcs_recip_q16=65536;g_psx_cyc_batch=0;g_psx_cyc_local_acc=nullptr;
    g_psx_call_bail=g_psx_precise_slice=g_precise_mode=g_dirty_interp_active=g_ls_mode=g_ls_replay_active=0;
    g_ds_recording=g_psx_guest_time_frozen=g_psx_render_pass_active=g_event_step_conservative=g_idle_skip_enabled=0;
    g_psx_ram_size=0x200000;g_psx_ram_mask=0x1fffff;g_psx_icache_active=0;
    std::memcpy(ram.data()+0xfcfe8,srw_visual_wait_expected,0x98);
    cpu={};cpu.gpr[2]=1;cpu.gpr[3]=0xffffffffu;cpu.gpr[4]=11;cpu.gpr[29]=0x801ff000;
    cpu.read_fudge=cpu.ld_which_t=32;cpu.read_word=psx_read_word;cpu.write_word=psx_write_word;
    put(cpu.gpr[29]+16,10000);put(0x80125550,10);srw_visual_wait_boundary(1);
}
static void passes(unsigned count,int safe=1){
    srw_visual_wait_note(&cpu,0x800fd010,safe);
    for(unsigned i=0;i<count;++i){
        psx_cycle_count+=15;const auto v=psx_read_word(cpu.gpr[29]+16)-1;put(cpu.gpr[29]+16,v);++g_guest_store_count;cpu.gpr[2]=v;
        srw_visual_wait_note(&cpu,0x800fd058,safe);
        psx_cycle_count+=15;cpu.gpr[2]=1;srw_visual_wait_note(&cpu,0x800fd010,safe);
    }
}
int main(){
    ready();passes(4);
    check(writes==1&&applications==1,"actual adapter applies exactly one plan");
    check(psx_cycle_count==910&&g_guest_store_count==27&&psx_read_word(cpu.gpr[29]+16)==9973,"equivalent clock/store/timeout state");
    check(services==0&&cpu.gpr[2]==1&&g_debug_last_store_pc==0x800fd01c,"no event or GPR substitution");
    srw_visual_wait_boundary(0);check(!g_srw_visual_wait_active&&applications==0,"normal boundary releases and clears evidence");
    passes(8);check(writes==1,"inactive never compresses");
    for(unsigned mode=0;mode<24;++mode){
        ready();
        if(mode==0)host_active=false;
        if(mode==1)g_psx_precise_slice=1;
        if(mode==2)g_precise_mode=1;
        if(mode==3)g_ls_mode=1;
        if(mode==4)g_ls_replay_active=1;
        if(mode==5)g_ds_recording=1;
        if(mode==6)g_psx_guest_time_frozen=1;
        if(mode==7)g_psx_render_pass_active=1;
        if(mode==8)g_event_step_conservative=1;
        if(mode==9)g_idle_skip_enabled=1;
        if(mode==10)g_psx_gcs_recip_q16=32768;
        if(mode==11)g_psx_cyc_batch=1;
        if(mode==12)g_psx_ram_size=0x800000;
        if(mode==13)cpu.cop0[12]=1u<<16;
        if(mode==14)cpu.write_word=nullptr;
        if(mode==15)native_registered=false;
        if(mode==16)native_ranges=false;
        if(mode==17){dirty_lo=0xfd000;dirty_hi=0xfe000;}
        if(mode==18)ram[0xfd010]^=1;
        if(mode==19)g_psx_icache_active=1;
        if(mode==20)distance=30;
        if(mode==22)plain_word=false;
        if(mode==23)g_overlay_flush_pending_cycles=[](){check(false,"overlay flush must not run");};
        passes(8,mode==21?0:1);
        check(writes==0&&applications==0,"unsafe adapter proof rejects without mutation");
        if(mode==23)check(g_overlay_flush_pending_cycles!=nullptr,"refusal preserves callback pointer");
    }
    ready();passes(3);srw_visual_wait_boundary(0);srw_visual_wait_boundary(1);passes(3);
    check(writes==0,"no learned evidence crosses leases");
    ready();passes(3);srw_visual_wait_note(&cpu,0x800fd010,0);passes(3);
    check(writes==0,"unsafe boundary erases evidence");
    ready();passes(3);srw_visual_wait_note(&cpu,0x80000000,1);passes(3);
    check(writes==0,"other native edge erases evidence");
    ready();for(auto pc:{0x800fd010u,0x800fd020u,0x800fd058u,0x800fd060u})g_psx_icache_tv[(pc&0xffc)>>2]=pc;
    g_psx_icache_active=1;passes(4);check(writes==1,"all exact cache fetches warm accepted");
    srw_visual_wait_boundary(0);
    std::printf("PASS %llu checks\n",static_cast<unsigned long long>(checks));
}
