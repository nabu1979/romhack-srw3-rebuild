#include "native_input.h"
#include <cstdio>
#include <cstdlib>
#include <limits>
#include <vector>
using namespace srw3::ps1_input;
namespace {
unsigned checks;
void check(bool value,const char* message) { ++checks; if(!value){std::fprintf(stderr,"FAIL: %s\n",message);std::exit(1);} }
struct Fixture {
    Adapter adapter;
    std::vector<unsigned char> ram=std::vector<unsigned char>(0x200000);
    std::array<std::uint32_t,32> g{};
    Timeline timeline{1,1};
    SourceProof source{true,true,true};
    Profile profile;
    std::uint64_t occurrence{},generation{};
    static constexpr std::uint32_t sp=0x801ff000u;
    explicit Fixture(Profile p=Profile::player52):profile(p) {
        g[28]=0x8013bcf0;g[29]=sp;g[31]=0x80069af4;
        put(0x8013c12c,p==Profile::player52?10:11,1);
        put(0x8013bf98,p==Profile::player52?1:6);
        for(unsigned i=0;i<6;++i)put(0x80150d08+4*i,p==Profile::player52?(i?0:0x80011375):(i==5?0x800173b1:0x80011100+4*i));
        put(0x80011d55,0x51,1);put(0x80011d56,1,1);put(0x80011d57,0,1);
        put(0x80011d5e,0x51,1);put(0x80011d5f,2,1);
        put(0x80011dca,0x52,1);put(0x80011dcb,0,1);put(0x80011dcc,0,1);put(0x80011dcd,0x10,1);
        put(0x80011dce,0x2d,2);put(0x80011dd0,4,2);put(0x80011dd2,0xfff5,2);
        put(0x80011dc7,0x0a,1);put(0x80011dc8,1,2);
        put(0x8011e028,0x8006a72c);put(0x8011e02c,0x8006ae90);put(0x8011e054,0x8006b64c);
        put(0x8011dc08+4*0x51,0x8006a5cc);put(0x8011dc08+4*0x52,0x8006b608);put(0x8011dc08+4*0x0a,0x80069fe4);
        for(unsigned i=0;i<16;++i)put(0x80156010+2*i,0xffffu^(1u<<i),2);
    }
    void put(std::uint32_t a,std::uint32_t value,unsigned n=4) { for(unsigned i=0;i<n;++i)ram.at(a-0x80000000+i)=static_cast<unsigned char>(value>>(8*i)); }
    View view(unsigned site) { return {g.data(),{ram.data(),ram.size()},timeline,source,occurrence,site}; }
    template<class F> auto immutable(F fn) {
        const auto saved_g=g;const auto saved_ram=ram;auto result=fn();
        check(saved_g==g&&saved_ram==ram,"adapter never writes CPU or RAM");return result;
    }
    void dispatch(unsigned address,unsigned opcode,unsigned target) {
        ++occurrence;g[29]=sp;g[31]=0x80069af4;g[2]=target;
        put(0x8013bf78,address);put(0x8013bf7c,opcode);
        immutable([&]{adapter.dispatch(view(0x80069aec),target);return 0;});
    }
    void prompt() { if(profile==Profile::player52)dispatch(0x80011dcb,0x52,0x8006b608);else dispatch(0x80011d56,0x51,0x8006a5cc); }
    Packet packet(unsigned held,unsigned edge,unsigned repeat=0,bool valid=true) {
        Packet p;p.timeline=timeline;p.generation=++generation;p.raw_word=(~held)&0xffffu;
        p.banks={std::uint16_t(edge),std::uint16_t(held),std::uint16_t(repeat),std::uint16_t(edge),std::uint16_t(held),std::uint16_t(repeat)};
        p.status=valid?0:255;p.id=0x41;p.owner_checked=p.native_decode=p.completed=p.valid_branch=true;
        return p;
    }
    void publish(Packet p) {
        adapter.begin_packet();
        for(unsigned i=0;i<3;++i){put(0x801557e2+2*i,p.banks[i],2);put(0x801557f2+2*i,p.banks[i+3],2);}
        immutable([&]{adapter.publish(p);return 0;});
    }
    void callback_frame(unsigned synthetic=0) {
        if(profile==Profile::player52){g[29]=sp-24;g[31]=0x8006b63c;g[5]=0;g[4]=read(0x801557f4,2);put(sp-8,0x80069af4);}
        else {
            g[29]=sp-24;g[31]=0x8006a600;put(sp-8,0x80069af4);
            immutable([&]{adapter.enemy_enter(view(0x8006a72c));return 0;});
            g[29]=sp-64;put(g[29]+32,0x8006a600);g[19]=read(0x801557f2,2);g[16]=g[19]|synthetic;g[2]=synthetic;
        }
    }
    unsigned read(unsigned a,unsigned n=4) {unsigned out=0;for(unsigned i=0;i<n;++i)out|=unsigned(ram.at(a-0x80000000+i))<<(8*i);return out;}
    bool allow(unsigned synthetic=0) { return immutable([&]{return profile==Profile::player52?adapter.allow_player52(view(0x8006b6b4)):adapter.allow_enemy51(view(0x8006a7a8),synthetic);}); }
    void ret(unsigned value) { g[29]=sp;g[31]=0x80069af4;g[2]=value;immutable([&]{adapter.returned(view(0x80069af4),value);return 0;}); }
    void wait_call(unsigned value=0xd002) {dispatch(0x80011dc8,0x0a,0x80069fe4);ret(value);}
    void no_input_return() { ret(profile==Profile::player52?0x5007:0);if(profile==Profile::player52)wait_call(); }
    void release() { prompt();publish(packet(0,0));callback_frame();check(!allow(),"release only arms");no_input_return(); }
    bool press(unsigned held=0x80,unsigned edge=0x80,unsigned repeat=0) {prompt();publish(packet(held,edge,repeat));callback_frame();return allow();}
    void finish_input() {
        ret(profile==Profile::player52?0x5003:0x5002);
        if(profile==Profile::enemy51){check(!adapter.confirmed(),"enemy still awaits actual choice");dispatch(0x80011d5f,0x51,0x8006a5cc);put(sp-8,0x80069af4);ret(0x5001);}
    }
    Token commit_receipt() {
        release();check(press(),"setup exit request");finish_input();
        const Token token=*adapter.confirmed();source.fixed_battle_exit=true;
        dispatch(0x80011eef,0x89,0x800934f4);ret(0x6001);
        check(adapter.watch_exit(token,{occurrence,0x6001,true}),"same-token original commit receipt starts exit watch");
        return token;
    }
    void exit_dispatch() {
        put(0x80011e94,8,1);put(0x80011e92,0x11,1);put(0x80011e93,1,1);
        put(0x8013bcf0+0x40d,1,1);put(0x8011dc08+4*8,0x80069f18);
        put(0x8013bf98,profile==Profile::player52?1:6);
        dispatch(0x80011e95,8,0x80069f18);
    }
    void exit_return() {
        put(0x8013bf98,profile==Profile::player52?0:5);
        put(0x8013bf78,profile==Profile::player52?0x80011375:0x800173b1);ret(0xf000);
    }
    void next_prompt() {put(0x8013bf98,profile==Profile::player52?1:6);prompt();}
};
void positive(Profile p) {
    Fixture f(p);f.release();check(f.press(),"fresh Square permits local Circle");
    check(!f.adapter.confirmed(),"local OR is not original confirmation return");
    check(!f.allow(),"duplicate callback cannot issue another OR");
    f.finish_input();check(f.adapter.confirmed()!=nullptr,"original return path confirms token");
    const Token token=*f.adapter.confirmed();check(token.profile==p&&token.request_occurrence!=0,"token binds profile and occurrence");
    check(token.depth==(p==Profile::player52?1u:6u),"exact profile depth");
    check(token.release_generation>token.prompt_floor&&token.press_generation>token.release_generation&&
        token.raw_generation==token.press_generation&&token.mapped_generation==token.press_generation,"receipt preserves actual publication generations");
    check(token.release_raw==0xffff&&token.release_mapped==0xffff&&token.press_raw==0x7fff&&token.press_mapped==0x7fff&&
        token.packet_valid&&token.identity_mapping&&token.eligible&&token.confirmed_owner&&!token.synthetic,"receipt uses proven native active-low inputs");
    check(token.confirmation_occurrence==token.request_occurrence&&token.confirmation_return==(p==Profile::player52?0x5003u:0x5002u)&&
        (p==Profile::player52?(!token.choice_occurrence&&!token.choice_return):
        (token.choice_occurrence>token.confirmation_occurrence&&token.choice_return==0x5001)),"receipt preserves distinct normal return routes");
    check(!f.adapter.finish(token,{}),"default completion proof cannot rearm");
    Token wrong=token;++wrong.serial;check(!f.adapter.finish(wrong,{true,true}),"wrong token cannot rearm");
    f.prompt();check(!f.allow(),"new prompt while locked cannot issue another OR");
    check(f.adapter.finish(token,{true,true}),"authenticated original completion rearms");
    check(!f.adapter.finish(token,{true,true}),"finish is one-shot");
    check(!f.press(),"next battle still needs post-prompt release");
}
}
int main() {
    positive(Profile::player52);positive(Profile::enemy51);
    for(Profile profile:{Profile::player52,Profile::enemy51}) {
        {Fixture f(profile);check(!f.press(),"Square held on prompt entry cannot arm");check(!f.adapter.confirmed(),"no stale request");}
        {Fixture f(profile);f.publish(f.packet(0,0));f.prompt();f.callback_frame();check(!f.allow(),"pre-prompt release excluded by floor");f.no_input_return();check(!f.press(),"pre-prompt release cannot authorize later Square");}
        for(unsigned mode=0;mode<8;++mode) {
            Fixture f(profile);f.release();f.prompt();auto p=f.packet(0x80,0x80);
            switch(mode){case 0:p.owner_checked=false;break;case 1:p.native_decode=false;break;case 2:p.completed=false;break;case 3:p.valid_branch=false;break;case 4:p.status=255;break;case 5:p.id=0x73;break;case 6:p.raw_word^=1;break;case 7:p.banks[4]^=1;break;}
            f.publish(p);f.callback_frame();check(!f.allow(),"malformed original publication cannot authorize");
        }
        for(unsigned mode=0;mode<6;++mode) {
            Fixture f(profile);f.release();f.prompt();auto p=f.packet(0x80,0x80);
            switch(mode){case 0:p.banks[0]=0;break;case 1:p.banks[3]=0;break;case 2:p.banks[2]=0x80;break;case 3:p.banks[5]=0x80;break;case 4:p.banks[0]=p.banks[3]=0xa0;break;case 5:p.banks[1]=p.banks[4]=0xa0;p.raw_word=(~0xa0u)&0xffffu;break;}
            f.publish(p);f.callback_frame();check(!f.allow(),"repeat/chord is not fresh Square-only");
        }
        {Fixture f(profile);f.release();f.publish(f.packet(0,0,0,false));check(!f.press(),"unobserved invalid publication also disarms");}
        {Fixture f(profile);f.release();f.publish(f.packet(0x20,0x20));check(!f.press(),"intermediate non-Square press disarms");}
        {Fixture f(profile);f.release();f.adapter.invalidate_packet();check(!f.press(),"packet-sequence failure disarms");}
        {Fixture f(profile);f.release();f.prompt();auto p=f.packet(0x80,0x80);f.publish(p);f.publish(p);f.callback_frame();check(!f.allow(),"publication replay cannot be repaired");}
        {Fixture f(profile);f.release();f.prompt();auto p=f.packet(0x80,0x80);p.generation+=2;f.publish(p);f.callback_frame();check(!f.allow(),"publication gap loses release evidence");}
        {Fixture f(profile);f.release();f.prompt();f.publish(f.packet(0x80,0x80));f.put(0x801557f2,0,2);f.callback_frame();check(!f.allow(),"later bank mutation refused");}
        {Fixture f(profile);f.release();f.prompt();f.publish(f.packet(0x80,0x80));f.put(0x80156010,0xffff,2);f.callback_frame();check(!f.allow(),"live mapping mutation refused");}
        for(unsigned mode=0;mode<12;++mode) {
            Fixture f(profile);f.release();f.prompt();f.publish(f.packet(0x80,0x80));f.callback_frame();
            switch(mode){case 0:f.g[28]^=4;break;case 1:f.g[29]-=4;break;case 2:f.g[31]^=4;break;
            case 3:f.put(Fixture::sp-8,0);break;case 4:f.put(0x8013bf98,3);break;case 5:f.put(0x80150d08,0);break;
            case 6:f.put(0x8013c12c,9,1);break;case 7:f.put(0x80152660,1,1);break;
            case 8:f.source.input_vm_handlers_native=false;break;case 9:f.source.fixed_prompt_scripts=false;break;
            case 10:f.source.serialized_native_notifications=false;break;case 11:++f.occurrence;break;}
            check(!f.allow(),"wrong callback owner rejected");check(!f.adapter.confirmed(),"bad owner has no confirmed token");
        }
        for(unsigned mode=0;mode<6;++mode) {
            Fixture f(profile);f.release();check(f.press(),"setup return-fault request");
            f.g[29]=Fixture::sp;f.g[31]=0x80069af4;f.g[2]=profile==Profile::player52?0x5003:0x5002;
            auto v=f.view(0x80069af4);unsigned result=f.g[2];
            switch(mode){case 0:f.g[29]-=4;break;case 1:f.g[31]^=4;break;case 2:++v.occurrence;break;case 3:result^=1;break;case 4:f.put(0x80150d08,0);break;case 5:v.site^=4;break;}
            f.adapter.returned(v,result);check(!f.adapter.confirmed()&&f.adapter.snapshot().locked,"bad original return cancels but cannot rearm");
        }
        {Fixture f(profile);f.release();check(f.press(),"setup root reset");++f.timeline.root;f.adapter.reset(f.timeline);f.finish_input();check(!f.adapter.confirmed(),"root replacement drops pending permission");}
        {Fixture f(profile);f.release();check(f.press(),"setup restore");++f.timeline.epoch;f.timeline.root=1;f.generation=0;f.adapter.reset(f.timeline);f.finish_input();check(!f.adapter.confirmed(),"restored timeline drops pending permission");}
        {Fixture f(profile);f.release();check(f.press(),"setup invalidation");f.adapter.invalidate();f.finish_input();check(!f.adapter.confirmed()&&f.adapter.snapshot().locked,"cancellation retains consumed lock");}
        {Fixture f(profile);f.prompt();f.publish(f.packet(0x20,0x20));f.callback_frame();check(!f.allow(),"ordinary Circle produces no Square request");f.ret(profile==Profile::player52?0x5003:0x5002);check(!f.adapter.confirmed(),"ordinary Circle has no downstream token");}
        {Fixture f(profile);f.prompt();f.publish(f.packet(0x40,0x40));f.callback_frame();check(!f.allow(),"ordinary Cross produces no Square request");f.ret(0x5005);check(!f.adapter.confirmed(),"cancel input has no token");}
    }
    {Fixture f;f.prompt();f.publish(f.packet(0,0));f.callback_frame();check(!f.allow(),"player release");f.ret(0x5007);
     f.wait_call(0);check(f.adapter.snapshot().phase==Phase::player_wait&&f.adapter.snapshot().armed,"original wait continuation preserves release");
     f.wait_call();check(f.press(),"exact wait loop preserves freshness across dispatches");f.finish_input();check(f.adapter.confirmed(),"player request confirmed");}
    for(unsigned mode=0;mode<5;++mode){Fixture f;f.prompt();f.publish(f.packet(0,0));f.callback_frame();(void)f.allow();f.ret(0x5007);
        switch(mode){case 0:f.put(0x80011dc8,2,2);break;case 1:f.put(0x80150d08,0);break;case 2:f.put(0x8013bf98,6);break;case 3:f.put(0x8011dc08+4*0x0a,0);break;case 4:f.put(0x80011dce,0x2e,2);break;}
        f.wait_call();check(f.adapter.snapshot().phase==Phase::closed,"malformed player wait loop rejected");}
    {Fixture f;f.release();f.prompt();f.publish(f.packet(0x80,0x80));f.callback_frame();f.g[5]=1;check(!f.allow(),"player mode1 not mode0");}
    {Fixture f;f.release();f.prompt();f.publish(f.packet(0x80,0x80));f.callback_frame();f.g[4]^=1;check(!f.allow(),"player A0 is actual mapped held");}
    {Fixture f;f.release();f.prompt();f.publish(f.packet(0x80,0x80));f.callback_frame();f.g[2]=0x80150000;check(f.allow(),"player V0 is not synthetic input");}
    {Fixture f(Profile::enemy51);f.release();f.prompt();f.publish(f.packet(0x80,0x80));f.callback_frame(0x20);check(!f.allow(0x20),"enemy original synthetic rejected");}
    {Fixture f(Profile::enemy51);f.release();check(f.press(),"enemy request");f.ret(0x5002);f.dispatch(0x80011d5f,0x51,0x8006a5cc);f.ret(0x5003);check(!f.adapter.confirmed(),"wrong enemy choice semantic rejected");}
    {Fixture f;f.prompt();f.prompt();check(f.adapter.snapshot().phase==Phase::closed,"reentrant VM dispatch rejected");}
    {Fixture f;f.prompt();auto v=f.view(0x80069aec);f.adapter.dispatch(v,0x8006b608);check(f.adapter.snapshot().phase==Phase::closed,"dispatch occurrence replay rejected");}
    {Fixture f;f.release();f.prompt();f.publish(f.packet(0x80,0x80));f.callback_frame();auto v=f.view(0x8006b6b4);v.memory.size=1;check(!f.adapter.allow_player52(v),"truncated memory refused");}
    {Fixture f;f.release();f.prompt();f.publish(f.packet(0x80,0x80));f.callback_frame();auto v=f.view(0x8006b6b4);v.g=nullptr;check(!f.adapter.allow_player52(v),"null CPU refused");}
    {Fixture f;auto p=f.packet(0,0);p.generation=std::numeric_limits<std::uint64_t>::max();f.publish(p);check(f.adapter.snapshot().phase==Phase::disabled,"generation exhaustion disables");}
    {Fixture f;f.timeline.epoch=0;f.prompt();check(f.adapter.snapshot().phase==Phase::disabled,"zero epoch disables");}
    for(Profile profile:{Profile::player52,Profile::enemy51}) {
        {Fixture f(profile);const auto old=f.commit_receipt();
         f.next_prompt();check(f.adapter.snapshot().locked&&!f.adapter.exited(),"commit receipt alone never rearms at another prompt");
         f.exit_dispatch();f.exit_return();check(f.adapter.exited()&&f.adapter.snapshot().locked,"outer script exit only records receipt and keeps lock");
         check(!f.adapter.confirmed(),"exited receipt is not a reusable confirmed input");
         check(f.adapter.exited()->token.serial==old.serial&&f.adapter.exited()->return_depth==(profile==Profile::player52?0u:5u),"exit receipt binds old token and actual outer depth");
         f.dispatch(0x80011000,0,0);check(f.adapter.snapshot().locked,"unrelated VM dispatch cannot rearm");
         f.next_prompt();check(!f.adapter.snapshot().locked&&f.adapter.snapshot().phase==Phase::prompt&&!f.adapter.exited(),"later independent exact prompt reopens through new API");
         f.callback_frame();check(!f.allow(),"old held Square cannot request in reopened prompt");f.no_input_return();
         f.release();check(f.press(),"new prompt release and fresh Square can request next battle");f.finish_input();
         check(f.adapter.confirmed()&&f.adapter.confirmed()->serial>old.serial,"next battle gets distinct authenticated token");}
        for(unsigned mode=0;mode<7;++mode) {
            Fixture f(profile);f.commit_receipt();f.exit_dispatch();
            f.put(0x8013bf98,profile==Profile::player52?0:5);
            f.put(0x8013bf78,profile==Profile::player52?0x80011375:0x800173b1);
            f.g[29]=Fixture::sp;f.g[31]=0x80069af4;f.g[2]=0xf000;
            auto v=f.view(0x80069af4);unsigned value=0xf000;
            switch(mode){case 0:f.g[29]-=4;break;case 1:f.g[31]^=4;break;case 2:++v.occurrence;break;
            case 3:f.put(0x8013bf98,profile==Profile::player52?1:6);break;case 4:f.put(0x8013bf78,0x80011e8a);break;
            case 5:f.g[16]^=1;break;case 6:value=0x6001;f.g[2]=value;break;}
            f.adapter.returned(v,value);check(!f.adapter.exited()&&f.adapter.snapshot().locked,"malformed outer return cannot create exit receipt or unlock");
        }
        {Fixture f(profile);f.commit_receipt();f.exit_dispatch();f.source.fixed_battle_exit=false;f.exit_return();check(!f.adapter.exited()&&f.adapter.snapshot().locked,"source loss cancels exit without unlocking");}
        {Fixture f(profile);f.commit_receipt();f.exit_dispatch();f.exit_return();f.adapter.returned(f.view(0x80069af4),0xf000);check(!f.adapter.exited()&&f.adapter.snapshot().locked,"duplicate outer return invalidates receipt without unlocking");}
        {Fixture f(profile);f.release();check(f.press(),"exit proof refusal setup");f.finish_input();const auto token=*f.adapter.confirmed();
         check(!f.adapter.watch_exit(token,{}),"default exit proof cannot watch");
         check(!f.adapter.watch_exit(token,{f.occurrence,0x6001,true}),"confirmation occurrence is not a later original commit");}
    }
    std::printf("PASS %u checks; synthetic CPU/RAM only, no runtime or game linked\n",checks);
}
