// SPDX-License-Identifier: MIT
#pragma once
#include "../sfc-resolution-kernel/sfc_resolution_kernel.hpp"
#include <array>
#include <cstdint>

namespace srw3::sfc_seed {
enum class Profile { unknown=0, verified_hardware_reset_path=1 };
enum class Error { none, unknown_profile, outside_word_domain };
struct Input {
    Profile profile=Profile::unknown;
    std::uint32_t seed_word=0;
    // Wide values checked before narrowing. Three caller-supplied table slices.
    std::array<std::array<std::uint32_t,64>,3> tables{};
};
struct Result {
    std::array<std::uint16_t,64> prepared_words{};
    sfc_resolution::RngState ring_after_warmup{};
    std::uint16_t seed_word_after_warmup=0;
    std::uint32_t warmup_draws=0;
};
// Pure bounded reset-path arithmetic; no SRAM, entropy, persistence or ROM I/O.
// Caller must authenticate table source and supply the actual chosen seed.
// Failure leaves result unchanged. This does not model later main-loop ticks.
Error initialize_reset(const Input&, Result&) noexcept;
}
