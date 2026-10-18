#include "reusable_owner.hpp"
#include "../sfc-fixed-exchange/sha256.hpp"
#include <cstring>
#include <limits>
#include <utility>

namespace srw3::reusable_owner {
namespace {
constexpr const char* boot_sha="2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319";
// Exact immutable-span gate retained from the original fixed-profile bridge.
constexpr unsigned spans[]={0x21458,0x664,0x27e6c,0x644,0x2bd58,0x14d0,
  0x253dc,58,0x2b3b9,31,0x308e0,17,0x25096,62,0x29fe7,49,0x30627,17,
  0x11de2c,4,0x122770,8,0x11e4f,2,0x11eee,2};
bool same_rng(const sfc_resolution::RngState& a,const sfc_resolution::RngState& b) noexcept {
    return a.words==b.words&&a.byte_pointer==b.byte_pointer;
}
Status wrapped(legacy::Error e) noexcept {return e==legacy::Error::none?Status{}:Status{Error::legacy_rejected,e};}
bool changes_progress(boot::CardOperation c) noexcept {
    return c==boot::CardOperation::load||c==boot::CardOperation::import||c==boot::CardOperation::rebind||c==boot::CardOperation::new_campaign;
}
unsigned le(const std::vector<std::uint8_t>& b,std::size_t p,unsigned n){
    if(p>b.size()||n>b.size()-p)throw 1;
    unsigned v=0;for(unsigned i=0;i<n;++i)v|=unsigned(b[p+i])<<(8*i);return v;
}
}
Status authenticate_profile(const std::vector<std::uint8_t>& rom,const std::vector<std::uint8_t>& ps1_boot,VerifiedProfile& out) noexcept {
    try {
        if(ps1_boot.empty()||ps1_boot.size()>0x400000u||fixed_exchange::sha256(ps1_boot)!=boot_sha||le(ps1_boot,0x18,4)!=0x80010000u)return {Error::source};
        VerifiedProfile next{};
        if(boot::authenticate_source(rom,next.seed_)!=boot::Error::none)return {Error::source};
        next.arithmetic_.values=fixed_exchange::verify(rom);
        for(unsigned i=0;i<2;++i){const auto& actor=next.arithmetic_.values.actors[i];
            next.arithmetic_.capability[i]=le(rom,actor.unit_record+7,1);
            next.arithmetic_.attributes[i]=le(rom,actor.weapon_record,2);
        }
        next.boot_=ps1_boot;next.verified_=true;out=std::move(next);return {};
    }catch(...){return {Error::source};}
}
bool equal(const Ticket& a,const Ticket& b) noexcept {
    return a.owner_==b.owner_&&a.boot_==b.boot_&&a.epoch_==b.epoch_&&a.progress_==b.progress_&&a.serial_==b.serial_&&a.kind_==b.kind_;
}
Error detail::increment(std::uint64_t value,std::uint64_t& out) noexcept {
    if(value==std::numeric_limits<std::uint64_t>::max())return Error::exhausted;
    out=value+1;return Error::none;
}
Status Owner::base() const noexcept {
    if(!profile_.verified_)return {Error::source};
    if(!session_.started())return {Error::not_started};
    if(session_.rng().byte_pointer>126u||(session_.rng().byte_pointer&1u))return {Error::rng_changed};
    return {};
}
Status Owner::check(const Ticket& ticket,Phase phase) const noexcept {
    auto e=base();if(!e)return e;
    if(phase_!=phase)return {Error::wrong_phase};
    if(!equal(ticket,active_)||ticket.owner_!=this||ticket.boot_!=session_.generation()||ticket.progress_!=progress_||ticket.serial_!=serial_||ticket.epoch_!=epoch_)return {Error::token};
    const auto& expected=phase==Phase::exchange?transaction_.owner.rng:card_before_;
    if(!same_rng(session_.rng(),expected))return {Error::rng_changed};
    return {};
}
Ticket Owner::next_ticket(Phase kind,std::uint64_t epoch) const noexcept {
    Ticket t{};t.owner_=this;t.boot_=session_.generation();t.epoch_=epoch;t.progress_=progress_;t.serial_=serial_+1;t.kind_=kind;return t;
}
bool Owner::static_source(legacy::Memory mem) const noexcept {
    if(!mem.bytes||mem.size!=0x200000u)return false;
    for(unsigned i=0;i<sizeof(spans)/sizeof(spans[0]);i+=2){
        const unsigned p=spans[i],n=spans[i+1];const std::size_t f=p-0x10000u+0x800u;
        if(p>mem.size||n>mem.size-p||f>profile_.boot_.size()||n>profile_.boot_.size()-f||std::memcmp(mem.bytes+p,profile_.boot_.data()+f,n)!=0)return false;
    }
    return true;
}
Status Owner::start_boot(int dir,const boot::StorageHooks& hooks) noexcept {
    if(!profile_.verified_)return {Error::source};
    const auto e=boot::start_boot_posix(dir,profile_.seed_,session_,hooks);
    return e==boot::Error::none?Status{}:Status{Error::boot,legacy::Error::none,e};
}
View Owner::view() const noexcept {
    return {session_.started(),session_.generation(),epoch_,progress_,serial_,session_.rng(),phase_,active_,card_,card_before_,transaction_};
}
Status Owner::prepare(legacy::Memory mem,const unsigned* g,Ticket& out) noexcept {
    auto e=base();if(!e)return e;
    if(phase_!=Phase::idle)return {Error::wrong_phase};
    std::uint64_t next_epoch=0,next_serial=0;
    if(detail::increment(epoch_,next_epoch)!=Error::none||detail::increment(serial_,next_serial)!=Error::none)return {Error::exhausted};
    if(!static_source(mem))return {Error::source};
    // Earlier than the old commit-tail caller check: reject unsupported callers
    // before either packet can be published, without widening any original guard.
    if(!g||g[31]!=0x80093528u)return {Error::legacy_rejected,legacy::Error::frame};
    legacy::State next{};e=wrapped(legacy::initialize(next,session_.rng()));if(!e)return e;
    e=wrapped(legacy::admit(mem,g,profile_.arithmetic_,next));if(!e)return e;
    const auto t=next_ticket(Phase::exchange,next_epoch);
    transaction_=next;epoch_=t.epoch_;serial_=t.serial_;active_=t;phase_=Phase::exchange;out=t;return {};
}
Status Owner::evasion(const Ticket& t,legacy::Memory mem,const unsigned* g) noexcept {
    auto e=check(t,Phase::exchange);if(!e)return e;
    if(!static_source(mem))return {Error::source};
    auto next=transaction_;e=wrapped(legacy::evasion(mem,g,next));if(!e)return e;transaction_=next;return {};
}
Status Owner::barrier(const Ticket& t,legacy::Memory mem,const unsigned* g) noexcept {
    auto e=check(t,Phase::exchange);if(!e)return e;
    if(!static_source(mem))return {Error::source};
    auto next=transaction_;e=wrapped(legacy::barrier(mem,g,next));if(!e)return e;transaction_=next;return {};
}
Status Owner::publish(const Ticket& t,legacy::Memory mem,const unsigned* g,legacy::Publication& out) noexcept {
    auto e=check(t,Phase::exchange);if(!e)return e;
    if(!static_source(mem))return {Error::source};
    legacy::State next{};legacy::Publication pub{};
    e=wrapped(legacy::prepare_publication(mem,g,transaction_,next,pub));if(!e)return e;
    if(transaction_.stage!=3u&&transaction_.stage!=6u)return {Error::wrong_phase};
    if(transaction_.stage==6u&&!same_rng(next.owner.rng,session_.rng()))return {Error::rng_changed};
    // Only fixed-size assignments follow complete current-input validation.
    if(transaction_.stage==3u)*session_.owned_rng()=next.owner.rng;
    transaction_=next;out=pub;return {};
}
Status Owner::commit_enter(const Ticket& t,legacy::Memory mem,const unsigned* g) noexcept {
    auto e=check(t,Phase::exchange);if(!e)return e;
    if(!static_source(mem))return {Error::source};
    auto next=transaction_;e=wrapped(legacy::commit_enter(mem,g,next));if(!e)return e;transaction_=next;return {};
}
Status Owner::commit_finish(const Ticket& t,legacy::Memory mem,const unsigned* g,unsigned ret) noexcept {
    auto e=check(t,Phase::exchange);if(!e)return e;
    if(!static_source(mem))return {Error::source};
    auto next=transaction_;e=wrapped(legacy::commit_finish(mem,g,ret,next));if(!e)return e;
    if(next.stage!=9u||next.owner.phase!=legacy::owner::Phase::idle||!same_rng(next.owner.rng,session_.rng()))return {Error::wrong_phase};
    transaction_={};active_={};phase_=Phase::idle;return {};
}
Status Owner::cancel_idle() const noexcept {
    auto e=base();if(!e)return e;return phase_==Phase::idle?Status{}:Status{Error::wrong_phase};
}
Status Owner::begin_card(boot::CardOperation operation,Ticket& out) noexcept {
    auto e=base();if(!e)return e;
    if(phase_!=Phase::idle)return {Error::wrong_phase};
    const auto ce=boot::permit_card_operation(session_,operation,true);
    if(ce!=boot::Error::none)return {Error::card_rejected,legacy::Error::none,ce};
    std::uint64_t next_serial=0,next_progress=0;
    if(detail::increment(serial_,next_serial)!=Error::none||(changes_progress(operation)&&detail::increment(progress_,next_progress)!=Error::none))return {Error::exhausted};
    const auto t=next_ticket(Phase::card_operation,epoch_);
    card_before_=session_.rng();card_=operation;active_=t;serial_=t.serial_;phase_=Phase::card_operation;out=t;return {};
}
Status Owner::finish_card(const Ticket& t,bool success) noexcept {
    auto e=check(t,Phase::card_operation);if(!e)return e;
    // The overflow check happened before granting the pre-load lease.
    if(success&&changes_progress(card_))++progress_;
    card_before_={};card_=boot::CardOperation::cancel;active_={};phase_=Phase::idle;return {};
}
} // namespace srw3::reusable_owner
