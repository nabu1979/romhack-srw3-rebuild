#include "rifle_session_adapter.hpp"
namespace srw3::profile_rifle {
namespace {
Status life(lifetime::Error e) noexcept {return e==lifetime::Error::none?Status{}:Status{Error::lifecycle,e};}
Status read(reader::Error e) noexcept {return e==reader::Error::none?Status{}:Status{Error::reader,lifetime::Error::none,e};}
}
Status Adapter::validate() const noexcept {
    if(!active_)return {Error::state};
    return life(lifetime_.check_battle(ticket_,state_.owner.rng(),published_));
}
Status Adapter::admit(reader::Memory memory,const std::uint32_t* g,const reader::Authority& authority,
 const reader::SourceProof& proof,const std::vector<std::uint8_t>& rom,const std::vector<std::uint8_t>& boot,
 const model::Binding& binding) noexcept {
    if(active_||lifetime_.phase()!=lifetime::Phase::idle)return {Error::state};
    reader::State next{};const auto before=lifetime_.rng();
    if(next.owner.initialize(model::Policy::explicit_nonlethal_one_shot,binding,before)!=model::Error::none)return {Error::state};
    auto e=read(reader::admit(memory,g,authority,proof,rom,boot,next));if(!e)return e;
    lifetime::BattleTicket ticket;e=life(lifetime_.begin_battle(lifetime::Profile::rifle_fixture_v3,before,ticket));if(!e)return e;
    state_=next;ticket_=ticket;active_=true;published_=false;return {};
}
Status Adapter::invalidate_progress() noexcept {
    if(active_||lifetime_.phase()!=lifetime::Phase::card)return {Error::state};
    state_={};ticket_={};published_=false;return {};
}
template<class F>Status Adapter::transition(F&& f) noexcept {
    auto e=validate();if(!e)return e;
    auto next=state_;e=read(f(next));if(!e)return e;
    // Only prepare/accept_publication can change the ring. Any unexpected
    // change in a future frozen dependency is rejected before acceptance.
    if(!lifetime::same_rng(next.owner.rng(),lifetime_.rng()))return {Error::lifecycle,lifetime::Error::rng};
    const bool terminal=next.owner.phase()==model::Phase::terminal;
    if(terminal){e=life(lifetime_.complete_battle(ticket_,next.owner.rng()));if(!e)return e;}
    state_=next;if(terminal){active_=false;ticket_={};published_=false;}return {};
}
Status Adapter::evasion(reader::Memory m,const std::uint32_t* g,const reader::Authority& a) noexcept {return transition([&](auto& s){return reader::evasion(m,g,a,s);});}
Status Adapter::barrier(reader::Memory m,const std::uint32_t* g,const reader::Authority& a) noexcept {return transition([&](auto& s){return reader::barrier(m,g,a,s);});}
Status Adapter::prepare_publication(reader::Memory m,const std::uint32_t* g,const reader::Authority& a,PendingPublication& out) const noexcept {
    auto e=validate();if(!e)return e;if(published_)return {Error::pending};
    PendingPublication p;e=read(reader::publication(m,g,a,state_,p.next_,p.publication_));if(!e)return e;
    if(p.next_.owner.phase()!=model::Phase::published0)return {Error::pending};
    p.adapter_=this;p.ticket_=ticket_;p.capture_=state_.capture;out=p;return {};
}
Status Adapter::check_pending(const PendingPublication& p) const noexcept {
    auto e=validate();if(!e)return e;
    if(published_||p.adapter_!=this||!lifetime::equal(p.ticket_,ticket_)||p.capture_!=state_.capture||
       state_.owner.phase()!=model::Phase::barrier0||p.next_.owner.phase()!=model::Phase::published0)return {Error::pending};
    return {};
}
Status Adapter::accept_publication(const PendingPublication& p) noexcept {
    auto e=check_pending(p);if(!e)return e;
    e=life(lifetime_.publish_battle(ticket_,state_.owner.rng(),p.next_.owner.rng()));if(!e)return e;
    state_=p.next_;published_=true;return {};
}
Status Adapter::producer_finish(reader::Memory m,const std::uint32_t* g,std::uint32_t ret,const reader::Authority& a) noexcept {return transition([&](auto& s){return reader::producer_finish(m,g,ret,a,s);});}
Status Adapter::commit_enter(reader::Memory m,const std::uint32_t* g,const reader::Authority& a) noexcept {return transition([&](auto& s){return reader::commit_enter(m,g,a,s);});}
Status Adapter::commit_finish(reader::Memory m,const std::uint32_t* g,std::uint32_t ret,const reader::Authority& a) noexcept {return transition([&](auto& s){return reader::commit_finish(m,g,ret,a,s);});}
Status Adapter::scan_enter(reader::Memory m,const std::uint32_t* g,const reader::Authority& a) noexcept {return transition([&](auto& s){return reader::scan_enter(m,g,a,s);});}
Status Adapter::scan_finish(reader::Memory m,const std::uint32_t* g,std::uint32_t ret,const reader::Authority& a) noexcept {return transition([&](auto& s){return reader::scan_finish(m,g,ret,a,s);});}
Status Adapter::pop_enter(reader::Memory m,const std::uint32_t* g,const reader::Authority& a) noexcept {return transition([&](auto& s){return reader::pop_enter(m,g,a,s);});}
Status Adapter::pop_finish(reader::Memory m,const std::uint32_t* g,std::uint32_t ret,const reader::Authority& a) noexcept {return transition([&](auto& s){return reader::pop_finish(m,g,ret,a,s);});}
Status Adapter::vm_decoded(reader::Memory m,const std::uint32_t* g,const reader::Authority& a) noexcept {return transition([&](auto& s){return reader::vm_decoded(m,g,a,s);});}
}
