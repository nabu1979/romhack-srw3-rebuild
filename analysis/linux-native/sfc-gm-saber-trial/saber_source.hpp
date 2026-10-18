#pragma once
#include "../sfc-fixed-exchange/fixed_exchange.hpp"
#include <array>
#include <cstddef>
#include <cstdint>
#include <vector>

// Author-owned fixed-pair source reader. No new license grant. This does not
// read live state, run game code, or establish manual-selection admission.
namespace saber_source {
using Digest=std::array<std::uint8_t,32>;
inline constexpr std::array<fixed_exchange::Selection,2> selections{{
    {224,322,825,135,161,169,51,4,100},
    {211,170,783,115,20,20,51,2,100}}};
inline constexpr std::array<unsigned,2> sfc_mount_slots{{0,1}};
inline constexpr std::array<unsigned,2> ps1_mount_slots{{1,1}};
inline constexpr std::size_t boot_size=0x12d000;
inline constexpr const char* boot_sha256=
    "2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319";
inline constexpr const char* profile_domain="fixed_pair_gm_saber_counter_v1";
inline constexpr const char* ps1_selected_storage_sha256=
    "6fc716f72c527760f146c916d0dcca2e6283930c197e35fd8146823156f09acb";
inline constexpr std::size_t ps1_selected_storage_bytes=17;
inline constexpr std::array<std::uint32_t,2> ps1_weapon_entries{{0x8002ca40u,0x8002c998u}};
inline constexpr std::array<std::uint32_t,2> ps1_weapon_relatives{{0x3ea0u,0x3c7eu}};
inline constexpr std::array<std::uint32_t,2> ps1_weapon_records{{0x800308e0u,0x80030616u}};
inline constexpr std::array<std::uint32_t,2> ps1_mount_addresses{{0x80025410u,0x800250cau}};
inline constexpr std::array<std::uint32_t,2> ps1_stage0_power{{350,350}};
inline constexpr std::array<std::uint32_t,2> ps1_selected_stages{{3,0}};
// Original PS1 prepared checks only; never used as SFC damage operands.
inline constexpr std::array<std::uint32_t,2> ps1_prepared_power{{500,350}};
// B85B4..B85C8 derives low2 from selected source byte0 >> 6.
// 94510..94524 copies its bit0 to result flags independently of actor role.
inline constexpr std::array<std::uint32_t,2> ps1_prepared_type_low2{{1,1}};
inline constexpr std::array<std::uint32_t,2> ps1_result_context_bit{{1,1}};
inline constexpr std::array<std::uint32_t,2> ps1_prepared_selector_bit100{{0,0}};
inline constexpr std::array<std::uint32_t,2> ps1_prepared_source_byte39{{1,1}};

struct WeaponFacts {
    std::uint32_t max_range=0,resource_group=0,base_en=0,threshold=0,target_space_rank=0;
};
struct Source {
    fixed_exchange::Result values{};
    std::array<std::uint32_t,2> capability{},attributes{};
    Digest verified_source{};
    std::array<WeaponFacts,2> legality{};
};

// Both entire input hashes and sizes are checked before any source decode or
// shared arithmetic. The seal includes both revisions and this profile domain.
// Throws std::runtime_error on unsupported input. Inputs remain untouched.
Source verify(const std::vector<std::uint8_t>& rom,const std::vector<std::uint8_t>& boot);

namespace detail {
// Synthetic parser seams only. They never call derive_actor/exchange and do
// not return a verified Source or provide a production bypass of whole hashes.
struct Metadata {
    std::array<std::uint32_t,2> capability{},attributes{};
    std::array<WeaponFacts,2> legality{};
};
Metadata inspect_metadata(const std::vector<std::uint8_t>& rom,
                          const std::vector<std::uint8_t>& boot);
unsigned exact_sfc_mount(const fixed_exchange::detail::Reader&,std::size_t unit,
                         unsigned weapon,unsigned slot);
unsigned exact_ps1_mount(const std::vector<std::uint8_t>& boot,std::size_t unit_file,
                         unsigned weapon,unsigned slot,std::size_t selected_file);
} // namespace detail
} // namespace saber_source
