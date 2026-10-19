// Explicit authored production-Lifetime derivative; no new license grant.
#include "saber_session_adapter.hpp"
namespace srw3::ordinary_saber_owner_v2 {
namespace {
Status life(lifetime::Error e) noexcept {return e==lifetime::Error::none?Status{}:Status{Error::lifecycle,e};}
Status read(reader::Error e) noexcept {return e==reader::Error::none?Status{}:Status{Error::reader,lifetime::Error::none,e};}
Status clean(cleanup::Error e) noexcept {return e==cleanup::Error::none?Status{}:Status{Error::cleanup,lifetime::Error::none,reader::Error::none,e};}
}
Status Adapter::validate() const noexcept {
    if(!active_||!ever_admitted_||invalidated_)return {Error::state};
    return life(lifetime_.check_battle(ticket_,state_.model.rng,published_));
}
Status Adapter::admit(reader::Memory memory,const unsigned* g,const reader::Source& source,
                      const model::Binding& binding,const ordinary_saber_producer_v2::Gate& gate,
                      const ordinary_saber_producer_v2::ProducerReceipt& receipt) noexcept {
    if(active_||consumed()||lifetime_.phase()!=lifetime::Phase::idle)return {Error::state};
    if(!gate.belongs_to(lifetime_))return {Error::selection};
    ordinary_saber_producer_v2::Snapshot selection;
    if(gate.check_producer({memory.bytes,memory.size},g,receipt,selection)!=ordinary_saber_producer_v2::Error::none)return {Error::selection};
    reader::State next{};const auto before=lifetime_.rng();
    auto e=read(reader::initialize(next,binding,before));if(!e)return e;
    e=read(reader::admit(memory,g,source,selection,next));if(!e)return e;
    lifetime::BattleTicket ticket;
    e=life(lifetime_.begin_battle(lifetime::Profile::gm_saber_initial_nonlethal_v1,before,ticket));if(!e)return e;
    state_=next;ticket_=ticket;active_=ever_admitted_=true;published_=false;return {};
}
Status Adapter::invalidate_progress() noexcept {
    if(active_||lifetime_.phase()!=lifetime::Phase::card)return {Error::state};
    // Ordinary card load invalidates cached progress, not future real choices.
    // ever_admitted_ retains this prototype's explicit one-battle limit.
    state_={};ticket_={};published_=false;invalidated_=false;return {};
}
template<class F>Status Adapter::transition(F&& function) noexcept {
    auto e=validate();if(!e)return e;
    auto next=state_;e=function(next);if(!e)return e;
    if(!lifetime::same_rng(next.model.rng,lifetime_.rng()))return {Error::lifecycle,lifetime::Error::rng};
    const bool terminal=next.model.phase==model::Phase::terminal;
    if(terminal){e=life(lifetime_.complete_battle(ticket_,next.model.rng));if(!e)return e;}
    state_=next;if(terminal){active_=false;published_=false;ticket_={};}return {};
}
Status Adapter::evasion(reader::Memory m,const unsigned* g) noexcept {return transition([&](auto& s){return read(reader::evasion(m,g,s));});}
Status Adapter::barrier(reader::Memory m,const unsigned* g) noexcept {return transition([&](auto& s){return read(reader::barrier(m,g,s));});}
Status Adapter::prepare_publication(reader::Memory m,const unsigned* g,PendingPublication& out) const noexcept {
    auto e=validate();if(!e)return e;
    PendingPublication p;e=read(reader::prepare_publication(m,g,state_,p.next_,p.publication_));if(!e)return e;
    if(p.publication_.direction>1)return {Error::pending};
    const bool second=p.publication_.direction==1;
    if(published_!=second||p.next_.model.phase!=(second?model::Phase::published1:model::Phase::published0))return {Error::pending};
    if(second&&!lifetime::same_rng(p.next_.model.rng,lifetime_.rng()))return {Error::lifecycle,lifetime::Error::rng};
    p.adapter_=this;p.ticket_=ticket_;p.local_token_=state_.model.active;p.snapshot_=state_.raw_seal;out=p;return {};
}
Status Adapter::check_pending(const PendingPublication& p) const noexcept {
    auto e=validate();if(!e)return e;
    if(p.adapter_!=this||!lifetime::equal(p.ticket_,ticket_)||!model::equal(p.local_token_,state_.model.active)||p.snapshot_!=state_.raw_seal||p.publication_.direction>1)return {Error::pending};
    const bool second=p.publication_.direction==1;
    if(published_!=second||state_.model.phase!=(second?model::Phase::barrier1:model::Phase::barrier0)||
       p.next_.model.phase!=(second?model::Phase::published1:model::Phase::published0))return {Error::pending};
    if(second&&!lifetime::same_rng(p.next_.model.rng,lifetime_.rng()))return {Error::lifecycle,lifetime::Error::rng};
    return {};
}
Status Adapter::accept_publication(const PendingPublication& p) noexcept {
    auto e=check_pending(p);if(!e)return e;
    if(p.publication_.direction==0){e=life(lifetime_.publish_battle(ticket_,state_.model.rng,p.next_.model.rng));if(!e)return e;}
    state_=p.next_;published_=true;return {};
}
Status Adapter::commit_enter(reader::Memory m,const unsigned* g) noexcept {return transition([&](auto& s){return read(reader::commit_enter(m,g,s));});}
Status Adapter::commit_finish(reader::Memory m,const unsigned* g,unsigned ret) noexcept {return transition([&](auto& s){return read(reader::commit_finish(m,g,ret,s));});}
Status Adapter::scan_enter(reader::Memory m,const unsigned* g) noexcept {return transition([&](auto& s){return clean(cleanup::scan_enter(m,g,s.model,s.cleanup));});}
Status Adapter::scan_finish(reader::Memory m,const unsigned* g,unsigned ret) noexcept {return transition([&](auto& s){return clean(cleanup::scan_finish(m,g,ret,s.model,s.cleanup));});}
Status Adapter::pop_enter(reader::Memory m,const unsigned* g) noexcept {return transition([&](auto& s){return clean(cleanup::pop_enter(m,g,s.model,s.cleanup));});}
Status Adapter::pop_finish(reader::Memory m,const unsigned* g,unsigned ret) noexcept {return transition([&](auto& s){return clean(cleanup::pop_finish(m,g,ret,s.model,s.cleanup));});}
Status Adapter::vm_decoded(reader::Memory m,const unsigned* g) noexcept {
    return transition([&](auto& s){model::CleanupWitness witness{};bool produced=false;
        auto e=clean(cleanup::decoded(m,g,s.model,s.cleanup,witness,produced));if(!e)return e;
        return produced?read(reader::complete_cleanup(witness,s)):Status{};});
}
}
