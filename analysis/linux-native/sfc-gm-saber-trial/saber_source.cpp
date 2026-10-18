#include "saber_source.hpp"
#include "../sfc-fixed-exchange/sha256.hpp"
#include <algorithm>
#include <limits>
#include <stdexcept>
#include <string>

namespace saber_source {
namespace {
using Reader=fixed_exchange::detail::Reader;
using fixed_exchange::detail::require;
constexpr std::uint32_t load_address=0x80010000u;
constexpr std::uint32_t payload_bytes=0x12c800u;
constexpr std::array<std::uint32_t,3> roots{{0x80021458u,0x80027e6cu,0x8002bd58u}};
constexpr std::array<std::uint32_t,3> tables{{0x8002145cu,0x80027e70u,0x8002bd5cu}};
constexpr std::array<std::uint32_t,2> robot_records{{0x800253dcu,0x80025096u}};
constexpr std::array<std::uint32_t,2> pilot_records{{0x8002b3b9u,0x80029fe7u}};
constexpr std::array<std::size_t,2> sfc_units{{0x22197,0x21f11}};
constexpr std::array<std::size_t,2> sfc_pilots{{0x20e58,0x2031a}};
constexpr const char* name_sha256="111bdc315d410cb8da9f9e770fb0e34d69c5fdd485f4e360b06a330fd1c5c232";

std::size_t add(std::size_t base,std::size_t delta) {
    require(delta<=std::numeric_limits<std::size_t>::max()-base,"Source offset overflow");
    return base+delta;
}
std::size_t file(std::uint32_t cpu) {
    require(cpu>=load_address&&cpu<load_address+payload_bytes,"PS1 pointer outside payload");
    return std::size_t{cpu-load_address}+0x800;
}
std::uint32_t u32(const Reader& r,std::size_t at) {
    const auto* p=r.span(at,4);
    return std::uint32_t{p[0]}|(std::uint32_t{p[1]}<<8)|
           (std::uint32_t{p[2]}<<16)|(std::uint32_t{p[3]}<<24);
}
std::uint32_t relative_record(const Reader& r,std::uint32_t root,unsigned id) {
    const auto table=u32(r,file(root));
    const auto first=u32(r,file(table));
    require(first%4==0&&first/4<=4096&&id<first/4,"PS1 table ID or extent");
    const auto entry=std::uint64_t{table}+4*std::uint64_t{id};
    require(entry<=std::numeric_limits<std::uint32_t>::max(),"PS1 table entry overflow");
    const auto delta=u32(r,file(static_cast<std::uint32_t>(entry)));
    const auto target=entry+delta;
    require(target<=std::numeric_limits<std::uint32_t>::max(),"PS1 relative pointer overflow");
    const auto address=static_cast<std::uint32_t>(target);
    (void)r.span(file(address),1);return address;
}
std::string span_hash(const Reader& r,std::size_t at,std::size_t size) {
    const auto* start=r.span(at,size);
    require(size!=0,"Empty source hash span");
    return fixed_exchange::sha256(std::vector<std::uint8_t>(start,start+size));
}
std::string name_hash(const Reader& r,std::size_t at) {
    for(std::size_t n=1;n<=32;++n)
        if(r.u8(add(at,n-1))==255)return span_hash(r,at,n);
    throw std::runtime_error("Selected name lacks bounded terminator");
}
Digest seal() {
    // Delimit all components so the source/profile binding is unambiguous.
    const std::string text=std::string(profile_domain)+"\nSFC="+fixed_exchange::rom_sha256+
        "\nPS1="+boot_sha256+
        "\n224/322/825@1->135/161=169/51@0,L4,M100;211/170/783@1->115/20/51@1,L2,M100\n";
    const auto hash=fixed_exchange::sha256(std::vector<std::uint8_t>(text.begin(),text.end()));
    const auto nib=[](char c){return static_cast<unsigned>(c>='a'?c-'a'+10:c-'0');};
    Digest result{};
    for(std::size_t i=0;i<result.size();++i)
        result[i]=static_cast<std::uint8_t>((nib(hash[2*i])<<4)|nib(hash[2*i+1]));
    return result;
}
} // namespace

namespace detail {
unsigned exact_sfc_mount(const Reader& r,std::size_t unit,unsigned weapon,unsigned slot) {
    require(weapon<368&&slot<24,"SFC selected mount domain");
    (void)r.span(unit,0x16);
    unsigned matches=0,group=0;
    for(unsigned i=0;i<24;++i) {
        const auto word=r.u16(add(unit,0x16+2*std::size_t{i}));
        if(word==0){require(matches==1,"SFC selected mount absent or ambiguous");return group;}
        require((word&0x8000u)==0,"Conditional SFC mount unsupported");
        if((word&0x3ffu)==weapon) {
            require(i==slot,"SFC selected mount slot differs");
            ++matches;group=(word>>10)&15u;
        }
    }
    throw std::runtime_error("SFC mount list lacks bounded terminator");
}
unsigned exact_ps1_mount(const std::vector<std::uint8_t>& bytes,std::size_t unit,
                         unsigned weapon,unsigned slot,std::size_t selected_file) {
    require(weapon<2048&&slot<32,"PS1 selected mount domain");
    const Reader r(bytes);(void)r.span(unit,0x30);
    unsigned matches=0,group=0;std::uint32_t seen_slots=0;
    for(unsigned i=0;i<32;++i) {
        const auto at=add(unit,0x30+4*std::size_t{i});
        const auto word=r.u16(at);
        if(word==0){require(matches==1,"PS1 selected mount absent or ambiguous");return group;}
        const auto flags=r.u8(add(at,2)),mount_slot=word>>11;
        require((flags&0xc0u)==0,"Conditional PS1 mount unsupported");
        const auto bit=std::uint32_t{1}<<mount_slot;
        require((seen_slots&bit)==0,"PS1 duplicate mount slot");seen_slots|=bit;
        if((word&0x7ffu)==weapon) {
            require(mount_slot==slot&&at==selected_file,"PS1 selected mount slot or location differs");
            ++matches;group=flags&0x3fu;
        }
    }
    throw std::runtime_error("PS1 mount list lacks bounded terminator");
}
Metadata inspect_metadata(const std::vector<std::uint8_t>& rom,const std::vector<std::uint8_t>& boot) {
    require(rom.size()==fixed_exchange::rom_size,"Unsupported ROM size");
    require(boot.size()==boot_size,"Unsupported BOOT size");
    const Reader r(rom),p(boot);
    constexpr std::array<std::uint8_t,8> magic{{'P','S','-','X',' ','E','X','E'}};
    require(std::equal(magic.begin(),magic.end(),p.span(0,magic.size())),"Unsupported PS-X EXE magic");
    require(u32(p,0x18)==load_address&&u32(p,0x1c)==payload_bytes,"Unsupported BOOT layout");
    for(std::size_t k=0;k<roots.size();++k)
        require(u32(p,file(roots[k]))==tables[k],"PS1 source table root differs");
    require(r.u16(0x1a46)==0x0038,"SFC target-space mask differs");
    Metadata out{};
    for(std::size_t i=0;i<selections.size();++i) {
        const auto& selected=selections[i];
        const auto u=r.record('u',selected.unit_id),w=r.record('w',selected.weapon_id);
        require(u==sfc_units[i]&&r.record('p',selected.pilot_id)==sfc_pilots[i]&&
                r.record('p',selected.pilot_alias)==sfc_pilots[i]&&w==0x23479,
                "SFC selected source record differs");
        out.capability[i]=r.u8(u+7);out.attributes[i]=r.u16(w);
        out.legality[i]={r.u8(w+4),exact_sfc_mount(r,u,selected.weapon_id,sfc_mount_slots[i]),
                         r.u8(w+8),r.u8(w+9),(r.u16(w+10)>>(3*fixed_exchange::space_slot))&7u};
        const auto& fact=out.legality[i];
        require(out.capability[i]==0&&out.attributes[i]==0x40&&fact.max_range==1&&
                fact.resource_group==8&&fact.base_en==0&&fact.threshold==0&&fact.target_space_rank==7&&
                r.u8(w+7)==0&&(r.u16(w+10)&r.u16(0x1a46))!=0,
                "SFC fixed saber legality/resource contract differs");
        const auto robot=relative_record(p,roots[0],selected.ps1_robot);
        require(robot==robot_records[i]&&relative_record(p,roots[1],selected.ps1_pilot)==pilot_records[i],
                "PS1 selected actor record differs");
        require(tables[2]+4*selected.ps1_weapon==ps1_weapon_entries[i]&&
                u32(p,file(ps1_weapon_entries[i]))==ps1_weapon_relatives[i],"PS1 weapon entry differs");
        const auto weapon=relative_record(p,roots[2],selected.ps1_weapon);
        const auto next=relative_record(p,roots[2],selected.ps1_weapon+1);
        require(weapon==ps1_weapon_records[i]&&next>weapon&&next-weapon==ps1_selected_storage_bytes,
                "PS1 selected weapon storage differs");
        require(exact_ps1_mount(boot,file(robot),selected.ps1_weapon,ps1_mount_slots[i],
                                file(ps1_mount_addresses[i]))==0,"PS1 saber is managed ammo");
        const auto at=file(weapon);
        require((p.u8(at)>>6)==ps1_prepared_type_low2[i]&&
                ((p.u8(at)>>6)&1u)==ps1_result_context_bit[i]&&p.u16(at+5)==ps1_stage0_power[i]&&((p.u8(at+1)<<4)&0x100u)==ps1_prepared_selector_bit100[i]&&
                (p.u8(at+2)&0x3fu)==ps1_prepared_source_byte39[i]&&p.u8(at+12)==0&&
                p.u16(at+13)==0&&p.u8(at+16)==0,"PS1 saber prepared/resource metadata differs");
    }
    return out;
}
} // namespace detail

Source verify(const std::vector<std::uint8_t>& rom,const std::vector<std::uint8_t>& boot) {
    require(rom.size()==fixed_exchange::rom_size,"Unsupported ROM size");
    require(boot.size()==boot_size,"Unsupported BOOT size");
    require(fixed_exchange::sha256(rom)==fixed_exchange::rom_sha256,"Unsupported ROM SHA-256");
    require(fixed_exchange::sha256(boot)==boot_sha256,"Unsupported BOOT SHA-256");
    const auto metadata=detail::inspect_metadata(rom,boot);
    const Reader r(rom),p(boot);Source result{};
    result.capability=metadata.capability;result.attributes=metadata.attributes;result.legality=metadata.legality;
    for(std::size_t i=0;i<selections.size();++i) {
        require(span_hash(p,file(ps1_weapon_records[i]),ps1_selected_storage_bytes)==ps1_selected_storage_sha256,
                "PS1 selected weapon storage hash differs");
        require(name_hash(p,file(relative_record(p,0x8001c224u,selections[i].ps1_weapon)))==name_sha256,
                "PS1 selected saber name differs");
        const auto name=r.u16(0x36570+2*std::size_t{selections[i].weapon_id});
        require(name>=0x8000,"SFC selected name pointer differs");
        require(name_hash(r,0x30000+(name&0x7fffu))==name_sha256,"SFC selected saber name differs");
        result.values.actors[i]=fixed_exchange::detail::derive_actor(r,selections[i]);
    }
    result.values.tile=fixed_exchange::detail::consensus(r);
    result.values.exchanges[0]=fixed_exchange::detail::exchange(result.values.actors[0],result.values.actors[1],result.values.tile);
    result.values.exchanges[1]=fixed_exchange::detail::exchange(result.values.actors[1],result.values.actors[0],result.values.tile);
    result.verified_source=seal();return result;
}
} // namespace saber_source
