// Explicit authored ordinary-receipt derivative; no new license grant.
#include "trial_model.hpp"
#include <limits>
#include <tuple>

namespace srw3::ordinary_gm_saber_v3 {
namespace {
bool supported_policy(Policy p) noexcept { return p==Policy::fixed_pair_gm_saber_counter_v1; }
bool nonzero(const Digest& d) noexcept { for(auto v:d)if(v)return true;return false; }
bool same(const ActorKey& a,const ActorKey& b) noexcept {
    return std::tie(a.slot,a.row,a.robot,a.pilot)==std::tie(b.slot,b.row,b.robot,b.pilot);
}
bool same(const Battle& a,const Battle& b) noexcept {
    return same(a.actors[0],b.actors[0])&&same(a.actors[1],b.actors[1])&&
        a.occupied_rows_verified==b.occupied_rows_verified&&
        a.ordinary_dispatch_verified==b.ordinary_dispatch_verified&&
        a.entry_sp==b.entry_sp&&a.caller_ra==b.caller_ra&&a.raw_identity==b.raw_identity;
}
bool same_rng(const resolution::RngState& a,const resolution::RngState& b) noexcept {
    return a.words==b.words&&a.byte_pointer==b.byte_pointer;
}
bool forbidden_history(const State& s) noexcept {
    return s.terminal!=Terminal::none||s.any_reference_seen||s.reference_touched_fixed_actor||
        s.post_death_reference_completed||s.owned_enemy_retired||s.death_path;
}
bool fixed_selection(const fixed_exchange::Selection& a,const fixed_exchange::Selection& b) noexcept {
    return std::tie(a.ps1_robot,a.ps1_pilot,a.ps1_weapon,a.unit_id,a.pilot_id,
                    a.pilot_alias,a.weapon_id,a.level,a.morale)==
           std::tie(b.ps1_robot,b.ps1_pilot,b.ps1_weapon,b.unit_id,b.pilot_id,
                    b.pilot_alias,b.weapon_id,b.level,b.morale);
}
bool fixed_live(const LiveCapture& live) noexcept {
    if(!live.fixed_fields_verified||!live.manual_selection_snapshot_verified||!nonzero(live.raw_snapshot)||
       live.hp!=std::array<std::uint32_t,2>{800,900}||live.maximum_hp!=live.hp||
       live.morale!=std::array<std::uint32_t,2>{100,100}||
       live.en[0]>100||live.en[1]>80||
       live.coordinates[0][0]>=64||live.coordinates[0][1]>=64||
       live.coordinates[1][0]>=64||live.coordinates[1][1]>=64)return false;
    // Coordinates are bounded then tied to the original writer/Start snapshot
    // by the borrowing adapter. Original range 1 and typed-space checks remain.
    const auto dx=live.coordinates[0][0]>live.coordinates[1][0]?
        live.coordinates[0][0]-live.coordinates[1][0]:live.coordinates[1][0]-live.coordinates[0][0];
    const auto dy=live.coordinates[0][1]>live.coordinates[1][1]?
        live.coordinates[0][1]-live.coordinates[1][1]:live.coordinates[1][1]-live.coordinates[0][1];
    if(dx+dy!=1)return false;
    for(unsigned i=0;i<2;++i)
        if(live.map_flags[i]>255u||(live.map_flags[i]&6u)||live.linked_target[i]!=255u)return false;
    return true;
}
Error active(const State& s,const Token& t) noexcept {
    if(!supported_policy(s.policy))return Error::policy;
    if(s.phase==Phase::absent||s.phase==Phase::idle||s.phase==Phase::terminal)return Error::phase;
    if(forbidden_history(s)||s.owned_completed||s.last_epoch!=1||s.last_owned_ticket!=1)return Error::token;
    if(!equal(s.active,t)||t.epoch!=1||t.owned_ticket!=1||t.post_death_reference)return Error::token;
    if(t.route!=Route::owned)return Error::wrong_route;
    Route classified=Route::none;const auto classified_error=classify(t.battle,classified);
    if(classified_error!=Error::none)return classified_error;
    if(classified!=Route::owned)return Error::wrong_route;
    const bool published=s.phase==Phase::published0||s.phase==Phase::evasion1||s.phase==Phase::barrier1||
        s.phase==Phase::published1||s.phase==Phase::committing||s.phase==Phase::awaiting_cleanup;
    if(!same_rng(s.rng,published?s.contract.after:s.admission_rng))return Error::packet;
    if(s.live.capture_epoch!=t.epoch||s.live.raw_snapshot!=t.admitted_snapshot||!fixed_live(s.live))return Error::token;
    return Error::none;
}
Error owned(const State& s,const Token& t) noexcept {
    const auto e=active(s,t);if(e!=Error::none)return e;
    if(s.contract.outcome!=lethal::Outcome::no_kill||!s.contract.final_hp[0]||!s.contract.final_hp[1]||
       s.admitted_input.current_hp!=s.live.hp||s.admitted_input.maximum_hp!=s.live.maximum_hp||
       s.admitted_input.map_flags!=s.live.map_flags||s.admitted_input.linked_target!=s.live.linked_target)
        return Error::packet;
    return lethal::validate_against(s.contract,s.admitted_input,s.admission_rng)==lethal::Error::none?Error::none:Error::packet;
}
} // namespace

bool equal(const Token& a,const Token& b) noexcept {
    return a.epoch==b.epoch&&a.owned_ticket==b.owned_ticket&&a.route==b.route&&same(a.battle,b.battle)&&
        a.admitted_snapshot==b.admitted_snapshot&&a.post_death_reference==b.post_death_reference;
}
Error initialize(State& out,Policy policy,const Binding& binding,const resolution::RngState& rng) noexcept {
    if(out.phase!=Phase::absent||out.policy!=Policy::unknown)return Error::phase;
    if(!supported_policy(policy))return Error::policy;
    if(!nonzero(binding.source)||!nonzero(binding.rules)||!nonzero(binding.mapping)||!nonzero(binding.cleanup_trace))return Error::binding;
    auto check=rng;resolution::RngDraw draw{};
    if(resolution::step_rng(check,draw)!=resolution::Error::none)return Error::packet;
    State next{};next.policy=policy;next.phase=Phase::idle;next.binding=binding;next.rng=rng;
    out=next;return Error::none;
}
Error classify(const Battle& b,Route& output) noexcept {
    if(!b.occupied_rows_verified||!b.ordinary_dispatch_verified||!nonzero(b.raw_identity)||
       b.entry_sp<0x800009b8u||b.entry_sp>0x801ffffcu||b.entry_sp%4u||b.caller_ra!=0x80093528u||
       b.actors[0].slot==b.actors[1].slot||b.actors[0].row==b.actors[1].row)return Error::identity;
    for(const auto& a:b.actors){
        if(a.slot>=255u||a.row>=255u||a.robot>65535u||a.pilot>65535u)return Error::identity;
        for(const auto& f:fixed_actors)if((a.slot==f.slot||a.row==f.row)&&!same(a,f))return Error::target_mapping;
    }
    if(same(b.actors[0],fixed_actors[1])&&same(b.actors[1],fixed_actors[0]))return Error::reversed_pair;
    if(!same(b.actors[0],fixed_actors[0])||!same(b.actors[1],fixed_actors[1]))return Error::wrong_route;
    output=Route::owned;return Error::none;
}
Error prepare_owned(const Source& source,const LiveCapture& live,std::uint32_t index,lethal::Input& output) noexcept {
    if(index!=1)return Error::limit;
    if(!nonzero(source.verified_source))return Error::source;
    if(!fixed_live(live))return Error::live_domain;
    for(unsigned i=0;i<2;++i){
        const auto& law=source.legality[i];
        if(!fixed_selection(source.values.actors[i].selected,saber_source::selections[i])||
           source.capability[i]!=0||source.attributes[i]!=0x40u||(source.attributes[i]&0x80u)||
           law.max_range!=1||law.resource_group!=8||law.base_en!=0||law.threshold!=0||law.target_space_rank!=7)
            return Error::source;
    }
    try {
        // Rebuild both directions from source values. Cached exchange results
        // and all PS1 prepared arithmetic are deliberately excluded.
        auto actors=source.values.actors;
        for(unsigned i=0;i<2;++i)actors[i].selected.morale=live.morale[i];
        lethal::Input next{};
        next.profile=lethal::Profile::fixed_pair_gm_saber_first_nonlethal_v1;
        next.pair_evidence=lethal::PairEvidence::caller_verified_fixed_pair;
        next.current_hp=live.hp;next.maximum_hp=live.maximum_hp;
        next.map_flags=live.map_flags;next.linked_target=live.linked_target;
        for(unsigned i=0;i<2;++i){
            const auto& a=actors[i];const auto& d=actors[1-i];
            const auto derived=fixed_exchange::detail::exchange(a,d,source.values.tile);
            if(derived.core.hit_core!=(i==0?99u:96u)||a.grown.pilot.reaction!=(i==0?59u:54u)||
               a.unit.limit!=(i==0?115u:105u))return Error::source;
            resolution::Input ri{resolution::Profile::sfc_ordinary_explicit_state_v1,
                resolution::NeutralEvidence::declared_neutral_fixture,
                resolution::StatusEncoding::sfc_raw_status_and_flag_words,
                derived.core.hit_core,a.grown.pilot.reaction,a.unit.limit,d.grown.pilot.reaction,d.unit.limit,
                0,0,i==0?0x100u:0u,0,0};
            next.attacks[i]={packet::Profile::explicit_neutral_normal_attack,ri,derived.core.damage_core,live.hp[1-i],saber_source::ps1_result_context_bit[i]};
            sfc_reference::OrdinaryResult upper{};
            if(sfc_reference::evaluate_resolved_ordinary({sfc_reference::FinalProfile::observed_sfc_neutral_ordinary,
               derived.core.damage_core,live.hp[1-i],true,false,true},upper)!=sfc_reference::Error::none||
               upper.lethal||upper.before_hp_cap>=live.hp[1-i])return Error::live_domain;
        }
        output=next;return Error::none;
    }catch(...){return Error::source;}
}
Error begin(State& out,const Battle& battle,const Source* source,const LiveCapture* live,Token& token) noexcept {
    if(!supported_policy(out.policy))return Error::policy;
    if(out.phase!=Phase::idle||forbidden_history(out))return Error::phase;
    if(out.owned_completed)return Error::limit;
    if(out.last_epoch==std::numeric_limits<std::uint64_t>::max()||
       out.last_owned_ticket==std::numeric_limits<std::uint64_t>::max())return Error::overflow;
    if(out.last_epoch||out.last_owned_ticket)return Error::limit;
    Route route=Route::none;auto e=classify(battle,route);if(e!=Error::none)return e;
    if(!source||!live||source->verified_source!=out.binding.source)return Error::source;
    if(live->capture_epoch!=1)return Error::identity;
    State next=out;next.active={1,1,Route::owned,battle};
    next.last_epoch=next.last_owned_ticket=1;next.admission_rng=out.rng;
    lethal::Input in{};e=prepare_owned(*source,*live,1,in);if(e!=Error::none)return e;
    if(lethal::prepare(in,out.rng,next.contract)!=lethal::Error::none||
       next.contract.outcome!=lethal::Outcome::no_kill||!next.contract.final_hp[0]||!next.contract.final_hp[1])return Error::packet;
    next.admitted_input=in;next.live=*live;next.active.admitted_snapshot=live->raw_snapshot;
    next.commit_records={};next.commit_entry_hp={};next.commit_finished_hp={};
    next.phase=Phase::admitted;out=next;token=next.active;return Error::none;
}
Error hook_route(const State& s,const Token& t,Route& route) noexcept {
    const auto e=owned(s,t);if(e!=Error::none)return e;
    route=Route::owned;return Error::none;
}
Error evasion(State& s,const Token& t) noexcept {
    const auto e=owned(s,t);if(e!=Error::none)return e;
    if(s.phase!=Phase::admitted&&s.phase!=Phase::published0)return Error::phase;
    s.phase=s.phase==Phase::admitted?Phase::evasion0:Phase::evasion1;return Error::none;
}
Error barrier(State& s,const Token& t) noexcept {
    const auto e=owned(s,t);if(e!=Error::none)return e;
    if(s.phase!=Phase::evasion0&&s.phase!=Phase::evasion1)return Error::phase;
    s.phase=s.phase==Phase::evasion0?Phase::barrier0:Phase::barrier1;return Error::none;
}
Error publish(State& s,const Token& t,std::uint32_t direction,packet::Packet& output) noexcept {
    const auto e=owned(s,t);if(e!=Error::none)return e;
    if(direction>1||(direction==0?s.phase!=Phase::barrier0:s.phase!=Phase::barrier1))return Error::phase;
    State next=s;
    if(direction==0)next.rng=next.contract.after;
    next.phase=direction==0?Phase::published0:Phase::published1;
    const auto result=next.contract.generated[direction];s=next;output=result;return Error::none;
}
Error commit_enter(State& s,const Token& t,const lethal::ResultRecords& records,
                   const std::array<std::uint32_t,2>& hp) noexcept {
    const auto e=owned(s,t);if(e!=Error::none)return e;
    if(s.phase!=Phase::published1)return Error::phase;
    if(lethal::check_result_records(s.contract,records)!=lethal::Error::none)return Error::records;
    if(lethal::check_actor_hp(s.contract,lethal::HpBoundary::admitted_current,hp)!=lethal::Error::none)return Error::hp;
    s.commit_records=records;s.commit_entry_hp=hp;s.phase=Phase::committing;return Error::none;
}
Error commit_finish(State& s,const Token& t,const lethal::ResultRecords& records,
                    const std::array<std::uint32_t,2>& hp,const CommitTail& tail) noexcept {
    const auto e=owned(s,t);if(e!=Error::none)return e;
    if(s.phase!=Phase::committing)return Error::phase;
    if(!tail.original_preserved_frame_verified||tail.sp!=t.battle.entry_sp||
       tail.ra!=t.battle.caller_ra||tail.latched_return!=t.battle.caller_ra||tail.v0!=0x6001)return Error::frame;
    if(lethal::check_result_records(s.contract,records)!=lethal::Error::none||
       records.flags!=s.commit_records.flags||records.damage!=s.commit_records.damage)return Error::records;
    if(lethal::check_actor_hp(s.contract,lethal::HpBoundary::committed_current,hp)!=lethal::Error::none||
       s.commit_entry_hp!=s.live.hp||!hp[0]||!hp[1])return Error::hp;
    s.commit_finished_hp=hp;s.phase=Phase::awaiting_cleanup;return Error::none;
}
Error complete_cleanup(State& s,const Token& t,const CleanupWitness& witness) noexcept {
    const auto e=owned(s,t);if(e!=Error::none)return e;
    if(s.phase!=Phase::awaiting_cleanup)return Error::phase;
    if(!equal(witness.token,t))return Error::token;
    if(lethal::check_result_records(s.contract,s.commit_records)!=lethal::Error::none||
       s.commit_entry_hp!=s.live.hp||s.commit_finished_hp!=s.contract.final_hp)return Error::records;
    if(witness.reviewed_trace!=s.binding.cleanup_trace||!witness.subdispatcher_restored||
       !witness.vm_class6_dispatched||!witness.title_extension_returned||!witness.normal_script_resumed||
       witness.dead_unit_cleanup_complete||!witness.fixed_pair_alive||witness.retired_enemy_preserved||
       witness.disposition!=DeathDisposition::none)return Error::cleanup_incomplete;
    State next=s;next.owned_completed=1;next.terminal=Terminal::one_owned_complete;next.phase=Phase::terminal;
    next.active={};next.live={};next.admitted_input={};next.admission_rng={};next.contract={};
    next.commit_records={};next.commit_entry_hp={};next.commit_finished_hp={};
    s=next;return Error::none;
}
} // namespace srw3::ordinary_gm_saber_v3
