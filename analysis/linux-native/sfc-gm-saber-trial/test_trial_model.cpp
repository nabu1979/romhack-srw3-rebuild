// Synthetic arithmetic and attestations only. No ROM, saved RAM or game code.
#include "trial_model.hpp"
#include "lifecycle_outcome.hpp"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <limits>
namespace m=srw3::sfc_gm_saber_trial;
namespace l=srw3::saber_contract;
namespace r=srw3::sfc_resolution;
namespace p=srw3::sfc_owned_packet;
static unsigned checks=0;
#define CHECK(x) do{++checks;if(!(x)){std::fprintf(stderr,"FAIL %d: %s\n",__LINE__,#x);std::exit(1);}}while(0)
template<class T>static auto bytes(const T& x){std::array<unsigned char,sizeof(T)> b{};std::memcpy(b.data(),&x,sizeof(x));return b;}
static m::Digest digest(unsigned n){m::Digest d{};d[0]=static_cast<unsigned char>(n);return d;}
static bool same_rng(const r::RngState& a,const r::RngState& b){return a.words==b.words&&a.byte_pointer==b.byte_pointer;}
static m::Binding binding(){return {digest(1),digest(2),digest(3),digest(4)};}
static m::Source source(){
    m::Source s{};s.verified_source=digest(1);s.attributes={0x40,0x40};s.values.tile={100,100};
    s.legality={{{1,8,0,0,7},{1,8,0,0,7}}};
    for(unsigned i=0;i<2;++i){auto& a=s.values.actors[i];a.selected=saber_source::selections[i];
        // Artificial values exercise rebuilding. They are not extracted records.
        a.grown.pilot={i==0?20u:12u,0,i==0?0u:2u,i==0?59u:54u,0};
        a.unit={5,i==0?115u:105u};a.weapon={20,153};
        a.joint_percent=a.weapon_percent=a.size_percent=100;
        s.values.exchanges[i].core={999999,999999};
    }return s;
}
static m::Battle battle(){m::Battle b{};b.actors=m::fixed_actors;
    b.occupied_rows_verified=b.ordinary_dispatch_verified=true;b.entry_sp=0x80100000;
    b.caller_ra=0x80093528;b.raw_identity=digest(5);return b;}
static m::LiveCapture live(){m::LiveCapture v{};v.capture_epoch=1;v.hp=v.maximum_hp={800,900};
    v.morale={100,100};v.en={91,80};v.linked_target={255,255};v.coordinates={{{3,19},{3,20}}};
    v.fixed_fields_verified=true;v.raw_snapshot=digest(7);return v;}
static m::State initial(unsigned pointer=0,unsigned pattern=0){m::State s{};r::RngState rng{};rng.byte_pointer=pointer;
    for(unsigned i=0;i<rng.words.size();++i)rng.words[i]=static_cast<std::uint16_t>(pattern*(i+1));
    CHECK(m::initialize(s,m::Policy::fixed_pair_gm_saber_counter_v1,binding(),rng)==m::Error::none);return s;}
static l::ResultRecords records(const m::State& s){return {s.contract.commit_flags,
    {s.contract.generated[0].arithmetic.damage_result,s.contract.generated[1].arithmetic.damage_result}};}
static m::CommitTail tail(const m::Token& t){return {t.battle.entry_sp,t.battle.caller_ra,t.battle.caller_ra,0x6001,true};}
static m::CleanupWitness witness(const m::State& s){m::CleanupWitness w{};w.token=s.active;w.reviewed_trace=s.binding.cleanup_trace;
    w.subdispatcher_restored=w.vm_class6_dispatched=w.title_extension_returned=w.normal_script_resumed=true;return w;}
template<class F>static void rejected(m::State& s,F f){const auto before=bytes(s);CHECK(f()!=m::Error::none);CHECK(bytes(s)==before);}
static void issue(m::State& s,const m::Token& t){
    const auto before=s.rng;const auto after=s.contract.after;p::Packet result{};
    CHECK(m::evasion(s,t)==m::Error::none);CHECK(m::barrier(s,t)==m::Error::none);CHECK(same_rng(s.rng,before));
    CHECK(m::publish(s,t,0,result)==m::Error::none);CHECK(same_rng(s.rng,after));
    CHECK(result.ps1_flags==s.contract.generated[0].ps1_flags&&result.arithmetic.damage_result==s.contract.generated[0].arithmetic.damage_result);
    const auto packet_before=bytes(result);rejected(s,[&]{return m::publish(s,t,0,result);});CHECK(bytes(result)==packet_before);
    CHECK(m::evasion(s,t)==m::Error::none);CHECK(m::barrier(s,t)==m::Error::none);
    CHECK(m::publish(s,t,1,result)==m::Error::none);CHECK(same_rng(s.rng,after));
    CHECK(result.ps1_flags==s.contract.generated[1].ps1_flags&&result.arithmetic.damage_result==s.contract.generated[1].arithmetic.damage_result);
}
static void commit(m::State& s,const m::Token& t){const auto actual=records(s);
    CHECK(m::commit_enter(s,t,actual,s.live.hp)==m::Error::none);
    CHECK(m::commit_finish(s,t,actual,s.contract.final_hp,tail(t))==m::Error::none);}
static void single_battle_sequences(){
    for(unsigned pointer=0;pointer<128;pointer+=2)for(unsigned pattern:{0u,0x1234u,0xfffeu}){
        auto s=initial(pointer,pattern);const auto src=source();const auto v=live();const auto b=battle();m::Token t{};
        const auto original=s.rng;const auto source_before=src;const auto live_before=bytes(v);
        CHECK(m::begin(s,b,&src,&v,t)==m::Error::none);CHECK(bytes(src)==bytes(source_before)&&bytes(v)==live_before);
        CHECK(t.route==m::Route::owned&&t.owned_ticket==1&&t.epoch==1&&same_rng(s.rng,original));
        CHECK(s.contract.input.attacks[0].core_damage==296&&s.contract.input.attacks[1].core_damage==211);
        CHECK(s.admitted_input.attacks[0].resolution.adjusted_hit==99&&s.admitted_input.attacks[1].resolution.adjusted_hit==96);
        CHECK(s.contract.outcome==l::Outcome::no_kill&&s.contract.final_hp[0]>0&&s.contract.final_hp[1]>0);
        CHECK(!(s.contract.commit_flags[0]&8u)&&!(s.contract.commit_flags[1]&8u));
        for(unsigned i=0;i<2;++i){
            CHECK(s.admitted_input.attacks[i].ps1_context_bit==1u);
            CHECK((s.contract.generated[i].ps1_flags&1u)==1u&&(s.contract.commit_flags[i]&1u)==1u);
            CHECK(s.admitted_input.attacks[i].resolution.attacker_raw_flags==(i==0?0x100u:0u));
        }
        m::Route route=m::Route::none;CHECK(m::hook_route(s,t,route)==m::Error::none&&route==m::Route::owned);
        m::outcome::Summary summary{};CHECK(m::outcome::summarize(s,m::outcome::Event::admitted,route,summary));
        CHECK(summary.owned_completed==0&&summary.cleanup_completed==0&&summary.reference_completed==0);
        m::Token unused{};const auto unused_before=bytes(unused);
        rejected(s,[&]{return m::begin(s,b,&src,&v,unused);});CHECK(bytes(unused)==unused_before);
        issue(s,t);const auto after=s.rng;commit(s,t);
        CHECK(s.phase==m::Phase::awaiting_cleanup&&s.owned_completed==0);
        rejected(s,[&]{return m::begin(s,b,&src,&v,unused);});
        CHECK(m::complete_cleanup(s,t,witness(s))==m::Error::none);
        CHECK(s.phase==m::Phase::terminal&&s.terminal==m::Terminal::one_owned_complete&&s.owned_completed==1);
        CHECK(same_rng(s.rng,after));
        CHECK(m::outcome::summarize(s,m::outcome::Event::cleanup_completed,m::Route::owned,summary));
        CHECK(summary.owned_completed==1&&summary.reference_completed==0&&summary.cleanup_completed==1);
        rejected(s,[&]{return m::begin(s,b,&src,&v,unused);});
        auto other=b;other.actors={m::ActorKey{10,12,30,40},m::ActorKey{11,13,31,41}};
        rejected(s,[&]{return m::begin(s,other,nullptr,nullptr,unused);});
        rejected(s,[&]{return m::complete_cleanup(s,t,witness(s));});
    }
}
static void classification(){
    auto b=battle();m::Route route=m::Route::reference;CHECK(m::classify(b,route)==m::Error::none&&route==m::Route::owned);
    const auto reject=[&](m::Battle bad){const auto old=route;CHECK(m::classify(bad,route)!=m::Error::none);CHECK(route==old);};
    b.actors={m::ActorKey{10,12,30,40},m::ActorKey{11,13,31,41}};reject(b);
    b=battle();b.actors[0]={10,12,30,40};reject(b);
    b=battle();std::swap(b.actors[0],b.actors[1]);reject(b);
    b=battle();b.actors[0].robot++;reject(b);b=battle();b.actors[1].pilot++;reject(b);
    b=battle();b.actors[1].row=b.actors[0].row;reject(b);
    b=battle();b.actors[1].slot=b.actors[0].slot;reject(b);
    b=battle();b.occupied_rows_verified=false;reject(b);b=battle();b.ordinary_dispatch_verified=false;reject(b);
    b=battle();b.raw_identity={};reject(b);b=battle();b.entry_sp++;reject(b);
    b=battle();b.entry_sp=0x800009b4;reject(b);b=battle();b.caller_ra++;reject(b);
}
static void admission_rejections(){
    auto s=initial();auto src=source();auto v=live();const auto b=battle();m::Token t{};
    const auto no=[&]{const auto tb=bytes(t);const auto sb=bytes(src);const auto vb=bytes(v);
        rejected(s,[&]{return m::begin(s,b,&src,&v,t);});CHECK(bytes(t)==tb&&bytes(src)==sb&&bytes(v)==vb);};
    const auto test_source=[&](auto change){src=source();change(src);no();src=source();};
    const auto test_live=[&](auto change){v=live();change(v);no();v=live();};
    test_source([](auto& x){x.verified_source={};});test_source([](auto& x){x.verified_source=digest(8);});
    for(unsigned i=0;i<2;++i){
        test_source([&](auto& x){x.capability[i]=1;});test_source([&](auto& x){x.attributes[i]|=0x80;});
        test_source([&](auto& x){x.attributes[i]=0x120;});test_source([&](auto& x){x.values.actors[i].selected.weapon_id=178;});
        test_source([&](auto& x){x.values.actors[i].selected.ps1_weapon=784;});
        test_source([&](auto& x){x.values.actors[i].selected.level++;});test_source([&](auto& x){x.values.actors[i].selected.morale++;});
        test_source([&](auto& x){x.values.actors[i].grown.pilot.reaction++;});test_source([&](auto& x){x.values.actors[i].unit.limit++;});
        test_source([&](auto& x){x.values.actors[i].weapon.accuracy_unsigned++;});
        test_source([&](auto& x){x.values.actors[i].weapon.power_tens=255;});
        test_source([&](auto& x){x.legality[i].max_range=0;});test_source([&](auto& x){x.legality[i].max_range=2;});
        test_source([&](auto& x){x.legality[i].resource_group=0;});test_source([&](auto& x){x.legality[i].base_en=1;});
        test_source([&](auto& x){x.legality[i].threshold=1;});test_source([&](auto& x){x.legality[i].target_space_rank=6;});
        test_live([&](auto& x){--x.hp[i];});test_live([&](auto& x){x.hp[i]=0;});test_live([&](auto& x){++x.maximum_hp[i];});
        test_live([&](auto& x){++x.morale[i];});test_live([&](auto& x){--x.morale[i];});test_live([&](auto& x){++x.en[i];});
        test_live([&](auto& x){x.map_flags[i]=2;});test_live([&](auto& x){x.map_flags[i]=4;});
        test_live([&](auto& x){x.map_flags[i]=256;});test_live([&](auto& x){x.linked_target[i]=0;});
        for(unsigned axis=0;axis<2;++axis)test_live([&](auto& x){++x.coordinates[i][axis];});
    }
    // Exact doubled HP is rejected too, not just an over-cap critical.
    test_source([](auto& x){x.values.actors[0].grown.pilot.attack=36;
        x.values.actors[1].grown.pilot.piloting=6;x.values.actors[0].weapon.accuracy_unsigned=159;});
    test_live([](auto& x){x.coordinates[0]=x.coordinates[1];});
    test_live([](auto& x){x.coordinates={{{4,19},{4,20}}};}); // Distance one alone is insufficient.
    test_live([](auto& x){x.coordinates[0][0]=std::numeric_limits<unsigned>::max();});
    test_live([](auto& x){x.fixed_fields_verified=false;});test_live([](auto& x){x.raw_snapshot={};});
    test_live([](auto& x){x.capture_epoch=2;});
    rejected(s,[&]{return m::begin(s,b,nullptr,&v,t);});rejected(s,[&]{return m::begin(s,b,&src,nullptr,t);});
    l::Input input{};const auto input_before=bytes(input);
    for(unsigned index:{0u,2u,3u}){CHECK(m::prepare_owned(src,v,index,input)==m::Error::limit);CHECK(bytes(input)==input_before);}
    auto old=s;
    for(unsigned bad:{0u,1u,2u,99u}){s.policy=static_cast<m::Policy>(bad);no();s=old;}
    s.owned_completed=1;no();s=old;s.last_epoch=1;no();s=old;s.last_owned_ticket=1;no();s=old;
    s.last_epoch=std::numeric_limits<std::uint64_t>::max();no();s=old;
    s.any_reference_seen=true;no();s=old;s.reference_touched_fixed_actor=true;no();s=old;
    s.owned_enemy_retired=true;no();s=old;s.post_death_reference_completed=true;no();s=old;s.death_path=true;no();
}
static void initialization(){
    for(unsigned bad:{0u,1u,2u,99u}){m::State s{};rejected(s,[&]{return m::initialize(s,static_cast<m::Policy>(bad),binding(),{});});}
    for(unsigned i=0;i<4;++i){m::State s{};auto b=binding();
        if(i==0)b.source={};
        if(i==1)b.rules={};
        if(i==2)b.mapping={};
        if(i==3)b.cleanup_trace={};
        rejected(s,[&]{return m::initialize(s,m::Policy::fixed_pair_gm_saber_counter_v1,b,{});});}
    m::State s{};r::RngState rng{};rng.byte_pointer=1;
    rejected(s,[&]{return m::initialize(s,m::Policy::fixed_pair_gm_saber_counter_v1,binding(),rng);});
    s=initial();rejected(s,[&]{return m::initialize(s,m::Policy::fixed_pair_gm_saber_counter_v1,binding(),{});});
}
static void lifecycle_rejections(){
    auto s=initial();const auto src=source();const auto v=live();m::Token t{};
    CHECK(m::begin(s,battle(),&src,&v,t)==m::Error::none);
    p::Packet packet{};const auto pb=bytes(packet);m::Route route=m::Route::reference;
    rejected(s,[&]{return m::barrier(s,t);});rejected(s,[&]{return m::publish(s,t,0,packet);});CHECK(bytes(packet)==pb);
    rejected(s,[&]{return m::commit_enter(s,t,records(s),v.hp);});
    auto wrong=t;wrong.post_death_reference=true;rejected(s,[&]{return m::evasion(s,wrong);});
    wrong=t;wrong.route=m::Route::reference;CHECK(m::hook_route(s,wrong,route)!=m::Error::none&&route==m::Route::reference);
    wrong=t;wrong.admitted_snapshot[0]++;rejected(s,[&]{return m::evasion(s,wrong);});
    wrong=t;wrong.epoch++;rejected(s,[&]{return m::evasion(s,wrong);});
    auto original=s;s.rng.words[0]^=1;rejected(s,[&]{return m::evasion(s,t);});s=original;
    s.contract.generated[0].arithmetic.damage_result++;rejected(s,[&]{return m::evasion(s,t);});s=original;
    issue(s,t);auto actual=records(s),bad=actual;bad.flags[1]&=~1u;
    rejected(s,[&]{return m::commit_enter(s,t,bad,v.hp);});bad=actual;bad.flags[0]|=8;
    rejected(s,[&]{return m::commit_enter(s,t,bad,v.hp);});bad=actual;bad.damage[1]++;
    rejected(s,[&]{return m::commit_enter(s,t,bad,v.hp);});auto hp=v.hp;hp[0]--;
    rejected(s,[&]{return m::commit_enter(s,t,actual,hp);});
    CHECK(m::commit_enter(s,t,actual,v.hp)==m::Error::none);
    auto ct=tail(t);ct.latched_return++;rejected(s,[&]{return m::commit_finish(s,t,actual,s.contract.final_hp,ct);});
    ct=tail(t);ct.original_preserved_frame_verified=false;rejected(s,[&]{return m::commit_finish(s,t,actual,s.contract.final_hp,ct);});
    hp=s.contract.final_hp;hp[1]=0;rejected(s,[&]{return m::commit_finish(s,t,actual,hp,tail(t));});
    CHECK(m::commit_finish(s,t,actual,s.contract.final_hp,tail(t))==m::Error::none);
    const auto bad_witness=[&](auto change){auto w=witness(s);change(w);rejected(s,[&]{return m::complete_cleanup(s,t,w);});};
    bad_witness([](auto& w){w.fixed_pair_alive=false;});bad_witness([](auto& w){w.dead_unit_cleanup_complete=true;});
    bad_witness([](auto& w){w.retired_enemy_preserved=true;});bad_witness([](auto& w){w.disposition=m::DeathDisposition::side0_enemy_removed;});
    bad_witness([](auto& w){w.subdispatcher_restored=false;});bad_witness([](auto& w){w.vm_class6_dispatched=false;});
    bad_witness([](auto& w){w.title_extension_returned=false;});bad_witness([](auto& w){w.normal_script_resumed=false;});
    bad_witness([](auto& w){w.reviewed_trace[0]++;});bad_witness([](auto& w){w.token.epoch++;});
    CHECK(m::complete_cleanup(s,t,witness(s))==m::Error::none);
    m::outcome::Summary out{};const auto before=bytes(out);
    CHECK(!m::outcome::summarize(s,m::outcome::Event::cleanup_completed,m::Route::reference,out));CHECK(bytes(out)==before);
    s.owned_completed=2;CHECK(!m::outcome::summarize(s,m::outcome::Event::cleanup_completed,m::Route::owned,out));CHECK(bytes(out)==before);
}
int main(){initialization();classification();admission_rejections();single_battle_sequences();lifecycle_rejections();
    std::printf("PASS %u one-battle GM saber model checks; synthetic only\n",checks);}
