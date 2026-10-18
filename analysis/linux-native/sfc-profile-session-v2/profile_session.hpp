#pragma once
#include "../sfc-resolution-kernel/sfc_resolution_kernel.hpp"
#include "../sfc-card-rng-lifecycle/card_rng_lifecycle.hpp"
#include <cstdint>
namespace srw3::profile_session {
using RngState=sfc_resolution::RngState;
enum class Phase { unstarted, idle, battle, card };
enum class Error { none, bootstrap, rng, phase, profile, token, exhausted, publication, operation };
enum class TestBootstrap { explicit_ring_once_v1 };
enum class Profile { unknown, rifle_fixture_v3, gm_saber_initial_nonlethal_v1 };
class Lifetime;
class CardTicket {
    const Lifetime* owner_=nullptr;
    std::uint64_t boot_=0,progress_=0,serial_=0;
    card_rng::CardOperation operation_=card_rng::CardOperation::cancel;
    friend class Lifetime;
    friend bool equal(const CardTicket&,const CardTicket&) noexcept;
public: CardTicket()=default;
};
class BattleTicket {
    const Lifetime* owner_=nullptr;
    std::uint64_t boot_=0,progress_=0,epoch_=0,serial_=0;
    Profile profile_=Profile::unknown;
    friend class Lifetime;
    friend bool equal(const BattleTicket&,const BattleTicket&) noexcept;
public: BattleTicket()=default;
};
bool equal(const CardTicket&,const CardTicket&) noexcept;
bool equal(const BattleTicket&,const BattleTicket&) noexcept;
bool same_rng(const RngState&,const RngState&) noexcept;
// One authoritative running ring. This is a serialized host lifetime, not a
// guest/source qualifier or a thread-safe store transaction. The owning bridge
// validates source/current input/causal cleanup and serializes all callbacks.
// No restore, reset, reseed or mutable ring accessor exists.
class Lifetime {
    Phase phase_=Phase::unstarted;
    RngState rng_{};
    std::uint64_t boot_=0,progress_=0,epoch_=0,serial_=0;
    std::uint64_t publications_=0,completed_=0;
    BattleTicket battle_{};CardTicket card_{};
    bool published_=false;
    bool battle_matches(const BattleTicket&) const noexcept;
public:
    Lifetime()=default;
    Lifetime(const Lifetime&)=delete;Lifetime& operator=(const Lifetime&)=delete;
    Lifetime(Lifetime&&)=delete;Lifetime& operator=(Lifetime&&)=delete;
    bool started() const noexcept { return phase_!=Phase::unstarted; }
    Phase phase() const noexcept { return phase_; }
    const RngState& rng() const noexcept { return rng_; }
    std::uint64_t boot_generation() const noexcept { return boot_; }
    std::uint64_t progress_generation() const noexcept { return progress_; }
    std::uint64_t encounter_epoch() const noexcept { return epoch_; }
    std::uint64_t operation_serial() const noexcept { return serial_; }
    std::uint64_t publications() const noexcept { return publications_; }
    std::uint64_t completed_battles() const noexcept { return completed_; }
    // Explicit test bootstrap only. Does not implement the POSIX next-boot
    // reservation policy. Caller authenticates the declared test ring input.
    Error initialize_test_once(TestBootstrap,const RngState&) noexcept;
    Error begin_battle(Profile,const RngState& expected_before,BattleTicket&) noexcept;
    Error check_battle(const BattleTicket&,const RngState& expected_current,bool published) const noexcept;
    Error publish_battle(const BattleTicket&,const RngState& expected_before,const RngState& candidate) noexcept;
    // Only the profile adapter's verified full cleanup may invoke completion.
    Error complete_battle(const BattleTicket&,const RngState& expected_after) noexcept;
    Error begin_card(card_rng::CardOperation,CardTicket&) noexcept;
    // The card bridge proves actual success/no-apply cancellation. After apply,
    // errors must keep the lease; false must never disguise replaced progress.
    Error finish_card(const CardTicket&,bool success) noexcept;
};
}
