#ifndef SRW_ORDINARY_SECONDARY_RESULT_H
#define SRW_ORDINARY_SECONDARY_RESULT_H
#include <cstdint>
namespace srw3::visual_game {
// Original PS1 RESULT flags, not descriptor flags. Side 1 has no context bit.
// Only ordinary nonlethal miss, hit, and natural-critical hit are admitted.
constexpr bool ordinary_secondary_result(std::uint32_t flags) noexcept {
    return flags==0u || flags==2u || flags==6u;
}
}
#endif
