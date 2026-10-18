#include "saber_source.hpp"
#include "../sfc-fixed-exchange/sha256.hpp"
#include <fstream>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>

namespace {
namespace s=saber_source;
using Bytes=std::vector<std::uint8_t>;
std::size_t checks=0;
void check(bool value) {
    ++checks;if(!value)throw std::runtime_error("Check failed at "+std::to_string(checks));
}
template<class F>void rejects(F fn,const char* expected=nullptr) {
    bool rejected=false;
    try{fn();}catch(const std::runtime_error& error){
        rejected=true;if(expected)check(std::string(error.what())==expected);
    }
    check(rejected);
}
void le(Bytes& b,std::size_t at,unsigned value,unsigned width=2) {
    for(unsigned i=0;i<width;++i)b.at(at+i)=static_cast<std::uint8_t>(value>>(8*i));
}
constexpr std::size_t file(std::uint32_t at){return std::size_t{at-0x80010000u}+0x800;}
void pointer(Bytes& b,std::size_t at,std::size_t target) {
    le(b,at,static_cast<unsigned>((target-0x20000)|0x8000));
}
struct Synthetic {Bytes rom,boot;};
Synthetic synthetic() {
    // Fabricated minimum metadata. No source record or code bytes copied.
    Synthetic x{Bytes(fixed_exchange::rom_size),Bytes(s::boot_size)};
    const std::string magic="PS-X EXE";
    for(std::size_t i=0;i<magic.size();++i)x.boot[i]=static_cast<std::uint8_t>(magic[i]);
    le(x.boot,0x18,0x80010000u,4);le(x.boot,0x1c,0x12c800u,4);
    const std::array<std::uint32_t,3> roots{{0x80021458u,0x80027e6cu,0x8002bd58u}};
    const std::array<std::uint32_t,3> tables{{0x8002145cu,0x80027e70u,0x8002bd5cu}};
    for(std::size_t k=0;k<roots.size();++k) {
        le(x.boot,file(roots[k]),tables[k],4);le(x.boot,file(tables[k]),4000,4);
    }
    const std::array<std::uint32_t,2> robots{{0x800253dcu,0x80025096u}};
    const std::array<std::uint32_t,2> pilots{{0x8002b3b9u,0x80029fe7u}};
    const std::array<std::size_t,2> units{{0x22197,0x21f11}},sp{{0x20e58,0x2031a}};
    for(std::size_t i=0;i<2;++i) {
        const auto& a=s::selections[i];
        pointer(x.rom,0x20000+2*std::size_t{a.pilot_id},sp[i]);
        pointer(x.rom,0x20000+2*std::size_t{a.pilot_alias},sp[i]);
        pointer(x.rom,0x20fc2+2*std::size_t{a.unit_id},units[i]);
        const auto rentry=tables[0]+4*a.ps1_robot,pentry=tables[1]+4*a.ps1_pilot;
        le(x.boot,file(rentry),robots[i]-rentry,4);le(x.boot,file(pentry),pilots[i]-pentry,4);
        le(x.boot,file(s::ps1_weapon_entries[i]),s::ps1_weapon_relatives[i],4);
        le(x.boot,file(s::ps1_weapon_entries[i]+4),s::ps1_weapon_records[i]+17-s::ps1_weapon_entries[i]-4,4);
        const auto mount=file(robots[i])+0x30;
        le(x.boot,mount,i==0?826u:782u); // Unselected synthetic mount, slot0.
        le(x.boot,file(s::ps1_mount_addresses[i]),(1u<<11)|a.ps1_weapon);
        const auto w=file(s::ps1_weapon_records[i]);
        le(x.boot,w+5,350);x.boot[w]=0x40;x.boot[w+2]=1;
    }
    pointer(x.rom,0x22f21+2*51,0x23479);
    le(x.rom,0x221ad,0x2033);le(x.rom,0x21f27,362);le(x.rom,0x21f29,0x2033);
    le(x.rom,0x23479,0x40);x.rom[0x23479+4]=1;
    le(x.rom,0x23479+10,7u<<3);le(x.rom,0x1a46,0x38);
    return x;
}
void metadata_tests() {
    const auto original=synthetic();auto x=original;
    const auto got=s::detail::inspect_metadata(x.rom,x.boot);
    for(std::size_t i=0;i<2;++i) {
        check(got.capability[i]==0&&got.attributes[i]==0x40);
        const auto& f=got.legality[i];
        check(f.max_range==1&&f.resource_group==8&&f.base_en==0&&f.threshold==0&&f.target_space_rank==7);
    }
    check(x.rom==original.rom&&x.boot==original.boot);
    const auto rom_reject=[&](std::size_t at,unsigned v,unsigned width=1) {
        le(x.rom,at,v,width);rejects([&]{s::detail::inspect_metadata(x.rom,x.boot);});x=original;
    };
    const auto boot_reject=[&](std::size_t at,unsigned v,unsigned width=1) {
        le(x.boot,at,v,width);rejects([&]{s::detail::inspect_metadata(x.rom,x.boot);});x=original;
    };
    for(auto p:{std::size_t{0x22197},std::size_t{0x21f11}})rom_reject(p+7,1);
    for(auto v:{0u,0x80u,0x120u,0xffffu})rom_reject(0x23479,v,2);
    for(auto v:{0u,2u,255u})rom_reject(0x23479+4,v);
    for(auto field:{7u,8u,9u})rom_reject(0x23479+field,1);
    for(auto v:{0u,1u,6u})rom_reject(0x23479+10,v<<3,2);
    rom_reject(0x1a46,0,2);rom_reject(0x1a46,0x1c0,2);
    for(auto v:{0u,0x433u,0x3c33u})rom_reject(0x21f29,v,2);
    rom_reject(0x20000+2*169,0x831a,2);
    rom_reject(0x20fc2+2*115,0xa197,2);
    rom_reject(0x22f21+2*51,0x8479,2);
    boot_reject(0,0);boot_reject(0x18,0,4);boot_reject(0x1c,0,4);
    for(auto root:{0x80021458u,0x80027e6cu,0x8002bd58u})boot_reject(file(root),0,4);
    boot_reject(file(0x8002bd5cu),0,4);boot_reject(file(0x8002bd5cu),3999,4);
    boot_reject(file(0x8002bd5cu),16388,4);boot_reject(file(0x8002bd5cu),4,4);
    for(std::size_t i=0;i<2;++i) {
        boot_reject(file(s::ps1_weapon_entries[i]),0xffffffffu,4);
        boot_reject(file(s::ps1_weapon_entries[i]+4),0xffffffffu,4);
        boot_reject(file(s::ps1_weapon_entries[i]+4),s::ps1_weapon_relatives[i],4);
        boot_reject(file(s::ps1_mount_addresses[i])+2,1);
        const auto w=file(s::ps1_weapon_records[i]);
        for(auto wrong:{0u,0x80u,0xc0u})boot_reject(w,wrong);
        boot_reject(w+5,351,2);boot_reject(w+1,0x10);boot_reject(w+2,0);
        boot_reject(w+12,1);boot_reject(w+13,1,2);boot_reject(w+16,1);
    }
    x.rom.pop_back();rejects([&]{s::detail::inspect_metadata(x.rom,x.boot);});x=original;
    x.boot.pop_back();rejects([&]{s::detail::inspect_metadata(x.rom,x.boot);});
}
void mount_tests() {
    Bytes b(512);fixed_exchange::detail::Reader r(b);
    le(b,0x16,0x2033);check(s::detail::exact_sfc_mount(r,0,51,0)==8);
    rejects([&]{s::detail::exact_sfc_mount(r,0,51,1);});
    le(b,0x18,0x2033);rejects([&]{s::detail::exact_sfc_mount(r,0,51,0);});
    le(b,0x18,0);le(b,0x16,0xa033);rejects([&]{s::detail::exact_sfc_mount(r,0,51,0);});
    le(b,0x16,0);rejects([&]{s::detail::exact_sfc_mount(r,0,51,0);});
    for(unsigned i=0;i<24;++i)le(b,0x16+2*i,i==0?0x2033u:61u);
    rejects([&]{s::detail::exact_sfc_mount(r,0,51,0);});
    rejects([&]{s::detail::exact_sfc_mount(r,std::numeric_limits<std::size_t>::max(),51,0);});
    rejects([&]{s::detail::exact_sfc_mount(r,0,368,0);});
    rejects([&]{s::detail::exact_sfc_mount(r,0,51,24);});
    b.assign(512,0);le(b,0x30,782);le(b,0x34,(1u<<11)|783u);
    check(s::detail::exact_ps1_mount(b,0,783,1,0x34)==0);
    rejects([&]{s::detail::exact_ps1_mount(b,0,783,2,0x34);});
    rejects([&]{s::detail::exact_ps1_mount(b,0,783,1,0x38);});
    le(b,0x38,(2u<<11)|783u);rejects([&]{s::detail::exact_ps1_mount(b,0,783,1,0x34);});
    le(b,0x38,(1u<<11)|784u);rejects([&]{s::detail::exact_ps1_mount(b,0,783,1,0x34);});
    le(b,0x38,0);b[0x32]=0x40;rejects([&]{s::detail::exact_ps1_mount(b,0,783,1,0x34);});
    b[0x32]=0;b[0x36]=0x80;rejects([&]{s::detail::exact_ps1_mount(b,0,783,1,0x34);});
    b[0x36]=0;le(b,0x34,0);rejects([&]{s::detail::exact_ps1_mount(b,0,783,1,0x34);});
    for(unsigned i=0;i<32;++i)le(b,0x30+4*i,(i<<11)|(i==1?783u:782u));
    rejects([&]{s::detail::exact_ps1_mount(b,0,783,1,0x34);});
    rejects([&]{s::detail::exact_ps1_mount(b,std::numeric_limits<std::size_t>::max(),783,1,0);});
    rejects([&]{s::detail::exact_ps1_mount(b,0,2048,1,0x34);});
    rejects([&]{s::detail::exact_ps1_mount(b,0,783,32,0x34);});
    b.resize(0x36);rejects([&]{s::detail::exact_ps1_mount(b,0,783,1,0x34);});
}
void gate_tests() {
    auto x=synthetic();
    // A valid synthetic metadata fixture never acquires a verified-source seal.
    rejects([&]{s::verify(x.rom,x.boot);},"Unsupported ROM SHA-256");
    x.rom.clear();rejects([&]{s::verify(x.rom,x.boot);},"Unsupported ROM size");
    x=synthetic();x.boot.clear();rejects([&]{s::verify(x.rom,x.boot);},"Unsupported BOOT size");
    check(fixed_exchange::selections[1].ps1_weapon==784&&fixed_exchange::selections[1].weapon_id==178);
    check(s::selections[1].ps1_weapon==783&&s::selections[1].weapon_id==51);
    check(s::ps1_selected_stages==std::array<std::uint32_t,2>{3,0});
    check(s::ps1_prepared_power==std::array<std::uint32_t,2>{500,350});
    check(s::ps1_prepared_type_low2==std::array<std::uint32_t,2>{1,1});
    check(s::ps1_result_context_bit==std::array<std::uint32_t,2>{1,1});
}
Bytes read(const char* path,std::size_t expected) {
    std::ifstream input(path,std::ios::binary|std::ios::ate);
    if(!input||input.tellg()!=static_cast<std::streamoff>(expected))throw std::runtime_error("Private input size/open");
    input.seekg(0);Bytes value(expected);
    if(!input.read(reinterpret_cast<char*>(value.data()),static_cast<std::streamsize>(value.size())))
        throw std::runtime_error("Private input read");
    return value;
}
void pinned_tests(const char* rom_path,const char* boot_path) {
    auto rom=read(rom_path,fixed_exchange::rom_size),boot=read(boot_path,s::boot_size);
    const auto before_rom=rom,before_boot=boot;
    const auto source=s::verify(rom,boot),again=s::verify(rom,boot);
    check(source.verified_source==again.verified_source&&source.verified_source!=s::Digest{});
    check(source.values.exchanges[0].core.damage_core==325&&source.values.exchanges[0].core.hit_core==99);
    check(source.values.exchanges[1].core.damage_core==294&&source.values.exchanges[1].core.hit_core==96);
    for(std::size_t i=0;i<2;++i) {
        check(source.values.actors[i].weapon.power_tens==35&&source.values.actors[i].weapon.accuracy_unsigned==130);
        check(source.values.actors[i].selected.ps1_weapon==s::selections[i].ps1_weapon);
        check(source.values.actors[i].selected.weapon_id==51&&source.values.actors[i].weapon_record==0x23479);
        check(source.capability[i]==0&&source.attributes[i]==0x40&&source.legality[i].resource_group==8);
    }
    check(rom==before_rom&&boot==before_boot);
    boot[0]^=1;rejects([&]{s::verify(rom,boot);},"Unsupported BOOT SHA-256");boot=before_boot;
    rom[0]^=1;rejects([&]{s::verify(rom,boot);},"Unsupported ROM SHA-256");
    check(fixed_exchange::sha256(before_rom)==fixed_exchange::rom_sha256);
    check(fixed_exchange::sha256(before_boot)==s::boot_sha256);
    std::cout<<"PASS pinned pure source reconstruction: incoming325/99, counter294/96; no guest execution\n";
}
} // namespace
int main(int argc,char** argv) {
    try {
        if(argc!=1&&argc!=3)throw std::runtime_error("Usage: test_saber_source [SFC-ROM UI-BOOT]");
        metadata_tests();mount_tests();gate_tests();
        if(argc==3)pinned_tests(argv[1],argv[2]);
        std::cout<<"PASS "<<checks<<" saber source checks; frozen selections unchanged\n";
    }catch(const std::exception& error){std::cerr<<error.what()<<'\n';return 1;}
}
