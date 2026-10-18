#ifndef SRW3_HOST_OUTPUT_SCOPE_H
#define SRW3_HOST_OUTPUT_SCOPE_H
#include "visual_skip_scope.h"
#include <limits>

namespace srw3::visual_skip {
constexpr std::uint64_t next_host_timeline(std::uint64_t current) noexcept {
    return current == std::numeric_limits<std::uint64_t>::max() ? current : current + 1;
}
// Emulation-thread only; Host methods are infallible/non-reentrant. No guest
// execution may be entered by Host. Audio quiet may be published atomically.
class HostOutputScope {
public:
    bool can_begin(Lease lease, const Capability& cap) const noexcept {
        return !(active_ || !supported(cap) || !lease.context.epoch || !lease.context.battle ||
            !lease.context.prompt || !lease.serial || !timeline_serial() ||
            lease.context.epoch != timeline_serial() || lease.context.epoch <= epoch_floor_ ||
            lease.context.epoch < last_epoch_ ||
            (lease.context.epoch == last_epoch_ && lease.serial <= last_serial_));
    }
    template<class Host> bool begin(Lease lease, const Capability& cap, Host& host) noexcept {
        if (!can_begin(lease, cap)) return false;
        // Catch up before changing host gate; no guest clock is changed.
        host.catch_up();
        lease_ = lease;
        last_epoch_ = lease.context.epoch;
        last_serial_ = lease.serial;
        active_ = true;
        host.quiet(true);
        host.drop_output();
        host.flush_host();
        return true;
    }
    template<class Host> bool end(Lease lease, Host& host) noexcept {
        if (!active_ || lease != lease_) return false;
        host.catch_up(); // Still quiet: consume through the exact tail boundary.
        release(host);
        return true;
    }
    template<class Host> void cancel(Host& host, bool new_timeline) noexcept {
        if (new_timeline) {
            timeline_serial_ = next_host_timeline(timeline_serial_);
            if (last_epoch_ > epoch_floor_) epoch_floor_ = last_epoch_;
        }
        if (!active_) return;
        // Same-timeline cancellation must consume the last hidden interval.
        // Reset/restore must not advance the replaced guest timeline.
        if (!new_timeline) host.catch_up();
        release(host);
    }
    // Zero is terminal exhaustion, never a usable epoch. Pure read.
    std::uint64_t timeline_serial() const noexcept {
        return timeline_serial_ == std::numeric_limits<std::uint64_t>::max() ? 0 : timeline_serial_;
    }
    bool active() const noexcept { return active_; }
    Lease lease() const noexcept { return active_ ? lease_ : Lease{}; }
private:
    template<class Host> void release(Host& host) noexcept {
        host.drop_output();
        host.flush_host();
        active_ = false;
        lease_ = {};
        host.quiet(false);
        host.reanchor();
    }
    bool active_{};
    Lease lease_{};
    std::uint64_t last_epoch_{}, last_serial_{}, epoch_floor_{};
    std::uint64_t timeline_serial_{1};
};
} // namespace srw3::visual_skip
#endif
