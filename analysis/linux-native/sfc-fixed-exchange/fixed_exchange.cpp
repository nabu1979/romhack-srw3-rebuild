// SPDX-License-Identifier: MIT
#include "fixed_exchange.hpp"
#include "sha256.hpp"
#include <stdexcept>

namespace fixed_exchange {
namespace detail {
void require(bool condition,const char* message) {
    if(!condition) throw std::runtime_error(message);
}
const std::uint8_t* Reader::span(std::size_t offset,std::size_t length)const {
    require(offset<=bytes.size() && length<=bytes.size()-offset,"Read outside source");
    return length==0 ? nullptr : bytes.data()+offset;
}
unsigned Reader::u8(std::size_t offset)const {return *span(offset,1);}
unsigned Reader::u16(std::size_t offset)const {
    const auto* p=span(offset,2);return unsigned{p[0]}|(unsigned{p[1]}<<8);
}
std::size_t Reader::pointer(std::size_t offset)const {
    const auto word=u16(offset);
    require(word>=0x8000,"Pointer outside bank04 high-half LoROM");
    const auto result=std::size_t{0x20000}+(word&0x7fffU);
    (void)span(result,1);return result;
}
std::size_t Reader::record(char kind,unsigned id)const {
    std::size_t table=0;unsigned low=0,high=0;
    switch(kind) {
        case 'p':table=0x20000;high=192;break;
        case 'u':table=0x20fc2;low=1;high=208;break;
        case 'w':table=0x22f21;high=368;break;
        default:throw std::runtime_error("Unsupported record kind");
    }
    require(id>=low && id<high,"Record ID outside checked table");
    return pointer(table+2*std::size_t{id});
}
void mounted(const Reader& r,std::size_t unit,unsigned weapon) {
    unsigned matches=0;
    for(unsigned i=0;i<24;++i) {
        const auto word=r.u16(unit+0x16+2*std::size_t{i});
        if(word==0) {require(matches==1,"Selected weapon absent or ambiguous");return;}
        require((word&0x8000U)==0,"Conditional mounted weapon unsupported");
        if((word&0x3ffU)==weapon) ++matches;
    }
    throw std::runtime_error("Mounted weapon list lacks bounded terminator");
}
Actor derive_actor(const Reader& r,const Selection& s) {
    require(s.level>=1 && s.level<=99,"Invalid displayed level");
    require(s.morale<=200,"Invalid morale");
    Actor a{};a.selected=s;
    a.pilot_record=r.record('p',s.pilot_id);
    require(a.pilot_record==r.record('p',s.pilot_alias),"Pilot aliases differ");
    a.unit_record=r.record('u',s.unit_id);a.weapon_record=r.record('w',s.weapon_id);
    mounted(r,a.unit_record,s.weapon_id);
    const auto p=a.pilot_record,u=a.unit_record,w=a.weapon_record;
    a.raw_pilot={r.u8(p+0xf),r.u8(p+0xd),r.u8(p+0xe),r.u8(p+0x10),r.u8(p+0xa)};
    a.raw_sp=r.u8(p+0x11);
    const auto descriptor=r.u16(p+0xb);
    const auto growth=[&](unsigned group,unsigned shift) {
        const auto pattern=(descriptor>>shift)&7U;
        const auto offset=r.pointer(0x22ab7+2*std::size_t{group*8+pattern});
        const auto needed=(std::size_t{s.level}+1)/2;
        return srw3::sfc_growth_input::PackedGrowthSpan{r.span(offset,needed),needed};
    };
    const srw3::sfc_growth_input::NeutralGrowthInput gi{
        srw3::sfc_growth_input::Profile::observed_neutral_sfc_growth,0,s.level,
        a.raw_pilot,a.raw_sp,{growth(2,6),growth(0,12),growth(1,9),growth(3,3),growth(4,0)}};
    require(srw3::sfc_growth_input::build_grown_pilot(gi,a.grown)==
            srw3::sfc_growth_input::GrowthError::none,"Growth component rejected input");
    a.raw_unit={r.u8(u+0x11),r.u8(u+0x12)};
    // Conditional neutral-core replay: the saved pre-confirmation state records
    // zero armor/limit stages and absent parts. This is not a live-state reader.
    const srw3::sfc_mech_input::NeutralMechInput mi{
        srw3::sfc_mech_input::Profile::observed_neutral_sfc_mech,
        srw3::sfc_mech_input::PartsState::explicitly_absent,
        srw3::sfc_mech_input::SpecialState::explicitly_neutral,a.raw_unit,0,0};
    require(srw3::sfc_mech_input::build_upgraded_unit(mi,a.unit)==
            srw3::sfc_mech_input::MechError::none,"Machine component rejected input");
    a.weapon={r.u8(w+5),r.u8(w+6)};
    a.pilot_rank=(r.u16(p+7)>>(3*space_slot))&7U;
    a.unit_rank=(r.u16(u+8)>>(3*space_slot))&7U;
    a.weapon_rank=(r.u16(w+10)>>(3*space_slot))&7U;
    // Read the original selected coefficient cells, never transplant PS1 ranks.
    a.joint_percent=r.u8(0x1b98+a.pilot_rank+a.unit_rank);
    a.weapon_percent=r.u8(0x1cc9+a.weapon_rank);
    a.size_percent=r.u16(0x1c5e + ((r.u16(u+4)&0x30U)>>3));
    return a;
}
TilePair consensus(const Reader& r) {
    // Candidate membership and semantic slot are documented assertions scoped
    // to original scenario0/tileset2; the exact SFC class remains unresolved.
    TilePair selected{};bool first=true;
    for(const auto c:tile_candidates) {
        const TilePair pair{r.u8(0x1e1b+2*std::size_t{c}),r.u8(0x1e1c+2*std::size_t{c})};
        require(pair.hit<=100 && pair.damage<=100,"Invalid tile coefficient");
        if(first) {selected=pair;first=false;}
        else require(pair.hit==selected.hit && pair.damage==selected.damage,
                     "Space candidates disagree; cannot choose a tile coefficient");
    }
    return selected;
}
Exchange exchange(const Actor& attacker,const Actor& defender,TilePair tile) {
    const srw3::sfc_prepared_input::NeutralSfcInput input{
        srw3::sfc_prepared_input::Profile::observed_neutral_sfc_values,
        {attacker.grown.pilot,attacker.unit,attacker.selected.morale},
        {defender.grown.pilot,defender.unit,defender.selected.morale},attacker.weapon,
        {srw3::sfc_prepared_input::TerrainResolution::explicit_sfc_coefficients,
         attacker.weapon_percent,attacker.joint_percent,defender.joint_percent,tile.damage,tile.hit},
        defender.size_percent};
    Exchange result{};
    require(srw3::sfc_prepared_input::build_prepared_input(input,result.prepared)==
            srw3::sfc_prepared_input::BuildError::none,"Prepared component rejected input");
    require(srw3::sfc_reference::evaluate_prepared_core(result.prepared,result.core)==
            srw3::sfc_reference::Error::none,"Core component rejected input");
    return result;
}
Result derive_unpinned(const std::vector<std::uint8_t>& rom) {
    const Reader r(rom);Result result{};
    for(std::size_t i=0;i<selections.size();++i) result.actors[i]=derive_actor(r,selections[i]);
    result.tile=consensus(r);
    result.exchanges[0]=exchange(result.actors[0],result.actors[1],result.tile);
    result.exchanges[1]=exchange(result.actors[1],result.actors[0],result.tile);
    return result;
}
}
Result verify(const std::vector<std::uint8_t>& rom) {
    detail::require(rom.size()==rom_size,"Unsupported ROM size");
    detail::require(sha256(rom)==rom_sha256,"Unsupported ROM SHA-256");
    return detail::derive_unpinned(rom);
}
}
