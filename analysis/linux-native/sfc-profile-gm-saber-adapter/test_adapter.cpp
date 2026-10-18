// Authored synthetic host tests only. The included frozen test contributes its
// unchanged fixture builders and independently runs its existing main suite.
#include "saber_session_adapter.hpp"
#include "../sfc-gm-saber-trial/test_runtime_owner.cpp"
#include <type_traits>

namespace {
namespace a=srw3::profile_saber;
namespace l=srw3::profile_session;
const m::Binding binding{digest(1),digest(2),digest(3),digest(4)};
struct Before {
    l::Phase phase; l::RngState ring;
    std::uint64_t boot,progress,epoch,serial,publications,completed;
    explicit Before(const l::Lifetime& s):phase(s.phase()),ring(s.rng()),boot(s.boot_generation()),progress(s.progress_generation()),
      epoch(s.encounter_epoch()),serial(s.operation_serial()),publications(s.publications()),completed(s.completed_battles()){}
    bool same(const l::Lifetime& s)const{return phase==s.phase()&&l::same_rng(ring,s.rng())&&boot==s.boot_generation()&&progress==s.progress_generation()&&
      epoch==s.encounter_epoch()&&serial==s.operation_serial()&&publications==s.publications()&&completed==s.completed_battles();}
};
template<class F>void reject(a::Adapter& adapter,l::Lifetime& owner,Fixture& f,F fn){
    const Before life(owner);const auto state=bytes(adapter.inspection());const auto ram=f.ram;const auto g=f.g;
    const bool active=adapter.active(),consumed=adapter.consumed();
    const auto result=fn();if(result)std::fprintf(stderr,"unexpected acceptance at test check %u phase %u\n",checks,static_cast<unsigned>(adapter.phase()));
    CHECK(!result);CHECK(life.same(owner)&&bytes(adapter.inspection())==state&&ram==f.ram&&g==f.g);
    CHECK(active==adapter.active()&&consumed==adapter.consumed());
}
void sync(Fixture& f,const a::Adapter& adapter){f.state=adapter.inspection();}
void cleanup_all(Fixture& f,a::Adapter& adapter,l::Lifetime& life){
    const auto outer=adapter.inspection().cleanup.outer_sp;const auto ring=life.rng();
    const auto completed=life.completed_battles();
    auto held=[&]{CHECK(adapter.active()&&life.phase()==l::Phase::battle&&life.completed_battles()==completed&&l::same_rng(ring,life.rng()));};
    f.put(0x8013bf78,0x80011ef1,4);f.g[29]=outer;f.g[31]=0x80069af4;f.g[2]=0x80011ef1;f.g[3]=0x85;f.put(0x8013bf7c,f.g[3],4);
    CHECK(adapter.vm_decoded(f.memory(),f.g.data()));held();
    // The frozen decoder ignores unrelated decodes while waiting. A final-
    // looking opcode here is not a cleanup receipt and cannot release the lease.
    auto bad=f;bad.put(0x8013bf78,0x800173b2,4);bad.g[2]=0x800173b2;bad.g[3]=0x82;bad.put(0x8013bf7c,bad.g[3],4);
    {const Before waiting(life);const auto unchanged=bytes(adapter.inspection());
     CHECK(adapter.vm_decoded(bad.memory(),bad.g.data()));CHECK(waiting.same(life)&&unchanged==bytes(adapter.inspection()));}held();
    f.put(0x8013bf78,0x80011f47,4);f.g[29]=outer-24;f.g[31]=0x8008b74c;f.put(f.g[29]+16,0x80069af4,4);
    CHECK(adapter.scan_enter(f.memory(),f.g.data()));held();f.g[2]=0x6001;
    CHECK(adapter.scan_finish(f.memory(),f.g.data(),f.g[31]));held();
    f.put(0x8013bf78,0x80011f51,4);f.g[29]=outer;f.g[31]=0x80069af4;
    CHECK(adapter.pop_enter(f.memory(),f.g.data()));held();
    f.put(0x8013bf98,6,4);f.put(0x8013bf78,0x80011e8a,4);f.g[2]=0xf000;
    CHECK(adapter.pop_finish(f.memory(),f.g.data(),f.g[31]));held();
    f.put(0x8013bf78,0x80011e8b,4);f.g[2]=0x80011e8b;f.g[3]=0x89;f.put(0x8013bf7c,f.g[3],4);
    CHECK(adapter.vm_decoded(f.memory(),f.g.data()));held();
    f.put(0x8013bf78,0x80011e95,4);CHECK(adapter.pop_enter(f.memory(),f.g.data()));held();
    f.put(0x8013bf98,5,4);f.put(0x8013bf78,0x800173b1,4);f.g[2]=0xf000;
    CHECK(adapter.pop_finish(f.memory(),f.g.data(),f.g[31]));held();
    f.put(0x8013bf78,0x800173b2,4);f.g[2]=0x800173b2;f.g[3]=0x82;f.put(0x8013bf7c,f.g[3],4);
    bad=f;bad.g[2]=0x800173b3;reject(adapter,life,bad,[&]{return adapter.vm_decoded(bad.memory(),bad.g.data());});held();
    CHECK(adapter.vm_decoded(f.memory(),f.g.data()));
    CHECK(!adapter.active()&&adapter.phase()==m::Phase::terminal&&adapter.consumed());
    CHECK(life.phase()==l::Phase::idle&&life.completed_battles()==completed+1&&l::same_rng(ring,life.rng()));
    reject(adapter,life,f,[&]{return adapter.vm_decoded(f.memory(),f.g.data());});
}
void run_shared(){
    static_assert(!std::is_copy_constructible<a::Adapter>::value&&!std::is_move_constructible<a::Adapter>::value);
    l::Lifetime life; a::Adapter adapter(life);Fixture f;
    reject(adapter,life,f,[&]{return adapter.admit(f.memory(),f.g.data(),f.source,binding);});
    l::RngState ring{};for(unsigned i=0;i<64;++i)ring.words[i]=static_cast<std::uint16_t>(777+13*i);
    CHECK(life.initialize_test_once(l::TestBootstrap::explicit_ring_once_v1,ring)==l::Error::none);
    // A preceding synthetic rifle lease shows that saber takes the CURRENT ring;
    // this is a lifecycle test, not a claim of a new mixed native game route.
    l::BattleTicket prior;CHECK(life.begin_battle(l::Profile::rifle_fixture_v3,ring,prior)==l::Error::none);
    auto advanced=ring;advanced.words[31]^=0x2468;advanced.byte_pointer=2;
    CHECK(life.publish_battle(prior,ring,advanced)==l::Error::none);
    CHECK(life.complete_battle(prior,advanced)==l::Error::none);
    Fixture reference(true);reject(adapter,life,reference,[&]{return adapter.admit(reference.memory(),reference.g.data(),reference.source,binding);});
    auto wrong=f;wrong.put(0x8013c0ad,2);reject(adapter,life,wrong,[&]{return adapter.admit(wrong.memory(),wrong.g.data(),wrong.source,binding);});
    wrong=f;wrong.put(bases[1]+30*9+22,899,2);reject(adapter,life,wrong,[&]{return adapter.admit(wrong.memory(),wrong.g.data(),wrong.source,binding);});
    l::CardTicket card;CHECK(life.begin_card(srw3::card_rng::CardOperation::save,card)==l::Error::none);
    reject(adapter,life,f,[&]{return adapter.admit(f.memory(),f.g.data(),f.source,binding);});
    CHECK(life.finish_card(card,true)==l::Error::none);
    CHECK(adapter.admit(f.memory(),f.g.data(),f.source,binding));sync(f,adapter);
    CHECK(l::same_rng(adapter.inspection().model.admission_rng,advanced)&&l::same_rng(life.rng(),advanced));
    CHECK(life.encounter_epoch()==2&&life.publications()==1&&life.completed_battles()==1);
    CHECK(life.begin_card(srw3::card_rng::CardOperation::load,card)==l::Error::phase);
    reject(adapter,life,f,[&]{return adapter.invalidate_progress();});
    // Completion-like callbacks before publication must neither retire nor
    // mutate the saber owner or its unpublished Lifetime lease.
    wrong=f;wrong.at_commit();
    reject(adapter,life,wrong,[&]{return adapter.commit_enter(wrong.memory(),wrong.g.data());});
    reject(adapter,life,f,[&]{return adapter.vm_decoded(f.memory(),f.g.data());});
    CHECK(adapter.active()&&life.phase()==l::Phase::battle&&life.publications()==1&&life.completed_battles()==1);
    a::PendingPublication p0;
    for(unsigned direction=0;direction<2;++direction){
        f.at_e(direction);wrong=f;wrong.put(frame+0x380+20+0x32,0,2);
        reject(adapter,life,wrong,[&]{return adapter.evasion(wrong.memory(),wrong.g.data());});
        CHECK(adapter.evasion(f.memory(),f.g.data()));sync(f,adapter);
        f.at_b(direction);CHECK(adapter.barrier(f.memory(),f.g.data()));sync(f,adapter);f.at_p(direction);
        a::PendingPublication pending;const Before prepared(life);const auto old=bytes(adapter.inspection());
        CHECK(adapter.prepare_publication(f.memory(),f.g.data(),pending));CHECK(prepared.same(life)&&old==bytes(adapter.inspection()));
        CHECK(pending.publication().direction==direction);
        if(direction==0)p0=pending;
        else reject(adapter,life,f,[&]{return adapter.accept_publication(p0);});
        l::Lifetime foreign;CHECK(foreign.initialize_test_once(l::TestBootstrap::explicit_ring_once_v1,advanced)==l::Error::none);
        a::Adapter other(foreign);Fixture other_f;CHECK(other.admit(other_f.memory(),other_f.g.data(),other_f.source,binding));
        reject(other,foreign,other_f,[&]{return other.accept_publication(pending);});
        const auto before=life.rng();CHECK(adapter.check_pending(pending));CHECK(adapter.accept_publication(pending));sync(f,adapter);
        CHECK(life.publications()==2&&life.completed_battles()==1);
        CHECK(l::same_rng(life.rng(),adapter.inspection().model.contract.after));
        if(direction)CHECK(l::same_rng(before,life.rng()));
        else CHECK(!l::same_rng(before,life.rng()));
        reject(adapter,life,f,[&]{return adapter.accept_publication(pending);});
        const auto pub=pending.publication();f.put(pub.result_address,pub.flags,2);f.put(pub.result_address+2,pub.damage,2);f.put(pub.result_address+4,pub.damage,2);
    }
    f.at_commit();CHECK(adapter.commit_enter(f.memory(),f.g.data()));sync(f,adapter);
    f.tail(adapter.inspection().model.contract.final_hp);wrong=f;wrong.put(bases[4]+0x10a+18*7+1,7);
    reject(adapter,life,wrong,[&]{return adapter.commit_finish(wrong.memory(),wrong.g.data(),ra);});
    CHECK(adapter.commit_finish(f.memory(),f.g.data(),ra));sync(f,adapter);
    CHECK(adapter.phase()==m::Phase::awaiting_cleanup&&life.phase()==l::Phase::battle&&life.completed_battles()==1);
    cleanup_all(f,adapter,life);
    CHECK(life.publications()==2&&life.completed_battles()==2&&life.boot_generation()==1);
    Fixture fresh;reject(adapter,life,fresh,[&]{return adapter.admit(fresh.memory(),fresh.g.data(),fresh.source,binding);});
    // Retain the real saber pending capability across completion and into a
    // different profile/epoch. It cannot publish into that following lease.
    const auto subsequent_before=life.rng();l::BattleTicket subsequent;
    CHECK(life.begin_battle(l::Profile::rifle_fixture_v3,subsequent_before,subsequent)==l::Error::none);
    reject(adapter,life,fresh,[&]{return adapter.accept_publication(p0);});
    {const Before held(life);CHECK(life.complete_battle(subsequent,subsequent_before)==l::Error::publication);CHECK(held.same(life));}
    auto subsequent_after=subsequent_before;subsequent_after.words[17]^=0x1357;
    CHECK(life.publish_battle(subsequent,subsequent_before,subsequent_after)==l::Error::none);
    CHECK(life.complete_battle(subsequent,subsequent_after)==l::Error::none);
    CHECK(life.begin_card(srw3::card_rng::CardOperation::load,card)==l::Error::none);
    const auto after=life.rng();CHECK(adapter.invalidate_progress());CHECK(adapter.consumed()&&adapter.phase()==m::Phase::absent);
    CHECK(life.finish_card(card,true)==l::Error::none&&l::same_rng(after,life.rng()));
    reject(adapter,life,fresh,[&]{return adapter.admit(fresh.memory(),fresh.g.data(),fresh.source,binding);});
    // Invalidating an unused capability must not let a later card load create
    // a new initial-role receipt or initialize a new ring.
    a::Adapter unused(life);CHECK(life.begin_card(srw3::card_rng::CardOperation::save,card)==l::Error::none);
    CHECK(unused.invalidate_progress());CHECK(life.finish_card(card,true)==l::Error::none);
    reject(unused,life,fresh,[&]{return unused.admit(fresh.memory(),fresh.g.data(),fresh.source,binding);});
    std::printf("PASS %u shared saber adapter checks; synthetic host only; P0 one publication P1 unchanged\n",checks);
    checks=0;
}
// Run this suite first; the included, unchanged legacy main remains the normal
// entrypoint and runs all its independent baseline regressions afterwards.
struct RunShared {RunShared(){run_shared();}} run_shared_before_main;
}
