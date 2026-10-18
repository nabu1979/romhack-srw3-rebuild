#pragma once
#include "../sfc-gundam-rifle-arithmetic/gundam_rifle_arithmetic.hpp"
#include <array>
#include <cstdint>

namespace srw3::gundam_rifle_owner {
namespace arithmetic=gundam_rifle_arithmetic;
namespace source=gundam_rifle_source;
namespace resolution=sfc_resolution;
using Digest=std::array<std::uint8_t,32>;
enum class Error { none, state, binding, declaration, frame, sequence, stale,
                   source, lethal, records, resource, cleanup };
enum class Phase { absent, idle, admitted, evasion0, barrier0, published0,
                   evasion1, calculated, committing, committed,
                   removal_returned, inner_returned, terminal, invalidated };
enum class Policy { unknown, explicit_nonlethal_one_shot };
struct Binding { Digest rules{},native_contract{},cleanup_contract{}; };
struct Records {
    std::uint32_t primary_flags=0,primary_damage=0,primary_display=0;
    std::uint32_t secondary_flags=0,secondary_damage=0,secondary_display=0;
};
struct Costs {
    // Original descriptor order: primary, primary support, secondary, support.
    std::array<std::uint32_t,4> en16{},en18{},en1a{},special1b{};
};
struct Mutable {
    std::array<std::uint32_t,2> hp{},en{},morale{},map_flags{};
    // Literal persistent rows, never a weapon-to-resource map or source maxima.
    std::array<std::array<std::uint8_t,18>,2> ammo{};
};
struct Frame {
    std::uint32_t sp=0,ra=0,v0=0;
    std::array<std::uint32_t,9> saved{}; // current S0..S7,FP at function entry/exit
};
struct Vm { std::uint32_t operand=0,depth=0; std::array<std::uint32_t,2> stack{}; };
struct Boundary {
    source::AdmissionMoment moment{};
    Digest immutable_identity{};
    Mutable raw{};
    // External declarations. This pure component cannot authenticate RAM/native
    // ownership, current capture, ordinary eligibility or these booleans.
    bool current_reader_verified=false,native_contract_verified=false;
    bool source_prepared_consistent=false; // only consumed at E0/B0/P0/E1
};
struct Admission {
    Boundary at{};
    Frame frame{};
    Vm vm{};
    std::uint32_t outer_ra=0,calculation_target=0,commit_target=0;
    Records retained{};
    bool ordinary_stationary_action_verified=false;
    bool neutral_modifiers_and_response_verified=false;
    bool direct_single_pilot_graph_closed=false;
    bool roots_rows_resources_nonaliasing_verified=false;
};
class Owner;
class Token {
    std::uint64_t session_=0,generation_=0,capture_=0;
    Digest identity_{};
    friend class Owner;
public:
    Token()=default;
};
struct Evasion {
    Boundary at{}; Frame frame{};
    std::uint32_t direction=0,other=0,saved_caller_ra=0;
    std::uint32_t robot_argument=0,pilot_argument=0;
};
struct Barrier {
    Boundary at{}; Frame frame{};
    std::uint32_t direction=0,descriptor=0,builder_saved_ra=0,caller_saved_ra=0;
    std::uint32_t robot_argument=0,action_argument=0,receiver_copy=0,other_action=0,extra=0;
};
struct PublicationSite {
    Boundary at{}; Frame frame{}; Costs costs{};
    std::uint32_t direction=0,other=0,result=0,saved_ra=0,caller_saved_ra=0;
    std::uint32_t defender_descriptor=0,attacker_robot=0,attacker_pilot=0;
    std::uint32_t defender_robot=0,defender_pilot=0,fp_defender_robot=0;
    std::uint32_t support_byte=0,support_word=0,prefix_flags=0;
};
struct Publication {
    std::uint32_t result_address=0,flags=0,s2_damage=0;
    // No secondary destination/value, HP, EN or resource write is exposed.
};
struct ProducerTail {
    Boundary at{}; Frame frame{}; Vm vm{}; Records records{}; Costs costs{};
    std::uint32_t latched_return=0;
};
struct CommitEntry {
    Boundary at{}; Frame frame{}; Vm vm{}; Records records{}; Costs costs{};
    std::uint32_t outer_ra=0,table_base=0;
};
struct CommitTail {
    Boundary at{}; Frame frame{}; Vm vm{}; Records records{}; Costs costs{};
    std::uint32_t latched_return=0;
};
enum class CleanupSite { removal_return, inner_pop, outer_pop };
struct Cleanup {
    source::AdmissionMoment moment{};
    Digest immutable_identity{};
    CleanupSite site=CleanupSite::removal_return;
    Vm vm{};
    std::uint32_t returned_from_operand=0,next_opcode=0;
    bool original_causal_return_verified=false;
    bool fixed_pair_identity_and_alive_verified=false;
    bool no_unit_retired_verified=false;
    bool native_contract_verified=false;
};

// An immutable-inside pure owner. No guest reader, write, callback or runtime
// connection exists. Copying an Owner is an explicit prospective transaction;
// the caller must keep one authoritative instance, serialize access, and commit
// its publication proposal with the two original guest stores atomically at
// the wrapper boundary. This is not a process-wide anti-replay mechanism.
class Owner {
    Phase phase_=Phase::absent;
    Binding binding_{};
    resolution::RngState rng_{},pending_rng_{};
    arithmetic::Output arithmetic_{};
    Token token_{};
    source::AdmissionMoment last_{};
    Admission admission_{};
    CommitEntry commit_{};
    bool token_matches(const Token&) const noexcept;
    bool stamp(const source::AdmissionMoment&) const noexcept;
    bool boundary(const Boundary&,const Mutable&) const noexcept;
public:
    Owner()=default;
    Phase phase() const noexcept { return phase_; }
    resolution::RngState rng() const noexcept { return rng_; }
    bool runtime_ready() const noexcept { return false; }
    Error initialize(Policy,const Binding&,const resolution::RngState&) noexcept;
    Error begin(const std::vector<std::uint8_t>& rom,const std::vector<std::uint8_t>& boot,
                const source::Request&,const source::LiveFacts&,const source::AdmissionMoment&,
                const arithmetic::ResolutionDeclarations&,const Admission&,Token&) noexcept;
    Error evasion(const Token&,const Evasion&) noexcept;
    Error barrier(const Token&,const Barrier&) noexcept;
    // Does not mutate this owner. Failure preserves next_owner and publication.
    Error prepare_publication(const Token&,const PublicationSite&,Owner& next_owner,
                              Publication&) const noexcept;
    Error producer_finish(const Token&,const ProducerTail&) noexcept;
    Error commit_enter(const Token&,const CommitEntry&) noexcept;
    Error commit_finish(const Token&,const CommitTail&) noexcept;
    Error cleanup(const Token&,const Cleanup&) noexcept;
    // Explicit trial stop; never rolls back guest stores or returns to idle.
    void invalidate() noexcept { phase_=Phase::invalidated; }
};
}
