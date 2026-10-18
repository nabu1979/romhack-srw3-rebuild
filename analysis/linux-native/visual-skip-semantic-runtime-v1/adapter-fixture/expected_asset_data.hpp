#pragma once
#include <array>
#include <cstdint>
#include <cstddef>
namespace srw::semantic_skip::assets {
template<std::size_t N> constexpr std::array<std::uint8_t,N> pattern(unsigned seed) {
 std::array<std::uint8_t,N> out{};
 for(std::size_t i=0;i<N;++i)out[i]=static_cast<std::uint8_t>((i*13+seed)&255);
 return out;
}
template<std::size_t N> constexpr std::array<std::uint8_t,N> main_bytes(unsigned seed) {
 std::array<std::uint8_t,N> out{};
 for(std::size_t i=0;i<N;++i)out[i]=static_cast<std::uint8_t>(((i+0x2e)*13+seed)&255);
 return out;
}
template<std::size_t N> constexpr std::array<std::uint8_t,N> replacement(std::array<std::uint8_t,N> out) {
 for(auto& b:out)b^=0xA5;return out;
}
inline constexpr auto kAsset154=pattern<0x2e + 280 + 16>(7);
inline constexpr auto kAsset57=pattern<0x2e + 322 + 16>(83);
inline constexpr auto kCommonTasks=pattern<16>(101);
inline constexpr auto kOriginalMain154=main_bytes<280>(7);
inline constexpr auto kOriginalMain57=main_bytes<322>(83);
inline constexpr auto kReplacementMain154=replacement(kOriginalMain154);
inline constexpr auto kReplacementMain57=replacement(kOriginalMain57);
inline constexpr std::uint32_t kMain154Address=0x801606DA,kMain57Address=0x801636DA;
inline constexpr auto immutable=pattern<16>(207);
struct ExpectedRegion {std::uint32_t address;const std::uint8_t* bytes;std::size_t size;};
inline constexpr ExpectedRegion kLoadedAssetRegions[]={
 {0x801606AC,kAsset154.data(),kAsset154.size()},
 {0x801636AC,kAsset57.data(),kAsset57.size()},
 {0x8015E6AC,kCommonTasks.data(),kCommonTasks.size()}};
inline constexpr ExpectedRegion kImmutableRegions[]={{0x80110000,immutable.data(),immutable.size()}};
}
