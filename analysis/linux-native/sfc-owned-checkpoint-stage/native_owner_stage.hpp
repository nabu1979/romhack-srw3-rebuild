#pragma once
#include "../sfc-save-codec/sfc_save_codec.hpp"
#include "../sfc-owned-lethal-trial/runtime_owner.hpp"
// Personal prototype. No additional license grant. Detached values only.
namespace srw3::sfc_owned_checkpoint_stage {
namespace codec=sfc_save_codec;
namespace runtime=::srw_lethal_runtime;
constexpr bool runtime_connection_ready=false;
enum class Error { none, unsafe_boundary, active_owner, unsupported_terminal, codec_rejected };
// Caller attestations, not verification of a runtime PC, lease or CPU/RAM shape.
// Native safe-context/dispatcher and staged payload checks belong to the outer
// provider. The current external-prepared fixture cannot use this adapter.
struct Boundary {
    codec::Boundary machine{};
    bool visual_scope_active=true;
    bool exact_checkpoint_verified=false;
};
Error capture_native(const runtime::State&,const codec::Digest& implementation,
                     const Boundary&,codec::Bytes&) noexcept;
// Produces a detached fresh wrapper. Dead admission/cache/commit/cleanup fields
// are zeroed; RNG, lifecycle counters and retirement receipt remain exact.
// No destination-owner eligibility, whole-machine preparation or live commit.
Error prepare_native(const std::uint8_t*,std::size_t,const codec::Expected&,
                     runtime::State&) noexcept;
} // namespace srw3::sfc_owned_checkpoint_stage
