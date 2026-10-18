// Authored synthetic host fixtures only. This executable deliberately replaces
// saber_source::verify at link time. It cannot authenticate or test real inputs.
// Production sources have no bypass, injection callback or test constructor.
#ifndef SRW_SABER_ENDPOINT_STUB_TEST
#error This source is exclusively the separately linked synthetic test target.
#endif
#include "saber_endpoint.hpp"
#include "../sfc-gm-saber-trial/test_runtime_owner.cpp"
#include <algorithm>
#include <stdexcept>
#include <type_traits>
namespace n=srw3::profile_saber_neutral;
namespace l=srw3::profile_session;
namespace {
std::vector<std::uint8_t> accepted_rom{0x53,0x59,0x4e,0x54,0x48};
std::vector<std::uint8_t> accepted_boot;
o::Source accepted_source;
unsigned verify_calls=0;
void initialize_fixture(Fixture& f){
    // The legacy fixture fills this original opcode when commit begins. Pin
    // its authored value before source setup so static checks never need edits.
    f.put(0x80011eee,0x0589,2);
}
void setup_authenticator(){
    Fixture f;initialize_fixture(f);
    accepted_source=f.source;
    accepted_boot.assign(saber_source::boot_size,0);
    std::copy_n(f.ram.begin()+0x10000,accepted_boot.size()-0x800,accepted_boot.begin()+0x800);
    std::copy_n(f.ram.begin()+0x15dd00,0xf4,accepted_boot.begin()+0x12cbcc);
}
struct Before {
    l::Phase phase; l::RngState rng;
    std::uint64_t boot,progress,epoch,serial,publications,completed;
    explicit Before(const l::Lifetime& owner):phase(owner.phase()),rng(owner.rng()),
        boot(owner.boot_generation()),progress(owner.progress_generation()),epoch(owner.encounter_epoch()),
        serial(owner.operation_serial()),publications(owner.publications()),completed(owner.completed_battles()){}
    bool same(const l::Lifetime& owner)const{return phase==owner.phase()&&l::same_rng(rng,owner.rng())&&
        boot==owner.boot_generation()&&progress==owner.progress_generation()&&epoch==owner.encounter_epoch()&&
        serial==owner.operation_serial()&&publications==owner.publications()&&completed==owner.completed_battles();}
};
template<class F>void reject(n::Endpoint& endpoint,l::Lifetime& life,Fixture& fixture,F function){
    const Before before(life);const auto state=bytes(endpoint.inspection());
    const auto ram=fixture.ram;const auto registers=fixture.g;
    const bool ready=endpoint.source_ready(),active=endpoint.active(),consumed=endpoint.consumed();
    CHECK(!function());CHECK(before.same(life)&&state==bytes(endpoint.inspection()));
    CHECK(ram==fixture.ram&&registers==fixture.g);
    CHECK(ready==endpoint.source_ready()&&active==endpoint.active()&&consumed==endpoint.consumed());
}
void bootstrap(l::Lifetime& life,n::Endpoint& endpoint,n::InitialEpochCapability& capability){
    CHECK(endpoint.prepare_source(accepted_rom,accepted_boot));
    l::RngState ring{};for(unsigned i=0;i<64;++i)ring.words[i]=static_cast<std::uint16_t>(777+13*i);
    CHECK(life.initialize_test_once(l::TestBootstrap::explicit_ring_once_v1,ring)==l::Error::none);
    CHECK(endpoint.arm_initial_epoch(capability));
    CHECK(life.boot_generation()==1&&life.progress_generation()==1&&life.operation_serial()==0);
}
void sync(Fixture& fixture,const n::Endpoint& endpoint){fixture.state=endpoint.inspection();}
void cleanup(Fixture& f,n::Endpoint& endpoint,l::Lifetime& life){
    const auto outer=endpoint.inspection().cleanup.outer_sp;const auto ring=life.rng();
    auto held=[&]{CHECK(endpoint.waiting()&&endpoint.active()&&life.phase()==l::Phase::battle&&
        life.completed_battles()==0&&l::same_rng(ring,life.rng()));};
    f.put(0x8013bf78,0x80011ef1,4);f.g[29]=outer;f.g[31]=0x80069af4;f.g[2]=0x80011ef1;f.g[3]=0x85;f.put(0x8013bf7c,f.g[3],4);
    CHECK(endpoint.vm_decoded(f.memory(),f.g.data()));held();
    auto early=f;early.put(0x8013bf78,0x800173b2,4);early.g[2]=0x800173b2;early.g[3]=0x82;early.put(0x8013bf7c,early.g[3],4);
    {const Before before(life);const auto state=bytes(endpoint.inspection());
        CHECK(endpoint.vm_decoded(early.memory(),early.g.data()));CHECK(before.same(life)&&state==bytes(endpoint.inspection()));}held();
    f.put(0x8013bf78,0x80011f47,4);f.g[29]=outer-24;f.g[31]=0x8008b74c;f.put(f.g[29]+16,0x80069af4,4);
    CHECK(endpoint.scan_enter(f.memory(),f.g.data()));held();f.g[2]=0x6001;
    auto wrong=f;wrong.g[2]=0;
    reject(endpoint,life,wrong,[&]{return endpoint.scan_finish(wrong.memory(),wrong.g.data(),wrong.g[31]);});held();
    CHECK(endpoint.scan_finish(f.memory(),f.g.data(),f.g[31]));held();
    f.put(0x8013bf78,0x80011f51,4);f.g[29]=outer;f.g[31]=0x80069af4;
    CHECK(endpoint.pop_enter(f.memory(),f.g.data()));held();
    f.put(0x8013bf98,6,4);f.put(0x8013bf78,0x80011e8a,4);f.g[2]=0xf000;
    CHECK(endpoint.pop_finish(f.memory(),f.g.data(),f.g[31]));held();
    f.put(0x8013bf78,0x80011e8b,4);f.g[2]=0x80011e8b;f.g[3]=0x89;f.put(0x8013bf7c,f.g[3],4);
    CHECK(endpoint.vm_decoded(f.memory(),f.g.data()));held();
    f.put(0x8013bf78,0x80011e95,4);CHECK(endpoint.pop_enter(f.memory(),f.g.data()));held();
    f.put(0x8013bf98,5,4);f.put(0x8013bf78,0x800173b1,4);f.g[2]=0xf000;
    CHECK(endpoint.pop_finish(f.memory(),f.g.data(),f.g[31]));held();
    f.put(0x8013bf78,0x800173b2,4);f.g[2]=0x800173b2;f.g[3]=0x82;f.put(0x8013bf7c,f.g[3],4);
    wrong=f;wrong.g[2]=0x800173b3;
    reject(endpoint,life,wrong,[&]{return endpoint.vm_decoded(wrong.memory(),wrong.g.data());});held();
    CHECK(endpoint.vm_decoded(f.memory(),f.g.data()));
    CHECK(endpoint.phase()==m::Phase::terminal&&!endpoint.active()&&endpoint.consumed());
    CHECK(life.phase()==l::Phase::idle&&life.completed_battles()==1&&life.publications()==1&&l::same_rng(ring,life.rng()));
    reject(endpoint,life,f,[&]{return endpoint.vm_decoded(f.memory(),f.g.data());});
}
void full_sequence(){
    l::Lifetime life;n::Endpoint endpoint(life);n::InitialEpochCapability capability;Fixture f;initialize_fixture(f);
    bootstrap(life,endpoint,capability);
    CHECK(endpoint.verify_static(f.memory()));
    n::InitialEpochCapability empty;
    reject(endpoint,life,f,[&]{return endpoint.admit(f.memory(),f.g.data(),empty);});
    auto bad=f;bad.put(0x80030616,1);
    reject(endpoint,life,bad,[&]{return endpoint.admit(bad.memory(),bad.g.data(),capability);});
    bad=f;bad.put(bases[1]+30*9+22,899,2);
    reject(endpoint,life,bad,[&]{return endpoint.admit(bad.memory(),bad.g.data(),capability);});
    Fixture reference(true);initialize_fixture(reference);
    reject(endpoint,life,reference,[&]{return endpoint.admit(reference.memory(),reference.g.data(),capability);});
    const auto admitted_ring=life.rng();CHECK(endpoint.admit(f.memory(),f.g.data(),capability));sync(f,endpoint);
    CHECK(endpoint.active()&&endpoint.consumed()&&life.encounter_epoch()==1&&life.publications()==0);
    CHECK(l::same_rng(life.rng(),admitted_ring));
    reject(endpoint,life,f,[&]{return endpoint.admit(f.memory(),f.g.data(),capability);});
    reject(endpoint,life,f,[&]{return endpoint.invalidate_progress();});
    reject(endpoint,life,f,[&]{return endpoint.vm_decoded(f.memory(),f.g.data());});
    bad=f;bad.at_commit();reject(endpoint,life,bad,[&]{return endpoint.commit_enter(bad.memory(),bad.g.data());});
    n::PendingPublication p0;
    for(unsigned direction=0;direction<2;++direction){
        f.at_e(direction);CHECK(endpoint.evasion(f.memory(),f.g.data()));sync(f,endpoint);
        f.at_b(direction);CHECK(endpoint.barrier(f.memory(),f.g.data()));sync(f,endpoint);f.at_p(direction);
        n::PendingPublication before_barrier;const Before before(life);const auto state=bytes(endpoint.inspection());
        CHECK(endpoint.prepare_publication(f.memory(),f.g.data(),before_barrier));
        CHECK(before.same(life)&&state==bytes(endpoint.inspection()));
        bad=f;bad.put(results[direction],0,2);
        n::PendingPublication rejected_pending=before_barrier;const auto old_pending=bytes(rejected_pending);
        reject(endpoint,life,bad,[&]{return endpoint.prepare_publication(bad.memory(),bad.g.data(),rejected_pending);});
        CHECK(old_pending==bytes(rejected_pending));
        // The native host must invoke its real original store-cycle barrier and
        // backend proof here, then discard the pre-barrier proposal. This pure
        // test only verifies the second read/proposal and acceptance protocol.
        n::PendingPublication pending;CHECK(endpoint.prepare_publication(f.memory(),f.g.data(),pending));
        CHECK(pending.publication().direction==direction);
        if(direction==0)p0=pending;else reject(endpoint,life,f,[&]{return endpoint.accept_publication(p0);});
        l::Lifetime other_life;n::Endpoint other(other_life);n::InitialEpochCapability other_capability;
        bootstrap(other_life,other,other_capability);Fixture other_f;initialize_fixture(other_f);
        reject(other,other_life,other_f,[&]{return other.admit(other_f.memory(),other_f.g.data(),capability);});
        CHECK(other.admit(other_f.memory(),other_f.g.data(),other_capability));
        reject(other,other_life,other_f,[&]{return other.accept_publication(pending);});
        const auto ring=life.rng();const auto pub=pending.publication();
        CHECK(endpoint.check_pending(pending));f.put(pub.result_address,pub.flags,2);
        CHECK(endpoint.accept_publication(pending));sync(f,endpoint);
        CHECK(life.publications()==1&&life.completed_battles()==0&&(pub.flags&1u)==1u);
        CHECK(l::same_rng(life.rng(),endpoint.inspection().model.contract.after));
        if(direction)CHECK(l::same_rng(ring,life.rng()));else CHECK(!l::same_rng(ring,life.rng()));
        reject(endpoint,life,f,[&]{return endpoint.accept_publication(pending);});
        // Stand in only for unchanged original stores that follow the hook.
        f.put(pub.result_address+2,pub.damage,2);f.put(pub.result_address+4,pub.damage,2);
    }
    f.at_commit();CHECK(endpoint.commit_enter(f.memory(),f.g.data()));sync(f,endpoint);
    f.tail(endpoint.inspection().model.contract.final_hp);
    bad=f;bad.put(bases[4]+0x10a+18*7+1,7);
    reject(endpoint,life,bad,[&]{return endpoint.commit_finish(bad.memory(),bad.g.data(),ra);});
    CHECK(endpoint.commit_finish(f.memory(),f.g.data(),ra));sync(f,endpoint);
    CHECK(endpoint.waiting()&&life.phase()==l::Phase::battle&&life.completed_battles()==0);
    cleanup(f,endpoint,life);
    Fixture fresh;initialize_fixture(fresh);
    reject(endpoint,life,fresh,[&]{return endpoint.admit(fresh.memory(),fresh.g.data(),capability);});
    l::CardTicket card;CHECK(life.begin_card(srw3::card_rng::CardOperation::save,card)==l::Error::none);
    const auto final_ring=life.rng();CHECK(endpoint.invalidate_progress());
    CHECK(endpoint.phase()==m::Phase::absent&&endpoint.consumed()&&endpoint.source_ready());
    CHECK(life.finish_card(card,true)==l::Error::none&&l::same_rng(final_ring,life.rng()));
    reject(endpoint,life,fresh,[&]{return endpoint.admit(fresh.memory(),fresh.g.data(),capability);});
    reject(endpoint,life,fresh,[&]{return endpoint.arm_initial_epoch(empty);});
}
void capability_boundaries(){
    static_assert(!std::is_copy_constructible<n::Endpoint>::value&&!std::is_move_constructible<n::Endpoint>::value);
    for(unsigned scenario=0;scenario<4;++scenario){
        l::Lifetime life;n::Endpoint endpoint(life);n::InitialEpochCapability capability;Fixture f;initialize_fixture(f);
        const auto empty=bytes(capability);
        reject(endpoint,life,f,[&]{return endpoint.arm_initial_epoch(capability);});CHECK(empty==bytes(capability));
        reject(endpoint,life,f,[&]{return endpoint.prepare_source({},accepted_boot);});
        CHECK(!endpoint.source_ready());bootstrap(life,endpoint,capability);
        const auto original=bytes(capability);
        reject(endpoint,life,f,[&]{return endpoint.arm_initial_epoch(capability);});CHECK(original==bytes(capability));
        const auto verified=verify_calls;
        reject(endpoint,life,f,[&]{return endpoint.prepare_source(accepted_rom,accepted_boot);});CHECK(verified==verify_calls);
        l::CardTicket card;
        const auto op=(scenario==0||scenario==3)?srw3::card_rng::CardOperation::save:srw3::card_rng::CardOperation::load;
        CHECK(life.begin_card(op,card)==l::Error::none);
        if(scenario>=2)CHECK(endpoint.invalidate_progress());
        CHECK(life.finish_card(card,scenario!=1)==l::Error::none);
        reject(endpoint,life,f,[&]{return endpoint.admit(f.memory(),f.g.data(),capability);});
        reject(endpoint,life,f,[&]{return endpoint.arm_initial_epoch(capability);});CHECK(original==bytes(capability));
    }
    l::Lifetime initialized;n::Endpoint late(initialized);
    CHECK(initialized.initialize_test_once(l::TestBootstrap::explicit_ring_once_v1,{})==l::Error::none);
    Fixture f;initialize_fixture(f);reject(late,initialized,f,[&]{return late.prepare_source(accepted_rom,accepted_boot);});
}
void static_boundaries(){
    l::Lifetime life;n::Endpoint endpoint(life);n::InitialEpochCapability capability;Fixture f;initialize_fixture(f);
    bootstrap(life,endpoint,capability);
    CHECK(!endpoint.verify_static({nullptr,0x200000}));CHECK(!endpoint.verify_static({f.ram.data(),0x1fffff}));
    constexpr unsigned starts[]={0x21458,0x27e6c,0x2bd58,0x253dc,0x2b3b9,0x308e0,0x25096,0x29fe7,
        0x30616,0x11de2c,0x122770,0x11e4f,0x11ee9,0x11e85,0x121f4,0x173b1,0x15dd00};
    for(unsigned start:starts){auto altered=f;altered.ram[start]^=1;
        reject(endpoint,life,altered,[&]{return endpoint.verify_static(altered.memory());});}
    CHECK(n::extra_native_range_count==6);
}
}
namespace saber_source {
Source verify(const std::vector<std::uint8_t>& rom,const std::vector<std::uint8_t>& boot){
    ++verify_calls;
    if(rom!=accepted_rom||boot!=accepted_boot)throw std::runtime_error("authored test-link input mismatch");
    return accepted_source;
}
}
namespace {
struct RunEndpointSuite {
    RunEndpointSuite(){
        setup_authenticator();checks=0;full_sequence();capability_boundaries();static_boundaries();
        std::printf("PASS %u saber neutral endpoint checks; synthetic verifier stub; no game execution\n",checks);
        checks=0;
    }
} run_endpoint_suite_before_frozen_main;
}
