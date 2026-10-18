#pragma once
#include "../sfc-profile-session-v2/profile_session.hpp"
#include <array>
#include <cstdint>
namespace srw3::profile_neutral {
using Digest=std::array<std::uint8_t,32>;
enum class Selection { none, rifle_fixture_v3, gm_saber_initial_nonlethal_v1 };
enum class ReceiptPhase { absent,requested,restoring,applied,ready,consumed,invalid };
// A single true-boot Lifetime and immutable selected profile. Pure host contract;
// the native caller authenticates exact source/ring inputs before initialize.
class Host {
    profile_session::Lifetime lifetime_{};
    Selection selected_=Selection::none;
    bool admitted_=false;
    ReceiptPhase saber_receipt_=ReceiptPhase::absent;
    std::uint64_t invalidated_serial_=0;
public:
    Host()=default;Host(const Host&)=delete;Host& operator=(const Host&)=delete;
    Host(Host&&)=delete;Host& operator=(Host&&)=delete;
    profile_session::Lifetime& lifetime() noexcept{return lifetime_;}
    const profile_session::Lifetime& lifetime()const noexcept{return lifetime_;}
    Selection selected()const noexcept{return selected_;}
    bool admitted()const noexcept{return admitted_;}
    ReceiptPhase saber_receipt()const noexcept{return saber_receipt_;}
    bool initialize_test_once(Selection,const profile_session::RngState&) noexcept;
    bool restore_allowed()const noexcept;
    bool mark_admitted() noexcept;
    bool invalidation_already_acknowledged()const noexcept;
    bool mark_invalidated() noexcept;
    // GM-specific accepted-blob receipt; no rifle stationary/Circle semantics.
    bool saber_request() noexcept;
    bool saber_begin() noexcept;
    bool saber_applied(const Digest&) noexcept;
    bool saber_commit() noexcept;
    void saber_abort() noexcept;
    bool saber_admission_ready()const noexcept;
};
// Exactly one top-level callback may enter across battle/card/restore. Nested
// internal validation may borrow it only on the same thread, never cross-thread.
class CallbackScope {
    bool acquired_=false;
public:
    CallbackScope();~CallbackScope();
    CallbackScope(const CallbackScope&)=delete;CallbackScope& operator=(const CallbackScope&)=delete;
    static bool held_here() noexcept;
};
class InternalScope {
    bool acquired_=false;
public:
    InternalScope();~InternalScope();
    InternalScope(const InternalScope&)=delete;InternalScope& operator=(const InternalScope&)=delete;
};
Digest digest_from_hex(const char*);
}
