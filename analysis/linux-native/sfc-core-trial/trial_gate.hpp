// SPDX-License-Identifier: MIT
#pragma once
#include "../sfc-fixed-exchange/fixed_exchange.hpp"
namespace srw_trial {
enum class Outcome {prediction, rejected, applied};
Outcome compute(const unsigned char* ram, unsigned bytes, const unsigned* regs,
 const fixed_exchange::Result& source, unsigned& output) noexcept;
}
