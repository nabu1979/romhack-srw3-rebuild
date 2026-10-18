#pragma once
namespace semantic_bios {
inline constexpr unsigned checksum=0xABCD;
inline bool matches(const unsigned char*) noexcept {return false;}
}
