#pragma once
#include "../sfc-exchange-state/sfc_exchange_state.hpp"
#include "../sfc-owned-lethal-trial/cleanup_guard.hpp"
#include <array>
#include <cstddef>
#include <cstdint>

// Personal prototype. No additional license grant is made by these files.
// This is a whole-machine title-section codec, never an ordinary memcard codec.
namespace srw3::sfc_save_codec {
namespace exchange = sfc_exchange_state;
namespace native = sfc_owned_lethal_trial;
namespace cleanup = native::cleanup;
using Digest = std::array<std::uint8_t, 32>;
using Rng = sfc_resolution::RngState;
enum class Profile : std::uint32_t {
    unknown=0,
    external_prepared_idle_v1=1,
    native_fixed_mixed_v1=2,
    native_fixed_post_enemy_once_v1=3,
};
enum class Phase : std::uint32_t { unknown=0, idle=1, terminal=2 };
enum class Terminal : std::uint32_t {
    none=0, two_owned_complete=1, owned_death=2, fixed_actor_lost_in_reference=3,
};
struct Identity {
    Digest source{}, rules{}, mapping{}, cleanup_trace{}, implementation{};
};
struct Expected { Profile profile=Profile::unknown; Identity identity{}; };
struct Receipt {
    bool present=false;
    native::Token token{};
    std::array<std::uint32_t,3> roots{};
    std::uint32_t unit=0, robot=0, pilot=0;
};
struct State {
    Profile profile=Profile::unknown;
    Identity identity{};
    Rng rng{};
    Phase phase=Phase::unknown;
    Terminal terminal=Terminal::none;
    std::uint64_t external_ticket=0, last_epoch=0, last_owned_ticket=0;
    std::uint32_t owned_completed=0;
    bool any_reference_seen=false, reference_touched_fixed_actor=false;
    bool post_death_reference_completed=false, owned_enemy_retired=false;
    Receipt retired{};
};
enum class Error : std::uint32_t {
    none=0, null_data, wrong_size, bad_magic, unsupported_schema,
    bad_header, unknown_profile, bad_initialization, missing_identity,
    incompatible_identity, nonzero_reserved, unknown_section,
    duplicate_section, missing_section, section_order, section_schema,
    section_length, invalid_rng, unsupported_phase, invalid_state,
    invalid_receipt, unsafe_boundary, stale_transaction,
};
// Caller-supplied boundary attestations, never CPU/RAM verification. Defaults
// refuse capture. Native callback/commit/cleanup stacks must have returned.
struct Boundary {
    bool guest_state_materialized=false;
    bool native_host_context_active=true;
    bool external_publish_in_flight=true;
    bool cleanup_in_flight=true;
    bool restore_in_flight=true;
};
constexpr std::size_t wire_size=624;
using Bytes=std::array<std::uint8_t,wire_size>;

// All rejecting operations leave every output byte unchanged. No allocation,
// I/O, host pointer encoding, game calls, RNG draws, or live restore occurs.
Error validate(const State&) noexcept;
Error encode(const State&, Bytes&) noexcept;
// Caller supplies a readable wire_size-byte span when size equals wire_size.
// Raw pointer validity cannot be checked; wrong sizes are rejected unread.
// Requires the caller's independently trusted exact source/rules/map/cleanup/
// implementation and profile, not identities extracted from the incoming file.
Error decode(const std::uint8_t*, std::size_t, const Expected&, State&) noexcept;
bool equal(const State&, const State&) noexcept;

// Projection only at idle/terminal. Active/absent model phases are refused.
// implementation is an independently defined compatibility key, never a path.
Error capture_external(const exchange::State&, const Digest& implementation,
                       const Boundary&, State&) noexcept;
Error capture_native(const native::State&, const cleanup::RetiredEnemy&,
                     const Digest& implementation, const Boundary&, State&) noexcept;

// Produce detached values for a future staged CPU/RAM/title validation pass.
// These functions do not inspect or overwrite a live destination owner, prove
// guest references, restore the game, or authorize a native continuation.
// The eventual adapter must validate staged RAM and clear dead runtime/bridge
// caches before committing the entire machine bundle at a safe load boundary.
struct NativeStage { native::State model{}; cleanup::RetiredEnemy retired{}; };
Error stage_external(const State&, const Expected&, exchange::State&) noexcept;
Error stage_native(const State&, const Expected&, NativeStage&) noexcept;
const char* error_name(Error) noexcept;
} // namespace srw3::sfc_save_codec
