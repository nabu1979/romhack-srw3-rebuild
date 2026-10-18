// SPDX-License-Identifier: MIT
#pragma once
#include "sfc_growth_input.hpp"
#include "sfc_mech_input.hpp"
#include <array>
#include <cstddef>
#include <cstdint>
#include <vector>

namespace fixed_exchange {
constexpr std::size_t rom_size=1572864;
constexpr const char* rom_sha256="1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34";
constexpr unsigned space_slot=1;
constexpr std::array<unsigned,4> tile_candidates{{24,36,37,38}};
struct Selection {
    unsigned ps1_robot,ps1_pilot,ps1_weapon;
    unsigned unit_id,pilot_id,pilot_alias,weapon_id,level,morale;
};
// IDs/levels/morale are explicit selections from the approved one-call diagnostic
// and historical identity evidence, not inferred from equal cross-version IDs.
constexpr std::array<Selection,2> selections{{
    {224,322,825,135,161,169,51,4,100},
    {211,170,784,115,20,20,178,2,100}}};
struct Actor {
    Selection selected;
    std::size_t pilot_record,unit_record,weapon_record;
    srw3::sfc_prepared_input::PilotValues raw_pilot;
    unsigned raw_sp;
    srw3::sfc_growth_input::GrownPilotValues grown;
    srw3::sfc_prepared_input::UnitValues raw_unit,unit;
    srw3::sfc_prepared_input::WeaponBaseValues weapon;
    unsigned pilot_rank,unit_rank,weapon_rank,joint_percent,weapon_percent,size_percent;
};
struct TilePair {unsigned hit,damage;};
struct Exchange {
    srw3::sfc_reference::PreparedCoreInput prepared;
    srw3::sfc_reference::CoreResult core;
};
struct Result {std::array<Actor,2> actors;TilePair tile;std::array<Exchange,2> exchanges;};

// Verification-only entry: checks size and the exact private ROM SHA-256 before
// any source decode. No external state, full tables, or raw source bytes escape.
Result verify(const std::vector<std::uint8_t>& rom);

// Internal parser seams for synthetic tests. Production CLI always uses verify.
// These do not establish input identity or authorize arbitrary live inputs.
namespace detail {
class Reader {
public:
    explicit Reader(const std::vector<std::uint8_t>& b):bytes(b){}
    unsigned u8(std::size_t offset)const;
    unsigned u16(std::size_t offset)const;
    std::size_t pointer(std::size_t offset)const;
    std::size_t record(char kind,unsigned id)const;
    const std::uint8_t* span(std::size_t offset,std::size_t size)const;
private:
    const std::vector<std::uint8_t>& bytes;
};
void require(bool condition,const char* message);
void mounted(const Reader& r,std::size_t unit,unsigned weapon);
Actor derive_actor(const Reader& r,const Selection& s);
TilePair consensus(const Reader& r);
Exchange exchange(const Actor& attacker,const Actor& defender,TilePair tile);
Result derive_unpinned(const std::vector<std::uint8_t>& rom);
}
}
