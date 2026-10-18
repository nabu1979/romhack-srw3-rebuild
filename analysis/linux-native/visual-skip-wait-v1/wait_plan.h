#ifndef SRW_VISUAL_WAIT_PLAN_H
#define SRW_VISUAL_WAIT_PLAN_H

#include <array>
#include <cstdint>

// Pure planning only. No guest pointer, clock, runtime call, write, or logging.
namespace srw3::visual_wait {
constexpr std::uint32_t anchor = 0x800fd010u;
constexpr std::uint32_t inner = 0x800fd058u;
constexpr std::uint32_t counter_address = 0x80125550u;
constexpr unsigned stable_passes = 4;
constexpr std::uint32_t max_quantum = 256;
constexpr std::uint32_t max_advance = 16384;

// Each flag is an adapter proof, not a hint. Every flag is required.
enum Condition : std::uint32_t {
    active_lease = 1u << 0,
    exact_native_code = 1u << 1,
    ordinary_execution = 1u << 2, // no exception, precise, replay, netplay, freeze
    no_pending_interrupt = 1u << 3, // hardware AND software; no deferred switch
    identity_cycle_scale = 1u << 4,
    ordinary_ram = 1u << 5, // 2 MiB, no IsC, PGXP, recording, render pass
    warm_instruction_cache = 1u << 6,
    charges_published = 1u << 7,
    original_memory_accessors = 1u << 8,
    internal_deadline_valid = 1u << 9 // mask-blind; service lag already subtracted
};
constexpr std::uint32_t all_conditions = (1u << 10) - 1u;

struct Cpu {
    std::array<std::uint32_t, 32> gpr{};
    std::uint32_t hi{}, lo{};
    std::array<std::uint8_t, 33> read_absorb{};
    std::uint8_t read_absorb_which{}, read_fudge{}, ld_which{};
    std::uint32_t ld_absorb{};
    std::uint64_t muldiv_done{}, gte_done{};
};
bool operator==(const Cpu&, const Cpu&) noexcept;

struct Observation {
    // Nonzero and changed at every scope boundary, including restore/cancel.
    std::uint64_t scope{};
    std::uint32_t conditions{};
    std::uint32_t pc{};
    std::uint64_t cycle{}, stores{}, mmio{};
    std::uint32_t timeout_address{}, timeout{}, vsync{};
    // Nearest internal event AND service/publication deadline, measured from
    // cycle. Zero means unknown/due and must never permit a compression.
    std::uint32_t distance{};
    Cpu cpu{};
};
struct Plan {
    std::uint64_t scope{}, cycle{}, stores{};
    std::uint32_t timeout_address{}, old_timeout{};
    std::uint32_t iterations{}, cycles{};
    explicit operator bool() const noexcept { return iterations != 0; }
};

// Observations must be delivered at every actual interrupt boundary while
// active. An unavailable/unsafe boundary must reset(), never silently skip a
// notification. Planning resets learned evidence whether the caller applies
// the result or rejects it. Application is synchronous on the emulation thread.
class Planner {
public:
    void reset() noexcept;
    Plan observe(const Observation&) noexcept;
private:
    Observation previous_{};
    std::uint32_t quantum_{};
    unsigned streak_{};
    bool anchored_{}, saw_inner_{};
};
}
#endif
