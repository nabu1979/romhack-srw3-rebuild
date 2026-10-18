// SPDX-License-Identifier: MIT
#pragma once
#include "../sfc-fixed-exchange/fixed_exchange.hpp"
#include "../sfc-owned-packet/sfc_owned_packet.hpp"
#include "../sfc-exchange-state/sfc_exchange_state.hpp"
#include <array>
namespace srw_owned_trial {
namespace owner = srw3::sfc_exchange_state;
namespace packet = srw3::sfc_owned_packet;
namespace resolution = srw3::sfc_resolution;
constexpr const char* profile = "sfc_owned_ps1_selected_actions_fixed_v1";
enum class Error { none, memory, source, raw_profile, source_arithmetic, nonlethal,
                   state, sequence, frame, prepared, flags, owner_rejected,
                   prepared_hp, prepared_max_hp, prepared_en, prepared_morale,
                   prepared_weapon, prepared_power, prepared_selector,
                   prepared_en_cost, prepared_source_byte, prepared_exception,
                   commit_identity, commit_result, commit_endpoint };
struct Memory { const unsigned char* bytes=nullptr; unsigned size=0; };
struct Source {
    fixed_exchange::Result values{};
    std::array<unsigned,2> capability{}, attributes{};
};
struct Sample { unsigned address=0,value=0,width=0; };
struct Snapshot { std::array<Sample,256> fields{}; unsigned count=0; };
struct CommitProof {
    bool active=false;
    owner::Identity identity{};
    resolution::RngState rng{};
    unsigned entry_sp=0,return_pc=0,outer_return=0,operand=0;
    std::array<unsigned,9> saved{}; // S0..S7, FP.
    std::array<unsigned,5> roots{};
    std::array<unsigned,2> units{},robots{},pilots{},results{},descriptors{};
};
struct State {
    owner::State owner{};
    Snapshot raw{};
    std::array<packet::Packet,2> packets{};
    owner::Digest packet_seal{};
    CommitProof commit{};
    unsigned stage=0; // 0 unadmitted; 1 E0,2 B0,3 P0,4 E1,5 B1,6 P1,7 issued,8 committing,9 terminal.
};
struct Publication {
    unsigned result_address=0, flags=0, damage=0, direction=0;
};
// No guest writes or callbacks. Every error leaves all destination objects intact.
Error initialize(State&, const resolution::RngState&) noexcept;
Error admit(Memory,const unsigned* g,const Source&,State&) noexcept;
Error evasion(Memory,const unsigned* g,State&) noexcept;
Error barrier(Memory,const unsigned* g,State&) noexcept;
// On success returns a prospective state and publication. Caller owns the short
// non-reentrant write_half/GPR/owner commit. This is not whole-runtime savestate.
Error prepare_publication(Memory,const unsigned* g,const State&,State& next,Publication&) noexcept;
Error commit_enter(Memory,const unsigned* g,State&) noexcept;
Error commit_finish(Memory,const unsigned* g,unsigned latched_return,State&) noexcept;
const char* error_name(Error) noexcept;
}
