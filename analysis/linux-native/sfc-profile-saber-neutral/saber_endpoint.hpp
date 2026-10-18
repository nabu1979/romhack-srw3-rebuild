#pragma once
#include "../sfc-profile-gm-saber-adapter/saber_session_adapter.hpp"
#include <cstddef>
#include <cstdint>
#include <vector>

// Authored neutral-host endpoint. No new license grant. The sole v2 Lifetime
// belongs to the enclosing host; this component has no seed/bootstrap/RNG API.
namespace srw3::profile_saber_neutral {
namespace lifetime=profile_session;
namespace adapter=profile_saber;
namespace reader=srw_saber_runtime;
namespace model=reader::model;
using Memory=reader::Memory;
using PendingPublication=adapter::PendingPublication;
enum class Error { none, state, source, memory, static_source, capability, adapter };
struct Status {
    Error error=Error::none;
    adapter::Status adapter_status{};
    explicit operator bool() const noexcept { return error==Error::none; }
};
class Endpoint;
// Narrow, endpoint/source-bound INITIAL-EPOCH capability. It does not prove a
// restore request, accepted blob, apply, stationary state or live eligibility.
// The host must separately establish its typed accepted-restore receipt. Full
// frozen live eligibility is checked only by Endpoint::admit.
class InitialEpochCapability {
    const Endpoint* endpoint_=nullptr;
    model::Digest source_{};
    std::uint64_t boot_=0,progress_=0,epoch_=0,serial_=0;
    friend class Endpoint;
public:
    InitialEpochCapability()=default;
};
// These are ADDITIONAL to the unchanged sfc-owned-trial native_ranges. The
// enclosing backend must verify both sets and forced-interpreter exclusion.
inline constexpr unsigned extra_native_ranges[]={
    0x957a8,0x9f8,0x69aac,0x2b4,0x69de0,0x60,
    0x69f18,0x38,0x8b718,0x44,0x8c2d8,0xf8,
};
inline constexpr unsigned extra_native_range_count=
    sizeof(extra_native_ranges)/sizeof(extra_native_ranges[0])/2;
class Endpoint {
    lifetime::Lifetime& lifetime_;
    adapter::Adapter adapter_;
    reader::Source source_{};
    model::Binding binding_{};
    std::vector<std::uint8_t> boot_{};
    bool source_ready_=false,capability_issued_=false,capability_consumed_=false;
    Status validate_capability(const InitialEpochCapability&) const noexcept;
    Status ready_memory(Memory) const noexcept;
public:
    explicit Endpoint(lifetime::Lifetime& owner):lifetime_(owner),adapter_(owner){}
    Endpoint(const Endpoint&)=delete;Endpoint& operator=(const Endpoint&)=delete;
    Endpoint(Endpoint&&)=delete;Endpoint& operator=(Endpoint&&)=delete;
    // True-boot setup only: requires an unstarted Lifetime and can succeed once.
    // Calls the frozen whole-input saber_source::verify, never trusts a supplied
    // Source or digest. Rejection preserves all endpoint and Lifetime state.
    Status prepare_source(const std::vector<std::uint8_t>& rom,
                          const std::vector<std::uint8_t>& boot) noexcept;
    // Requires boot=1, progress=1, epoch=serial=publications=completed=0 and idle.
    // No restore assertion is made. May succeed only once for this endpoint.
    Status arm_initial_epoch(InitialEpochCapability&) noexcept;
    Status verify_static(Memory) const noexcept;
    bool source_ready() const noexcept { return source_ready_; }
    bool active() const noexcept { return adapter_.active(); }
    bool consumed() const noexcept { return capability_consumed_||adapter_.consumed(); }
    bool waiting() const noexcept { return adapter_.phase()==model::Phase::awaiting_cleanup; }
    model::Phase phase() const noexcept { return adapter_.phase(); }
    const reader::State& inspection() const noexcept { return adapter_.inspection(); }
    Status admit(Memory,const unsigned*,const InitialEpochCapability&) noexcept;
    // Only under a card lease, permanently destroys even unused capability.
    Status invalidate_progress() noexcept;
    Status evasion(Memory,const unsigned*) noexcept;
    Status barrier(Memory,const unsigned*) noexcept;
    Status prepare_publication(Memory,const unsigned*,PendingPublication&) const noexcept;
    Status check_pending(const PendingPublication&) const noexcept;
    Status accept_publication(const PendingPublication&) noexcept;
    Status commit_enter(Memory,const unsigned*) noexcept;
    Status commit_finish(Memory,const unsigned*,unsigned latched_return) noexcept;
    Status scan_enter(Memory,const unsigned*) noexcept;
    Status scan_finish(Memory,const unsigned*,unsigned latched_return) noexcept;
    Status pop_enter(Memory,const unsigned*) noexcept;
    Status pop_finish(Memory,const unsigned*,unsigned latched_return) noexcept;
    Status vm_decoded(Memory,const unsigned*) noexcept;
};
const char* error_name(Error) noexcept;
}
