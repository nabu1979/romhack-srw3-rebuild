// Self-authored synthetic RAM and arithmetic only; no game code or saved state.
#include "runtime_owner.hpp"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
namespace o=srw_saber_runtime;
namespace m=o::model;
namespace c=o::cleanup;
static unsigned checks=0;
#define CHECK(x) do{++checks;if(!(x)){std::fprintf(stderr,"FAIL %d: %s\n",__LINE__,#x);std::exit(1);}}while(0)
template<class T>static auto bytes(const T& value){std::array<unsigned char,sizeof(T)> b{};std::memcpy(b.data(),&value,sizeof(value));return b;}
static m::Digest digest(unsigned n){m::Digest d{};d[0]=static_cast<unsigned char>(n);return d;}
constexpr unsigned frame=0x801fe840u,entry=frame+0x7c0,ra=0x80093528u;
constexpr unsigned bases[5]={0x80010000u,0x80040000u,0x80050000u,0x80060000u,0x80070000u};
constexpr unsigned ds[4]={0x8015a428u,0x801557c0u,0x8015d948u,0x80156278u};
constexpr unsigned results[2]={0x8013c110u,0x8013c108u},ws[2]={1,1},weapons[2]={825,783};
struct Fixture {
    std::vector<unsigned char> ram=std::vector<unsigned char>(0x200000);
    std::array<unsigned,32> g{};o::Source source{};o::State state{};
    void put(unsigned address,unsigned value,unsigned width=1){CHECK(address>=0x80000000u&&address<=0x80200000u-width);
        for(unsigned k=0;k<width;++k)ram[address-0x80000000u+k]=static_cast<unsigned char>(value>>(8*k));}
    o::Memory memory(){return {ram.data(),static_cast<unsigned>(ram.size())};}
    void script_entry(){g[0]=0;g[28]=0x8013bcf0;g[29]=entry;g[31]=ra;put(entry+0x10,0x80069af4,4);
        put(0x8013bf78,0x80011e50,4);put(0x80011e4f,0x89);put(0x80011e50,4);
        put(0x8013bf98,6,4);for(unsigned k=0;k<6;++k)put(0x80150d08+4*k,k==5?0x800173b1:0x80011000+16*k,4);}
    void actor(const m::ActorKey& key,unsigned hp,unsigned morale,unsigned side){
        const auto unit=bases[0]+16*key.slot,robot=bases[1]+30*key.row,pilot=bases[2]+12*key.row;
        put(unit,side==0?0x2b001303:0x0f001403,4);put(unit+2,key.row);put(unit+8,65535,4);
        put(robot,key.robot,2);put(robot+16,key.row);put(robot+22,hp,2);put(robot+24,side==0?91:80,2);
        put(robot+7+ws[side]/2,side==0?3:0);put(pilot,key.pilot,2);put(pilot+2,side==0?4:2);put(pilot+8,255);put(pilot+9,morale);
        put(bases[3]+64*(19+side)+3,24);
    }
    explicit Fixture(bool reference=false,const o::resolution::RngState& rng={},
                     m::Policy policy=m::Policy::fixed_pair_gm_saber_counter_v1){
        script_entry();const unsigned roots[5]={0x8013bd28u,0x8013bd34u,0x8013bd38u,0x80150cf0u,0x8013bd3cu};
        for(unsigned k=0;k<5;++k)put(roots[k],bases[k],4);
        for(unsigned slot=0;slot<74;++slot)put(bases[0]+16*slot,255);
        for(unsigned i=0;i<2;++i){actor(m::fixed_actors[i],i==0?800:900,100,i);
            put(0x8013bffc+i,m::fixed_actors[i].slot);put(0x8013c0ac+i,ws[i]);}
        if(reference)for(unsigned i=0;i<2;++i){const m::ActorKey key{5+i,5+i,200+i,300+i};actor(key,100,100,i);put(0x8013bffc+i,key.slot);}
        put(0x80150391,0x29);put(bases[4]+0x10a+18*7+1,8);
        for(unsigned k=0;k<4;++k)put(0x80052818+4*k,ds[k],4);
        const unsigned table_roots[3]={0x80021458u,0x80027e6cu,0x8002bd58u},tables[3]={0x8002145cu,0x80027e70u,0x8002bd5cu};
        for(unsigned k=0;k<3;++k)put(table_roots[k],tables[k],4);
        const unsigned entries[6]={0x800217dcu,0x80028378u,0x8002ca40u,0x800217a8u,0x80028118u,0x8002c998u};
        const unsigned rels[6]={0x3c00,0x3041,0x3ea0,0x38ee,0x1ecf,0x3c7e};for(unsigned k=0;k<6;++k)put(entries[k],rels[k],4);
        put(0x80025410,0xb39,2);put(0x800250ca,0x0b0f,2);
        put(0x8011de2c,0x800934f4,4);put(0x80122770,0x8009426c,4);put(0x80122774,0x800957a8,4);
        put(0x80011ef0,0x85);put(0x80011f46,0x90);put(0x80011f47,7);put(0x80011f50,8);put(0x800173b1,0x82);
        put(0x80011e8a,0x89);put(0x80011e94,8);
        source.verified_source=digest(1);source.attributes={0x40,0x40};source.legality={{{1,8,0,0,7},{1,8,0,0,7}}};source.values.tile={100,100};
        for(unsigned i=0;i<2;++i){auto& a=source.values.actors[i];a.selected=saber_source::selections[i];
            a.grown.pilot={i==0?20u:12u,0,i==0?0u:2u,i==0?59u:54u,0};a.unit={5,i==0?115u:105u};
            a.weapon={20,153};a.joint_percent=a.weapon_percent=a.size_percent=100;
            source.values.exchanges[i].core={999999,999999};}
        CHECK(o::initialize(state,{digest(1),digest(2),digest(3),digest(4)},rng,policy)==o::Error::none);
    }
    void admit(){const auto before=ram;const auto registers=g;
        CHECK(o::admit(memory(),g.data(),source,state)==o::Error::none);CHECK(ram==before&&g==registers);}
    void prepared(unsigned direction){
        put(frame+0x7bc,ra,4);for(unsigned k=0;k<4;++k){put(frame+0x778+4*k,ds[k],4);for(unsigned off=0x16;off<0x1c;++off)put(ds[k]+off,0);}
        for(unsigned i=0;i<2;++i){put(frame+0x770+4*i,results[i],4);put(frame+0x788+i,255);}
        for(unsigned n=0;n<2;++n){const unsigned i=n?1-direction:direction,robot=frame+(n?0x380:0x1d0),pilot=frame+(n?0x710:0x6e0),w=robot+20*ws[i];
            for(unsigned off=0;off<0x1b0;++off)put(robot+off,0);
            put(robot+0x16,state.model.live.hp[i],2);put(robot+0x1a,i==0?800:900,2);put(robot+0x18,state.model.live.en[i],2);put(robot+0x1c,i==0?100:80,2);put(pilot+9,state.model.live.morale[i]);
            put(w+0x2c,weapons[i],2);put(w+0x30,i==0?500:350,2);put(w+0x32,1,2);put(w+0x39,1);}
    }
    void at_e(unsigned i){prepared(i);g[29]=frame;g[31]=0x80094624;g[4]=frame+0x380;g[5]=frame+0x710;g[19]=i;g[20]=1-i;}
    void at_b(unsigned i){g[29]=frame-0x38;g[31]=0x80094d40;g[4]=frame+0x1d0;g[5]=ws[i];g[6]=frame+0x10;g[7]=ws[1-i];g[20]=i;g[18]=ds[2*i];put(g[29]+0x30,0x800947dc,4);put(g[29]+0x10,0,4);}
    void at_p(unsigned i){const unsigned u=frame-0x1f8;g[29]=u;g[21]=i;g[23]=1-i;g[19]=results[i];g[30]=frame+0x380;
        put(u+0x1f4,0x80094a00,4);put(u+0x1fc,ds[2*(1-i)],4);put(u+0x208,frame+0x1d0,4);put(u+0x20c,frame+0x6e0,4);
        put(u+0x210,frame+0x380,4);put(u+0x214,frame+0x710,4);put(u+0x218,255,4);put(u+0x1c8,255);put(results[i],1,2);}
    void issue(){for(unsigned i=0;i<2;++i){at_e(i);CHECK(o::evasion(memory(),g.data(),state)==o::Error::none);
        at_b(i);CHECK(o::barrier(memory(),g.data(),state)==o::Error::none);at_p(i);o::State next{};o::Publication p{};
        CHECK(o::prepare_publication(memory(),g.data(),state,next,p)==o::Error::none);state=next;
        CHECK((p.flags&1u)==1u);
        put(p.result_address,p.flags,2);put(p.result_address+2,p.damage,2);put(p.result_address+4,p.damage,2);}}
    void at_commit(){g[29]=entry;g[31]=ra;g[2]=0x800957a8;g[3]=0x80122760;
        put(0x8013bf98,7,4);put(0x80150d20,0x80011e8a,4);
        put(0x8013bf78,0x80011eef,4);put(0x80011eee,0x0589,2);for(unsigned k=0;k<8;++k)g[16+k]=0x13570000+k;g[30]=0x24681234;}
    void tail(const std::array<unsigned,2>& hp){const auto& p=state.commit;
        for(unsigned i=0;i<2;++i){put(p.robots[i]+22,hp[i],2);put(p.units[i]+4,0x20000000,4);}
        for(unsigned k=0;k<8;++k){g[16+k]=p.saved[k];put(entry-0x28+4*k,p.saved[k],4);}
        g[30]=p.saved[8];put(entry-8,p.saved[8],4);put(entry-4,ra,4);g[29]=entry;g[31]=ra;g[2]=0x6001;}
    void cleanup(){auto& s=state.cleanup;auto& owner=state.model;m::CleanupWitness witness{};bool made=false;
        put(0x8013bf78,0x80011ef1,4);g[29]=s.outer_sp;g[31]=0x80069af4;g[2]=0x80011ef1;g[3]=0x85;put(0x8013bf7c,g[3],4);
        CHECK(c::decoded(memory(),g.data(),owner,s,witness,made)==c::Error::none&&!made);
        put(0x8013bf78,0x80011f47,4);g[29]=s.outer_sp-24;g[31]=0x8008b74c;put(g[29]+16,0x80069af4,4);
        if(s.enemy_death)put(s.units[0]+4,0x30000000,4);
        CHECK(c::scan_enter(memory(),g.data(),owner,s)==c::Error::none);
        if(s.enemy_death){put(s.units[0],255);put(s.robots[0],0,2);put(s.pilots[0],0,2);}g[2]=0x6001;
        CHECK(c::scan_finish(memory(),g.data(),g[31],owner,s)==c::Error::none);
        put(0x8013bf78,0x80011f51,4);g[29]=s.outer_sp;g[31]=0x80069af4;
        CHECK(c::pop_enter(memory(),g.data(),owner,s)==c::Error::none);
        put(0x8013bf98,6,4);put(0x8013bf78,0x80011e8a,4);g[2]=0xf000;
        CHECK(c::pop_finish(memory(),g.data(),g[31],owner,s)==c::Error::none);
        put(0x8013bf78,0x80011e8b,4);g[2]=0x80011e8b;g[3]=0x89;put(0x8013bf7c,g[3],4);
        CHECK(c::decoded(memory(),g.data(),owner,s,witness,made)==c::Error::none&&!made);
        put(0x8013bf78,0x80011e95,4);
        CHECK(c::pop_enter(memory(),g.data(),owner,s)==c::Error::none);
        put(0x8013bf98,5,4);put(0x8013bf78,0x800173b1,4);g[2]=0xf000;
        CHECK(c::pop_finish(memory(),g.data(),g[31],owner,s)==c::Error::none);
        put(0x8013bf78,0x800173b2,4);g[2]=0x800173b2;g[3]=0x82;put(0x8013bf7c,g[3],4);
        CHECK(c::decoded(memory(),g.data(),owner,s,witness,made)==c::Error::none&&made);
        CHECK(o::complete_cleanup(witness,state)==o::Error::none);
    }
};
template<class F>static void rejected(Fixture& f,F operation){const auto s=bytes(f.state);const auto g=bytes(f.g);const auto ram=f.ram;
    CHECK(operation()!=o::Error::none);CHECK(bytes(f.state)==s&&bytes(f.g)==g&&ram==f.ram);}
static void one_owned(){
    Fixture f;f.admit();CHECK(f.state.model.active.route==m::Route::owned);
    CHECK(f.state.model.contract.outcome==m::lethal::Outcome::no_kill);
    const auto before_rng=bytes(f.state.model.rng);
    f.at_e(0);auto bad=f;bad.put(bases[2]+12*9+9,101);
    rejected(bad,[&]{return o::evasion(bad.memory(),bad.g.data(),bad.state);});
    CHECK(bytes(f.state.model.rng)==before_rng);
    for(const auto change:std::array<std::array<unsigned,3>,7>{{
        {frame+0x380+20+0x2c,784,2},{frame+0x380+20+0x30,420,2},
        {frame+0x380+20+0x32,0,2},{frame+0x380+20+0x32,2,2},
        {frame+0x380+20+0x32,3,2},{frame+0x380+20+0x32,0x101,2},{frame+0x380+20+0x39,0,1}}}){
        bad=f;bad.put(change[0],change[1],change[2]);
        rejected(bad,[&]{return o::evasion(bad.memory(),bad.g.data(),bad.state);});
    }
    f.issue();CHECK(f.state.model.rng.byte_pointer==f.state.model.contract.after.byte_pointer);
    f.at_commit();CHECK(o::commit_enter(f.memory(),f.g.data(),f.state)==o::Error::none);
    f.tail(f.state.model.contract.final_hp);
    bad=f;bad.put(bases[4]+0x10a+18*7+1,7);
    rejected(bad,[&]{return o::commit_finish(bad.memory(),bad.g.data(),ra,bad.state);});
    for(unsigned descriptor:ds){bad=f;bad.put(descriptor+0x16,1,2);
        rejected(bad,[&]{return o::commit_finish(bad.memory(),bad.g.data(),ra,bad.state);});}
    bad=f;bad.put(bases[1]+30*9+24,79,2);
    rejected(bad,[&]{return o::commit_finish(bad.memory(),bad.g.data(),ra,bad.state);});
    bad=f;bad.put(0x8013bf98,6,4);
    rejected(bad,[&]{return o::commit_finish(bad.memory(),bad.g.data(),ra,bad.state);});
    CHECK(o::commit_finish(f.memory(),f.g.data(),ra,f.state)==o::Error::none);
    f.cleanup();CHECK(f.state.model.owned_completed==1&&f.state.model.phase==m::Phase::terminal);
    f.script_entry();rejected(f,[&]{return o::admit(f.memory(),f.g.data(),f.source,f.state);});
}
static void publication_flags(){
    Fixture f;f.admit();
    for(unsigned i=0;i<2;++i){
        f.at_e(i);CHECK(o::evasion(f.memory(),f.g.data(),f.state)==o::Error::none);
        f.at_b(i);CHECK(o::barrier(f.memory(),f.g.data(),f.state)==o::Error::none);f.at_p(i);
        // A result starts with the selected saber's bit0, not its actor role.
        for(unsigned flags:{0u,2u,3u,7u,0x101u,0x8001u}){
            f.put(results[i],flags,2);o::State next{};o::Publication pub{};
            const auto n=bytes(next);const auto p=bytes(pub);const auto state=bytes(f.state);
            const auto g=bytes(f.g);const auto ram=f.ram;
            CHECK(o::prepare_publication(f.memory(),f.g.data(),f.state,next,pub)==o::Error::flags);
            CHECK(bytes(next)==n&&bytes(pub)==p&&bytes(f.state)==state&&bytes(f.g)==g&&f.ram==ram);
        }
        f.put(results[i],1,2);o::State next{};o::Publication pub{};
        CHECK(o::prepare_publication(f.memory(),f.g.data(),f.state,next,pub)==o::Error::none);
        CHECK((pub.flags&1u)==1u);f.state=next;
        f.put(pub.result_address,pub.flags,2);f.put(pub.result_address+2,pub.damage,2);f.put(pub.result_address+4,pub.damage,2);
    }
    f.at_commit();auto bad=f;bad.put(results[1],f.state.model.contract.commit_flags[1]&~1u,2);
    rejected(bad,[&]{return o::commit_enter(bad.memory(),bad.g.data(),bad.state);});
    CHECK(o::commit_enter(f.memory(),f.g.data(),f.state)==o::Error::none);
    f.tail(f.state.model.contract.final_hp);bad=f;bad.put(results[1],f.state.model.contract.commit_flags[1]&~1u,2);
    rejected(bad,[&]{return o::commit_finish(bad.memory(),bad.g.data(),ra,bad.state);});
    CHECK(o::commit_finish(f.memory(),f.g.data(),ra,f.state)==o::Error::none);f.cleanup();
}
static void admission_domains(){
    Fixture f;
    for(const auto change:std::array<std::array<unsigned,3>,12>{{
        {0x8013c0ad,2,1},{bases[0]+16*7,4,1},{bases[0]+16*7+1,19,1},
        {bases[0]+16*7+3,0x0b,1},{bases[1]+30*9+22,899,2},
        {bases[2]+12*9+9,101,1},{bases[1]+30*22+24,96,2},
        {bases[1]+30*9+7,1,1},{0x80150391,0x28,1},
        {0x800250ca,0x1310,2},{0x8002c998,0x3c8b,4},{bases[0]+16*7+4,4,1}}}){
        auto bad=f;bad.put(change[0],change[1],change[2]);
        rejected(bad,[&]{return o::admit(bad.memory(),bad.g.data(),bad.source,bad.state);});
    }
    Fixture unrelated(true);rejected(unrelated,[&]{return o::admit(unrelated.memory(),unrelated.g.data(),unrelated.source,unrelated.state);});
    // Unselected spray ammo is conserved data, never saber eligibility.
    for(unsigned ammo:{0u,1u,8u,255u}){
        auto a=f;a.put(bases[4]+0x10a+18*7+1,ammo);a.admit();a.issue();a.at_commit();
        CHECK(o::commit_enter(a.memory(),a.g.data(),a.state)==o::Error::none);
        a.tail(a.state.model.contract.final_hp);
        CHECK(o::commit_finish(a.memory(),a.g.data(),ra,a.state)==o::Error::none);a.cleanup();
    }
}
int main(){one_owned();publication_flags();admission_domains();std::printf("PASS %u saber runtime-owner checks; synthetic memory only\n",checks);}
