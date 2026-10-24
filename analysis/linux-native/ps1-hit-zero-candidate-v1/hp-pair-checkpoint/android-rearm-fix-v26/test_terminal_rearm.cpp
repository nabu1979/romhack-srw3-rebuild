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
void lost_source(Adapter& a) {
#ifdef TEST_OLD_BEHAVIOR
 a.invalidate();
#else
 a.suspend_observation_preserving_exit();
#endif
}
void terminal(Fixture& f) {f.commit_receipt();f.exit_dispatch();f.exit_return();check(f.adapter.exited()!=nullptr,"terminal setup");}
void fresh(Fixture& f) {f.next_prompt();f.publish(f.packet(0,0));f.callback_frame();check(!f.allow(),"new release no action");f.no_input_return();check(f.press(),"new Square after retained exit");f.finish_input();}
}
int main() {
 for(auto p:{Profile::player52,Profile::enemy51}) {
  {Fixture f(p);terminal(f);auto old=f.adapter.exited()->token;lost_source(f.adapter);
   check(f.adapter.exited()&&f.adapter.snapshot().locked&&!f.adapter.snapshot().armed,"source loss retains only terminal proof");
   fresh(f);check(f.adapter.confirmed()->serial>old.serial,"new serial");check(!f.adapter.finish(old,{true,true}),"old token rejected");}
  {Fixture f(p);f.release();check(f.press(),"uncommitted setup");lost_source(f.adapter);f.next_prompt();check(f.adapter.snapshot().locked&&!f.adapter.exited(),"uncommitted remains closed locked");}
  {Fixture f(p);f.commit_receipt();lost_source(f.adapter);f.next_prompt();check(f.adapter.snapshot().locked&&!f.adapter.exited(),"commit without outer exit cannot recover");}
  {Fixture f(p);terminal(f);lost_source(f.adapter);f.adapter.returned(f.view(0x80069af4),0xf000);check(!f.adapter.exited()&&f.adapter.snapshot().locked,"duplicate exit revokes retained receipt");}
  {Fixture f(p);terminal(f);lost_source(f.adapter);f.adapter.invalidate();f.next_prompt();check(f.adapter.snapshot().locked&&!f.adapter.exited(),"sequence/general cancellation remains destructive");}
  {Fixture f(p);terminal(f);lost_source(f.adapter);++f.timeline.root;f.adapter.reset(f.timeline);check(!f.adapter.exited(),"new root discards old receipt");f.next_prompt();f.publish(f.packet(0x80,0x80));f.callback_frame();check(!f.allow(),"other root cannot use old release or token");}
  {Fixture f(p);terminal(f);lost_source(f.adapter);f.occurrence=0;f.next_prompt();check(!f.adapter.exited()&&f.adapter.snapshot().locked,"old occurrence revokes receipt");}
  {Fixture f(p);terminal(f);lost_source(f.adapter);f.next_prompt();f.ret(p==Profile::player52?0x5003:0x5002);check(!f.adapter.snapshot().locked,"ordinary Circle never acquires lock");f.release();check(f.press(),"normal then Square works");}
 }
 std::printf("PASS %u focused terminal rearm checks\n",checks);
}
