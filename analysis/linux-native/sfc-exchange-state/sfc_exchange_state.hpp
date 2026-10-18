// SPDX-License-Identifier: MIT
#pragma once
#include "../sfc-resolution-kernel/sfc_resolution_kernel.hpp"
#include <array>
#include <cstddef>
#include <cstdint>

namespace srw3::sfc_exchange_state {
using Digest = std::array<std::uint8_t,32>;
enum class Profile : std::uint32_t { unknown=0, external_prepared_two_normal_nonlethal_v1=1 };
enum class Initialization : std::uint32_t { absent=0, ready=1 };
enum class Phase : std::uint32_t { idle=0, admitted=1, published_0=2, published_1=3 };
enum class PacketKind : std::uint32_t { absent=0, resolved_ordinary=1 };
enum class Error : std::uint32_t {
    none, invalid_state, unknown_profile, missing_identity, invalid_rng,
    already_initialized, not_initialized, wrong_phase, wrong_ticket,
    ticket_exhausted, invalid_packet, kernel_rejected, result_mismatch,
    wrong_exchange, wrong_direction, abort_after_publication,
    null_data, wrong_size, bad_header, nonzero_reserved, incompatible_binding, active_restore_unsupported, aliased_output
};
struct Binding {
    Digest source{};
    Digest rules{};
    Digest mapping{};
};
struct Identity {
    std::uint64_t ticket=0;
    std::uint32_t entry_sp=0;
    std::uint32_t caller_ra=0;
    std::array<std::uint32_t,2> action_keys{};
    Digest raw_snapshot{};
};
struct Packet {
    PacketKind kind=PacketKind::absent;
    sfc_resolution::Input input{};
    sfc_resolution::Result result{};
};
struct Transaction {
    Identity identity{};
    sfc_resolution::RngState before{};
    sfc_resolution::RngState after{};
    std::array<Packet,2> packets{};
};
struct State {
    Profile profile=Profile::unknown;
    Initialization initialization=Initialization::absent;
    Phase phase=Phase::idle;
    std::uint64_t last_ticket=0;
    Binding binding{};
    sfc_resolution::RngState rng{};
    Transaction transaction{};
};

// Every rejecting operation leaves all destination objects unchanged.
// All-zero absent storage is not an initialized seed. Explicit initialization only.
Error initialize(State&, Profile, const Binding&, const sfc_resolution::RngState&) noexcept;
Error validate(const State&) noexcept;
// Prepared inputs/results are supplied by the caller. Both are replay-checked
// against the live RNG using the kernel, in slot order, before admission.
// Exactly two resolved ordinary packets. Caller must establish nonlethal normal
// domain; final damage/HP and counteraction policy are outside this library.
Error admit(State&, const Identity&, const std::array<Packet,2>&) noexcept;
// Ordered packet delivery only; no guest writes/calls. First publication commits
// the complete candidate RNG once. External writes need a separate commit scope.
Error publish(State&, const Identity&, std::uint32_t direction, Packet& out) noexcept;
Error finish(State&, const Identity&) noexcept;
// Abort only before publication; consumes the ticket, keeps the pre-admission RNG.
Error abort(State&, const Identity&) noexcept;

struct Boundary {
    bool guest_state_materialized=false;
    bool native_host_context_active=false;
    bool external_publish_in_flight=false;
    // Caller attests the CURRENT active phase can resume from staged CPU/RAM.
    // This library cannot discover or prove a runtime continuation contract.
    bool active_continuation_verified=false;
};
bool snapshot_safe(const State&, const Boundary&) noexcept;

constexpr std::size_t wire_size=896;
using Bytes=std::array<std::uint8_t,wire_size>;
Error encode(const State&, Bytes&) noexcept;
// Semantic decode only. Does not authenticate source/game identity or guest RAM.
Error decode(const std::uint8_t*,std::size_t,State&) noexcept;
// Compatibility-only restore decoder: incoming state must be ready and IDLE.
// Does not inspect the destination phase, callbacks or external commit state;
// caller must establish a safe load boundary and apply CPU/RAM/owner together.
// snapshot_safe is NOT called automatically.
// Active wire can be decoded for inspection, but live active restore is refused
// until a staged CPU/RAM continuation contract exists. Clear host cached tokens
// on every restore; identity fields are not proof that a host call is current.
// Absent states cannot pass this helper (use decode for a pre-init boot fixture).
Error decode_compatible(const std::uint8_t*,std::size_t,const Binding&,State&) noexcept;

// Structural equality, including option presence; not a raw native-layout memcmp.
bool equal(const State&,const State&) noexcept;
bool equal(const Packet&,const Packet&) noexcept;
bool equal(const Identity&,const Identity&) noexcept;
} // namespace srw3::sfc_exchange_state
