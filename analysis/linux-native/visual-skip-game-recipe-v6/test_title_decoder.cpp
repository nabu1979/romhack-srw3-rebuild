#include "title_decoder.h"
#include <cstdio>
#include <cstdlib>
#include <vector>
#include <cstring>
using namespace srw3::visual_game;
static unsigned checks=0;
static void check(bool ok,const char* label){++checks;if(!ok){std::fprintf(stderr,"FAIL %s\n",label);std::exit(1);}}
struct FakeHost:Host {
    std::uint64_t epoch=1;bool on=false,allow=true;unsigned begins=0,ends=0,cancels=0;Lease owned{};
    std::uint64_t timeline() noexcept override{return epoch;}
    bool active() noexcept override{return on;}
    bool begin(Lease l) noexcept override {if(!allow||on||l.context.epoch!=epoch)return false;owned=l;on=true;++begins;return true;}
    bool end(Lease l) noexcept override {if(!on||l!=owned)return false;on=false;++ends;return true;}
    bool cancel(Lease l) noexcept override {if(!on||l!=owned)return false;on=false;++cancels;return true;}
    void restore(){if(on)++cancels;on=false;++epoch;}
};
#ifdef SRW_TEST_RUNTIME_BRIDGE
#include "cpu_state.h"
#include "srw_visual_skip_host.h"
extern "C" { int g_psx_precise_slice=0; }
static FakeHost* bridge_host=nullptr;
static std::vector<unsigned char>* bridge_ram=nullptr;
static bool registered=true,native_match=true,inject_reentry=false;
static unsigned dirty_lo=0,dirty_hi=0,range_calls=0;
static srw_visual_title_health_fn health_callback=nullptr;
extern "C" int srw_visual_skip_host_register_title_health(srw_visual_title_health_fn fn){
    if(!fn||(health_callback&&health_callback!=fn))return 0;
    health_callback=fn;return 1;
}
extern "C" unsigned char* memory_get_ram_ptr(void){return bridge_ram->data();}
extern "C" unsigned memory_get_ram_bytes(void){return unsigned(bridge_ram->size());}
extern "C" int dirty_ram_text_image_registered(void){return registered;}
extern "C" void dirty_ram_span_get(unsigned* lo,unsigned* hi){*lo=dirty_lo;*hi=dirty_hi;}
extern "C" int dirty_ram_text_native_ok_ranges(const unsigned* ranges,unsigned count){
    ++range_calls;check(count==6&&ranges[0]==0x5499c&&ranges[10]==0xd5638,"actual bridge native source ranges");
    if(inject_reentry){inject_reentry=false;srw_visual_game_note(nullptr,999,0,0);}
    return native_match;
}
extern "C" uint64_t srw_visual_skip_host_timeline_serial(void){return bridge_host->timeline();}
extern "C" int srw_visual_skip_host_active(void){return bridge_host->active();}
extern "C" int srw_visual_skip_host_begin(uint64_t e,uint64_t b,uint64_t p,uint64_t s){return bridge_host->begin({{e,b,p},s});}
extern "C" int srw_visual_skip_host_end(uint64_t e,uint64_t b,uint64_t p,uint64_t s){return bridge_host->end({{e,b,p},s});}
extern "C" int srw_visual_skip_host_cancel(uint64_t e,uint64_t b,uint64_t p,uint64_t s){return bridge_host->cancel({{e,b,p},s});}
#endif
struct Fixture {
    Decoder d;FakeHost h;std::vector<unsigned char> ram=std::vector<unsigned char>(0x200000);
    std::array<std::uint32_t,32> g{};std::uint32_t outer=0x801ff000u;
    Fixture(){
#ifdef SRW_TEST_RUNTIME_BRIDGE
        bridge_host=&h;bridge_ram=&ram;
#endif
        g[28]=0x8013bcf0u;g[29]=outer;g[31]=0x80069af4u;
        put(0x8013c12c,11,1);put(0x80156173,0,1);put(0x80152660,0,1);
        for(unsigned i=0;i<16;++i)put(0x80156010+2*i,0xffffu^(1u<<i),2);
        for(unsigned i=0;i<6;++i)put(0x80150d08+4*i,i==5?0x800173b1u:0x80011000u+4*i);
        put(0x8013bf98,6);put(0x8013c110,3,2);put(0x8013c108,2,2);
    }
    void put(std::uint32_t a,std::uint32_t v,unsigned n=4){for(unsigned i=0;i<n;++i)ram[a-0x80000000u+i]=static_cast<unsigned char>(v>>(8*i));}
    void note(unsigned e,unsigned a=0,unsigned b=0,bool native=true){const auto before=g;const auto bytes=ram;
#ifdef SRW_TEST_RUNTIME_BRIDGE
        CPUState cpu{};std::memcpy(cpu.gpr,g.data(),sizeof cpu.gpr);cpu.pc=0x80012340;cpu.muldiv_ts_done=123456;
        const CPUState cpu_before=cpu;native_match=native;srw_visual_game_note(&cpu,e,a,b);
        check(std::memcmp(&cpu,&cpu_before,sizeof cpu)==0,"actual C ABI preserves full CPUState");
#else
        d.note({g.data()},{ram.data(),unsigned(ram.size())},e,a,b,native,h);
#endif
        check(g==before&&ram==bytes,"notification never writes guest");}
    bool confirm(unsigned synthetic=0){g[2]=synthetic;const auto before=g;const auto bytes=ram;bool result=false;
#ifdef SRW_TEST_RUNTIME_BRIDGE
        CPUState cpu{};std::memcpy(cpu.gpr,g.data(),sizeof cpu.gpr);const CPUState cpu_before=cpu;
        result=srw_visual_game_confirm(&cpu,synthetic)==1;
        check(std::memcmp(&cpu,&cpu_before,sizeof cpu)==0,"actual confirm C ABI preserves full CPUState");
#else
        result=d.confirm({g.data()},{ram.data(),unsigned(ram.size())},synthetic,true,h);
#endif
        check(g==before&&ram==bytes,"confirm returns decision without guest writes");return result;}
    void packet(unsigned held,unsigned edge,unsigned repeat,bool valid=true,bool identity=true){
        const auto save=g;g[29]=0x801fe000;g[31]=0x80012340;
        note(SRW_VISUAL_INPUT_BEGIN);g[29]-=24;
        for(unsigned p=0;p<2;++p){g[15]=p;g[12]=0x80156440+p*0x22;g[10]=0x801557e0+p*8;
            note(SRW_VISUAL_INPUT_PORT_BEGIN,p);
            if(p==0){
                note(SRW_VISUAL_INPUT_HEADER,valid?0:255,0x41);
                if(valid){note(SRW_VISUAL_INPUT_VALID_BRANCH,p);note(SRW_VISUAL_INPUT_WORD,(~held)&0xffff,p);}
                for(unsigned i=0;i<2;++i){put(0x801557e2+i*16,valid?edge:0,2);put(0x801557e4+i*16,valid?held:0,2);put(0x801557e6+i*16,valid?repeat:0,2);}
                put(0x80156010,identity?0xfffe:0xffff,2);
            }else note(SRW_VISUAL_INPUT_HEADER,255,0x41);
            note(SRW_VISUAL_INPUT_PUBLISH,p);
        }g=save;
    }
    void dispatch(unsigned p,unsigned op,unsigned sub,unsigned target,unsigned dep=6){
        g[29]=outer;g[31]=0x80069af4;g[2]=target;
        put(0x8013bf78,p);put(0x8013bf7c,op);put(p-1,op,1);put(p,sub,1);
        put(0x8011dc08+4*op,target);put(0x8013bf98,dep);if(dep==7&&p==0x8001845f)put(0x80150d20,0x80011e61);
        note(SRW_VISUAL_VM_DISPATCH,target);
    }
    void prompt(){put(0x80011d57,0,1);dispatch(0x80011d56,0x51,1,0x8006a5cc);}
    void enter_confirm(){g[29]=outer-24;g[31]=0x8006a600;put(g[29]+16,0x80069af4);note(SRW_VISUAL_CONFIRM_ENTER);g[29]-=40;put(g[29]+32,0x8006a600);}
    void ret(unsigned value){g[29]=outer;g[31]=0x80069af4;g[2]=value;note(SRW_VISUAL_VM_RETURN,value);}
    bool sample(unsigned held,unsigned edge,unsigned repeat=0,bool valid=true,bool identity=true,unsigned synthetic=0){packet(held,edge,repeat,valid,identity);enter_confirm();g[19]=valid?edge:0;g[16]=g[19]|synthetic;return confirm(synthetic);}
    void request(){prompt();check(!sample(0,0),"valid release arms only");ret(0);prompt();check(sample(0x80,0x80),"fresh square requests confirm");check(!confirm(),"duplicate same call cannot confirm twice");ret(0x5002);}
    void reach_animation(bool notify=true){dispatch(0x80011d5f,0x51,2,0x8006a5cc);ret(0x5001);
        dispatch(0x80011dfc,0x61,4,0x800dcce8);ret(0x6001);
        dispatch(0x80011e5d,6,0x8f,0x80069e40);ret(0xf000);
        dispatch(0x8001845f,0x70,5,0x800d46d4,7);g[29]=outer-24;g[31]=0x800d4708;put(g[29]+16,0x80069af4);if(notify)note(SRW_VISUAL_ANIMATION_BEGIN);
    }
    void cleanup_reset(unsigned p){
        put(0x8011e024,0x8006a610);put(p+1,0,1);
        put(0x80150d20,0x80011e64);put(0x80150d24,0x80013861);
        dispatch(p,0x51,0,0x8006a5cc,p==0x800138c2?8:6);
    }
    void commit_enter(){const bool was_active=h.on;ret(0xf000);
        dispatch(0x801606ad,0x30,0,0x80061234,8);ret(0x6001); // Original loaded-script nested depth.
        cleanup_reset(0x800138c2);check(h.on==was_active,"original nested map reset preserves scope");ret(0x6001);
        // Original post-animation caller 05 at11E87 enters cleanup 11EE9.
        dispatch(0x80011e88,5,0x61,0x80069de0);put(0x80150d20,0x80011e8a);put(0x8013bf98,7);ret(0xf000);
        dispatch(0x80011eef,0x89,5,0x800934f4,7);
        g[29]=outer-24;g[31]=0x80093528;put(g[29]+16,0x80069af4);
        for(unsigned i=16;i<=23;++i)g[i]=0xabc000+i;
        g[30]=0xaabbcc;
        note(SRW_VISUAL_COMMIT_ENTER);
    }
    void tail(){g[29]=outer-24;g[31]=0x80093528;g[2]=0x6001;note(SRW_VISUAL_COMMIT_TAIL,0x80093528);}
};
#ifdef SRW_TEST_RUNTIME_BRIDGE
int main(){
    Fixture f;f.request();f.reach_animation();check(f.h.on,"actual bridge begins runtime C ABI");
    f.commit_enter();f.tail();check(!f.h.on&&f.h.ends==1,"actual bridge ends runtime C ABI at normal tail");
    f.h.restore();f.request();f.reach_animation();check(f.h.on,"new timeline starts fresh");
    inject_reentry=true;f.packet(0,0,0);check(!f.h.on&&!inject_reentry&&f.h.cancels==1&&f.h.ends==1,"reentrant notification is cancel, not normal end");
    f.h.restore();f.request();f.reach_animation();dirty_lo=0x957a8;dirty_hi=0x957ac;
    f.packet(0,0,0);check(!f.h.on&&f.h.cancels==2&&f.h.ends==1,"dirty hook-bearing text cancels, not normal end");dirty_lo=dirty_hi=0;
    f.h.restore();f.request();registered=false;f.reach_animation();check(!f.h.on,"unregistered native reference cannot begin");registered=true;
    f.h.restore();f.request();f.reach_animation();check(f.h.on,"scope for null CPU test");
    srw_visual_game_note(nullptr,SRW_VISUAL_COMMIT_TAIL,0,0);check(!f.h.on&&f.h.cancels==3&&f.h.ends==1,"null CPU cancels, not normal end");
    check(range_calls>0,"actual native guard queried");
    check(health_callback&&health_callback()==1,"actual static health callback registered");
    const auto before_ram=f.ram;const auto before_g=f.g;dirty_lo=0x69850;dirty_hi=0x69854;
    check(health_callback()==0,"actual host-owned callback sees dirty text without title notification");
    dirty_lo=dirty_hi=0;registered=false;check(health_callback()==0,"host callback sees missing native registration");registered=true;
    check(f.ram==before_ram&&f.g==before_g,"health callback never writes CPU or guest RAM");
    g_psx_precise_slice=1;const auto native_calls=range_calls;
    check(health_callback()==0,"precise mode fails health before native proof");
    check(g_psx_precise_slice==1&&range_calls==native_calls,"precise capability check is non-mutating");
    g_psx_precise_slice=0;f.h.restore();f.request();g_psx_precise_slice=1;f.reach_animation();check(!f.h.on,"precise enabled cannot admit");
    g_psx_precise_slice=0;f.h.restore();f.request();f.reach_animation();check(f.h.on,"ordinary native admission still available");
    g_psx_precise_slice=1;f.packet(0,0,0);check(!f.h.on&&f.h.ends==1,"enabling precise while active cancels on notification");
    g_psx_precise_slice=0;check(health_callback()==1,"ordinary native health restored");
    std::printf("PASS %u checks; actual runtime bridge linked to fake host, no guest execution\n",checks);
}
#else
int main(){
    {Fixture f;f.request();f.reach_animation();check(f.h.on&&f.h.begins==1,"host scope begins after original route");
     f.commit_enter();check(f.h.on,"commit entry does not end");f.tail();check(!f.h.on&&f.h.ends==1&&f.h.cancels==0&&f.d.status().terminal,"one battle normal tail immediate end");
     f.tail();check(f.h.ends==1,"duplicate tail inert");f.ret(0x6001);f.prompt();check(!f.sample(0x80,0x80),"held square in next battle cannot arm");check(!f.h.on,"next battle remains normal");}
    {Fixture f;f.prompt();check(!f.sample(0,0,0,false),"invalid zeros never release");f.ret(0);f.prompt();check(!f.sample(0x80,0x80),"press after invalid zero no edge");}
    {Fixture f;f.prompt();check(!f.sample(0,0),"release");f.ret(0);f.prompt();check(!f.sample(0x80,0x80,0x80),"repeat not fresh");}
    {Fixture f;f.prompt();check(!f.sample(0,0),"release");f.ret(0);f.prompt();check(!f.sample(0x80,0x80,0,true,false),"remapped packet refused");}
    {Fixture f;f.prompt();check(!f.sample(0,0),"release");f.ret(0);f.prompt();check(!f.sample(0x80,0x80,0,true,true,0x20),"game synthetic rejected");}
    {Fixture f;f.request();f.h.restore();f.reach_animation();check(!f.h.on&&f.h.begins==0&&f.d.status().epoch==2,"restore pending request never begins");}
    {Fixture f;f.request();f.reach_animation();f.h.restore();f.note(SRW_VISUAL_INPUT_BEGIN);check(!f.h.on&&f.d.status().epoch==2&&!f.d.status().consumed,"restore active resets title epoch");}
    {Fixture f;f.request();f.h.allow=false;f.reach_animation();check(!f.h.on&&f.h.begins==0&&!f.d.status().consumed,"host refusal no consumption");f.ret(0x5001);check(f.d.status().stage==Stage::closed,"host-refused route expires at original return");}
    {Fixture f;f.request();f.reach_animation();f.h.on=false;f.commit_enter();check(!f.h.on&&f.d.status().consumed,"spontaneous host cancel preserves consumed lock");f.tail();check(f.d.status().terminal,"cancelled output still tracks original tail");}
    {Fixture f;f.request();f.reach_animation();f.commit_enter();f.g[16]^=1;f.tail();check(!f.h.on&&!f.d.status().terminal&&f.h.ends==0&&f.h.cancels==1,"bad saved register cancels not completion");}
    {Fixture f;f.request();f.reach_animation();f.note(SRW_VISUAL_VM_ROOT_RESET);check(!f.h.on&&!f.d.status().consumed&&f.h.ends==0&&f.h.cancels==1,"root replacement cancels");}
    {Fixture f;f.request();f.reach_animation();f.note(999);check(!f.h.on&&f.d.status().consumed,"unknown notification fail-open but battle locked");}
    {Fixture f;f.request();f.reach_animation();f.note(SRW_VISUAL_INPUT_BEGIN,0,0,false);check(!f.h.on,"native guard invalidation cancels");}
    {Fixture f;f.packet(0,0,0);f.prompt();f.enter_confirm();f.g[19]=f.g[16]=0;
     check(!f.confirm(),"pre-prompt release sample cannot arm");f.ret(0);f.prompt();check(!f.sample(0x80,0x80),"post-prompt press still needs fresh release");}
    {Fixture f;f.prompt();check(!f.sample(0,0),"release for chord");f.ret(0);f.prompt();check(!f.sample(0xa0,0xa0),"square plus circle is not square-only request");}
    {Fixture f;f.prompt();check(!f.sample(0,0),"release for stale banks");f.ret(0);f.prompt();
     f.packet(0x80,0x80,0);f.enter_confirm();f.g[19]=f.g[16]=0x80;f.put(0x801557f2,0,2);check(!f.confirm(),"later bank mutation cannot reuse captured packet");}
    {Fixture f;f.prompt();check(!f.sample(0,0),"release for wrongcaller");f.ret(0);f.prompt();
     f.packet(0x80,0x80,0);f.enter_confirm();f.g[19]=f.g[16]=0x80;f.put(f.g[29]+32,0x80012340);check(!f.confirm(),"wrong saved confirm caller rejected");}
    for(unsigned m=0;m<10;++m){Fixture f;f.request();f.reach_animation(false);
        switch(m){
        case 0:f.g[31]^=4;break;case 1:f.g[29]-=4;break;case 2:f.put(f.g[29]+16,0);break;
        case 3:f.put(0x80150d08,0);break;case 4:f.put(0x80150d20,0);break;case 5:f.put(0x8013bf98,6);break;
        case 6:f.put(0x8013c110,0,2);break;case 7:f.put(0x8013c108,0,2);break;
        case 8:f.put(0x80156010,0,2);break;case 9:f.g[28]^=4;break;
        }
        f.note(SRW_VISUAL_ANIMATION_BEGIN);check(!f.h.on&&f.h.begins==0,"bad admission proof never calls host begin");
    }
    {Fixture f;f.request();f.reach_animation();f.note(999);f.ret(0x5001);f.prompt();
     check(!f.sample(0,0)&&!f.sample(0x80,0x80),"consumed cancelled battle cannot reopen before normal tail");check(f.h.begins==1,"cancel never reconsumes battle");}
    for(unsigned m=0;m<9;++m){Fixture f;f.request();f.reach_animation();f.ret(0xf000);
        const unsigned p=0x800138c2;f.put(0x8011e024,0x8006a610);f.put(p+1,0,1);
        f.put(0x80150d20,0x80011e64);f.put(0x80150d24,0x80013861);
        unsigned operand=p,sub=0,dep=8,target=0x8006a5cc;
        switch(m){
        case 0:operand=0x80014000;break;case 1:sub=1;break;case 2:f.put(p+1,1,1);break;
        case 3:f.put(0x8011e024,0x8006a614);break;case 4:dep=6;break;
        case 5:f.put(0x80150d20,0);break;case 6:f.put(0x80150d24,0);break;
        case 7:f.put(0x80150d08,0);break;case 8:target=0x8006a610;break;
        }
        f.dispatch(operand,0x51,sub,target,dep);
        check(!f.h.on&&f.h.ends==0&&f.h.cancels==1,"unknown or malformed cleanup menu remains cancellation");
    }
    {Fixture f;f.request();f.reach_animation();f.ret(0xf000);f.cleanup_reset(0x800138c2);
     check(f.h.on,"proven reset dispatch admitted");f.ret(0);check(!f.h.on&&f.h.cancels==1,"reset must return original 6001");}
    {Fixture f;f.request();f.reach_animation();f.ret(0xf000);f.cleanup_reset(0x800138c2);
     f.put(0x80150d24,0);f.ret(0x6001);check(!f.h.on&&f.h.cancels==1,"reset return preserves owned nested prefix");}
    {Fixture f;f.request();f.reach_animation();f.ret(0xf000);f.cleanup_reset(0x80011ee4);
     check(f.h.on,"separate non-interactive reset source admitted at its own depth6");f.ret(0x6001);check(f.h.on,"separate reset returns original 6001");}
    for(unsigned m=0;m<3;++m){Fixture f;f.request();f.reach_animation();f.commit_enter();
        switch(m){case 0:f.put(0x8013bf98,6);break;case 1:f.put(0x80150d20,0x80011e64);break;case 2:f.put(0x80150d08,0);break;}
        f.tail();check(!f.h.on&&f.h.ends==0&&f.h.cancels==1,"commit tail requires depth7 and exact cleanup caller prefix");
    }
    for(unsigned m=0;m<2;++m){Fixture f;f.request();f.reach_animation();f.ret(0xf000);
        f.put(0x80150d20,m?0x80011e64:0x80011e8a);
        f.dispatch(0x80011eef,0x89,5,0x800934f4,m?7:6);
        f.g[29]=f.outer-24;f.g[31]=0x80093528;f.put(f.g[29]+16,0x80069af4);
        f.note(SRW_VISUAL_COMMIT_ENTER);check(!f.h.on&&f.h.cancels==1,"commit entry rejects old depth6 and wrong cleanup return");
    }
    {Fixture f;f.h.epoch=0;f.prompt();check(!f.sample(0,0)&&!f.sample(0x80,0x80),"exhausted timeline permanently inert");}
    std::printf("PASS %u checks; synthetic CPU/RAM events, no guest execution\n",checks);
}

#endif
