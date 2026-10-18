#pragma once
#include "../sfc-profile-session-v2/profile_session.hpp"
#include "../sfc-gm-saber-trial/runtime_owner.hpp"

namespace srw3::profile_saber {
namespace lifetime=profile_session;
namespace reader=srw_saber_runtime;
namespace model=reader::model;
namespace cleanup=reader::cleanup;
enum class Error { none, lifecycle, reader, cleanup, state, pending };
struct Status {
    Error error=Error::none;
    lifetime::Error lifetime_error=lifetime::Error::none;
    reader::Error reader_error=reader::Error::none;
    cleanup::Error cleanup_error=cleanup::Error::none;
    explicit operator bool() const noexcept { return error==Error::none; }
};
class Adapter;
class PendingPublication {
    const Adapter* adapter_=nullptr;
    lifetime::BattleTicket ticket_{};
    model::Token local_token_{};
    model::Digest snapshot_{};
    reader::State next_{};
    reader::Publication publication_{};
    friend class Adapter;
public:
    PendingPublication()=default;
    const reader::Publication& publication() const noexcept { return publication_; }
};

// One initial fixed saber encounter, borrowing the sole running Lifetime.
// Source/binding authenticity and native execution/current-boundary proof remain
// the enclosing bridge's responsibility. No RNG input/bootstrap/reset API.
class Adapter {
    lifetime::Lifetime& lifetime_;
    reader::State state_{};
    lifetime::BattleTicket ticket_{};
    bool active_=false,published_=false,ever_admitted_=false,invalidated_=false;
    Status validate() const noexcept;
    template<class F>Status transition(F&&) noexcept;
public:
    explicit Adapter(lifetime::Lifetime& owner):lifetime_(owner){}
    Adapter(const Adapter&)=delete;Adapter& operator=(const Adapter&)=delete;
    Adapter(Adapter&&)=delete;Adapter& operator=(Adapter&&)=delete;
    bool active() const noexcept { return active_; }
    bool consumed() const noexcept { return ever_admitted_||invalidated_; }
    model::Phase phase() const noexcept { return state_.model.phase; }
    const reader::State& inspection() const noexcept { return state_; }
    Status admit(reader::Memory,const unsigned*,const reader::Source&,const model::Binding&) noexcept;
    // Only under a card lease. Clears progress-derived state and permanently
    // invalidates this initial-role capability; no load/Save rearming occurs.
    Status invalidate_progress() noexcept;
    Status evasion(reader::Memory,const unsigned*) noexcept;
    Status barrier(reader::Memory,const unsigned*) noexcept;
    Status prepare_publication(reader::Memory,const unsigned*,PendingPublication&) const noexcept;
    Status check_pending(const PendingPublication&) const noexcept;
    // The native bridge must reprepare after its original store barrier, hold
    // exclusion/current proof across the original result effect and acceptance,
    // and stop on any post-effect failure. Pure acceptance is not guest rollback.
    Status accept_publication(const PendingPublication&) noexcept;
    Status commit_enter(reader::Memory,const unsigned*) noexcept;
    Status commit_finish(reader::Memory,const unsigned*,unsigned latched_return) noexcept;
    Status scan_enter(reader::Memory,const unsigned*) noexcept;
    Status scan_finish(reader::Memory,const unsigned*,unsigned latched_return) noexcept;
    Status pop_enter(reader::Memory,const unsigned*) noexcept;
    Status pop_finish(reader::Memory,const unsigned*,unsigned latched_return) noexcept;
    // Only the real frozen decoder's produced witness can retire the lease.
    Status vm_decoded(reader::Memory,const unsigned*) noexcept;
};
}
