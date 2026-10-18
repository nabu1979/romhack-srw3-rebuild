#include "trial_model.hpp"
#include <limits>
#include <tuple>

namespace srw3::sfc_owned_lethal_trial {
namespace {
bool supported_policy(Policy p) noexcept {
    return p==Policy::explicit_experimental_mixed_reference||
        p==Policy::explicit_experimental_post_enemy_reference_once;
}
bool nonzero(const Digest& d) noexcept { for(auto v:d) if(v) return true; return false; }
bool same(const ActorKey& a,const ActorKey& b) noexcept {
    return std::tie(a.slot,a.row,a.robot,a.pilot)==std::tie(b.slot,b.row,b.robot,b.pilot);
}
bool same(const Battle& a,const Battle& b) noexcept {
    return same(a.actors[0],b.actors[0]) && same(a.actors[1],b.actors[1]) &&
        a.occupied_rows_verified==b.occupied_rows_verified &&
        a.ordinary_dispatch_verified==b.ordinary_dispatch_verified &&
        a.entry_sp==b.entry_sp && a.caller_ra==b.caller_ra && a.raw_identity==b.raw_identity;
}
bool touches_fixed(const Battle& b) noexcept {
    for(const auto& a:b.actors) for(const auto& f:fixed_actors) if(a.slot==f.slot) return true;
    return false;
}
bool touches_retired_enemy(const Battle& b) noexcept {
    for(const auto& a:b.actors)
        if(a.slot==fixed_actors[0].slot||a.row==fixed_actors[0].row)return true;
    return false;
}
bool post_reference_available(const State& s) noexcept {
    return s.policy==Policy::explicit_experimental_post_enemy_reference_once&&
        s.terminal==Terminal::owned_death&&s.owned_enemy_retired&&
        !s.post_death_reference_completed&&s.owned_completed>0;
}
bool same_rng(const resolution::RngState& a,const resolution::RngState& b) noexcept {
    return a.words==b.words&&a.byte_pointer==b.byte_pointer;
}
bool has_kill(const lethal::ResultRecords& records) noexcept {
    return (records.flags[0]&8u)||(records.flags[1]&8u);
}
bool commit_death(const State& s,bool finished) noexcept {
    if(s.active.route==Route::owned)return s.contract.outcome!=lethal::Outcome::no_kill;
    return has_kill(s.commit_records)||(finished&&
        (s.commit_finished_hp[0]==0||s.commit_finished_hp[1]==0));
}
Error active(const State& s,const Token& t) noexcept {
    if(!supported_policy(s.policy)) return Error::policy;
    if(s.phase==Phase::absent||s.phase==Phase::idle||s.phase==Phase::terminal) return Error::phase;
    if(!equal(s.active,t)) return Error::token;
    if(t.epoch!=s.last_epoch||t.owned_ticket!=s.last_owned_ticket) return Error::token;
    if(t.route!=Route::owned&&t.route!=Route::reference)return Error::wrong_route;
    if(t.post_death_reference){
        if(!post_reference_available(s))return Error::token;
        if(t.route!=Route::reference)return Error::wrong_route;
        Route classified=Route::none;
        const auto e=classify(t.battle,classified);if(e!=Error::none)return e;
        if(classified!=Route::reference)return Error::wrong_route;
        if(touches_retired_enemy(t.battle))return Error::target_mapping;
    }else if(s.terminal!=Terminal::none||s.post_death_reference_completed||s.owned_enemy_retired)return Error::token;
    const bool published=t.route==Route::owned&&
        (s.phase==Phase::published0||s.phase==Phase::evasion1||s.phase==Phase::barrier1||
         s.phase==Phase::published1||s.phase==Phase::committing||s.phase==Phase::awaiting_cleanup);
    if(!same_rng(s.rng,published?s.contract.after:s.admission_rng))return Error::packet;
    if(t.route==Route::owned&&(s.live.capture_epoch!=t.epoch||s.live.raw_snapshot!=t.admitted_snapshot))return Error::token;
    return Error::none;
}
Error owned(const State& s,const Token& t) noexcept {
    const auto e=active(s,t); if(e!=Error::none)return e;
    if(t.route!=Route::owned)return Error::wrong_route;
    return lethal::validate_against(s.contract,s.admitted_input,s.admission_rng)==lethal::Error::none?Error::none:Error::packet;
}
bool fixed_selection(const fixed_exchange::Selection& a,const fixed_exchange::Selection& b) noexcept {
    return std::tie(a.ps1_robot,a.ps1_pilot,a.ps1_weapon,a.unit_id,a.pilot_id,
                    a.pilot_alias,a.weapon_id,a.level,a.morale)==
           std::tie(b.ps1_robot,b.ps1_pilot,b.ps1_weapon,b.unit_id,b.pilot_id,
                    b.pilot_alias,b.weapon_id,b.level,b.morale);
}
} // namespace

bool equal(const Token& a,const Token& b) noexcept {
    return a.epoch==b.epoch && a.owned_ticket==b.owned_ticket && a.route==b.route && same(a.battle,b.battle)&&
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
    output=same(b.actors[0],fixed_actors[0])&&same(b.actors[1],fixed_actors[1])?Route::owned:Route::reference;
    return Error::none;
}
Error prepare_owned(const Source& source,const LiveCapture& live,std::uint32_t index,lethal::Input& output) noexcept {
    if(index<1||index>2)return Error::limit;
    if(!nonzero(source.verified_source))return Error::source;
    if(!live.fixed_fields_verified||!nonzero(live.raw_snapshot)||
       live.maximum_hp!=std::array<std::uint32_t,2>{800,900}||
       live.en[1]!=80||(live.en[0]!=91&&(index!=2||live.en[0]!=96))||
       live.gm_ammo<1||live.gm_ammo>8)return Error::live_domain;
    for(unsigned i=0;i<2;++i){
        if(!live.hp[i]||live.hp[i]>live.maximum_hp[i]||live.morale[i]<100||live.morale[i]>102||
           live.map_flags[i]>255u||(live.map_flags[i]&6u)||live.linked_target[i]!=255u)return Error::live_domain;
        if(!fixed_selection(source.values.actors[i].selected,fixed_exchange::selections[i])||
           source.capability[i]!=0||source.attributes[i]!=(i==0?0x40u:0x120u))return Error::source;
    }
    if(index==1&&(live.hp!=live.maximum_hp||live.morale!=std::array<std::uint32_t,2>{100,100}||live.gm_ammo!=8))return Error::live_domain;
    try {
        auto actors=source.values.actors;
        for(unsigned i=0;i<2;++i)actors[i].selected.morale=live.morale[i];
        lethal::Input next{};
        next.profile=lethal::Profile::fixed_pair_two_normal_unlinked_current_hp_v1;
        next.pair_evidence=lethal::PairEvidence::caller_verified_fixed_pair;
        next.current_hp=live.hp;next.maximum_hp=live.maximum_hp;
        next.map_flags=live.map_flags;next.linked_target=live.linked_target;
        for(unsigned i=0;i<2;++i){
            const auto& a=actors[i];const auto& d=actors[1-i];
            const auto derived=fixed_exchange::detail::exchange(a,d,source.values.tile);
            if(derived.core.hit_core!=(i==0?99u:86u)||a.grown.pilot.reaction!=(i==0?59u:54u)||
               a.unit.limit!=(i==0?115u:105u))return Error::source;
            resolution::Input ri{resolution::Profile::sfc_ordinary_explicit_state_v1,
                resolution::NeutralEvidence::declared_neutral_fixture,
                resolution::StatusEncoding::sfc_raw_status_and_flag_words,
                derived.core.hit_core,a.grown.pilot.reaction,a.unit.limit,d.grown.pilot.reaction,d.unit.limit,
                0,0,i==0?0x100u:0u,0,0};
            next.attacks[i]={packet::Profile::explicit_neutral_normal_attack,ri,derived.core.damage_core,live.hp[1-i],i==0?1u:0u};
            // Preserve fixture-v1's full-HP first-battle upper-bound eligibility.
            if(index==1){
                sfc_reference::OrdinaryResult upper{};
                if(sfc_reference::evaluate_resolved_ordinary({sfc_reference::FinalProfile::observed_sfc_neutral_ordinary,
                   derived.core.damage_core,live.hp[1-i],true,false,true},upper)!=sfc_reference::Error::none||upper.lethal)
                    return Error::live_domain;
            }
        }
        output=next;return Error::none;
    }catch(...){return Error::source;}
}
Error begin(State& out,const Battle& battle,const Source* source,const LiveCapture* live,Token& token) noexcept {
    if(!supported_policy(out.policy))return Error::policy;
    const bool post_reference=out.phase==Phase::terminal&&post_reference_available(out);
    if(out.phase!=Phase::idle&&!post_reference)return Error::phase;
    if(!post_reference&&(out.terminal!=Terminal::none||out.post_death_reference_completed||out.owned_enemy_retired))return Error::phase;
    if(!post_reference&&out.owned_completed>=2)return Error::limit;
    if(out.last_epoch==std::numeric_limits<std::uint64_t>::max())return Error::overflow;
    Route route=Route::none;auto e=classify(battle,route);if(e!=Error::none)return e;
    if(post_reference){
        if(route!=Route::reference)return Error::wrong_route;
        if(touches_retired_enemy(battle))return Error::target_mapping;
    }
    State next=out;next.active={out.last_epoch+1,out.last_owned_ticket,route,battle};
    next.active.post_death_reference=post_reference;
    next.last_epoch=next.active.epoch;next.live={};next.admitted_input={};
    next.admission_rng=out.rng;next.contract={};next.death_path=false;
    next.commit_records={};next.commit_entry_hp={};next.commit_finished_hp={};
    if(route==Route::owned){
        if(!source||!live||source->verified_source!=out.binding.source)return Error::source;
        if(live->capture_epoch!=next.active.epoch)return Error::identity;
        if(out.last_owned_ticket==std::numeric_limits<std::uint64_t>::max())return Error::overflow;
        lethal::Input in{};e=prepare_owned(*source,*live,out.owned_completed+1,in);if(e!=Error::none)return e;
        if(lethal::prepare(in,out.rng,next.contract)!=lethal::Error::none)return Error::packet;
        next.admitted_input=in;next.live=*live;next.active.admitted_snapshot=live->raw_snapshot;
        next.last_owned_ticket=out.last_owned_ticket+1;next.active.owned_ticket=next.last_owned_ticket;
    }else{
        next.any_reference_seen=true;
        next.reference_touched_fixed_actor|=touches_fixed(battle);
    }
    next.phase=Phase::admitted;out=next;token=next.active;return Error::none;
}
Error hook_route(const State& s,const Token& t,Route& route) noexcept {
    const auto e=active(s,t);if(e!=Error::none)return e;
    route=t.route;return Error::none;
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
    const auto packet=next.contract.generated[direction];s=next;output=packet;return Error::none;
}
Error commit_enter(State& s,const Token& t,const lethal::ResultRecords& records,
                   const std::array<std::uint32_t,2>& hp) noexcept {
    const auto e=active(s,t);if(e!=Error::none)return e;
    if(t.route==Route::owned){
        const auto oe=owned(s,t);if(oe!=Error::none)return oe;
        if(s.phase!=Phase::published1)return Error::phase;
        if(lethal::check_result_records(s.contract,records)!=lethal::Error::none)return Error::records;
        if(lethal::check_actor_hp(s.contract,lethal::HpBoundary::admitted_current,hp)!=lethal::Error::none)return Error::hp;
    }else{
        if(s.phase!=Phase::admitted)return Error::phase;
        if(t.post_death_reference&&has_kill(records))return Error::records;
        for(unsigned i=0;i<2;++i){
            if(records.flags[i]>65535u||records.damage[i]>65535u)return Error::records;
            if(hp[i]==0||hp[i]>65535u)return Error::hp;
        }
    }
    s.commit_records=records;s.commit_entry_hp=hp;
    s.death_path=commit_death(s,false);
    s.phase=Phase::committing;return Error::none;
}
Error commit_finish(State& s,const Token& t,const lethal::ResultRecords& records,
                    const std::array<std::uint32_t,2>& hp,const CommitTail& tail) noexcept {
    const auto e=active(s,t);if(e!=Error::none)return e;
    if(s.phase!=Phase::committing)return Error::phase;
    if(s.death_path!=commit_death(s,false))return Error::records;
    if(!tail.original_preserved_frame_verified||tail.sp!=t.battle.entry_sp||
       tail.ra!=t.battle.caller_ra||tail.latched_return!=t.battle.caller_ra||tail.v0!=0x6001)return Error::frame;
    if(t.route==Route::owned){
        const auto oe=owned(s,t);if(oe!=Error::none)return oe;
        if(lethal::check_result_records(s.contract,records)!=lethal::Error::none)return Error::records;
        if(lethal::check_actor_hp(s.contract,lethal::HpBoundary::committed_current,hp)!=lethal::Error::none)return Error::hp;
    }else{
        if(records.flags!=s.commit_records.flags||records.damage!=s.commit_records.damage)return Error::records;
        if(t.post_death_reference&&has_kill(records))return Error::records;
        for(unsigned i=0;i<2;++i){
            if(s.commit_entry_hp[i]==0||s.commit_entry_hp[i]>65535u||hp[i]>s.commit_entry_hp[i]||
               (t.post_death_reference&&hp[i]==0))return Error::hp;
        }
    }
    s.commit_finished_hp=hp;s.death_path=commit_death(s,true);
    s.phase=Phase::awaiting_cleanup;return Error::none;
}
Error complete_cleanup(State& s,const Token& t,const CleanupWitness& witness) noexcept {
    const auto e=active(s,t);if(e!=Error::none)return e;
    if(s.phase!=Phase::awaiting_cleanup)return Error::phase;
    if(t.route==Route::owned){const auto oe=owned(s,t);if(oe!=Error::none)return oe;}
    if(s.death_path!=commit_death(s,true))return Error::records;
    if(!equal(witness.token,t))return Error::token;
    // A script-reported fixed-actor loss is also a death requiring proof, even
    // when it was not indicated by this battle's original result records.
    const bool death=s.death_path||
        (t.route==Route::reference&&!t.post_death_reference&&!witness.fixed_pair_alive);
    if(witness.reviewed_trace!=s.binding.cleanup_trace||!witness.subdispatcher_restored||
       !witness.vm_class6_dispatched||!witness.title_extension_returned||!witness.normal_script_resumed||
       (death&&!witness.dead_unit_cleanup_complete))return Error::cleanup_incomplete;
    const auto required_disposition=!death?DeathDisposition::none:
        t.route==Route::reference?DeathDisposition::reference_original_path_complete:
        s.contract.outcome==lethal::Outcome::first_kill?DeathDisposition::side1_allied_event_resolved:
        DeathDisposition::side0_enemy_removed;
    if(witness.disposition!=required_disposition)return Error::cleanup_incomplete;
    if(t.post_death_reference){
        if(!witness.retired_enemy_preserved||witness.fixed_pair_alive||s.death_path||
           has_kill(s.commit_records)||s.commit_entry_hp[0]==0||s.commit_entry_hp[1]==0||
           s.commit_finished_hp[0]==0||s.commit_finished_hp[1]==0||
           witness.disposition!=DeathDisposition::none)return Error::cleanup_incomplete;
    }else if(witness.retired_enemy_preserved)return Error::cleanup_incomplete;
    if(t.route==Route::reference&&witness.fixed_pair_alive){
        for(unsigned i=0;i<2;++i)for(const auto& f:fixed_actors)
            if(same(t.battle.actors[i],f)&&s.commit_finished_hp[i]==0)return Error::cleanup_incomplete;
    }
    State next=s;
    if(t.route==Route::owned){
        if(next.owned_completed>=2)return Error::limit;
        ++next.owned_completed;
        if(next.death_path){
            next.terminal=Terminal::owned_death;
            next.owned_enemy_retired=s.contract.outcome==lethal::Outcome::counter_kill&&
                witness.disposition==DeathDisposition::side0_enemy_removed;
        }else if(next.owned_completed==2)next.terminal=Terminal::two_owned_complete;
    }else if(t.post_death_reference)next.post_death_reference_completed=true;
    else if(!witness.fixed_pair_alive)next.terminal=Terminal::fixed_actor_lost_in_reference;
    if(t.route==Route::owned&&next.death_path&&witness.fixed_pair_alive)return Error::cleanup_incomplete;
    if(t.route==Route::owned&&!next.death_path&&!witness.fixed_pair_alive)return Error::cleanup_incomplete;
    next.phase=next.terminal==Terminal::none?Phase::idle:Phase::terminal;
    next.active={};next.live={};next.admitted_input={};next.admission_rng={};next.contract={};next.death_path=false;
    next.commit_records={};next.commit_entry_hp={};next.commit_finished_hp={};
    s=next;return Error::none;
}
} // namespace srw3::sfc_owned_lethal_trial
