#pragma once
#include "gundam_rifle_owner.hpp"
#include "../sfc-gundam-rifle-source/test_support.hpp"
#include <stdexcept>
namespace owner_test {
namespace o=srw3::gundam_rifle_owner;
inline unsigned checks=0;
inline void check(bool x){++checks;if(!x)throw std::runtime_error("owner check "+std::to_string(checks));}
inline bool same_rng(const o::resolution::RngState&a,const o::resolution::RngState&b){return a.words==b.words&&a.byte_pointer==b.byte_pointer;}
struct Fixture {
    o::Owner owner{};o::Token token{};o::source::Request request=test_support::request();
    o::source::LiveFacts facts=test_support::facts();o::source::AdmissionMoment moment=test_support::moment();
    o::arithmetic::ResolutionDeclarations declarations{true,true};o::Admission admission{};
    o::Publication published{};
    explicit Fixture(unsigned seed=1){
        facts.player.hp=facts.player.max_hp=1500;facts.enemy.hp=facts.enemy.max_hp=800;
        facts.player.en=100;facts.enemy.en=96;
        facts.player.max_en=facts.enemy.max_en=100;
        facts.current_ammo=10;
        o::Binding binding{};binding.rules[0]=1;binding.native_contract[0]=2;binding.cleanup_contract[0]=3;
        o::resolution::RngState rng{};for(unsigned i=0;i<64;++i)rng.words[i]=static_cast<std::uint16_t>(seed*991u+i*17u);
        check(owner.initialize(o::Policy::explicit_nonlethal_one_shot,binding,rng)==o::Error::none);
        admission.at.moment=moment;admission.at.immutable_identity[0]=5;
        admission.at.current_reader_verified=admission.at.native_contract_verified=true;
        admission.at.raw.hp={1500,800};admission.at.raw.en={100,96};admission.at.raw.morale={100,100};
        admission.at.raw.map_flags={0x08000000,0x08000000};
        for(auto& row:admission.at.raw.ammo)row.fill(255);
        admission.at.raw.ammo[0][0]=10;admission.at.raw.ammo[0][1]=5;admission.at.raw.ammo[1][0]=5;
        admission.frame.sp=0x801ff000;admission.frame.ra=0x80093528;admission.frame.v0=0x8009426c;
        for(unsigned i=0;i<9;++i)admission.frame.saved[i]=100u+i;
        admission.vm={0x80011e50,1,{0x80011375,0}};
        admission.outer_ra=0x80069af4;admission.calculation_target=0x8009426c;admission.commit_target=0x800957a8;
        admission.retained.primary_flags=0x23;admission.retained.primary_damage=167;
        admission.ordinary_stationary_action_verified=admission.neutral_modifiers_and_response_verified=true;
        admission.direct_single_pilot_graph_closed=admission.roots_rows_resources_nonaliasing_verified=true;
    }
    o::Boundary at(unsigned n)const{auto b=admission.at;b.moment.capture+=n;b.moment.tick+=n;b.source_prepared_consistent=true;return b;}
    o::Error begin(const std::vector<std::uint8_t>&r={},const std::vector<std::uint8_t>&b={}){return owner.begin(r,b,request,facts,moment,declarations,admission,token);}
    o::Evasion ev(unsigned direction)const{
        o::Evasion e{};e.at=at(direction?4:1);const auto c=admission.frame.sp-0x7c0u;
        e.frame.sp=c;e.frame.ra=0x80094624;e.direction=direction;e.other=1-direction;
        e.saved_caller_ra=admission.frame.ra;e.robot_argument=c+0x380;e.pilot_argument=c+0x710;return e;
    }
    o::Barrier barrier()const{
        o::Barrier b{};b.at=at(2);const auto c=admission.frame.sp-0x7c0u;
        b.frame.sp=c-0x38;b.frame.ra=0x80094d40;b.descriptor=0x8015a428;
        b.builder_saved_ra=0x800947dc;b.caller_saved_ra=admission.frame.ra;b.robot_argument=c+0x1d0;
        b.action_argument=1;b.receiver_copy=c+0x10;b.other_action=0xfb;return b;
    }
    o::PublicationSite pub()const{
        o::PublicationSite p{};p.at=at(3);const auto c=admission.frame.sp-0x7c0u;
        p.frame.sp=c-0x1f8;p.frame.ra=0x80094a00;p.other=1;p.result=0x8013c110;
        p.saved_ra=0x80094a00;p.caller_saved_ra=admission.frame.ra;p.defender_descriptor=0x8015d948;
        p.attacker_robot=c+0x1d0;p.attacker_pilot=c+0x6e0;p.defender_robot=c+0x380;
        p.defender_pilot=c+0x710;p.fp_defender_robot=p.defender_robot;p.support_byte=p.support_word=255;return p;
    }
    void to_publication(){
        const auto old=owner.rng();check(owner.evasion(token,ev(0))==o::Error::none);check(owner.barrier(token,barrier())==o::Error::none);
        o::Owner next{};check(owner.prepare_publication(token,pub(),next,published)==o::Error::none);
        check(owner.phase()==o::Phase::barrier0&&same_rng(owner.rng(),old));owner=next;
    }
    o::Records records(bool display_consumed)const{return {published.flags,published.s2_damage,display_consumed?0u:published.s2_damage,0,0,0};}
    o::ProducerTail producer()const{
        o::ProducerTail p{};p.at=at(5);p.frame=admission.frame;p.frame.v0=0x6001;p.vm=admission.vm;
        p.latched_return=admission.frame.ra;p.records=records(false);return p;
    }
    o::CommitEntry entry()const{
        o::CommitEntry e{};e.at=at(6);e.frame=admission.frame;e.frame.v0=0x800957a8;
        e.vm={0x80011eef,2,{0x80011375,0x80011e8a}};e.records=records(true);e.outer_ra=0x80069af4;e.table_base=0x80122760;return e;
    }
    o::CommitTail tail()const{
        o::CommitTail t{};t.at=at(7);t.frame=entry().frame;t.frame.v0=0x6001;t.vm=entry().vm;
        t.records=records(true);t.latched_return=admission.frame.ra;t.at.raw.hp[1]-=published.s2_damage;
        --t.at.raw.ammo[0][0];if(published.flags&2u)++t.at.raw.morale[1];
        for(auto& f:t.at.raw.map_flags)f|=0x20000000u;
        return t;
    }
    o::Cleanup cleanup(unsigned n)const{
        o::Cleanup c{};c.moment=at(8+n).moment;c.immutable_identity=admission.at.immutable_identity;
        c.original_causal_return_verified=c.fixed_pair_identity_and_alive_verified=c.no_unit_retired_verified=c.native_contract_verified=true;
        if(n==0){c.site=o::CleanupSite::removal_return;c.returned_from_operand=0x80011f47;c.vm={0x80011f49,2,{0x80011375,0x80011e8a}};c.next_opcode=0x89;}
        else if(n==1){c.site=o::CleanupSite::inner_pop;c.returned_from_operand=0x80011f51;c.vm={0x80011e8b,1,{0x80011375,0}};c.next_opcode=0x89;}
        else {c.site=o::CleanupSite::outer_pop;c.returned_from_operand=0x80011e95;c.vm={0x80011376,0,{}};c.next_opcode=0x12;}return c;
    }
    void to_commit(){check(owner.evasion(token,ev(1))==o::Error::none);check(owner.producer_finish(token,producer())==o::Error::none);check(owner.commit_enter(token,entry())==o::Error::none);}
    void finish(){check(owner.commit_finish(token,tail())==o::Error::none);for(unsigned n=0;n<3;++n)check(owner.cleanup(token,cleanup(n))==o::Error::none);check(owner.phase()==o::Phase::terminal&&!owner.runtime_ready());}
};
}
