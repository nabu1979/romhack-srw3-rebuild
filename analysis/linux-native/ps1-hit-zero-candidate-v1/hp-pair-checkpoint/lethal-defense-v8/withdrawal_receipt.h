#pragma once
#include <cstdint>
namespace srw3::native_binding {
// Read-only evidence of the existing finite callback chain; never an admission override.
struct CompletedWithdrawal {
 bool valid{};
 std::uint32_t site_operand{};
 std::uint64_t timeline_epoch{},timeline_root{},token_serial{},confirmed_count{},calculation_count{};
};
}
