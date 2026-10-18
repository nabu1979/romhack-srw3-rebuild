// SPDX-License-Identifier: MIT
#pragma once
#include "../sfc-resolution-kernel/sfc_resolution_kernel.hpp"
#include <array>
#include <cstddef>
#include <cstdint>

namespace srw3::sfc_rng_wire {
// Standalone algorithm-state codec only. No campaign identity, exchange state,
// seed selection, file access, integrity authentication or runtime attachment.
constexpr std::size_t wire_size = 160;
using Bytes = std::array<std::uint8_t, wire_size>;
enum class Error { none, invalid_pointer, null_data, wrong_size, wrong_magic,
                   unsupported_version, wrong_header_size, wrong_total_size,
                   unsupported_algorithm, nonzero_reserved };
Error encode(const sfc_resolution::RngState&, Bytes&) noexcept;
// Read-only parsing; destination is unchanged for every error. The caller must
// provide a readable 160-byte buffer when size==wire_size; wrong sizes are
// rejected without reading data. This cannot validate a raw pointer.
Error decode(const std::uint8_t* data, std::size_t size,
             sfc_resolution::RngState&) noexcept;
}
