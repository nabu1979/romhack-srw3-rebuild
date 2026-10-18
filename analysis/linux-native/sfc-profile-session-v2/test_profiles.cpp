#include "profile_session.hpp"
#include <array>
#include <iostream>
#include <stdexcept>
#include <type_traits>
#include <utility>

using namespace srw3::profile_session;
using srw3::card_rng::CardOperation;
namespace {
unsigned checks=0;
unsigned battles=0;
constexpr std::array<Profile,2> profiles{{Profile::rifle_fixture_v3,Profile::gm_saber_initial_nonlethal_v1}};
void check(bool condition,const char* context) {
    if(!condition)throw std::runtime_error(std::string(context)+" at check "+std::to_string(checks));
    ++checks;
}
struct Snapshot {
    Phase phase;
    RngState ring;
    std::uint64_t boot,progress,epoch,serial,published,completed;
    explicit Snapshot(const Lifetime& l):phase(l.phase()),ring(l.rng()),boot(l.boot_generation()),
        progress(l.progress_generation()),epoch(l.encounter_epoch()),serial(l.operation_serial()),
        published(l.publications()),completed(l.completed_battles()){}
    bool same(const Lifetime& l)const {
        return phase==l.phase()&&same_rng(ring,l.rng())&&boot==l.boot_generation()&&
            progress==l.progress_generation()&&epoch==l.encounter_epoch()&&serial==l.operation_serial()&&
            published==l.publications()&&completed==l.completed_battles();
    }
};
template<class Action>
void reject(Lifetime& life,Error expected,Action action,const char* context) {
    const Snapshot before(life);
    check(action()==expected,context);
    check(before.same(life),"rejection changed observable lifetime state");
}
RngState fixture() {
    RngState ring{};
    for(unsigned i=0;i<ring.words.size();++i)ring.words[i]=static_cast<std::uint16_t>(19+109*i);
    ring.byte_pointer=126;
    return ring;
}
RngState candidate(const RngState& before,unsigned index) {
    auto after=before;
    after.words[index%64]^=static_cast<std::uint16_t>(0x5101+index);
    after.byte_pointer=(after.byte_pointer+2)&126;
    return after;
}
void initialize(Lifetime& life,const RngState& ring) {
    check(life.initialize_test_once(TestBootstrap::explicit_ring_once_v1,ring)==Error::none,"bootstrap");
}
void supported_and_foreign_profiles() {
    const auto ring=fixture();
    // Same and different profiles, both owners actively leased, with identical
    // counters/rings. Reject at token validation rather than an idle-phase gate.
    for(auto left:profiles)for(auto right:profiles) {
        Lifetime life,other;
        BattleTicket ticket,foreign;
        initialize(life,ring);initialize(other,ring);
        check(life.begin_battle(left,ring,ticket)==Error::none,"admit supported left profile");
        check(other.begin_battle(right,ring,foreign)==Error::none,"admit supported right profile");
        check(!equal(ticket,foreign),"tickets from separate owners differ");
        const auto after=candidate(ring,3);
        for(bool published:{false,true}) {
            if(published) {
                check(life.publish_battle(ticket,ring,after)==Error::none,"publish left");
                check(other.publish_battle(foreign,ring,after)==Error::none,"publish right");
            }
            const auto current=life.rng();
            reject(life,Error::token,[&]{return life.check_battle(foreign,current,published);},"foreign check");
            reject(life,Error::token,[&]{return life.publish_battle(foreign,current,after);},"foreign publication");
            reject(life,Error::token,[&]{return life.complete_battle(foreign,current);},"foreign completion");
            reject(other,Error::token,[&]{return other.check_battle(ticket,current,published);},"reverse foreign check");
            reject(other,Error::token,[&]{return other.publish_battle(ticket,current,after);},"reverse foreign publication");
            reject(other,Error::token,[&]{return other.complete_battle(ticket,current);},"reverse foreign completion");
            check(life.check_battle(ticket,current,published)==Error::none,"left remains usable");
            check(other.check_battle(foreign,current,published)==Error::none,"right remains usable");
        }
        check(life.complete_battle(ticket,after)==Error::none,"finish left");
        check(other.complete_battle(foreign,after)==Error::none,"finish right");
        battles+=2;
    }
}
void sequential_profiles_and_cards() {
    Lifetime life;
    auto ring=fixture();
    BattleTicket previous,output;
    CardTicket card,previous_card;
    for(auto profile:profiles) {
        reject(life,Error::phase,[&]{return life.begin_battle(profile,ring,output);},"unstarted profile");
        check(equal(output,previous),"unstarted output preserved");
    }
    initialize(life,ring);
    for(unsigned n=0;n<128;++n) {
        const auto profile=profiles[n%profiles.size()];
        const auto before=life.rng();
        // Includes unknown, future/unregistered and negative enum values. No
        // neutral/reference/no-draw profile is implicitly admitted.
        for(auto unsupported:{Profile::unknown,static_cast<Profile>(-1),static_cast<Profile>(3),static_cast<Profile>(999)}) {
            output=previous;
            reject(life,Error::profile,[&]{return life.begin_battle(unsupported,before,output);},"unsupported profile");
            check(equal(output,previous),"unsupported output preserved");
        }
        auto wrong=before;wrong.words[(n+13)%64]^=1;
        output=previous;
        reject(life,Error::rng,[&]{return life.begin_battle(profile,wrong,output);},"mismatched entry ring");
        check(equal(output,previous),"bad ring output preserved");
        BattleTicket ticket;
        check(life.begin_battle(profile,before,ticket)==Error::none,"alternating profile admission");
        check(life.encounter_epoch()==n+1,"monotonic encounter epoch");
        check(!equal(ticket,previous),"new encounter ticket differs");
        check(same_rng(before,life.rng()),"admission preserves whole ring");
        reject(life,Error::token,[&]{return life.check_battle(previous,before,false);},"stale cross-profile check");
        reject(life,Error::token,[&]{return life.publish_battle(previous,before,before);},"stale cross-profile publication");
        reject(life,Error::token,[&]{return life.complete_battle(previous,before);},"stale cross-profile completion");
        for(auto attempted:profiles) {
            output=previous;
            reject(life,Error::phase,[&]{return life.begin_battle(attempted,before,output);},"profile lease exclusion");
            check(equal(output,previous),"busy battle output preserved");
        }
        card=previous_card;
        reject(life,Error::phase,[&]{return life.begin_card(CardOperation::load,card);},"battle excludes card");
        check(equal(card,previous_card),"busy card output preserved");
        reject(life,Error::publication,[&]{return life.complete_battle(ticket,before);},"premature completion");
        reject(life,Error::publication,[&]{return life.check_battle(ticket,before,true);},"premature published check");
        const auto after=candidate(before,n);
        reject(life,Error::rng,[&]{return life.publish_battle(ticket,wrong,after);},"wrong publication prestate");
        for(auto pointer:{1u,127u,128u,0xffffffffu}) {
            auto invalid=after;invalid.byte_pointer=pointer;
            reject(life,Error::rng,[&]{return life.publish_battle(ticket,before,invalid);},"invalid candidate pointer");
        }
        check(life.publish_battle(ticket,before,after)==Error::none,"publish alternating profile");
        reject(life,Error::publication,[&]{return life.publish_battle(ticket,after,after);},"duplicate publication");
        reject(life,Error::publication,[&]{return life.check_battle(ticket,after,false);},"published state mismatch");
        reject(life,Error::rng,[&]{return life.complete_battle(ticket,before);},"wrong completion ring");
        check(life.complete_battle(ticket,after)==Error::none,"complete alternating profile");
        ++battles;
        check(life.completed_battles()==n+1&&life.publications()==n+1,"one publication and completion each");
        reject(life,Error::phase,[&]{return life.complete_battle(ticket,after);},"duplicate completion");
        previous=ticket;
        const auto generation=life.progress_generation();
        const auto serial=life.operation_serial();
        check(life.begin_card(CardOperation::load,card)==Error::none,"card lease after each profile");
        check(life.operation_serial()==serial+1,"card serial advances");
        reject(life,Error::token,[&]{return life.finish_card(previous_card,true);},"stale card lease");
        for(auto attempted:profiles) {
            output=previous;
            reject(life,Error::phase,[&]{return life.begin_battle(attempted,after,output);},"card excludes both profiles");
            check(equal(output,previous),"card phase output preserved");
        }
        reject(life,Error::phase,[&]{return life.check_battle(previous,after,true);},"old battle during card");
        const bool replaced=n%3!=0;
        check(life.finish_card(card,replaced)==Error::none,"card finish");
        check(life.progress_generation()==generation+(replaced?1:0),"card progress change exact");
        check(same_rng(after,life.rng()),"card outcome preserves whole ring");
        previous_card=card;
    }
    // Rejected unknown profile must also preserve a nondefault output ticket.
    output=previous;
    reject(life,Error::profile,[&]{return life.begin_battle(Profile::unknown,life.rng(),output);},"final unsupported profile");
    check(equal(output,previous),"final output preserved");
}
}
int main() {
    try {
        static_assert(static_cast<int>(Profile::unknown)==0&&static_cast<int>(Profile::rifle_fixture_v3)==1);
        static_assert(static_cast<int>(Profile::gm_saber_initial_nonlethal_v1)==2);
        static_assert(!std::is_copy_constructible<Lifetime>::value&&!std::is_move_constructible<Lifetime>::value);
        static_assert(!std::is_copy_assignable<Lifetime>::value&&!std::is_move_assignable<Lifetime>::value);
        static_assert(std::is_same<decltype(std::declval<Lifetime&>().rng()),const RngState&>::value);
        static_assert(!std::is_convertible<CardTicket,BattleTicket>::value&&!std::is_convertible<BattleTicket,CardTicket>::value);
        supported_and_foreign_profiles();
        sequential_profiles_and_cards();
        check(battles==136,"authored battle count");
        std::cout<<"checks="<<checks<<" profile_isolation=true supported_profiles=2 synthetic_battles="<<battles<<" guest_execution=false\n";
    }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
}
