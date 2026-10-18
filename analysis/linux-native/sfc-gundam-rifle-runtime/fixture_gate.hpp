#pragma once
#include <array>
#include <cstdint>

namespace srw3::rifle_runtime {
using Digest=std::array<std::uint8_t,32>;
enum class FixturePhase { absent, idle, restoring, applied, waiting, starting, consumed, invalid };
// Host feature state only. The bridge authenticates the actual loaded blob and
// supplies the current checkpoint/VM verification. No guest input is sampled.
class FixtureGate {
    Digest expected_{};
    bool configured_=false;
    std::uint64_t generation_=0;
    FixturePhase phase_=FixturePhase::absent;
    void invalidate_and_advance() noexcept;
public:
    bool configure(const Digest&) noexcept;
    void restore_request() noexcept;
    void buffer_begin() noexcept;
    void buffer_applied(const Digest&) noexcept;
    void restore_commit(bool current_confirmation_verified) noexcept;
    void restore_abort() noexcept;
    void reset() noexcept;
    // The original52/sub0 return:5007 wait,5003 Circle,5005 Cross.
    void original_decision(bool exact_wait_owner,std::uint32_t result) noexcept;
    bool consume(std::uint64_t generation) noexcept;
    FixturePhase phase() const noexcept { return phase_; }
    std::uint64_t generation() const noexcept { return generation_; }
    bool starting() const noexcept { return phase_==FixturePhase::starting; }
};
}
