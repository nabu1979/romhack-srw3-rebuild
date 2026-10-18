#ifndef SRW_COMPONENT_SAMPLING_CORE_HPP
#define SRW_COMPONENT_SAMPLING_CORE_HPP

#include <cstddef>
#include <cstdint>

namespace srw_sampling {

enum class Category : std::uint8_t {
    sw_draw = 0,
    fallback_route = 1,
    mmio_sync = 2,
    static_validation = 3
};

constexpr std::size_t kCategoryCount = 4;
constexpr std::uint64_t kMeanGaps[kCategoryCount] = {64, 1024, 4096, 4096};
constexpr std::uint64_t kSelectionCap = 4096;
constexpr std::uint64_t kInvocationClockCap = 2 * kCategoryCount * kSelectionCap;
constexpr std::uint64_t kTotalClockCap = kInvocationClockCap + 2;
using Ticket = std::uint64_t;
using Clock = bool (*)(void*, std::uint64_t*) noexcept;

struct CategorySnapshot {
    std::uint64_t calls = 0;
    std::uint64_t selected = 0;
    std::uint64_t completed = 0;
    std::uint64_t incomplete = 0;
    std::uint64_t sample_cpu_ns = 0;
    std::uint64_t sample_max_ns = 0;
    bool truncated = false;
    std::uint64_t errors = 0;
    bool category_valid = false;
};

struct Snapshot {
    CategorySnapshot categories[kCategoryCount]{};
    std::uint64_t scope_cpu_ns = 0;
    std::uint64_t clock_calls = 0;
    std::uint64_t invocation_clock_calls = 0;
    bool global_valid = false;
    bool normal_end = false;
    bool enabled = false;
};

// One instance belongs to one host thread. The adapter supplies a monotonic
// thread CPU clock, preserves errno, and never passes guest values to this API.
// Clock returns true and writes nanoseconds, or returns false on any failure.
// No method allocates. Tickets are opaque and zero denotes an unsampled call.
class Sampler {
public:
    explicit Sampler(Clock clock, void* clock_context = nullptr) noexcept;
    Sampler(const Sampler&) = delete;
    Sampler& operator=(const Sampler&) = delete;
    Sampler(Sampler&&) = delete;
    Sampler& operator=(Sampler&&) = delete;

    // A repeated begin invalidates the existing interval without replacing it.
    // Disabled begins perform no clock reads. Generation exhaustion is permanent.
    bool begin(bool enabled) noexcept;
    Ticket enter(Category category) noexcept;
    void leave(Ticket ticket) noexcept;
    // Deactivates before reading the terminal clock. Repeated finish is inert.
    Snapshot finish(bool normal_end) noexcept;
    bool active() const noexcept { return active_; }

private:
    friend struct SamplerTestAccess;
    static constexpr std::size_t kTicketCount = kCategoryCount * kSelectionCap;
    static constexpr unsigned kTicketSlotBits = 15;
    static constexpr Ticket kTicketSlotMask = (Ticket{1} << kTicketSlotBits) - 1;
    static constexpr Ticket kMaxGeneration = UINT64_MAX >> kTicketSlotBits;

    void fail_category(std::size_t category) noexcept;
    void fail_all() noexcept;
    bool increment(std::uint64_t& counter, std::size_t category) noexcept;
    bool read_clock(bool invocation, std::uint64_t& result) noexcept;
    bool next_gap(std::size_t category, std::uint64_t& gap) noexcept;
    void mark_incomplete(std::size_t category) noexcept;

    Clock clock_;
    void* clock_context_;
    Snapshot snapshot_{};
    std::uint64_t generation_ = 0;
    std::uint64_t scope_start_ = 0;
    std::uint64_t last_clock_ = 0;
    std::uint64_t rng_[kCategoryCount]{};
    std::uint64_t countdown_[kCategoryCount]{};
    std::uint64_t started_[kTicketCount]{};
    bool live_[kTicketCount]{};
    bool stop_selection_[kCategoryCount]{};
    unsigned scope_clock_calls_ = 0;
    bool active_ = false;
    bool clock_usable_ = true;
    bool have_last_clock_ = false;
    bool have_scope_start_ = false;
};

}  // namespace srw_sampling
#endif
