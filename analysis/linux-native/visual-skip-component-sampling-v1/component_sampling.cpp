/* Test-only host CPU sampling. No guest state or output-state decisions. */
#include "srw_component_sampling.h"
#include "sampling_core.hpp"
#include "sampling_core.cpp"
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <limits>

namespace {
bool host_cpu_clock(void*, uint64_t* out) noexcept {
    const int saved_errno = errno;
    timespec value{};
    const int rc = clock_gettime(CLOCK_THREAD_CPUTIME_ID, &value);
    errno = saved_errno;
    if (rc != 0 || value.tv_sec < 0 || value.tv_nsec < 0 || value.tv_nsec >= 1000000000L)
        return false;
    const uint64_t seconds = static_cast<uint64_t>(value.tv_sec);
    if (seconds > (UINT64_MAX - static_cast<uint64_t>(value.tv_nsec)) / 1000000000u)
        return false;
    *out = seconds * 1000000000u + static_cast<uint64_t>(value.tv_nsec);
    return true;
}
thread_local srw_sampling::Sampler sampler(host_cpu_clock, nullptr);
bool enabled() noexcept {
    static const bool result = []() {
        const char* value = std::getenv("PSX_SRW_COMPONENT_SAMPLING");
        return value && std::strcmp(value, "1") == 0;
    }();
    return result;
}
void report(const srw_sampling::Snapshot& s) noexcept {
    const auto& a = s.categories[0]; const auto& b = s.categories[1];
    const auto& c = s.categories[2]; const auto& d = s.categories[3];
#define FIELDS "\"calls\":%llu,\"selected\":%llu,\"completed\":%llu,\"incomplete\":%llu,\"sample_cpu_ns\":%llu,\"sample_max_ns\":%llu,\"truncated\":%u,\"errors\":%llu,\"valid\":%u"
#define VALUES(x) (unsigned long long)(x).calls, (unsigned long long)(x).selected, (unsigned long long)(x).completed, (unsigned long long)(x).incomplete, (unsigned long long)(x).sample_cpu_ns, (unsigned long long)(x).sample_max_ns, (unsigned)(x).truncated, (unsigned long long)(x).errors, (unsigned)(x).category_valid
    std::fprintf(stderr, "[srw-component-sampling] {\"normal_end\":%u,\"valid\":%u,\"scope_cpu_ns\":%llu,\"clock_calls\":%llu,\"sw_draw\":{" FIELDS "},\"fallback_route\":{" FIELDS "},\"mmio_sync\":{" FIELDS "},\"static_validation\":{" FIELDS "}}\n",
        (unsigned)s.normal_end, (unsigned)s.global_valid,
        (unsigned long long)s.scope_cpu_ns, (unsigned long long)s.clock_calls,
        VALUES(a), VALUES(b), VALUES(c), VALUES(d));
    std::fflush(stderr);
#undef FIELDS
#undef VALUES
}
}
extern "C" {
thread_local int srw_component_sampling_active = 0;
uint64_t srw_component_sample_enter_active(enum SrwComponentCategory category) {
    return sampler.enter(static_cast<srw_sampling::Category>(category));
}
void srw_component_sample_leave(uint64_t ticket) {
    if (ticket) sampler.leave(ticket);
}
void srw_component_sample_begin(void) {
    const int saved_errno = errno;
    const bool opt_in = enabled();
    srw_component_sampling_active = sampler.begin(opt_in) ? 1 : 0;
    errno = saved_errno;
}
void srw_component_sample_finish(int normal_end) {
    const int saved_errno = errno;
    srw_component_sampling_active = 0;
    if (!sampler.active()) { errno = saved_errno; return; }
    const auto snapshot = sampler.finish(normal_end != 0);
    if (snapshot.enabled) report(snapshot);
    errno = saved_errno;
}
}
