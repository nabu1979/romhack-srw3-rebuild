#include "sampling_core.hpp"

#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <limits>
#include <initializer_list>
#include <type_traits>

namespace srw_sampling {
// White-box injection is test-only. Runtime callers have no API for adjusting
// counters, RNG, clock budgets or generations from guest state.
struct SamplerTestAccess {
    static void select_next(Sampler& s, Category c) {
        s.countdown_[static_cast<std::size_t>(c)] = 1;
    }
    static void skip_next(Sampler& s, Category c) {
        s.countdown_[static_cast<std::size_t>(c)] = 2;
    }
    static Snapshot snapshot(const Sampler& s) { return s.snapshot_; }
    static std::uint64_t countdown(const Sampler& s, Category c) {
        return s.countdown_[static_cast<std::size_t>(c)];
    }
    static bool gap(Sampler& s, Category c, std::uint64_t& result) {
        return s.next_gap(static_cast<std::size_t>(c), result);
    }
    static void calls_max(Sampler& s, Category c) {
        s.snapshot_.categories[static_cast<std::size_t>(c)].calls = UINT64_MAX;
    }
    static void sum_max(Sampler& s, Category c) {
        s.snapshot_.categories[static_cast<std::size_t>(c)].sample_cpu_ns = UINT64_MAX;
    }
    static void completed_max(Sampler& s, Category c) {
        s.snapshot_.categories[static_cast<std::size_t>(c)].completed = UINT64_MAX;
    }
    static void incomplete_max(Sampler& s, Category c) {
        s.snapshot_.categories[static_cast<std::size_t>(c)].incomplete = UINT64_MAX;
    }
    static void errors_max(Sampler& s, Category c) {
        s.snapshot_.categories[static_cast<std::size_t>(c)].errors = UINT64_MAX;
    }
    static void generation_last_available(Sampler& s) {
        s.generation_ = Sampler::kMaxGeneration - 1;
    }
    static void exhausted_clock_budget(Sampler& s) {
        s.snapshot_.clock_calls = kTotalClockCap;
        s.snapshot_.invocation_clock_calls = kInvocationClockCap;
    }
    static void collide_next_slot(Sampler& s, Category c) {
        const auto i = static_cast<std::size_t>(c);
        s.live_[i * kSelectionCap + s.snapshot_.categories[i].selected] = true;
    }
    static void corrupt_rng(Sampler& s, Category c) {
        s.rng_[static_cast<std::size_t>(c)] = 0;
    }
    static void corrupt_countdown(Sampler& s, Category c) {
        s.countdown_[static_cast<std::size_t>(c)] = 0;
    }
};
}

namespace {
using namespace srw_sampling;
using Access = SamplerTestAccess;

#define CHECK(condition) do { if (!(condition)) { \
    std::fprintf(stderr, "FAIL %s:%d: %s\n", __FILE__, __LINE__, #condition); \
    std::abort(); \
} } while (false)

constexpr Category kCategories[kCategoryCount] = {
    Category::sw_draw, Category::fallback_route,
    Category::mmio_sync, Category::static_validation
};

struct FakeClock {
    std::uint64_t next = 100;
    std::uint64_t step = 10;
    std::uint64_t calls = 0;
    std::uint64_t fail_at = 0;
    std::uint64_t backwards_at = 0;
    static bool read(void* context, std::uint64_t* result) noexcept {
        auto& c = *static_cast<FakeClock*>(context);
        ++c.calls;
        if (c.calls == c.fail_at) return false;
        if (c.calls == c.backwards_at) {
            *result = 0;
            return true;
        }
        *result = c.next;
        if (c.next <= UINT64_MAX - c.step) c.next += c.step;
        return true;
    }
};

Ticket select(Sampler& s, Category c) {
    Access::select_next(s, c);
    Ticket ticket = s.enter(c);
    CHECK(ticket != 0);
    return ticket;
}

void check_opt_out() {
    FakeClock c;
    Sampler s(FakeClock::read, &c);
    CHECK(!s.active());
    for (Category cat : kCategories) CHECK(s.enter(cat) == 0);
    s.leave(UINT64_MAX);
    CHECK(!s.begin(false));
    for (unsigned n = 0; n < 10000; ++n)
        for (Category cat : kCategories) CHECK(s.enter(cat) == 0);
    const auto result = s.finish(true);
    CHECK(!result.enabled && !result.normal_end && !result.global_valid);
    CHECK(result.clock_calls == 0 && c.calls == 0);
    for (const auto& category : result.categories) CHECK(category.calls == 0);
    CHECK(!s.finish(false).normal_end);
}

void check_sampled_and_unsampled() {
    FakeClock c;
    Sampler s(FakeClock::read, &c);
    CHECK(s.begin(true));
    CHECK(c.calls == 1);
    for (std::size_t i = 0; i < kCategoryCount; ++i) {
        Access::skip_next(s, kCategories[i]);
        CHECK(s.enter(kCategories[i]) == 0);
        CHECK(c.calls == 1 + 2 * i);
        const Ticket ticket = s.enter(kCategories[i]);
        CHECK(ticket != 0);
        s.leave(ticket);
        s.leave(ticket);  // Duplicate leave is inert.
        s.leave(0);
    }
    const auto result = s.finish(true);
    CHECK(result.normal_end && result.global_valid && result.enabled);
    CHECK(result.clock_calls == 10 && result.invocation_clock_calls == 8);
    CHECK(c.calls == result.clock_calls && result.scope_cpu_ns == 90);
    for (const auto& category : result.categories) {
        CHECK(category.calls == 2 && category.selected == 1 && category.completed == 1);
        CHECK(category.incomplete == 0 && category.sample_cpu_ns == 10);
        CHECK(category.sample_max_ns == 10 && category.category_valid);
        CHECK(!category.truncated && category.errors == 0);
    }
    CHECK(!s.active());
    CHECK(s.enter(Category::sw_draw) == 0);
    CHECK(s.finish(false).normal_end && c.calls == 10);
}

void check_inclusive_nesting() {
    FakeClock c;
    Sampler s(FakeClock::read, &c);
    CHECK(s.begin(true));
    Ticket outer = select(s, Category::fallback_route);  // 110
    Ticket inner = select(s, Category::fallback_route);  // 120
    Ticket mmio = select(s, Category::mmio_sync);        // 130
    s.leave(mmio);                                       // 140: 10
    s.leave(inner);                                      // 150: 30
    s.leave(outer);                                      // 160: 50
    const auto result = s.finish(true);                  // 170
    CHECK(result.global_valid && result.scope_cpu_ns == 70);
    CHECK(result.categories[1].sample_cpu_ns == 80);  // Deliberately inclusive.
    CHECK(result.categories[1].sample_max_ns == 50);
    CHECK(result.categories[1].completed == 2);
    CHECK(result.categories[2].sample_cpu_ns == 10);
    CHECK(result.clock_calls == 8);
}

void check_abandoned_and_stale() {
    FakeClock c;
    Sampler s(FakeClock::read, &c);
    CHECK(s.begin(true));
    const Ticket old = select(s, Category::fallback_route);
    const Ticket inner = select(s, Category::mmio_sync);
    s.leave(inner);
    const auto result = s.finish(true);
    CHECK(!result.global_valid && result.normal_end);
    CHECK(result.categories[1].selected == 1 && result.categories[1].completed == 0);
    CHECK(result.categories[1].incomplete == 1 && result.categories[1].sample_cpu_ns == 0);
    CHECK(!result.categories[1].category_valid && result.categories[1].errors == 0);
    CHECK(result.categories[2].category_valid && result.categories[2].completed == 1);
    CHECK(result.clock_calls == 5);
    s.leave(old);
    CHECK(c.calls == 5);
    CHECK(s.begin(true));
    const Ticket current = select(s, Category::fallback_route);
    CHECK(old != current);
    const auto before_stale = c.calls;
    s.leave(old);
    s.leave(current & ~Ticket{32767});  // Same generation, reserved zero slot.
    s.leave((current & ~Ticket{32767}) | Ticket{32767});  // Invalid slot.
    CHECK(c.calls == before_stale);
    s.leave(current);
    const auto next = s.finish(true);
    CHECK(next.global_valid && next.categories[1].completed == 1);
    CHECK(next.categories[1].incomplete == 0 && next.clock_calls == 4);
}

void check_non_lifo_consumes_only_own_ticket() {
    FakeClock c;
    Sampler s(FakeClock::read, &c);
    CHECK(s.begin(true));
    const auto a = select(s, Category::sw_draw);
    const auto abandoned = select(s, Category::sw_draw);
    const auto b = select(s, Category::sw_draw);
    s.leave(a);
    s.leave(b);
    const auto result = s.finish(true);
    CHECK(result.categories[0].completed == 2 && result.categories[0].incomplete == 1);
    CHECK(result.categories[0].sample_cpu_ns == 50);
    s.leave(abandoned);
    CHECK(c.calls == 7);
}

void check_cancel_restore_and_repeat_begin() {
    FakeClock c;
    Sampler s(FakeClock::read, &c);
    CHECK(s.begin(true));
    const auto abandoned = select(s, Category::sw_draw);
    auto result = s.finish(false);
    CHECK(!result.normal_end && !result.global_valid);
    CHECK(result.categories[0].incomplete == 1);
    for (const auto& cat : result.categories) CHECK(!cat.category_valid);
    CHECK(s.begin(true));
    const auto ticket = select(s, Category::sw_draw);
    const auto before = c.calls;
    CHECK(!s.begin(true));
    CHECK(c.calls == before && s.active());
    s.leave(abandoned);
    CHECK(c.calls == before);
    s.leave(ticket);
    result = s.finish(true);
    CHECK(result.normal_end && !result.global_valid);
    CHECK(result.categories[0].completed == 1);
    for (const auto& cat : result.categories) CHECK(!cat.category_valid && cat.errors == 1);
    CHECK(s.begin(true));
    s.leave(select(s, Category::sw_draw));
    result = s.finish(true);
    CHECK(result.global_valid && result.categories[0].errors == 0);
    CHECK(!s.begin(false));
    CHECK(s.finish(true).clock_calls == 0);
}

void check_caps_and_bounded_clocks() {
    FakeClock c;
    Sampler s(FakeClock::read, &c);
    CHECK(s.begin(true));
    for (std::uint64_t n = 0; n < kSelectionCap; ++n)
        for (Category cat : kCategories) s.leave(select(s, cat));
    CHECK(c.calls == kInvocationClockCap + 1);
    for (unsigned n = 0; n < 20; ++n)
        for (Category cat : kCategories) CHECK(s.enter(cat) == 0);
    const auto result = s.finish(true);
    CHECK(result.clock_calls == kTotalClockCap && c.calls == kTotalClockCap);
    CHECK(result.invocation_clock_calls == 32768);
    for (const auto& category : result.categories) {
        CHECK(category.calls == kSelectionCap + 20);
        CHECK(category.selected == kSelectionCap && category.completed == kSelectionCap);
        CHECK(category.incomplete == 0 && category.truncated && category.errors == 0);
    }
    CHECK(s.finish(true).clock_calls == kTotalClockCap && c.calls == kTotalClockCap);
}

void check_all_tickets_abandoned() {
    FakeClock c;
    Sampler s(FakeClock::read, &c);
    CHECK(s.begin(true));
    for (std::uint64_t n = 0; n < kSelectionCap; ++n)
        for (Category cat : kCategories) select(s, cat);
    const auto result = s.finish(true);
    CHECK(!result.global_valid && result.clock_calls == kCategoryCount * kSelectionCap + 2);
    for (const auto& category : result.categories) {
        CHECK(category.selected == kSelectionCap && category.incomplete == kSelectionCap);
        CHECK(category.completed == 0 && category.sample_cpu_ns == 0);
        CHECK(!category.category_valid && category.errors == 0);
    }
}

void check_failures_and_backwards_clocks() {
    for (std::uint64_t failed_read = 1; failed_read <= 4; ++failed_read) {
        FakeClock c;
        c.fail_at = failed_read;
        Sampler s(FakeClock::read, &c);
        CHECK(s.begin(true));
        Access::select_next(s, Category::sw_draw);
        const auto ticket = s.enter(Category::sw_draw);
        s.leave(ticket);
        const auto result = s.finish(true);
        CHECK(!result.global_valid && result.normal_end);
        CHECK(c.calls == failed_read && result.clock_calls == failed_read);
        for (const auto& category : result.categories) CHECK(!category.category_valid);
        if (failed_read == 2 || failed_read == 3)
            CHECK(result.categories[0].incomplete == 1 && result.categories[0].completed == 0);
        if (failed_read == 4) CHECK(result.categories[0].completed == 1);
    }
    for (std::uint64_t failed_read = 2; failed_read <= 4; ++failed_read) {
        FakeClock c;
        c.backwards_at = failed_read;
        Sampler s(FakeClock::read, &c);
        CHECK(s.begin(true));
        Access::select_next(s, Category::sw_draw);
        s.leave(s.enter(Category::sw_draw));
        const auto result = s.finish(true);
        CHECK(!result.global_valid && result.clock_calls == failed_read);
        CHECK(result.scope_cpu_ns == 0);
    }
    Sampler no_clock(nullptr);
    CHECK(no_clock.begin(true));
    const auto result = no_clock.finish(true);
    CHECK(!result.global_valid && result.clock_calls == 0);
}

void check_zero_duration_and_max_timestamp() {
    FakeClock c;
    c.next = UINT64_MAX;
    c.step = 0;
    Sampler s(FakeClock::read, &c);
    errno = EDOM;
    CHECK(s.begin(true));
    s.leave(select(s, Category::static_validation));
    const auto result = s.finish(true);
    CHECK(result.global_valid && result.scope_cpu_ns == 0 && errno == EDOM);
    CHECK(result.categories[3].completed == 1 && result.categories[3].sample_cpu_ns == 0);
    CHECK(result.categories[3].sample_max_ns == 0 && result.clock_calls == 4);
    // Raw zero-duration/floor-sized samples remain zero; no adjustment occurs.
}

void check_generation_exhaustion() {
    FakeClock c;
    Sampler s(FakeClock::read, &c);
    Access::generation_last_available(s);
    CHECK(s.begin(true));
    const auto last = select(s, Category::sw_draw);
    s.leave(last);
    CHECK(s.finish(true).global_valid);
    const auto before = c.calls;
    for (unsigned n = 0; n < 4; ++n) {
        CHECK(!s.begin(true));
        CHECK(!s.active());
        CHECK(s.enter(Category::sw_draw) == 0);
        s.leave(last);
        const auto result = s.finish(true);
        CHECK(!result.global_valid && !result.normal_end && result.enabled);
        CHECK(result.clock_calls == 0 && c.calls == before);
    }
    CHECK(!s.begin(false));
    CHECK(!s.begin(true));  // Opt-out cannot reset lifetime generation exhaustion.
}

void check_overflow_and_corrupt_state() {
    {
        FakeClock c;
        Sampler s(FakeClock::read, &c);
        CHECK(s.begin(true));
        Access::calls_max(s, Category::sw_draw);
        Access::errors_max(s, Category::sw_draw);
        CHECK(s.enter(Category::sw_draw) == 0);
        const auto result = s.finish(true);
        CHECK(!result.global_valid && result.categories[0].calls == UINT64_MAX);
        CHECK(result.categories[0].errors == UINT64_MAX && result.clock_calls == 2);
    }
    for (bool completed_overflow : {false, true}) {
        FakeClock c;
        Sampler s(FakeClock::read, &c);
        CHECK(s.begin(true));
        const auto ticket = select(s, Category::sw_draw);
        if (completed_overflow) Access::completed_max(s, Category::sw_draw);
        else Access::sum_max(s, Category::sw_draw);
        s.leave(ticket);
        const auto result = s.finish(true);
        CHECK(!result.global_valid && result.categories[0].incomplete == 1);
        CHECK(result.categories[0].errors == 1 && !result.categories[0].category_valid);
        if (completed_overflow) CHECK(result.categories[0].completed == UINT64_MAX);
        else CHECK(result.categories[0].sample_cpu_ns == UINT64_MAX);
    }
    {
        FakeClock c;
        Sampler s(FakeClock::read, &c);
        CHECK(s.begin(true));
        select(s, Category::sw_draw);
        Access::incomplete_max(s, Category::sw_draw);
        const auto result = s.finish(true);
        CHECK(!result.global_valid && result.categories[0].incomplete == UINT64_MAX);
        CHECK(result.categories[0].errors == 1);
    }
    {
        FakeClock c;
        Sampler s(FakeClock::read, &c);
        CHECK(s.begin(true));
        Access::exhausted_clock_budget(s);
        Access::select_next(s, Category::sw_draw);
        CHECK(s.enter(Category::sw_draw) == 0);
        const auto result = s.finish(true);
        CHECK(!result.global_valid && result.clock_calls == kTotalClockCap);
        CHECK(result.invocation_clock_calls == kInvocationClockCap && c.calls == 1);
    }
    {
        FakeClock c;
        Sampler s(FakeClock::read, &c);
        CHECK(s.begin(true));
        Access::collide_next_slot(s, Category::sw_draw);
        Access::select_next(s, Category::sw_draw);
        CHECK(s.enter(Category::sw_draw) == 0);
        const auto result = s.finish(true);
        CHECK(!result.global_valid && result.categories[0].errors == 1);
        CHECK(result.clock_calls == 2);
    }
    {
        FakeClock c;
        Sampler s(FakeClock::read, &c);
        CHECK(s.begin(true));
        Access::corrupt_rng(s, Category::sw_draw);
        Access::select_next(s, Category::sw_draw);
        CHECK(s.enter(Category::sw_draw) == 0);
        CHECK(!s.finish(true).global_valid);
    }
    {
        FakeClock c;
        Sampler s(FakeClock::read, &c);
        CHECK(s.begin(true));
        Access::corrupt_countdown(s, Category::sw_draw);
        CHECK(s.enter(Category::sw_draw) == 0);
        CHECK(!s.finish(true).global_valid);
    }
    {
        FakeClock c;
        Sampler s(FakeClock::read, &c);
        CHECK(s.begin(true));
        CHECK(s.enter(static_cast<Category>(255)) == 0);
        CHECK(!s.finish(true).global_valid);
    }
}

void check_uniform_gaps_and_independence() {
    FakeClock ca, cb;
    Sampler a(FakeClock::read, &ca), b(FakeClock::read, &cb);
    CHECK(a.begin(true) && b.begin(true));
    for (std::size_t i = 0; i < kCategoryCount; ++i) {
        const auto gap = Access::countdown(a, kCategories[i]);
        CHECK(gap >= 1 && gap <= 2 * kMeanGaps[i] - 1);
        CHECK(gap == Access::countdown(b, kCategories[i]));
    }
    // Extra calls in all other categories and different clock values cannot
    // affect the sw_draw selection sequence. There is no guest-argument API.
    cb.step = 3;
    for (unsigned n = 0; n < 50000; ++n) {
        const Ticket ta = a.enter(Category::sw_draw);
        const Ticket tb = b.enter(Category::sw_draw);
        CHECK((ta != 0) == (tb != 0));
        a.leave(ta);
        b.leave(tb);
        for (Category other : {Category::fallback_route, Category::mmio_sync,
                               Category::static_validation}) b.leave(b.enter(other));
    }
    CHECK(a.finish(true).global_valid && b.finish(true).global_valid);
    CHECK(a.begin(true));
    constexpr std::uint64_t samples = 100000;
    for (std::size_t i = 0; i < kCategoryCount; ++i) {
        std::uint64_t sum = 0, minimum = UINT64_MAX, maximum = 0;
        for (std::uint64_t n = 0; n < samples; ++n) {
            std::uint64_t gap = 0;
            CHECK(Access::gap(a, kCategories[i], gap));
            CHECK(gap >= 1 && gap <= 2 * kMeanGaps[i] - 1);
            sum += gap;
            if (gap < minimum) minimum = gap;
            if (gap > maximum) maximum = gap;
        }
        const auto target = samples * kMeanGaps[i];
        CHECK(sum > target - target / 50 && sum < target + target / 50);
        CHECK(minimum == 1 && maximum == 2 * kMeanGaps[i] - 1);
    }
    CHECK(a.finish(true).global_valid);
}
}

int main() {
    static_assert(kInvocationClockCap == 32768 && kTotalClockCap == 32770, "clock cap");
    static_assert(std::is_same<decltype(&Sampler::enter),
                  Ticket (Sampler::*)(Category) noexcept>::value, "host-only entry API");
    static_assert(std::is_same<decltype(&Sampler::leave),
                  void (Sampler::*)(Ticket) noexcept>::value, "opaque-only leave API");
    check_opt_out();
    check_sampled_and_unsampled();
    check_inclusive_nesting();
    check_abandoned_and_stale();
    check_non_lifo_consumes_only_own_ticket();
    check_cancel_restore_and_repeat_begin();
    check_caps_and_bounded_clocks();
    check_all_tickets_abandoned();
    check_failures_and_backwards_clocks();
    check_zero_duration_and_max_timestamp();
    check_generation_exhaustion();
    check_overflow_and_corrupt_state();
    check_uniform_gaps_and_independence();
    std::puts("PASS: sampling core (13 suites); 32768 invocation + 2 scope clock bound verified");
    return 0;
}
