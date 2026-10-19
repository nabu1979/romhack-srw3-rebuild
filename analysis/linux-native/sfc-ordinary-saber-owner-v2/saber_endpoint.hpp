#pragma once
#include "saber_session_adapter.hpp"
#include <cstddef>
#include <cstdint>
#include <vector>
#include <memory>

// Authored ordinary endpoint. No new license grant. The sole production Lifetime
// belongs to the enclosing host; this component has no seed/bootstrap/RNG API.
namespace srw3::ordinary_saber_endpoint_v2 {
namespace lifetime=profile_session_production;
namespace adapter=ordinary_saber_owner_v2;
namespace reader=srw_ordinary_saber_runtime_v2;
namespace model=reader::model;
using Memory=reader::Memory;
using PendingPublication=adapter::PendingPublication;
enum class Error { none, state, source, memory, static_source, capability, adapter };
struct Status {
    Error error=Error::none;
    adapter::Status adapter_status{};
    explicit operator bool() const noexcept { return error==Error::none; }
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
    bool source_ready_=false;
    std::unique_ptr<ordinary_saber_producer_v2::Gate> gate_;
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
    Status verify_static(Memory) const noexcept;
    bool source_ready() const noexcept { return source_ready_; }
    bool active() const noexcept { return adapter_.active(); }
    bool consumed() const noexcept { return adapter_.consumed(); }
    bool waiting() const noexcept { return adapter_.phase()==model::Phase::awaiting_cleanup; }
    model::Phase phase() const noexcept { return adapter_.phase(); }
    const reader::State& inspection() const noexcept { return adapter_.inspection(); }
    // Functional existing main-VM seams. Source/code/records are checked by Gate.
    ordinary_saber_producer_v2::Error before(Memory,const unsigned*,unsigned,ordinary_saber_producer_v2::Notice&) noexcept;
    ordinary_saber_producer_v2::Error after(Memory,const unsigned*,unsigned,ordinary_saber_producer_v2::Notice&) noexcept;
    Status admit(Memory,const unsigned*) noexcept;
    // Under the sole card lease, invalidate pending choice and progress cache.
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
