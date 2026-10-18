#include "gundam_rifle_owner.hpp"
#include <algorithm>

namespace srw3::gundam_rifle_owner {
namespace {
bool nonzero(const Digest& d) { return std::any_of(d.begin(),d.end(),[](auto x){return x!=0;}); }
bool same_moment(const source::AdmissionMoment& a,const source::AdmissionMoment& b) {
    return a.session==b.session&&a.generation==b.generation&&a.capture==b.capture&&a.tick==b.tick;
}
bool valid_moment(const source::AdmissionMoment& a) {
    return a.session&&a.generation&&a.capture&&a.tick;
}
bool same(const Mutable& a,const Mutable& b) {
    return a.hp==b.hp&&a.en==b.en&&a.morale==b.morale&&a.map_flags==b.map_flags&&a.ammo==b.ammo;
}
bool zero_costs(const Costs& c) {
    for(const auto* a:{&c.en16,&c.en18,&c.en1a,&c.special1b})for(auto v:*a)if(v)return false;
    return true;
}
bool calc_vm(const Vm& v) {
    return v.operand==0x80011e50u&&v.depth==1&&v.stack[0]==0x80011375u;
}
bool commit_vm(const Vm& v) {
    return v.operand==0x80011eefu&&v.depth==2&&v.stack[0]==0x80011375u&&v.stack[1]==0x80011e8au;
}
bool records_match(const Records& r,const arithmetic::Output& a,bool displayed) {
    const auto& p=a.packet.primary;
    return r.primary_flags==p.ps1_flags&&r.primary_damage==p.arithmetic.damage_result&&
        r.primary_display==(displayed?0u:p.arithmetic.damage_result)&&
        r.secondary_flags==0&&r.secondary_damage==0&&r.secondary_display==0;
}
bool restored(const Frame& a,const Frame& b) {
    return a.sp==b.sp&&a.ra==b.ra&&a.saved==b.saved&&a.v0==0x6001;
}
}

bool Owner::token_matches(const Token& t) const noexcept {
    return t.session_&&t.session_==token_.session_&&t.generation_==token_.generation_&&
        t.capture_==token_.capture_&&t.identity_==token_.identity_;
}
bool Owner::stamp(const source::AdmissionMoment& m) const noexcept {
    return valid_moment(m)&&m.session==last_.session&&m.generation==last_.generation&&
        m.capture>last_.capture&&m.tick>=last_.tick;
}
bool Owner::boundary(const Boundary& b,const Mutable& expected) const noexcept {
    return stamp(b.moment)&&b.immutable_identity==token_.identity_&&
        b.current_reader_verified&&b.native_contract_verified&&same(b.raw,expected);
}
Error Owner::initialize(Policy p,const Binding& b,const resolution::RngState& r) noexcept {
    if(phase_!=Phase::absent)return Error::state;
    if(p!=Policy::explicit_nonlethal_one_shot||!nonzero(b.rules)||!nonzero(b.native_contract)||!nonzero(b.cleanup_contract))return Error::binding;
    if(r.byte_pointer>126||(r.byte_pointer&1))return Error::binding;
    binding_=b;rng_=r;phase_=Phase::idle;return Error::none;
}
Error Owner::begin(const std::vector<std::uint8_t>& rom,const std::vector<std::uint8_t>& boot,
                  const source::Request& request,const source::LiveFacts& facts,
                  const source::AdmissionMoment& moment,const arithmetic::ResolutionDeclarations& declarations,
                  const Admission& a,Token& output) noexcept {
    if(phase_!=Phase::idle)return Error::state;
    if(!valid_moment(moment)||!same_moment(moment,a.at.moment)||!nonzero(a.at.immutable_identity)||
       !a.at.current_reader_verified||!a.at.native_contract_verified||
       !a.ordinary_stationary_action_verified||!a.neutral_modifiers_and_response_verified||
       !a.direct_single_pilot_graph_closed||!a.roots_rows_resources_nonaliasing_verified)return Error::declaration;
    if(!calc_vm(a.vm)||a.frame.sp<0x800009b8u||a.frame.sp>0x801fffecu||(a.frame.sp&3u)||
       a.frame.ra!=0x80093528u||a.frame.v0!=0x8009426cu||a.outer_ra!=0x80069af4u||a.calculation_target!=0x8009426cu||
       a.commit_target!=0x800957a8u)return Error::frame;
    // The original prefix overwrites bits0..14 and damage. Only bit15 survives.
    if(a.retained.primary_flags>65535||a.retained.secondary_flags>65535||
       ((a.retained.primary_flags|a.retained.secondary_flags)&0x8000u))return Error::records;
    if(a.at.raw.hp!=std::array<std::uint32_t,2>{{facts.player.hp,facts.enemy.hp}}||
       a.at.raw.en!=std::array<std::uint32_t,2>{{facts.player.en,facts.enemy.en}}||
       a.at.raw.morale!=std::array<std::uint32_t,2>{{facts.player.morale,facts.enemy.morale}}||
       a.at.raw.ammo[0][0]!=facts.current_ammo)return Error::resource;
    // Deliberately narrow initial ordinary setup. These are checked current
    // declarations, never values copied out of the previous saved state.
    if(a.at.raw.hp!=std::array<std::uint32_t,2>{{1500,800}}||
       a.at.raw.en!=std::array<std::uint32_t,2>{{100,96}}||
       a.at.raw.morale!=std::array<std::uint32_t,2>{{100,100}}||
       ((a.at.raw.map_flags[0]|a.at.raw.map_flags[1])&0x10000004u))return Error::declaration;
    try {
        Owner next=*this;auto next_rng=rng_;arithmetic::Output value{};
        if(arithmetic::evaluate_declared(rom,boot,request,facts,moment,declarations,next_rng,value)!=arithmetic::Error::none)return Error::source;
        const auto& p=value.packet.primary;
        if(p.arithmetic.lethal||p.arithmetic.damage_result>=facts.enemy.hp||(p.ps1_flags&8u))return Error::lethal;
        if(value.runtime_ready||value.packet.runtime_ready||value.packet.secondary_damage||
           value.packet.secondary_ps1_flags||value.packet.secondary_draws||value.packet.sfc_response_flag!=0x400||
           (p.ps1_flags&~6u)||p.resolution.heat||p.resolution.heat_applied)return Error::source;
        next.pending_rng_=next_rng;next.arithmetic_=value;next.admission_=a;next.last_=moment;
        next.token_.session_=moment.session;next.token_.generation_=moment.generation;
        next.token_.capture_=moment.capture;next.token_.identity_=a.at.immutable_identity;
        next.phase_=Phase::admitted;output=next.token_;*this=next;return Error::none;
    }catch(...){return Error::source;}
}
Error Owner::evasion(const Token& t,const Evasion& e) noexcept {
    if(!token_matches(t))return Error::stale;
    if(phase_!=Phase::admitted&&phase_!=Phase::published0)return Error::sequence;
    const std::uint32_t i=phase_==Phase::admitted?0u:1u,c=admission_.frame.sp-0x7c0u;
    if(!boundary(e.at,admission_.at.raw)||!e.at.source_prepared_consistent)return Error::declaration;
    if(e.direction!=i||e.other!=1-i||e.frame.sp!=c||e.frame.ra!=0x80094624u||
       e.saved_caller_ra!=admission_.frame.ra||e.robot_argument!=c+0x380u||e.pilot_argument!=c+0x710u)return Error::frame;
    last_=e.at.moment;phase_=i?Phase::evasion1:Phase::evasion0;return Error::none;
}
Error Owner::barrier(const Token& t,const Barrier& b) noexcept {
    if(!token_matches(t))return Error::stale;
    if(phase_!=Phase::evasion0)return Error::sequence;
    const auto c=admission_.frame.sp-0x7c0u;
    if(!boundary(b.at,admission_.at.raw)||!b.at.source_prepared_consistent)return Error::declaration;
    if(b.direction||b.frame.sp!=c-0x38u||b.frame.ra!=0x80094d40u||b.descriptor!=0x8015a428u||
       b.builder_saved_ra!=0x800947dcu||b.caller_saved_ra!=admission_.frame.ra||
       b.robot_argument!=c+0x1d0u||b.action_argument!=1||b.receiver_copy!=c+0x10u||
       b.other_action!=0xfbu||b.extra)return Error::frame;
    last_=b.at.moment;phase_=Phase::barrier0;return Error::none;
}
Error Owner::prepare_publication(const Token& t,const PublicationSite& p,Owner& output,Publication& publication) const noexcept {
    if(!token_matches(t))return Error::stale;
    if(phase_!=Phase::barrier0)return Error::sequence;
    if(!boundary(p.at,admission_.at.raw)||!p.at.source_prepared_consistent)return Error::declaration;
    const auto c=admission_.frame.sp-0x7c0u,u=c-0x1f8u;
    if(p.direction||p.other!=1||p.frame.sp!=u||p.frame.ra!=0x80094a00u||p.result!=0x8013c110u||
       p.saved_ra!=0x80094a00u||p.caller_saved_ra!=admission_.frame.ra||p.defender_descriptor!=0x8015d948u||
       p.attacker_robot!=c+0x1d0u||p.attacker_pilot!=c+0x6e0u||p.defender_robot!=c+0x380u||
       p.defender_pilot!=c+0x710u||p.fp_defender_robot!=c+0x380u||p.support_byte!=255||p.support_word!=255)return Error::frame;
    if(p.prefix_flags||!zero_costs(p.costs))return Error::records;
    Owner next=*this;next.rng_=pending_rng_;next.last_=p.at.moment;next.phase_=Phase::published0;
    Publication proposed{0x8013c110u,arithmetic_.packet.primary.ps1_flags,arithmetic_.packet.primary.arithmetic.damage_result};
    output=next;publication=proposed;return Error::none;
}
Error Owner::producer_finish(const Token& t,const ProducerTail& p) noexcept {
    if(!token_matches(t))return Error::stale;
    if(phase_!=Phase::evasion1)return Error::sequence;
    if(!boundary(p.at,admission_.at.raw))return Error::declaration;
    if(!calc_vm(p.vm)||!restored(p.frame,admission_.frame)||p.latched_return!=admission_.frame.ra)return Error::frame;
    if(!records_match(p.records,arithmetic_,false)||!zero_costs(p.costs))return Error::records;
    last_=p.at.moment;phase_=Phase::calculated;return Error::none;
}
Error Owner::commit_enter(const Token& t,const CommitEntry& c) noexcept {
    if(!token_matches(t))return Error::stale;
    if(phase_!=Phase::calculated)return Error::sequence;
    if(!boundary(c.at,admission_.at.raw))return Error::declaration;
    if(!commit_vm(c.vm)||c.frame.sp!=admission_.frame.sp||c.frame.ra!=0x80093528u||
       c.frame.v0!=0x800957a8u||c.outer_ra!=0x80069af4u||c.table_base!=0x80122760u)return Error::frame;
    if(!records_match(c.records,arithmetic_,true)||!zero_costs(c.costs))return Error::records;
    commit_=c;last_=c.at.moment;phase_=Phase::committing;return Error::none;
}
Error Owner::commit_finish(const Token& t,const CommitTail& c) noexcept {
    if(!token_matches(t))return Error::stale;
    if(phase_!=Phase::committing)return Error::sequence;
    Mutable expected=commit_.at.raw;
    expected.hp[1]-=arithmetic_.packet.primary.arithmetic.damage_result;
    --expected.ammo[0][0];
    if(arithmetic_.packet.primary.resolution.hit)++expected.morale[1];
    for(auto& f:expected.map_flags)f|=0x20000000u;
    if(!boundary(c.at,expected))return Error::resource;
    if(!commit_vm(c.vm)||!restored(c.frame,commit_.frame)||c.latched_return!=commit_.frame.ra)return Error::frame;
    if(!records_match(c.records,arithmetic_,true)||!zero_costs(c.costs))return Error::records;
    last_=c.at.moment;phase_=Phase::committed;return Error::none;
}
Error Owner::cleanup(const Token& t,const Cleanup& c) noexcept {
    if(!token_matches(t))return Error::stale;
    if(phase_!=Phase::committed&&phase_!=Phase::removal_returned&&phase_!=Phase::inner_returned)return Error::sequence;
    if(!stamp(c.moment)||c.immutable_identity!=token_.identity_||!c.original_causal_return_verified||
       !c.fixed_pair_identity_and_alive_verified||!c.no_unit_retired_verified||!c.native_contract_verified)return Error::cleanup;
    Phase next=Phase::terminal;
    if(phase_==Phase::committed){
        if(c.site!=CleanupSite::removal_return||c.returned_from_operand!=0x80011f47u||
           c.vm.operand!=0x80011f49u||c.vm.depth!=2||c.vm.stack[0]!=0x80011375u||c.vm.stack[1]!=0x80011e8au||c.next_opcode!=0x89)return Error::cleanup;
        next=Phase::removal_returned;
    }else if(phase_==Phase::removal_returned){
        if(c.site!=CleanupSite::inner_pop||c.returned_from_operand!=0x80011f51u||
           c.vm.operand!=0x80011e8bu||c.vm.depth!=1||c.vm.stack[0]!=0x80011375u||c.next_opcode!=0x89)return Error::cleanup;
        next=Phase::inner_returned;
    }else if(c.site!=CleanupSite::outer_pop||c.returned_from_operand!=0x80011e95u||
             c.vm.operand!=0x80011376u||c.vm.depth!=0||c.next_opcode!=0x12)return Error::cleanup;
    last_=c.moment;phase_=next;return Error::none;
}
}
