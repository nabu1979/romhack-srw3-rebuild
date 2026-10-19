#ifndef SRW_PS1_ORIGINAL_RESULT_GUARD_H
#define SRW_PS1_ORIGINAL_RESULT_GUARD_H

#include <array>
#include <cstddef>
#include <cstdint>

namespace srw3::ps1_result_guard {

// Host-only observation types. No guest execution or memory-write interface.
struct Memory {
    const unsigned char* bytes{};
    std::size_t size{};
};
using Registers = std::array<std::uint32_t, 32>;
using Prefix = std::array<std::uint32_t, 6>;

struct Context {
    std::uint64_t epoch{}, battle{}, request{}, root_generation{};
};

// Trusted adapter assertions, not a substitute for source verification.
// In particular, the existing title bridge's native_ok does NOT establish
// original_result_path: it omits 0x8009426C and its calculation dependencies.
struct SourceProof {
    bool vm_and_animation_native{};
    bool original_result_path{};
};

struct Observation {
    const Registers* registers{};
    Memory memory{};
    Context context{};
    SourceProof source{};
    // Logical hook site, not CPUState.pc (which can be cleared by CPS entry).
    std::uint32_t site{};
    std::uint64_t occurrence{};
};

// Copies of two existing eight-byte records, never recomputed or written back.
// Only flags at offset 0 and damage halfwords at +2/+4 have been interpreted.
// Bytes +6/+7 are conservatively held opaque and checked for exact equality.
struct Publication {
    std::array<unsigned char, 8> secondary{}; // 0x8013C108
    std::array<unsigned char, 8> primary{};   // 0x8013C110
};

enum class Phase { empty, ready, calculating, published, animation, qualified, closed };

class Guard {
public:
    Guard() noexcept = default;
    Guard(const Guard&) = delete;
    Guard& operator=(const Guard&) = delete;
    Guard(Guard&&) = delete;
    Guard& operator=(Guard&&) = delete;

    // The owner supplies its authenticated confirmed-battle prefix/context.
    // A guard object must survive cancellations and timeline restores.
    // Reopening the same/older epoch+battle is forbidden, even after failure.
    bool begin_battle(Context, const Prefix&, bool confirmed_route) noexcept;
    bool calculation_dispatch(const Observation&, std::uint32_t latched_target,
                              bool confirmed_calculation_route) noexcept;
    bool calculation_return(const Observation&, std::uint32_t observed_return) noexcept;
    bool animation_dispatch(const Observation&, std::uint32_t latched_target) noexcept;
    // One-shot result qualification. This does not authorize a runtime skip:
    // the existing input/route/capability/lease/commit checks remain mandatory.
    bool qualify(const Observation&, bool authenticated_animation_route) noexcept;
    void invalidate() noexcept;

    Phase phase() const noexcept { return phase_; }
    bool has_publication() const noexcept;
    // Read-only host copy; the adapter must not write it to guest memory.
    const Publication* publication() const noexcept;

private:
    bool reject() noexcept;
    bool common(const Observation&, unsigned depth) const noexcept;
    bool calculation_owner(const Observation&) const noexcept;
    bool same_publication(const Observation&) const noexcept;

    Phase phase_{Phase::empty};
    Context context_{};
    Prefix prefix_{};
    std::uint64_t epoch_floor_{}, battle_floor_{};
    std::uint64_t calculation_occurrence_{}, animation_occurrence_{};
    std::uint32_t dispatch_sp_{};
    std::array<std::uint32_t, 9> saved_{};
    Publication publication_{};
};

constexpr std::uint32_t normal_calculation_return = 0x6001u;
// Derived from 0x80094BF4..0x80094C6C and unchanged wrapper, not assumed
// from the separate opcode 89/05 commit path. See verify_sources.py.
constexpr bool fixed_both_hit_nonlethal(std::uint16_t primary,
                                       std::uint16_t secondary) noexcept {
    return primary == 3u && secondary == 2u;
}

} // namespace srw3::ps1_result_guard
#endif
