#ifndef SRW3_VISUAL_SKIP_SCOPE_RECOVERY_V1_H
#define SRW3_VISUAL_SKIP_SCOPE_RECOVERY_V1_H

// Newly authored recovery-v1 implementation, not the missing historical source.
// Private use only. No third-party license grant is made by this file.
#include <cstdint>
#include <limits>

namespace srw3::visual_skip {
inline constexpr const char* recovery_version = "visual-skip-scope-recovery-v1";
inline constexpr std::uint32_t recovery_api_version = 1;
inline constexpr std::uint32_t released_buttons = 0xffffu;
inline constexpr std::uint32_t square_only_buttons = 0x7fffu;
inline constexpr std::uint32_t original_normal_return = 0x6001u;

// UINT64_MAX is an exhaustion sentinel, never a usable identity/generation.
constexpr std::uint64_t next_counter(std::uint64_t current) noexcept {
    return current == std::numeric_limits<std::uint64_t>::max() ? current : current + 1;
}
struct Context { std::uint64_t epoch{}, battle{}, prompt{}; };
constexpr bool operator==(Context a, Context b) noexcept {
    return a.epoch == b.epoch && a.battle == b.battle && a.prompt == b.prompt;
}
constexpr bool operator!=(Context a, Context b) noexcept { return !(a == b); }
struct Lease { Context context{}; std::uint64_t serial{}; };
constexpr bool operator==(Lease a, Lease b) noexcept {
    return a.context == b.context && a.serial == b.serial;
}
constexpr bool operator!=(Lease a, Lease b) noexcept { return !(a == b); }

enum class Renderer { unknown, software_sdl2 };
struct Capability {
    Renderer renderer{Renderer::unknown};
    bool aspect_4_3{}, input_supported{};
    bool render_thread{}, present_thread{}, frame_generation{}, xr{}, netplay{};
    bool replay{}, headless{}, other_fast_forward{}, other_hard_mute{};
};
bool supported(const Capability&) noexcept;
struct Sample {
    Context context{};
    std::uint64_t raw_generation{}, mapped_generation{};
    // Native PS1 active-low words, not the game's byte-swapped input banks.
    // Wider storage deliberately permits rejecting out-of-range callers.
    std::uint32_t raw_active_low{released_buttons};
    std::uint32_t mapped_active_low{released_buttons};
    std::uint32_t synthetic{}; // Game-command synthetic value; not input provenance.
    bool packet_valid{}, identity_mapping{}, eligible{};
};
enum class Phase { idle, prompt, requested, active, committing, completed, cancelled, disabled };
enum class Result {
    ok, request_created, wrong_phase, invalid_context, stale_context,
    invalid_sample, invalid_generation, unsupported_capability, invalid_lease,
    invalid_proof, host_refused, exhausted
};
struct BeginProof { bool same_battle{}, original_admission{}, host_accepted{}; };
struct CommitProof {
    std::uint64_t occurrence{};
    std::uint32_t sp{}, ra{};
    bool verified{};
};
struct TailProof {
    std::uint64_t occurrence{};
    std::uint32_t sp{}, ra{}, return_value{};
    bool restored_registers{}, normal_return{};
};
struct Snapshot {
    Phase phase{Phase::idle};
    Context context{};
    Lease lease{};
    std::uint64_t generation{};
    bool armed{}, consumed{};
};

// Pure, emulation-thread-only state machine. No guest execution, guest writes,
// callbacks, allocation, I/O or host output mutation. The title decoder proves
// route ownership. Host admission and these calls must have no guest re-entry.
class Coordinator {
public:
    Result restore(std::uint64_t epoch) noexcept;
    Result open_prompt(Context) noexcept;
    Result sample(const Sample&) noexcept;
    Lease pending_lease() const noexcept;
    Result can_begin(Lease, const Capability&, bool same_battle,
                     bool original_admission) const noexcept;
    Result begin(Lease, const Capability&, BeginProof) noexcept;
    Result commit_enter(Lease, CommitProof) noexcept;
    Result normal_tail(Lease, TailProof) noexcept;
    Result cancel(Context) noexcept;
    bool suppress_outputs() const noexcept;
    Snapshot snapshot() const noexcept;
private:
    Result exhaust() noexcept;
    Result bad_owned_proof() noexcept;
    Phase phase_{Phase::idle};
    Context context_{};
    Lease lease_{};
    CommitProof commit_{};
    std::uint64_t epoch_{}, serial_{}, generation_{};
    bool armed_{}, consumed_{};
};
} // namespace srw3::visual_skip
#endif
