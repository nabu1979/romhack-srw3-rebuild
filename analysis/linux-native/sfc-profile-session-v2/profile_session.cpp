#include "profile_session.hpp"
#include <limits>
namespace srw3::profile_session {
namespace {
constexpr auto maximum=std::numeric_limits<std::uint64_t>::max();
bool valid(const RngState& r) noexcept { return r.byte_pointer<=126&&!(r.byte_pointer&1); }
bool replaces(card_rng::CardOperation x) noexcept {
    return x==card_rng::CardOperation::load||x==card_rng::CardOperation::import||
        x==card_rng::CardOperation::rebind||x==card_rng::CardOperation::new_campaign;
}
bool operation(card_rng::CardOperation x) noexcept {
    return replaces(x)||x==card_rng::CardOperation::save||x==card_rng::CardOperation::cancel;
}
}
bool same_rng(const RngState& a,const RngState& b) noexcept {return a.words==b.words&&a.byte_pointer==b.byte_pointer;}
bool equal(const CardTicket& a,const CardTicket& b) noexcept {
    return a.owner_==b.owner_&&a.boot_==b.boot_&&a.progress_==b.progress_&&a.serial_==b.serial_&&a.operation_==b.operation_;
}
bool equal(const BattleTicket& a,const BattleTicket& b) noexcept {
    return a.owner_==b.owner_&&a.boot_==b.boot_&&a.progress_==b.progress_&&a.epoch_==b.epoch_&&a.serial_==b.serial_&&a.profile_==b.profile_;
}
Error Lifetime::initialize_test_once(TestBootstrap policy,const RngState& r) noexcept {
    if(started()||policy!=TestBootstrap::explicit_ring_once_v1)return Error::bootstrap;
    if(!valid(r))return Error::rng;
    rng_=r;boot_=1;progress_=1;phase_=Phase::idle;return Error::none;
}
bool Lifetime::battle_matches(const BattleTicket& t) const noexcept {
    return t.owner_==this&&t.boot_==boot_&&t.progress_==progress_&&t.epoch_==epoch_&&
        t.serial_==serial_&&(t.profile_==Profile::rifle_fixture_v3||
        t.profile_==Profile::gm_saber_initial_nonlethal_v1)&&equal(t,battle_);
}
Error Lifetime::begin_battle(Profile profile,const RngState& before,BattleTicket& out) noexcept {
    if(phase_!=Phase::idle)return Error::phase;
    if(profile!=Profile::rifle_fixture_v3&&profile!=Profile::gm_saber_initial_nonlethal_v1)return Error::profile;
    if(!valid(rng_)||!same_rng(rng_,before))return Error::rng;
    if(epoch_==maximum||serial_==maximum||publications_==maximum||completed_==maximum)return Error::exhausted;
    BattleTicket t;t.owner_=this;t.boot_=boot_;t.progress_=progress_;t.epoch_=epoch_+1;t.serial_=serial_+1;t.profile_=profile;
    battle_=t;epoch_=t.epoch_;serial_=t.serial_;published_=false;phase_=Phase::battle;out=t;return Error::none;
}
Error Lifetime::check_battle(const BattleTicket& t,const RngState& expected,bool published) const noexcept {
    if(phase_!=Phase::battle)return Error::phase;
    if(!battle_matches(t))return Error::token;
    if(published_!=published)return Error::publication;
    if(!valid(rng_)||!same_rng(rng_,expected))return Error::rng;
    return Error::none;
}
Error Lifetime::publish_battle(const BattleTicket& t,const RngState& before,const RngState& after) noexcept {
    const auto e=check_battle(t,before,false);if(e!=Error::none)return e;
    if(!valid(after))return Error::rng;
    // Counter capacity was reserved before admission. No fallible work follows.
    rng_=after;published_=true;++publications_;return Error::none;
}
Error Lifetime::complete_battle(const BattleTicket& t,const RngState& after) noexcept {
    const auto e=check_battle(t,after,true);if(e!=Error::none)return e;
    battle_={};published_=false;++completed_;phase_=Phase::idle;return Error::none;
}
Error Lifetime::begin_card(card_rng::CardOperation op,CardTicket& out) noexcept {
    if(phase_!=Phase::idle)return Error::phase;
    if(!operation(op))return Error::operation;
    if(serial_==maximum||(replaces(op)&&progress_==maximum))return Error::exhausted;
    CardTicket t;t.owner_=this;t.boot_=boot_;t.progress_=progress_;t.serial_=serial_+1;t.operation_=op;
    card_=t;serial_=t.serial_;phase_=Phase::card;out=t;return Error::none;
}
Error Lifetime::finish_card(const CardTicket& t,bool success) noexcept {
    if(phase_!=Phase::card)return Error::phase;
    if(t.owner_!=this||t.boot_!=boot_||t.progress_!=progress_||t.serial_!=serial_||!equal(t,card_))return Error::token;
    if(success&&replaces(t.operation_))++progress_;
    card_={};phase_=Phase::idle;return Error::none;
}
}
