#include "sampling_core.hpp"

#include <limits>

namespace srw_sampling {
namespace {
constexpr std::uint64_t kSeeds[kCategoryCount] = {
    UINT64_C(0xa0761d6478bd642f), UINT64_C(0xe7037ed1a0b428db),
    UINT64_C(0x8ebc6af09c88c6e3), UINT64_C(0x589965cc75374cc3)
};
constexpr std::uint64_t kMax = std::numeric_limits<std::uint64_t>::max();
}

Sampler::Sampler(Clock clock, void* clock_context) noexcept
    : clock_(clock), clock_context_(clock_context) {}

void Sampler::fail_category(std::size_t category) noexcept {
    CategorySnapshot& s = snapshot_.categories[category];
    s.category_valid = false;
    snapshot_.global_valid = false;
    stop_selection_[category] = true;
    if (s.errors != kMax) ++s.errors;
}

void Sampler::fail_all() noexcept {
    for (std::size_t i = 0; i < kCategoryCount; ++i) fail_category(i);
}

bool Sampler::increment(std::uint64_t& counter, std::size_t category) noexcept {
    if (counter == kMax) {
        fail_category(category);
        return false;
    }
    ++counter;
    return true;
}

bool Sampler::read_clock(bool invocation, std::uint64_t& result) noexcept {
    if (!clock_usable_) return false;
    if (!clock_ || snapshot_.clock_calls >= kTotalClockCap ||
        (invocation && snapshot_.invocation_clock_calls >= kInvocationClockCap) ||
        (!invocation && scope_clock_calls_ >= 2)) {
        clock_usable_ = false;
        fail_all();
        return false;
    }
    ++snapshot_.clock_calls;
    if (invocation) ++snapshot_.invocation_clock_calls;
    else ++scope_clock_calls_;
    std::uint64_t now = 0;
    if (!clock_(clock_context_, &now) || (have_last_clock_ && now < last_clock_)) {
        clock_usable_ = false;
        fail_all();
        return false;
    }
    last_clock_ = now;
    have_last_clock_ = true;
    result = now;
    return true;
}

bool Sampler::next_gap(std::size_t category, std::uint64_t& gap) noexcept {
    // Xorshift64 is a permutation of the nonzero uint64_t states. Subtracting
    // one gives a uniform domain [0, UINT64_MAX-1]. Reject its remainder rather
    // than introducing modulo bias. A fixed retry bound fails closed even if
    // internal state is corrupted; no selection path has an unbounded loop.
    const std::uint64_t width = 2 * kMeanGaps[category] - 1;
    const std::uint64_t limit = kMax - (kMax % width);
    for (unsigned attempt = 0; attempt != 8; ++attempt) {
        std::uint64_t state = rng_[category];
        if (state == 0) break;
        state ^= state << 13;
        state ^= state >> 7;
        state ^= state << 17;
        rng_[category] = state;
        const std::uint64_t value = state - 1;
        if (value < limit) {
            gap = 1 + value % width;
            return true;
        }
    }
    fail_category(category);
    return false;
}

bool Sampler::begin(bool enabled) noexcept {
    if (active_) {
        fail_all();
        return false;
    }
    snapshot_ = Snapshot{};
    snapshot_.enabled = enabled;
    if (!enabled) return false;
    if (generation_ == kMaxGeneration) {
        fail_all();
        return false;
    }
    ++generation_;
    snapshot_.global_valid = true;
    scope_start_ = 0;
    last_clock_ = 0;
    scope_clock_calls_ = 0;
    clock_usable_ = true;
    have_last_clock_ = false;
    have_scope_start_ = false;
    for (std::size_t slot = 0; slot < kTicketCount; ++slot) live_[slot] = false;
    for (std::size_t i = 0; i < kCategoryCount; ++i) {
        snapshot_.categories[i].category_valid = true;
        stop_selection_[i] = false;
        rng_[i] = kSeeds[i];
        countdown_[i] = 0;
        next_gap(i, countdown_[i]);
    }
    active_ = true;
    have_scope_start_ = read_clock(false, scope_start_);
    return true;
}

Ticket Sampler::enter(Category category) noexcept {
    if (!active_) return 0;
    const std::size_t index = static_cast<std::size_t>(category);
    if (index >= kCategoryCount) {
        fail_all();
        return 0;
    }
    CategorySnapshot& s = snapshot_.categories[index];
    if (!increment(s.calls, index)) return 0;
    if (stop_selection_[index]) return 0;
    if (s.selected >= kSelectionCap) {
        s.truncated = true;
        stop_selection_[index] = true;
        return 0;
    }
    if (countdown_[index] == 0) {
        fail_category(index);
        return 0;
    }
    --countdown_[index];
    if (countdown_[index] != 0) return 0;
    if (!next_gap(index, countdown_[index])) return 0;

    const std::size_t slot = index * kSelectionCap + static_cast<std::size_t>(s.selected);
    if (slot >= kTicketCount || live_[slot]) {
        fail_category(index);
        return 0;
    }
    ++s.selected;  // Bounded above by kSelectionCap.
    std::uint64_t start = 0;
    if (!read_clock(true, start)) {
        mark_incomplete(index);
        return 0;
    }
    started_[slot] = start;
    live_[slot] = true;
    return (generation_ << kTicketSlotBits) | static_cast<Ticket>(slot + 1);
}

void Sampler::mark_incomplete(std::size_t category) noexcept {
    increment(snapshot_.categories[category].incomplete, category);
    snapshot_.categories[category].category_valid = false;
    snapshot_.global_valid = false;
}

void Sampler::leave(Ticket ticket) noexcept {
    if (!active_ || ticket == 0 || (ticket >> kTicketSlotBits) != generation_) return;
    const Ticket encoded_slot = ticket & kTicketSlotMask;
    if (encoded_slot == 0 || encoded_slot > kTicketCount) return;
    const std::size_t slot = static_cast<std::size_t>(encoded_slot - 1);
    if (!live_[slot]) return;
    live_[slot] = false;  // Consume only this ticket, including on failure.
    const std::size_t category = slot / kSelectionCap;
    CategorySnapshot& s = snapshot_.categories[category];
    std::uint64_t end = 0;
    if (!read_clock(true, end)) {
        mark_incomplete(category);
        return;
    }
    // read_clock enforces global monotonicity, but keep this local subtraction
    // guarded as well: never invent a duration from unsigned underflow.
    if (end < started_[slot]) {
        fail_category(category);
        mark_incomplete(category);
        return;
    }
    const std::uint64_t elapsed = end - started_[slot];
    if (s.sample_cpu_ns > kMax - elapsed || s.completed == kMax) {
        fail_category(category);
        mark_incomplete(category);
        return;
    }
    s.sample_cpu_ns += elapsed;
    if (elapsed > s.sample_max_ns) s.sample_max_ns = elapsed;
    ++s.completed;
}

Snapshot Sampler::finish(bool normal_end) noexcept {
    if (!active_) return snapshot_;
    active_ = false;
    snapshot_.normal_end = normal_end;
    std::uint64_t end = 0;
    if (read_clock(false, end) && have_scope_start_) {
        if (end >= scope_start_) snapshot_.scope_cpu_ns = end - scope_start_;
        else fail_all();
    } else {
        snapshot_.global_valid = false;
    }
    for (std::size_t slot = 0; slot < kTicketCount; ++slot) {
        if (!live_[slot]) continue;
        live_[slot] = false;
        mark_incomplete(slot / kSelectionCap);
    }
    if (!normal_end) {
        snapshot_.global_valid = false;
        for (std::size_t i = 0; i < kCategoryCount; ++i)
            snapshot_.categories[i].category_valid = false;
    }
    return snapshot_;
}

}  // namespace srw_sampling
