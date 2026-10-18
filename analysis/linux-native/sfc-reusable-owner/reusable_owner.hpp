#pragma once
// Private prototype additions; no new license grant.
#include "../sfc-card-rng-lifecycle/card_rng_lifecycle.hpp"
#include "../sfc-owned-trial/owned_trial.hpp"
#include <cstdint>
#include <vector>

namespace srw3::reusable_owner {
namespace legacy=srw_owned_trial;
namespace boot=srw3::card_rng;
constexpr bool runtime_connected=false;
enum class Error { none, source, boot, not_started, wrong_phase, token, rng_changed, exhausted, legacy_rejected, card_rejected };
struct Status {
    Error error=Error::none;
    legacy::Error legacy_error=legacy::Error::none;
    boot::Error boot_error=boot::Error::none;
    explicit operator bool() const noexcept {return error==Error::none;}
};
class VerifiedProfile {
public:
    bool verified() const noexcept {return verified_;}
private:
    bool verified_=false;
    boot::Source seed_{};
    legacy::Source arithmetic_{};
    std::vector<std::uint8_t> boot_;
    friend Status authenticate_profile(const std::vector<std::uint8_t>&,const std::vector<std::uint8_t>&,VerifiedProfile&) noexcept;
    friend class Owner;
};
Status authenticate_profile(const std::vector<std::uint8_t>& rom,const std::vector<std::uint8_t>& ps1_boot,VerifiedProfile&) noexcept;
enum class Phase { idle, exchange, card_operation };
class Owner;
// Ephemeral capability; never serialized or reused after its Owner's lifetime.
class Ticket {
public:
    std::uint64_t epoch() const noexcept {return epoch_;}
    std::uint64_t progress_generation() const noexcept {return progress_;}
    std::uint64_t serial() const noexcept {return serial_;}
private:
    const Owner* owner_=nullptr;
    std::uint64_t boot_=0,epoch_=0,progress_=0,serial_=0;
    Phase kind_=Phase::idle;
    friend class Owner;
    friend bool equal(const Ticket&,const Ticket&) noexcept;
};
bool equal(const Ticket&,const Ticket&) noexcept;
namespace detail { Error increment(std::uint64_t,std::uint64_t&) noexcept; }
// Inspection copy only, not a restore API. Covers every mutable owner/session field.
struct View {
    bool started=false;
    std::uint64_t boot_generation=0,epoch=0,progress_generation=1,serial=0;
    sfc_resolution::RngState rng{};
    Phase phase=Phase::idle;
    Ticket active{};
    boot::CardOperation card=boot::CardOperation::cancel;
    sfc_resolution::RngState card_before{};
    legacy::State transaction{};
};
class Owner {
public:
    explicit Owner(const VerifiedProfile& profile):profile_(profile){}
    Owner(const Owner&)=delete;Owner& operator=(const Owner&)=delete;
    Owner(Owner&&)=delete;Owner& operator=(Owner&&)=delete;
    // Boot/storage only. All exchange and card functions below are pure host-state
    // operations: no I/O, entropy, guest writes, callbacks or initialization.
    Status start_boot(int dir,const boot::StorageHooks& hooks={}) noexcept;
    const boot::Session& session() const noexcept {return session_;}
    View view() const noexcept;
    Status prepare(legacy::Memory,const unsigned* g,Ticket&) noexcept;
    Status evasion(const Ticket&,legacy::Memory,const unsigned* g) noexcept;
    Status barrier(const Ticket&,legacy::Memory,const unsigned* g) noexcept;
    // Revalidates current RAM/GPR through the unchanged legacy publication guard,
    // then atomically publishes pure host state + output. First P commits pair RNG;
    // second P neither draws nor writes Session RNG. Actual guest stores remain a
    // future serialized, non-failing integration obligation.
    Status publish(const Ticket&,legacy::Memory,const unsigned* g,legacy::Publication&) noexcept;
    Status commit_enter(const Ticket&,legacy::Memory,const unsigned* g) noexcept;
    Status commit_finish(const Ticket&,legacy::Memory,const unsigned* g,unsigned return_pc) noexcept;
    Status cancel_idle() const noexcept;
    // Reserve BEFORE guest card operation. No new exchange can start while held.
    // Only successful load/import/rebind/new_campaign changes progress generation.
    // Success is a caller-provided fact, not proof discovered by this module.
    Status begin_card(boot::CardOperation,Ticket&) noexcept;
    Status finish_card(const Ticket&,bool success) noexcept;
private:
    VerifiedProfile profile_;
    boot::Session session_;
    Phase phase_=Phase::idle;
    std::uint64_t epoch_=0,progress_=1,serial_=0;
    Ticket active_{};
    boot::CardOperation card_=boot::CardOperation::cancel;
    sfc_resolution::RngState card_before_{};
    legacy::State transaction_{};
    Status base() const noexcept;
    Status check(const Ticket&,Phase) const noexcept;
    Ticket next_ticket(Phase,std::uint64_t epoch) const noexcept;
    bool static_source(legacy::Memory) const noexcept;
};
} // namespace srw3::reusable_owner
