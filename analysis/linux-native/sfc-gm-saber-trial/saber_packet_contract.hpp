#pragma once
#include "../sfc-owned-packet/sfc_owned_packet.hpp"
#include <array>
#include <cstdint>

// Pure value contract. No guest memory, runtime hook, seed policy, transaction,
// serialization, actor mapping, resource consumption or death-cleanup writer.
namespace srw3::saber_contract {
enum class Profile : std::uint32_t {
    unknown = 0,
    fixed_pair_gm_saber_first_nonlethal_v1 = 1,
};
enum class PairEvidence : std::uint32_t {
    unknown = 0,
    // Caller attests the already-pinned Dra-C/soldier -> GM/Hayato mapping,
    // selected saber825/saber783, source stats and all neutral/resource checks.
    // This is a declaration, NOT live identity verification by this library.
    caller_verified_fixed_pair = 1,
};
enum class Error : std::uint32_t {
    none = 0,
    unknown_profile,
    undeclared_pair,
    outside_hp_domain,
    outside_map_field_width,
    target_substitution,
    carrier_target,
    linked_target,
    wrong_direction_context,
    inconsistent_pair,
    non_neutral_context,
    unsupported_critical_profile,
    potential_lethality,
    packet_rejected,
    admission_mismatch,
    replay_mismatch,
    unknown_hp_boundary,
    result_mismatch,
    hp_mismatch,
};
struct Input {
    Profile profile = Profile::unknown;
    PairEvidence pair_evidence = PairEvidence::unknown;
    // Side-indexed: side0 initiates; side1 is the potential counteractor.
    // Only the first full-HP boundary is supported: both arrays must be
    // exactly {800,900}. Wounded actors or alternate maximums are rejected.
    std::array<std::uint32_t, 2> current_hp{};
    std::array<std::uint32_t, 2> maximum_hp{};
    // Wide values ensure malformed external bytes cannot be silently narrowed.
    std::array<std::uint32_t, 2> map_flags{};
    std::array<std::uint32_t, 2> linked_target{};
    // Direction-indexed; target HP must be original current_hp[1-direction].
    // PS1 result context bits must be {1,1}, as derived from prepared+0x32
    // bit0 for the pinned saber825/saber783 pair and the 0x80094524 path.
    // This is independent of SFC attacker raw role flags, which stay 0100/0.
    // Both resolutions are always mandatory.
    std::array<sfc_owned_packet::Input, 2> attacks{};
};
enum class Outcome : std::uint32_t {
    no_kill = 0,
    // Reserved for caller compatibility only. Neither kill outcome is
    // produced by prepare or accepted by validate in this nonlethal profile.
    first_kill = 1,
    counter_kill = 2,
};
struct Contract {
    Input input{};
    sfc_resolution::RngState before{};
    sfc_resolution::RngState after{};
    // Immutable generated results. Both directions must remain nonlethal.
    std::array<sfc_owned_packet::Packet, 2> generated{};
    // PS1 RESULT flags only, identical to both generated records. These are
    // NOT descriptor flags. No kill normalization or suppression is supported.
    std::array<std::uint32_t, 2> commit_flags{};
    // Direction-indexed applied damage. A resolved miss has zero damage;
    // both generated directions are otherwise applied without suppression.
    std::array<std::uint32_t, 2> applied_damage{};
    // Side-indexed expected raw HP after the original commit routine returns.
    std::array<std::uint32_t, 2> final_hp{};
    // Bit0/bit1 mean outgoing attack eligibility, including a resolved miss.
    // The original commit loop still traverses BOTH actors/common tails.
    std::uint32_t outgoing_attack_mask = 0;
    Outcome outcome = Outcome::no_kill;
};

// Require nonlethality even for a potential critical in BOTH directions before
// replaying both packets in order from an explicit RNG copy. No death path.
// Failure leaves output untouched. No mutation
// of an independently supplied input/RNG, including failure in packet1.
Error prepare(const Input&, const sfc_resolution::RngState&, Contract&) noexcept;
// Structural replay validation of every generated/derived value and both RNG
// states. It does not authenticate input, bind a ticket or prove a live frame.
Error validate(const Contract&) noexcept;
// Compare against independently retained trusted admission values BEFORE replay.
// The caller still owns their authenticity, lifetime, identity and source binding.
Error validate_against(const Contract&, const Input& trusted_input,
                       const sfc_resolution::RngState& trusted_before) noexcept;
bool equal(const Contract&, const Contract&) noexcept;

struct ResultRecords {
    std::array<std::uint32_t, 2> flags{};
    // Durable result +2 values, never mutable presentation result +4 values.
    std::array<std::uint32_t, 2> damage{};
};
// These observation helpers perform self-replay only. A live adapter MUST first
// validate_against independently retained trusted admission input/before-RNG,
// plus its own ticket/source/frame/lifecycle checks. They do not bind identity.
// Entry/finish share exact flags and unchanged computed damage records.
// No requirement is imposed on the separate presentation amount at result+4.
Error check_result_records(const Contract&, const ResultRecords&) noexcept;
enum class HpBoundary : std::uint32_t {
    unknown = 0,
    admitted_current = 1,
    committed_current = 2,
};
Error check_actor_hp(const Contract&, HpBoundary,
                    const std::array<std::uint32_t, 2>&) noexcept;
// Only BEFORE animation: descriptor +0E=current, +10=maximum. This never
// interprets or produces descriptor flags, particularly its unrelated bit8.
Error check_initial_descriptor_hp(const Contract&,
                                 const std::array<std::uint32_t, 2>& current,
                                 const std::array<std::uint32_t, 2>& maximum) noexcept;
} // namespace srw3::saber_contract
