#pragma once
#include <cstdint>
namespace srw3::native_route {
// Both original 05 calls enter 80011BA5; the immutable source-page proof and
// complete token prefix remain required. No arbitrary caller or depth admitted.
constexpr bool known_player_return(std::uint32_t a) noexcept {
 return a==0x80011375u || a==0x8001128du;
}
}
