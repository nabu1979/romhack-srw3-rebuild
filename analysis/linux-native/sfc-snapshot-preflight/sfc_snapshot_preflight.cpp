#include "sfc_snapshot_preflight.hpp"
#include <limits>

namespace srw3::sfc_snapshot_preflight {
namespace {
std::uint32_t u32(const std::uint8_t* p) noexcept {
    return std::uint32_t(p[0])|(std::uint32_t(p[1])<<8u)|
           (std::uint32_t(p[2])<<16u)|(std::uint32_t(p[3])<<24u);
}
std::uint64_t u64(const std::uint8_t* p) noexcept {
    return std::uint64_t(u32(p))|(std::uint64_t(u32(p+4))<<32u);
}
std::uint32_t u16(const std::uint8_t* p) noexcept {
    return std::uint32_t(p[0])|(std::uint32_t(p[1])<<8u);
}
bool nonzero(const codec::Digest& a) noexcept {for(auto v:a)if(v)return true;return false;}
bool expected_valid(const Expected& x) noexcept {
    const auto& i=x.title.identity;
    if(x.domain!=Domain::reset_devices_ntsc_2m_v1||
       (x.title.profile!=codec::Profile::native_fixed_mixed_v1&&
        x.title.profile!=codec::Profile::native_fixed_post_enemy_once_v1)||
       !nonzero(i.source)||!nonzero(i.rules)||!nonzero(i.mapping)||
       !nonzero(i.cleanup_trace)||!nonzero(i.implementation))return false;
    if(x.build.entry_pc<0x80000000u||x.build.entry_pc>=0x80200000u||x.build.entry_pc%4u)return false;
    for(auto w:x.checkpoint_code)if(w)return true;
    return false;
}
Error fail(Error e,Diagnostic* d,std::uint32_t tag=0,std::size_t off=0) noexcept {
    if(d)*d={e,tag,off};
    return e;
}
std::size_t index(Tag tag) noexcept {
    for(std::size_t i=0;i<order.size();++i)if(order[i]==tag)return i;
    return order.size();
}
// Exact current writer shapes only. Compressed/legacy/private/multitap layouts
// are not part of this profile. Device legality is separate from these lengths.
std::size_t length(Tag tag) noexcept {
    switch(tag){
    case Tag::cpu:return 524;case Tag::ram:return 0x200000;case Tag::spad:return 1024;
    case Tag::irq:return 12;case Tag::timer:return 48;case Tag::clock:return 8;
    case Tag::gpu:return 288;case Tag::vram:return 0x100000;case Tag::spu:return 3316;
    case Tag::spuram:return 0x80000;case Tag::cdrom:return 23744;case Tag::dma:return 253;
    case Tag::sio:return 565;case Tag::dirty:return 64;case Tag::mdec:return 340;
    case Tag::icache:return 4096;case Tag::game_start:return 4;case Tag::cputim:return 48;
    case Tag::spucd:return 4;case Tag::title:return codec::wire_size;
    }return 0;
}
const Section& section(const Framing& f,Tag tag) noexcept {return f.sections[index(tag)];}
bool range(std::uint32_t address,std::uint32_t bytes,std::uint32_t alignment=4) noexcept {
    return bytes<=0x200000u&&address>=0x80000000u&&address<=0x80200000u-bytes&&address%alignment==0;
}
std::uint32_t ram32(const std::uint8_t* ram,std::uint32_t address) noexcept {return u32(ram+(address-0x80000000u));}
std::uint32_t ram16(const std::uint8_t* ram,std::uint32_t address) noexcept {return u16(ram+(address-0x80000000u));}
std::uint8_t ram8(const std::uint8_t* ram,std::uint32_t address) noexcept {return ram[address-0x80000000u];}
bool checkpoint(const std::uint8_t* cpu,const std::uint8_t* ram,const std::uint8_t* dirty,
                const Expected& x,const codec::State& title,std::array<std::uint32_t,3>& roots) noexcept {
    if(u32(cpu)!=0||u32(cpu+128)!=checkpoint_pc||u32(cpu+8)!=0x800173b2u||
       u32(cpu+12)!=0x82u||u32(cpu+112)!=0x8013bcf0u||u32(cpu+124)!=0x80069af4u||
       !range(u32(cpu+116),4)||ram32(ram,0x8013bf98u)!=5||
       ram32(ram,0x8013bf78u)!=0x800173b2u||ram32(ram,0x8013bf7cu)!=0x82u||
       ram8(ram,0x800173b1u)!=0x82u)return false;
    for(std::size_t i=0;i<x.checkpoint_code.size();++i)
        if(u32(ram+(checkpoint_pc-0x80000000u)+4u*i)!=x.checkpoint_code[i])return false;
    // No dirty-code fallback may replace this source-qualified dispatch entry.
    constexpr std::uint32_t page=(checkpoint_pc-0x80000000u)>>12u;
    if(u32(dirty+4u*(page/32u))&(1u<<(page%32u)))return false;
    for(std::uint32_t i=0;i<5;++i)if(!range(ram32(ram,0x80150d08u+4u*i),1,1))return false;
    roots={ram32(ram,0x8013bd28u),ram32(ram,0x8013bd34u),ram32(ram,0x8013bd38u)};
    constexpr std::array<std::uint32_t,3> spans{{74u*16u,255u*30u,255u*12u}};
    for(std::size_t i=0;i<3;++i){
        if(!range(roots[i],spans[i]))return false;
        for(std::size_t j=0;j<i;++j)
            if(roots[i]<roots[j]+spans[j]&&roots[j]<roots[i]+spans[i])return false;
    }
    if(title.retired.present&&title.retired.roots!=roots)return false;
    for(std::size_t i=0;i<codec::native::fixed_actors.size();++i){
        const auto& k=codec::native::fixed_actors[i];
        const auto unit=roots[0]+16u*k.slot,robot=roots[1]+30u*k.row,pilot=roots[2]+12u*k.row;
        const bool removed=i==0&&title.owned_enemy_retired;
        if(ram8(ram,unit+2)!=k.row||ram8(ram,robot+16)!=k.row||
           ram8(ram,pilot+8)!=255||ram8(ram,unit+8)!=255||(ram8(ram,unit+4)&4u))return false;
        if(removed){
            if(ram8(ram,unit)!=255||ram16(ram,robot)!=0||ram16(ram,pilot)!=0||ram16(ram,robot+22)!=0)return false;
        }else if(ram8(ram,unit)==255||(ram32(ram,unit+4)&0x10000000u)||
                 ram16(ram,robot)!=k.robot||ram16(ram,pilot)!=k.pilot||ram16(ram,robot+22)==0)return false;
    }
    // The source guard disallows any queued eligible unit removal here.
    for(std::uint32_t slot=0;slot<74;++slot){
        const auto p=roots[0]+slot*16u;
        if(ram8(ram,p)!=255&&(ram32(ram,p+4)&0x10000000u)&&(ram32(ram,p)&0x60000000u))return false;
    }
    return true;
}
std::uint8_t word_byte(std::size_t n,std::size_t at,std::uint32_t value) noexcept {
    return n>=at&&n-at<4?static_cast<std::uint8_t>(value>>(8u*static_cast<unsigned>(n-at))):0;
}
// Whole-wire whitelist, not a partial bounds check. No ignored/reserved bytes
// are accepted. Details/source proofs are in payload-scope.md.
std::uint8_t reset_byte(Tag tag,std::size_t n) noexcept {
    switch(tag){
    case Tag::gpu:
        return word_byte(n,96,1)|word_byte(n,120,0x200)|word_byte(n,124,0xc00)|
               word_byte(n,128,0x10)|word_byte(n,132,0x100)|word_byte(n,216,0xffffffffu)|
               word_byte(n,220,0xffffffffu)|word_byte(n,280,0x200);
    case Tag::dma:return word_byte(n,84,0x07654321u);
    case Tag::mdec:
        if(n>=68&&n<196)return 1;
        if(n>=332&&n<340)return 255;
        if(n==62)return 3;
        if(n==63)return 4;
        return word_byte(n,0,2);
    case Tag::icache:return n%4u==0?1:0;
    case Tag::cdrom:
        if(n==1)return 2;
        if(n==3)return 31;
        if(n>=4876&&n<=4878)return 255;
        return word_byte(n,4757,0xffffffffu)|word_byte(n,4795,0xffffffffu)|
               word_byte(n,4883,1)|word_byte(n,4887,1)|word_byte(n,4891,32)|
               word_byte(n,4935,0x32464443u)|word_byte(n,23739,0x33464443u);
    case Tag::sio:
        if(n==1||(n>=34&&n<38)||(n>=541&&n<553))return 255;
        if(n==2)return 5;
        if(n==184||n==327||n==470)return 8;
        if(n==563||n==564)return 1;
        return 0;
    default:return 0;
    }
}
bool reset_payload(Tag tag,const std::uint8_t* p,std::size_t size) noexcept {
    for(std::size_t n=0;n<size;++n)if(p[n]!=reset_byte(tag,n))return false;
    return true;
}
bool supported_title(const codec::State& s) noexcept {
    if(s.last_epoch==0)return false; // Candidate is after a completed cleanup.
    if(s.phase==codec::Phase::idle)return s.terminal==codec::Terminal::none;
    return s.phase==codec::Phase::terminal&&
        (s.terminal==codec::Terminal::two_owned_complete||
         (s.terminal==codec::Terminal::owned_death&&s.owned_enemy_retired));
}
} // namespace

Error check_header(const std::uint8_t* p,std::size_t size,const Expected& x,
                   char* reason,std::size_t cap) noexcept {
    Error e=Error::none;
    if(!expected_valid(x))e=Error::invalid_expected;
    else if(!p)e=Error::null_data;
    else if(size<header_bytes)e=Error::truncated;
    else if(size>max_bundle_bytes)e=Error::too_large;
    else if(u32(p)!=magic)e=Error::bad_magic;
    else if(u32(p+4)!=version)e=Error::unsupported_version;
    else if(u32(p+8)!=x.build.bios_checksum||u32(p+12)!=x.build.entry_pc||
            u32(p+16)!=x.build.codegen_hash||u32(p+20)!=x.build.abi_tag||
            u32(p+24)!=x.build.implementation_key||u32(p+32)!=x.build.layout_cookie)e=Error::incompatible_build;
    else if(u32(p+28)!=section_count)e=Error::wrong_section_count;
    if(reason&&cap){
        const char* s=e==Error::none?"":error_name(e);std::size_t n=0;
        while(n+1<cap&&s[n]){reason[n]=s[n];++n;}reason[n]=0;
    }
    return e;
}
Error inspect_framing(const std::uint8_t* p,std::size_t size,const Expected& x,Framing& out,Diagnostic* d) noexcept {
    auto e=check_header(p,size,x);if(e!=Error::none)return fail(e,d);
    Framing next{};std::array<bool,section_count> seen{};std::size_t at=header_bytes;
    for(std::size_t i=0;i<section_count;++i){
        if(size-at<16)return fail(Error::truncated,d,0,at);
        const auto rawtag=u32(p+at),flags=u32(p+at+4);const auto bytes=u64(p+at+8);
        const auto tag=static_cast<Tag>(rawtag);const auto idx=index(tag);
        if(idx==section_count)return fail(Error::unknown_section,d,rawtag,at);
        if(seen[idx])return fail(Error::duplicate_section,d,rawtag,at);
        if(tag!=order[i])return fail(Error::section_order,d,rawtag,at);
        if(flags!=0)return fail(Error::unsupported_flags,d,rawtag,at+4);
        at+=16;
        if(bytes!=length(tag))return fail(Error::section_length,d,rawtag,at-8);
        if(bytes>size-at)return fail(Error::truncated,d,rawtag,at);
        next.sections[i]={tag,at,static_cast<std::size_t>(bytes)};seen[idx]=true;
        at+=static_cast<std::size_t>(bytes);
    }
    if(at!=size)return fail(Error::trailing_bytes,d,0,at);
    next.bytes=size;out=next;return fail(Error::none,d);
}
Error inspect_candidate(const std::uint8_t* p,std::size_t size,const Expected& x,Candidate& out,Diagnostic* d) noexcept {
    Candidate next{};auto e=inspect_framing(p,size,x,next.framing,d);if(e!=Error::none)return e;
    const auto& f=next.framing;
    auto data=[&](Tag t){return p+section(f,t).offset;};
    auto reject=[&](Error why,Tag tag){return fail(why,d,static_cast<std::uint32_t>(tag),section(f,tag).offset);};
    const auto& t=section(f,Tag::title);
    if(codec::decode(p+t.offset,t.length,x.title,next.title)!=codec::Error::none)return reject(Error::title_invalid,Tag::title);
    if(!supported_title(next.title))return reject(Error::unsupported_title_state,Tag::title);
    if(!checkpoint(data(Tag::cpu),data(Tag::ram),data(Tag::dirty),x,next.title,next.roots))return reject(Error::invalid_checkpoint,Tag::cpu);
    if(u32(data(Tag::game_start))!=1)return reject(Error::unsupported_payload,Tag::game_start);
    next.clock=u64(data(Tag::clock));const auto* tim=data(Tag::cputim);
    if(tim[41]>31||tim[42]>32||tim[43]>32||u32(tim+44)>255||
       u32(tim)>std::numeric_limits<std::uint64_t>::max()-next.clock||
       u32(tim+4)>std::numeric_limits<std::uint64_t>::max()-next.clock)return reject(Error::invalid_cpu_timing,Tag::cputim);
    for(auto tag:{Tag::irq,Tag::timer,Tag::gpu,Tag::spu,Tag::dma,Tag::mdec,Tag::icache,Tag::spucd,Tag::cdrom,Tag::sio}){
        const auto& s=section(f,tag);
        if(!reset_payload(tag,p+s.offset,s.length))return reject(Error::unsupported_payload,tag);
    }
    out=next;return fail(Error::none,d);
}
const char* error_name(Error e) noexcept {
    switch(e){
#define E(x) case Error::x:return #x
    E(none);E(invalid_expected);E(null_data);E(truncated);E(too_large);E(bad_magic);
    E(unsupported_version);E(incompatible_build);E(wrong_section_count);E(unknown_section);
    E(duplicate_section);E(section_order);E(unsupported_flags);E(section_length);E(trailing_bytes);
    E(title_invalid);E(unsupported_title_state);E(invalid_checkpoint);E(unsupported_payload);E(invalid_cpu_timing);
#undef E
    }return "unknown_error";
}
} // namespace srw3::sfc_snapshot_preflight
