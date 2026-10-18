// Synthetic source values and synthetic proof attestations only; no ROM/state.
#include "trial_model.hpp"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <limits>

namespace m=srw3::sfc_owned_lethal_trial;
namespace l=srw3::sfc_lethal_contract;
namespace r=srw3::sfc_resolution;
namespace p=srw3::sfc_owned_packet;
static unsigned checks=0;
#define CHECK(x) do { ++checks; if(!(x)){std::fprintf(stderr,"FAIL %d: %s\n",__LINE__,#x);std::exit(1);} } while(0)
template<class T> static std::array<unsigned char,sizeof(T)> bytes(const T& x){
    std::array<unsigned char,sizeof(T)> b{};std::memcpy(b.data(),&x,sizeof(T));return b;
}
static m::Digest digest(unsigned n){m::Digest d{};d[0]=static_cast<unsigned char>(n);return d;}
static bool same_rng(const r::RngState& a,const r::RngState& b){return a.words==b.words&&a.byte_pointer==b.byte_pointer;}
static m::Binding binding(){return {digest(1),digest(2),digest(3),digest(4)};}
static m::Source source(){
    m::Source s{};s.verified_source=digest(1);s.attributes={0x40,0x120};s.values.tile={100,100};
    for(unsigned i=0;i<2;++i){
        auto& a=s.values.actors[i];a.selected=fixed_exchange::selections[i];
        // Artificial arithmetic, not copied records. The required reaction,
        // limit and identity declarations model the fixed adapter's interface.
        a.grown.pilot={i==0?20u:12u,0,0,i==0?59u:54u,0};
        a.unit={5,i==0?115u:105u};a.weapon={20,i==0?153u:145u};
        a.joint_percent=a.weapon_percent=a.size_percent=100;
        s.values.exchanges[i].core={999999,999999}; // Must never be trusted.
    }
    return s;
}
static m::Battle battle(){
    m::Battle b{};b.actors=m::fixed_actors;b.occupied_rows_verified=b.ordinary_dispatch_verified=true;
    b.entry_sp=0x80100000;b.caller_ra=0x80093528;b.raw_identity=digest(5);return b;
}
static m::Battle other(bool touches=false){
    auto b=battle();b.actors[0]={10,12,30,40};if(!touches)b.actors[1]={11,13,31,41};
    b.raw_identity=digest(6);return b;
}
static m::LiveCapture live(std::uint64_t epoch=1){
    m::LiveCapture v{};v.capture_epoch=epoch;v.hp=v.maximum_hp={800,900};v.morale={100,100};v.en={91,80};
    v.linked_target={255,255};v.gm_ammo=8;v.fixed_fields_verified=true;v.raw_snapshot=digest(7);return v;
}
static m::State initial(unsigned pointer=0,m::Policy policy=m::Policy::explicit_experimental_mixed_reference){
    m::State s{};r::RngState rng{};rng.byte_pointer=pointer;
    CHECK(m::initialize(s,policy,binding(),rng)==m::Error::none);
    CHECK(same_rng(s.rng,rng)&&s.phase==m::Phase::idle);return s;
}
static l::ResultRecords records(const m::State& s){return {s.contract.commit_flags,
    {s.contract.generated[0].arithmetic.damage_result,s.contract.generated[1].arithmetic.damage_result}};}
static m::CommitTail tail(const m::Token& t){return {t.battle.entry_sp,t.battle.caller_ra,t.battle.caller_ra,0x6001,true};}
static m::CleanupWitness witness(const m::State& s){
    m::CleanupWitness w{};w.token=s.active;w.reviewed_trace=s.binding.cleanup_trace;
    w.subdispatcher_restored=w.vm_class6_dispatched=w.title_extension_returned=w.normal_script_resumed=true;
    w.dead_unit_cleanup_complete=s.death_path;
    if(s.death_path){
        if(s.active.route==m::Route::reference)w.disposition=m::DeathDisposition::reference_original_path_complete;
        else {w.fixed_pair_alive=false;w.disposition=s.contract.outcome==l::Outcome::first_kill?
            m::DeathDisposition::side1_allied_event_resolved:m::DeathDisposition::side0_enemy_removed;}
    }
    return w;
}
template<class F> static void rejected(m::State& s,F f){
    const auto before=bytes(s);CHECK(f()!=m::Error::none);CHECK(bytes(s)==before);
}
static void issue(m::State& s,const m::Token& t){
    const auto before=s.rng;const auto after=s.contract.after;
    CHECK(m::evasion(s,t)==m::Error::none);CHECK(m::barrier(s,t)==m::Error::none);
    CHECK(same_rng(s.rng,before));p::Packet packet{};
    CHECK(m::publish(s,t,0,packet)==m::Error::none);
    CHECK(packet.ps1_flags==s.contract.generated[0].ps1_flags&&same_rng(s.rng,after));
    CHECK(m::evasion(s,t)==m::Error::none);CHECK(m::barrier(s,t)==m::Error::none);
    CHECK(m::publish(s,t,1,packet)==m::Error::none);
    CHECK(packet.ps1_flags==s.contract.generated[1].ps1_flags&&same_rng(s.rng,after));
}
static void commit_owned(m::State& s,const m::Token& t){
    const auto actual=records(s);
    CHECK(m::commit_enter(s,t,actual,s.live.hp)==m::Error::none);
    CHECK(m::commit_finish(s,t,actual,s.contract.final_hp,tail(t))==m::Error::none);
    CHECK(s.phase==m::Phase::awaiting_cleanup);
}
static void close_reference(m::State& s,const m::Token& t,bool death=false,bool fixed_alive=true){
    const auto rng=s.rng;const auto ticket=s.last_owned_ticket;const auto count=s.owned_completed;
    l::ResultRecords actual{};if(death)actual.flags[0]=10;
    CHECK(m::commit_enter(s,t,actual,{123,456})==m::Error::none);
    CHECK(m::commit_finish(s,t,actual,{123,death?0u:456u},tail(t))==m::Error::none);
    auto w=witness(s);w.fixed_pair_alive=fixed_alive;
    CHECK(m::complete_cleanup(s,t,w)==m::Error::none);
    CHECK(same_rng(s.rng,rng)&&s.last_owned_ticket==ticket&&s.owned_completed==count);
}
static void two_owned_sequences(){
    for(unsigned pointer=0;pointer<128;pointer+=2)for(bool reference:{false,true}){
        auto s=initial(pointer);const auto src=source();auto v=live();auto b=battle();m::Token t{};
        const auto before=s.rng;
        CHECK(m::begin(s,b,&src,&v,t)==m::Error::none);
        CHECK(t.route==m::Route::owned&&t.owned_ticket==1&&t.epoch==1&&same_rng(s.rng,before));
        CHECK(s.contract.input.attacks[0].core_damage==296&&s.contract.input.attacks[1].core_damage==211);
        const auto first_hp=s.contract.final_hp;
        CHECK((first_hp==std::array<std::uint32_t,2>{378,308}));
        issue(s,t);commit_owned(s,t);
        m::Token unused{};
        rejected(s,[&]{return m::begin(s,b,&src,&v,unused);});
        CHECK(m::complete_cleanup(s,t,witness(s))==m::Error::none);
        CHECK(s.phase==m::Phase::idle&&s.owned_completed==1&&s.last_owned_ticket==1);
        const auto first_after=s.rng;
        CHECK(first_after.byte_pointer==((pointer+8)&126u));
        if(reference){
            m::Token ref{};CHECK(m::begin(s,other(true),nullptr,nullptr,ref)==m::Error::none);
            CHECK(ref.route==m::Route::reference&&ref.epoch==2&&ref.owned_ticket==1);
            m::Route route=m::Route::none;CHECK(m::hook_route(s,ref,route)==m::Error::none&&route==m::Route::reference);
            rejected(s,[&]{return m::evasion(s,ref);});
            close_reference(s,ref);
            CHECK(s.any_reference_seen&&s.reference_touched_fixed_actor);
            CHECK(same_rng(s.rng,first_after));
        }
        v.capture_epoch=s.last_epoch+1;v.hp=first_hp;v.morale={101,101};v.gm_ammo=7;v.raw_snapshot=digest(8);
        const auto source_before=bytes(src);
        const auto live_before=bytes(v);
        CHECK(m::begin(s,b,&src,&v,t)==m::Error::none);
        CHECK(bytes(src)==source_before&&bytes(v)==live_before);
        CHECK(t.owned_ticket==2&&s.contract.input.attacks[0].core_damage==298&&s.contract.input.attacks[1].core_damage==213);
        CHECK(s.contract.outcome==l::Outcome::first_kill);
        CHECK(s.contract.generated[0].ps1_flags==15&&s.contract.generated[1].ps1_flags==14&&s.contract.commit_flags[1]==6);
        CHECK(s.contract.final_hp[0]==378&&s.contract.final_hp[1]==0);
        CHECK(same_rng(s.contract.before,first_after));
        issue(s,t);commit_owned(s,t);
        auto wrong=witness(s);wrong.disposition=m::DeathDisposition::side0_enemy_removed;
        rejected(s,[&]{return m::complete_cleanup(s,t,wrong);});
        CHECK(m::complete_cleanup(s,t,witness(s))==m::Error::none);
        CHECK(s.phase==m::Phase::terminal&&s.terminal==m::Terminal::owned_death&&s.owned_completed==2);
        CHECK(s.rng.byte_pointer==((pointer+16)&126u));
        rejected(s,[&]{return m::begin(s,other(),nullptr,nullptr,unused);});
        rejected(s,[&]{return m::complete_cleanup(s,t,wrong);});
    }
}
static void classification_tests(){
    auto b=battle();m::Route route=m::Route::none;
    CHECK(m::classify(b,route)==m::Error::none&&route==m::Route::owned);
    CHECK(m::classify(other(),route)==m::Error::none&&route==m::Route::reference);
    for(unsigned i=0;i<2;++i){
        b=battle();b.actors[i].row++;route=m::Route::owned;
        CHECK(m::classify(b,route)==m::Error::target_mapping&&route==m::Route::owned);
        b=battle();b.actors[i].robot++;CHECK(m::classify(b,route)==m::Error::target_mapping);
        b=battle();b.actors[i].pilot++;CHECK(m::classify(b,route)==m::Error::target_mapping);
        b=battle();b.actors[i].slot=10+i;CHECK(m::classify(b,route)==m::Error::target_mapping);
        b=other();b.actors[i].slot=256;CHECK(m::classify(b,route)==m::Error::identity);
        b=other();b.actors[i].row=256;CHECK(m::classify(b,route)==m::Error::identity);
        b=other();b.actors[i].robot=65536;CHECK(m::classify(b,route)==m::Error::identity);
    }
    b=battle();std::swap(b.actors[0],b.actors[1]);CHECK(m::classify(b,route)==m::Error::reversed_pair);
    b=battle();b.occupied_rows_verified=false;CHECK(m::classify(b,route)==m::Error::identity);
    b=battle();b.ordinary_dispatch_verified=false;CHECK(m::classify(b,route)==m::Error::identity);
    b=battle();b.caller_ra++;CHECK(m::classify(b,route)==m::Error::identity);
    b=battle();b.entry_sp++;CHECK(m::classify(b,route)==m::Error::identity);
    b=battle();b.raw_identity={};CHECK(m::classify(b,route)==m::Error::identity);
    b=other();b.actors[1].row=b.actors[0].row;CHECK(m::classify(b,route)==m::Error::identity);
}
static void admission_tests(){
    auto src=source();auto v=live();auto b=battle();auto s=initial();m::Token t{};
    auto bad=v;bad.hp[1]--;rejected(s,[&]{return m::begin(s,b,&src,&bad,t);});
    CHECK(!s.any_reference_seen&&s.last_epoch==0&&s.last_owned_ticket==0&&t.route==m::Route::none);
    bad=v;bad.fixed_fields_verified=false;rejected(s,[&]{return m::begin(s,b,&src,&bad,t);});
    bad=v;bad.capture_epoch=2;rejected(s,[&]{return m::begin(s,b,&src,&bad,t);});
    bad=v;bad.gm_ammo=7;rejected(s,[&]{return m::begin(s,b,&src,&bad,t);});
    bad=v;bad.morale[1]=101;rejected(s,[&]{return m::begin(s,b,&src,&bad,t);});
    auto invalid=src;invalid.values.actors[0].selected.ps1_weapon++;rejected(s,[&]{return m::begin(s,b,&invalid,&v,t);});
    auto moved=b;moved.actors[0].slot=10;rejected(s,[&]{return m::begin(s,moved,nullptr,nullptr,t);});
    CHECK(!s.any_reference_seen&&s.last_epoch==0&&t.route==m::Route::none);
    invalid=src;invalid.verified_source=digest(99);rejected(s,[&]{return m::begin(s,b,&invalid,&v,t);});
    invalid=src;invalid.values.actors[1].weapon.power_tens=256;rejected(s,[&]{return m::begin(s,b,&invalid,&v,t);});
    invalid=src;invalid.values.actors[0].grown.pilot.attack=255;rejected(s,[&]{return m::begin(s,b,&invalid,&v,t);});
    for(unsigned i=0;i<2;++i){
        l::Input output{};const auto unchanged=bytes(output);
        for(unsigned hp:{0u,65536u}){bad=v;bad.hp[i]=hp;CHECK(m::prepare_owned(src,bad,2,output)==m::Error::live_domain);CHECK(bytes(output)==unchanged);}
        for(unsigned morale:{99u,103u,65536u}){bad=v;bad.morale[i]=morale;CHECK(m::prepare_owned(src,bad,2,output)==m::Error::live_domain);}
        for(unsigned flags:{2u,4u,256u}){bad=v;bad.map_flags[i]=flags;CHECK(m::prepare_owned(src,bad,2,output)==m::Error::live_domain);}
        bad=v;bad.linked_target[i]=511;CHECK(m::prepare_owned(src,bad,2,output)==m::Error::live_domain);
        bad=v;bad.maximum_hp[i]++;CHECK(m::prepare_owned(src,bad,2,output)==m::Error::live_domain);
        bad=v;bad.en[i]--;CHECK(m::prepare_owned(src,bad,2,output)==m::Error::live_domain);
    }
    l::Input out{};
    bad=v;bad.en={96,80};CHECK(m::prepare_owned(src,bad,1,out)==m::Error::live_domain);
    CHECK(m::prepare_owned(src,bad,2,out)==m::Error::none);
    for(unsigned en:{0u,90u,92u,95u,97u,100u,101u}){
        bad=v;bad.en[0]=en;CHECK(m::prepare_owned(src,bad,2,out)==m::Error::live_domain);
    }
    for(unsigned ammo:{0u,9u,256u}){bad=v;bad.gm_ammo=ammo;CHECK(m::prepare_owned(src,bad,2,out)==m::Error::live_domain);}
    CHECK(m::prepare_owned(src,v,0,out)==m::Error::limit);CHECK(m::prepare_owned(src,v,3,out)==m::Error::limit);
    // A genuinely unrelated route is selected before any target-only eligibility.
    CHECK(m::begin(s,other(),nullptr,nullptr,t)==m::Error::none&&t.route==m::Route::reference);
    close_reference(s,t);CHECK(s.phase==m::Phase::idle&&s.last_owned_ticket==0);
}
static void lifecycle_rejections(){
    auto s=initial();const auto src=source();auto v=live();auto b=battle();m::Token t{};
    CHECK(m::begin(s,b,&src,&v,t)==m::Error::none);
    auto stale=t;stale.epoch++;rejected(s,[&]{return m::evasion(s,stale);});
    stale=t;stale.route=m::Route::reference;rejected(s,[&]{return m::evasion(s,stale);});
    stale=t;stale.admitted_snapshot[0]^=1;rejected(s,[&]{return m::evasion(s,stale);});
    m::Token replacement{};rejected(s,[&]{return m::begin(s,other(),nullptr,nullptr,replacement);});
    p::Packet out{};const auto untouched=bytes(out);
    rejected(s,[&]{return m::publish(s,t,0,out);});CHECK(bytes(out)==untouched);
    rejected(s,[&]{return m::barrier(s,t);});
    rejected(s,[&]{return m::commit_enter(s,t,records(s),v.hp);});
    CHECK(m::evasion(s,t)==m::Error::none);rejected(s,[&]{return m::evasion(s,t);});
    CHECK(m::barrier(s,t)==m::Error::none);rejected(s,[&]{return m::publish(s,t,1,out);});
    CHECK(m::publish(s,t,0,out)==m::Error::none);const auto after=s.rng;
    rejected(s,[&]{return m::publish(s,t,0,out);});CHECK(same_rng(s.rng,after));
    CHECK(m::evasion(s,t)==m::Error::none);CHECK(m::barrier(s,t)==m::Error::none);CHECK(m::publish(s,t,1,out)==m::Error::none);
    auto actual=records(s);actual.flags[0]|=0x8000;rejected(s,[&]{return m::commit_enter(s,t,actual,v.hp);});
    actual=records(s);auto hp=v.hp;hp[0]--;rejected(s,[&]{return m::commit_enter(s,t,actual,hp);});
    CHECK(m::commit_enter(s,t,actual,v.hp)==m::Error::none);
    rejected(s,[&]{return m::complete_cleanup(s,t,witness(s));});
    auto proof=tail(t);proof.v0=0;rejected(s,[&]{return m::commit_finish(s,t,actual,s.contract.final_hp,proof);});
    proof=tail(t);proof.original_preserved_frame_verified=false;rejected(s,[&]{return m::commit_finish(s,t,actual,s.contract.final_hp,proof);});
    CHECK(m::commit_finish(s,t,actual,s.contract.final_hp,tail(t))==m::Error::none);
    rejected(s,[&]{return m::commit_finish(s,t,actual,s.contract.final_hp,tail(t));});
    auto w=witness(s);
    w.subdispatcher_restored=false;rejected(s,[&]{return m::complete_cleanup(s,t,w);});
    w=witness(s);w.vm_class6_dispatched=false;rejected(s,[&]{return m::complete_cleanup(s,t,w);});
    w=witness(s);w.title_extension_returned=false;rejected(s,[&]{return m::complete_cleanup(s,t,w);});
    w=witness(s);w.normal_script_resumed=false;rejected(s,[&]{return m::complete_cleanup(s,t,w);});
    w=witness(s);w.reviewed_trace=digest(99);rejected(s,[&]{return m::complete_cleanup(s,t,w);});
    CHECK(m::complete_cleanup(s,t,witness(s))==m::Error::none);
    rejected(s,[&]{return m::evasion(s,t);});
    // Stale epoch cannot claim a fresh second-battle read.
    v.hp={378,308};v.morale={101,101};v.gm_ammo=7;
    rejected(s,[&]{return m::begin(s,b,&src,&v,replacement);});
}
static void corruption_and_reference_death(){
    auto s=initial();auto src=source();auto v=live();m::Token t{};
    CHECK(m::begin(s,battle(),&src,&v,t)==m::Error::none);
    auto broken=s;broken.contract.input.maximum_hp[0]++;
    rejected(broken,[&]{return m::evasion(broken,t);});
    broken=s;broken.rng.words[3]^=1;rejected(broken,[&]{return m::evasion(broken,t);});
    broken=s;broken.live.raw_snapshot[0]^=1;rejected(broken,[&]{return m::evasion(broken,t);});
    auto ref=initial();CHECK(m::begin(ref,other(true),nullptr,nullptr,t)==m::Error::none);
    const auto rng=ref.rng;const auto ticket=ref.last_owned_ticket;
    p::Packet packet{};rejected(ref,[&]{return m::publish(ref,t,0,packet);});
    close_reference(ref,t,true,false);
    CHECK(ref.phase==m::Phase::terminal&&ref.terminal==m::Terminal::fixed_actor_lost_in_reference);
    CHECK(same_rng(ref.rng,rng)&&ref.last_owned_ticket==ticket&&ref.owned_completed==0);
    m::State absent{};auto bad_binding=binding();bad_binding.cleanup_trace={};
    const auto before=bytes(absent);
    CHECK(m::initialize(absent,m::Policy::explicit_experimental_mixed_reference,bad_binding,{})==m::Error::binding);
    CHECK(bytes(absent)==before);
    CHECK(m::initialize(absent,m::Policy::unknown,binding(),{})==m::Error::policy);
}
static void commit_evidence_regressions(){
    auto s=initial();m::Token t{};l::ResultRecords actual{{2,2},{5,7}};
    CHECK(m::begin(s,other(),nullptr,nullptr,t)==m::Error::none);
    rejected(s,[&]{return m::commit_enter(s,t,actual,{0,200});});
    rejected(s,[&]{return m::commit_enter(s,t,actual,{100,65536});});
    auto bad=actual;bad.flags[0]=65536;rejected(s,[&]{return m::commit_enter(s,t,bad,{100,200});});
    bad=actual;bad.damage[1]=65536;rejected(s,[&]{return m::commit_enter(s,t,bad,{100,200});});
    CHECK(m::commit_enter(s,t,actual,{100,200})==m::Error::none);
    bad=actual;bad.flags[0]|=8;rejected(s,[&]{return m::commit_finish(s,t,bad,{100,0},tail(t));});
    bad=actual;bad.damage[1]++;rejected(s,[&]{return m::commit_finish(s,t,bad,{100,200},tail(t));});
    rejected(s,[&]{return m::commit_finish(s,t,actual,{101,200},tail(t));});
    rejected(s,[&]{return m::commit_finish(s,t,actual,{100,65536},tail(t));});
    // A zero endpoint strengthens the required cleanup even without kill8.
    CHECK(m::commit_finish(s,t,actual,{0,200},tail(t))==m::Error::none&&s.death_path);
    auto w=witness(s);w.dead_unit_cleanup_complete=false;
    rejected(s,[&]{return m::complete_cleanup(s,t,w);});
    auto broken=s;broken.death_path=false;
    rejected(broken,[&]{return m::complete_cleanup(broken,t,witness(broken));});
    CHECK(m::complete_cleanup(s,t,witness(s))==m::Error::none);

    // A prior nondeath witness cannot be replayed for the next nondeath token.
    CHECK(m::begin(s,other(),nullptr,nullptr,t)==m::Error::none);
    CHECK(m::commit_enter(s,t,actual,{100,200})==m::Error::none);
    CHECK(m::commit_finish(s,t,actual,{95,193},tail(t))==m::Error::none);
    const auto stale=witness(s);
    CHECK(m::complete_cleanup(s,t,stale)==m::Error::none);
    CHECK(m::begin(s,other(),nullptr,nullptr,t)==m::Error::none);
    CHECK(m::commit_enter(s,t,actual,{100,200})==m::Error::none);
    CHECK(m::commit_finish(s,t,actual,{95,193},tail(t))==m::Error::none);
    rejected(s,[&]{return m::complete_cleanup(s,t,stale);});
    w=witness(s);w.token.battle.raw_identity[0]^=1;
    rejected(s,[&]{return m::complete_cleanup(s,t,w);});
    // Fixed-actor loss reported after normal commit also requires death proof.
    w=witness(s);w.fixed_pair_alive=false;
    rejected(s,[&]{return m::complete_cleanup(s,t,w);});
    w.dead_unit_cleanup_complete=true;w.disposition=m::DeathDisposition::reference_original_path_complete;
    CHECK(m::complete_cleanup(s,t,w)==m::Error::none);
    CHECK(s.terminal==m::Terminal::fixed_actor_lost_in_reference);

    auto fixed=initial();CHECK(m::begin(fixed,other(true),nullptr,nullptr,t)==m::Error::none);
    CHECK(m::commit_enter(fixed,t,actual,{100,200})==m::Error::none);
    CHECK(m::commit_finish(fixed,t,actual,{100,0},tail(t))==m::Error::none);
    w=witness(fixed); // A fixed actor at HP0 cannot be attested alive.
    rejected(fixed,[&]{return m::complete_cleanup(fixed,t,w);});
    w.fixed_pair_alive=false;CHECK(m::complete_cleanup(fixed,t,w)==m::Error::none);

    auto owned=initial();const auto src=source();auto v=live();
    CHECK(m::begin(owned,battle(),&src,&v,t)==m::Error::none);
    const auto next_hp=owned.contract.final_hp;issue(owned,t);commit_owned(owned,t);
    CHECK(m::complete_cleanup(owned,t,witness(owned))==m::Error::none);
    v.capture_epoch=2;v.hp=next_hp;v.morale={101,101};v.gm_ammo=7;v.raw_snapshot=digest(8);
    CHECK(m::begin(owned,battle(),&src,&v,t)==m::Error::none);
    issue(owned,t);commit_owned(owned,t);CHECK(owned.contract.outcome==l::Outcome::first_kill);
    broken=owned;broken.death_path=false;
    rejected(broken,[&]{return m::complete_cleanup(broken,t,witness(broken));});
    w=witness(owned);w.dead_unit_cleanup_complete=false;
    rejected(owned,[&]{return m::complete_cleanup(owned,t,w);});
    CHECK(m::complete_cleanup(owned,t,witness(owned))==m::Error::none);
}

static m::State enemy_counterkill_terminal(m::Policy policy){
    auto s=initial(0,policy);const auto src=source();auto v=live();m::Token t{};
    CHECK(m::begin(s,battle(),&src,&v,t)==m::Error::none);
    CHECK(!t.post_death_reference&&!s.post_death_reference_completed&&!s.owned_enemy_retired);
    issue(s,t);commit_owned(s,t);
    auto w=witness(s);w.retired_enemy_preserved=true;
    rejected(s,[&]{return m::complete_cleanup(s,t,w);});
    CHECK(m::complete_cleanup(s,t,witness(s))==m::Error::none);
    // Synthetic current-HP capture with both actors alive and a lethal counter.
    // It does not claim to reproduce a runtime turn or saved game.
    v.capture_epoch=2;v.hp={1,900};v.morale={101,101};v.gm_ammo=7;v.raw_snapshot=digest(8);
    CHECK(m::begin(s,battle(),&src,&v,t)==m::Error::none);
    CHECK(s.contract.outcome==l::Outcome::counter_kill);
    CHECK(s.contract.final_hp[0]==0&&s.contract.final_hp[1]>0);
    issue(s,t);commit_owned(s,t);
    w=witness(s);CHECK(w.disposition==m::DeathDisposition::side0_enemy_removed);
    CHECK(m::complete_cleanup(s,t,w)==m::Error::none);
    CHECK(s.phase==m::Phase::terminal&&s.terminal==m::Terminal::owned_death);
    CHECK(s.owned_completed==2&&s.last_owned_ticket==2&&!s.post_death_reference_completed&&s.owned_enemy_retired);
    return s;
}
static m::CleanupWitness post_reference_witness(const m::State& s){
    auto w=witness(s);w.fixed_pair_alive=false;w.retired_enemy_preserved=true;return w;
}
static void post_death_reference_tests(){
    constexpr auto opt_in=m::Policy::explicit_experimental_post_enemy_reference_once;
    auto old=enemy_counterkill_terminal(m::Policy::explicit_experimental_mixed_reference);
    m::Token t{};const auto untouched=bytes(t);
    rejected(old,[&]{return m::begin(old,other(),nullptr,nullptr,t);});
    CHECK(bytes(t)==untouched);
    const auto terminal=enemy_counterkill_terminal(opt_in);
    for(bool touches_survivor:{false,true}){
        auto s=terminal;const auto rng=s.rng;const auto ticket=s.last_owned_ticket;
        const auto count=s.owned_completed;const auto epoch=s.last_epoch;
        CHECK(m::begin(s,other(touches_survivor),nullptr,nullptr,t)==m::Error::none);
        CHECK(t.post_death_reference&&t.route==m::Route::reference&&t.epoch==epoch+1);
        CHECK(s.terminal==m::Terminal::owned_death&&!s.post_death_reference_completed&&s.owned_enemy_retired);
        CHECK(t.owned_ticket==ticket&&s.last_owned_ticket==ticket&&s.owned_completed==count);
        CHECK(same_rng(s.rng,rng)&&same_rng(s.admission_rng,rng));
        m::Route route=m::Route::none;
        CHECK(m::hook_route(s,t,route)==m::Error::none&&route==m::Route::reference);
        auto stale=t;stale.post_death_reference=false;
        CHECK(!m::equal(t,stale));
        CHECK(m::hook_route(s,stale,route)==m::Error::token);
        m::Token replacement{};rejected(s,[&]{return m::begin(s,other(),nullptr,nullptr,replacement);});
        rejected(s,[&]{return m::evasion(s,t);});
        rejected(s,[&]{return m::barrier(s,t);});
        p::Packet packet{};const auto packet_before=bytes(packet);
        rejected(s,[&]{return m::publish(s,t,0,packet);});CHECK(bytes(packet)==packet_before);
        for(unsigned i=0;i<2;++i){
            l::ResultRecords kill{};kill.flags[i]=8;
            rejected(s,[&]{return m::commit_enter(s,t,kill,{100,200});});
            std::array<std::uint32_t,2> zero_hp{100,200};zero_hp[i]=0;
            rejected(s,[&]{return m::commit_enter(s,t,{},zero_hp);});
        }
        const l::ResultRecords actual{{2,2},{5,7}};
        CHECK(m::commit_enter(s,t,actual,{100,200})==m::Error::none);
        CHECK(!s.death_path&&s.terminal==m::Terminal::owned_death);
        for(unsigned i=0;i<2;++i){
            auto kill=actual;kill.flags[i]|=8;
            rejected(s,[&]{return m::commit_finish(s,t,kill,{95,193},tail(t));});
            std::array<std::uint32_t,2> zero_hp{95,193};zero_hp[i]=0;
            rejected(s,[&]{return m::commit_finish(s,t,actual,zero_hp,tail(t));});
        }
        CHECK(m::commit_finish(s,t,actual,{95,193},tail(t))==m::Error::none);
        CHECK(!s.death_path&&s.terminal==m::Terminal::owned_death);
        auto w=post_reference_witness(s);
        w.retired_enemy_preserved=false;rejected(s,[&]{return m::complete_cleanup(s,t,w);});
        w=post_reference_witness(s);w.fixed_pair_alive=true;rejected(s,[&]{return m::complete_cleanup(s,t,w);});
        for(auto disposition:{m::DeathDisposition::side0_enemy_removed,
                             m::DeathDisposition::side1_allied_event_resolved,
                             m::DeathDisposition::reference_original_path_complete}){
            w=post_reference_witness(s);w.disposition=disposition;
            rejected(s,[&]{return m::complete_cleanup(s,t,w);});
        }
        w=post_reference_witness(s);w.subdispatcher_restored=false;rejected(s,[&]{return m::complete_cleanup(s,t,w);});
        w=post_reference_witness(s);w.vm_class6_dispatched=false;rejected(s,[&]{return m::complete_cleanup(s,t,w);});
        w=post_reference_witness(s);w.title_extension_returned=false;rejected(s,[&]{return m::complete_cleanup(s,t,w);});
        w=post_reference_witness(s);w.normal_script_resumed=false;rejected(s,[&]{return m::complete_cleanup(s,t,w);});
        w=post_reference_witness(s);w.reviewed_trace=digest(99);rejected(s,[&]{return m::complete_cleanup(s,t,w);});
        w=post_reference_witness(s);w.token.post_death_reference=false;rejected(s,[&]{return m::complete_cleanup(s,t,w);});
        w=post_reference_witness(s);w.token.epoch--;rejected(s,[&]{return m::complete_cleanup(s,t,w);});
        auto broken=s;broken.death_path=true;
        rejected(broken,[&]{return m::complete_cleanup(broken,t,post_reference_witness(broken));});
        broken=s;broken.commit_finished_hp[0]=0;broken.death_path=true;
        w=post_reference_witness(broken);w.dead_unit_cleanup_complete=true;
        w.disposition=m::DeathDisposition::reference_original_path_complete;
        rejected(broken,[&]{return m::complete_cleanup(broken,t,w);});
        broken=s;broken.commit_records.flags[1]|=8;broken.death_path=true;
        w=post_reference_witness(broken);w.dead_unit_cleanup_complete=true;
        w.disposition=m::DeathDisposition::reference_original_path_complete;
        rejected(broken,[&]{return m::complete_cleanup(broken,t,w);});
        CHECK(m::complete_cleanup(s,t,post_reference_witness(s))==m::Error::none);
        CHECK(s.phase==m::Phase::terminal&&s.terminal==m::Terminal::owned_death);
        CHECK(s.post_death_reference_completed&&s.owned_enemy_retired&&s.active.route==m::Route::none&&!s.active.post_death_reference);
        CHECK(same_rng(s.rng,rng)&&s.last_owned_ticket==ticket&&s.owned_completed==count&&s.last_epoch==epoch+1);
        CHECK(s.any_reference_seen&&s.reference_touched_fixed_actor==touches_survivor);
        rejected(s,[&]{return m::begin(s,other(),nullptr,nullptr,replacement);});
        rejected(s,[&]{return m::begin(s,battle(),nullptr,nullptr,replacement);});
        rejected(s,[&]{return m::complete_cleanup(s,t,w);});
    }
    // Terminal admission still performs the real classifier and rejects any
    // attempt to reuse the dead enemy's exact identity, slot, or occupied row.
    auto s=terminal;
    CHECK(m::begin(s,battle(),nullptr,nullptr,t)==m::Error::wrong_route);
    CHECK(bytes(s)==bytes(terminal));
    for(unsigned side=0;side<2;++side){
        auto b=other();b.actors[side]=m::fixed_actors[0];
        m::Route route=m::Route::none;
        CHECK(m::classify(b,route)==m::Error::none&&route==m::Route::reference);
        rejected(s,[&]{return m::begin(s,b,nullptr,nullptr,t);});
        b=other();b.actors[side].slot=m::fixed_actors[0].slot;
        rejected(s,[&]{return m::begin(s,b,nullptr,nullptr,t);});
        b=other();b.actors[side].row=m::fixed_actors[0].row;
        rejected(s,[&]{return m::begin(s,b,nullptr,nullptr,t);});
    }
    auto b=battle();std::swap(b.actors[0],b.actors[1]);
    CHECK(m::begin(s,b,nullptr,nullptr,t)==m::Error::reversed_pair);
    b=other();b.ordinary_dispatch_verified=false;
    CHECK(m::begin(s,b,nullptr,nullptr,t)==m::Error::identity);
    b=other();b.actors[1].pilot=65536;
    CHECK(m::begin(s,b,nullptr,nullptr,t)==m::Error::identity);
    for(auto reason:{m::Terminal::none,m::Terminal::two_owned_complete,m::Terminal::fixed_actor_lost_in_reference}){
        auto invalid=terminal;invalid.terminal=reason;
        rejected(invalid,[&]{return m::begin(invalid,other(),nullptr,nullptr,t);});
    }
    auto invalid=terminal;invalid.owned_completed=0;
    rejected(invalid,[&]{return m::begin(invalid,other(),nullptr,nullptr,t);});
    invalid=terminal;invalid.post_death_reference_completed=true;
    rejected(invalid,[&]{return m::begin(invalid,other(),nullptr,nullptr,t);});
    invalid=terminal;invalid.owned_enemy_retired=false;
    rejected(invalid,[&]{return m::begin(invalid,other(),nullptr,nullptr,t);});
    invalid=terminal;invalid.last_epoch=std::numeric_limits<std::uint64_t>::max();
    CHECK(m::begin(invalid,other(),nullptr,nullptr,t)==m::Error::overflow);

    // Opt-in must remain present through the active token's entire lifecycle.
    s=terminal;CHECK(m::begin(s,other(),nullptr,nullptr,t)==m::Error::none);
    invalid=s;invalid.policy=m::Policy::explicit_experimental_mixed_reference;
    rejected(invalid,[&]{return m::commit_enter(invalid,t,{}, {100,200});});
    invalid=s;invalid.terminal=m::Terminal::none;
    rejected(invalid,[&]{return m::commit_enter(invalid,t,{}, {100,200});});
    invalid=s;invalid.post_death_reference_completed=true;
    rejected(invalid,[&]{return m::commit_enter(invalid,t,{}, {100,200});});
    invalid=s;invalid.owned_enemy_retired=false;
    rejected(invalid,[&]{return m::commit_enter(invalid,t,{}, {100,200});});
    invalid=s;invalid.owned_completed=0;
    rejected(invalid,[&]{return m::commit_enter(invalid,t,{}, {100,200});});
    invalid=s;invalid.rng.words[0]^=1;
    rejected(invalid,[&]{return m::commit_enter(invalid,t,{}, {100,200});});
    invalid=s;invalid.active.post_death_reference=false;auto unmarked=t;unmarked.post_death_reference=false;
    rejected(invalid,[&]{return m::commit_enter(invalid,unmarked,{}, {100,200});});
    invalid=s;invalid.active.route=m::Route::owned;auto wrong_route=t;wrong_route.route=m::Route::owned;
    rejected(invalid,[&]{return m::commit_enter(invalid,wrong_route,{}, {100,200});});

    // Allied first-kill cleanup is terminal even under the opt-in profile.
    auto allied_death=initial(0,opt_in);const auto src=source();auto v=live();
    CHECK(m::begin(allied_death,battle(),&src,&v,t)==m::Error::none);
    const auto next_hp=allied_death.contract.final_hp;
    issue(allied_death,t);commit_owned(allied_death,t);
    CHECK(m::complete_cleanup(allied_death,t,witness(allied_death))==m::Error::none);
    CHECK(!allied_death.owned_enemy_retired);
    v.capture_epoch=2;v.hp=next_hp;v.morale={101,101};v.gm_ammo=7;v.raw_snapshot=digest(8);
    CHECK(m::begin(allied_death,battle(),&src,&v,t)==m::Error::none);
    CHECK(allied_death.contract.outcome==l::Outcome::first_kill);
    issue(allied_death,t);commit_owned(allied_death,t);
    CHECK(m::complete_cleanup(allied_death,t,witness(allied_death))==m::Error::none);
    CHECK(allied_death.terminal==m::Terminal::owned_death&&!allied_death.owned_enemy_retired);
    rejected(allied_death,[&]{return m::begin(allied_death,other(),nullptr,nullptr,t);});

    // Ordinary references under either profile cannot claim retired-enemy proof.
    for(auto policy:{m::Policy::explicit_experimental_mixed_reference,opt_in}){
        auto ordinary=initial(0,policy);CHECK(m::begin(ordinary,other(),nullptr,nullptr,t)==m::Error::none);
        CHECK(!t.post_death_reference&&ordinary.terminal==m::Terminal::none);
        CHECK(m::commit_enter(ordinary,t,{}, {100,200})==m::Error::none);
        CHECK(m::commit_finish(ordinary,t,{}, {100,200},tail(t))==m::Error::none);
        auto w=witness(ordinary);w.retired_enemy_preserved=true;
        rejected(ordinary,[&]{return m::complete_cleanup(ordinary,t,w);});
        CHECK(m::complete_cleanup(ordinary,t,witness(ordinary))==m::Error::none);
        CHECK(ordinary.phase==m::Phase::idle&&!ordinary.post_death_reference_completed);
    }
}

int main(){
    two_owned_sequences();classification_tests();admission_tests();lifecycle_rejections();corruption_and_reference_death();
    commit_evidence_regressions();post_death_reference_tests();
    std::printf("PASS %u isolated trial-model checks; synthetic cleanup witnesses; no game execution\n",checks);
}
