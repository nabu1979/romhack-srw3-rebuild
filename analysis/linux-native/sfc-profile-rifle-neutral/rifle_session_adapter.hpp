#pragma once
#include "../sfc-profile-session-v2/profile_session.hpp"
#include "../sfc-gundam-rifle-runtime/runtime_reader.hpp"
namespace srw3::profile_rifle {
namespace lifetime=profile_session;
namespace reader=rifle_runtime;
namespace model=reader::model;
enum class Error { none, lifecycle, reader, state, pending };
struct Status {
    Error error=Error::none;
    lifetime::Error lifetime_error=lifetime::Error::none;
    reader::Error reader_error=reader::Error::none;
    explicit operator bool() const noexcept { return error==Error::none; }
};
class Adapter;
class PendingPublication {
    const Adapter* adapter_=nullptr;
    lifetime::BattleTicket ticket_{};
    std::uint64_t capture_=0;
    reader::State next_{};
    model::Publication publication_{};
    friend class Adapter;
public:
    PendingPublication()=default;
    const model::Publication& publication() const noexcept { return publication_; }
};
// One transient frozen reader/Owner under the shared boot lifetime. Local
// Owner RNG copies are transaction witnesses; only Lifetime owns the stream.
class Adapter {
    lifetime::Lifetime& lifetime_;
    reader::State state_{};
    lifetime::BattleTicket ticket_{};
    bool active_=false,published_=false;
    Status validate() const noexcept;
    template<class F>Status transition(F&&) noexcept;
public:
    explicit Adapter(lifetime::Lifetime& l):lifetime_(l){}
    Adapter(const Adapter&)=delete;Adapter& operator=(const Adapter&)=delete;
    Adapter(Adapter&&)=delete;Adapter& operator=(Adapter&&)=delete;
    bool active() const noexcept { return active_; }
    model::Phase phase() const noexcept { return state_.owner.phase(); }
    const reader::State& inspection() const noexcept { return state_; }
    Status admit(reader::Memory,const std::uint32_t*,const reader::Authority&,
        const reader::SourceProof&,const std::vector<std::uint8_t>& rom,
        const std::vector<std::uint8_t>& boot,const model::Binding&) noexcept;
    // Only while the shared card lease is held and no battle is active.
    Status invalidate_progress() noexcept;
    Status evasion(reader::Memory,const std::uint32_t*,const reader::Authority&) noexcept;
    Status barrier(reader::Memory,const std::uint32_t*,const reader::Authority&) noexcept;
    Status prepare_publication(reader::Memory,const std::uint32_t*,const reader::Authority&,PendingPublication&) const noexcept;
    Status check_pending(const PendingPublication&) const noexcept;
    // Native bridge must keep its exclusion scope/current boundary until both
    // original guest result effects and this host acceptance complete. Failure
    // after a guest effect is fatal; this component cannot roll guest RAM back.
    Status accept_publication(const PendingPublication&) noexcept;
    Status producer_finish(reader::Memory,const std::uint32_t*,std::uint32_t,const reader::Authority&) noexcept;
    Status commit_enter(reader::Memory,const std::uint32_t*,const reader::Authority&) noexcept;
    Status commit_finish(reader::Memory,const std::uint32_t*,std::uint32_t,const reader::Authority&) noexcept;
    Status scan_enter(reader::Memory,const std::uint32_t*,const reader::Authority&) noexcept;
    Status scan_finish(reader::Memory,const std::uint32_t*,std::uint32_t,const reader::Authority&) noexcept;
    Status pop_enter(reader::Memory,const std::uint32_t*,const reader::Authority&) noexcept;
    Status pop_finish(reader::Memory,const std::uint32_t*,std::uint32_t,const reader::Authority&) noexcept;
    Status vm_decoded(reader::Memory,const std::uint32_t*,const reader::Authority&) noexcept;
};
}
