// Read-only source verification. No game, emulator, guest CPU or legacy tool.
#include "scene1_source_adapter.hpp"
#include "../sfc-fixed-exchange/sha256.hpp"
#include <array>
#include <cstring>
#include <fstream>
#include <iostream>
#include <iterator>
#include <stdexcept>

using namespace srw3;
namespace a=scene1_source_adapter;
namespace m=scene1_actor_mapping;
namespace {
unsigned checks=0U;
void check(bool value,const char* label) {
    ++checks;
    if (!value) throw std::runtime_error(label);
}
std::vector<std::uint8_t> load(const char* path) {
    std::ifstream input(path,std::ios::binary);
    if (!input) throw std::runtime_error("Cannot read explicit input path");
    return {std::istreambuf_iterator<char>(input),std::istreambuf_iterator<char>()};
}
m::Scene1LookupRequest request(m::Ps1SourceRevision revision,std::uint32_t slot) {
    return {{revision,m::SfcSourceRevision::original_1edfef0c},
        {m::Ps1SceneSelector{1U},m::Ps1RobotStatId{1U},m::Ps1PilotStatId{181U},
         m::Ps1WeaponStatId{slot+1U},m::Ps1MountSlot{slot}}};
}
a::ArithmeticDeclarations declarations(std::uint32_t level) {
    // Hypothetical explicit neutral stage-zero test declarations, not decoded
    // state, an initial-level choice, or a statement about the live actor.
    return {a::NeutralState::explicitly_neutral,a::NeutralState::explicitly_neutral,
        a::PartsState::explicitly_absent,a::StageSemantics::explicitly_sfc_armor_limit,
        0U,level,0U,0U};
}
void expected_error(const std::vector<std::uint8_t>& rom,
                    const std::vector<std::uint8_t>& boot,
                    const m::Scene1LookupRequest& q,a::Error expected,
                    const a::DecodedSources& sentinel) {
    a::DecodedSources out=sentinel;
    std::array<unsigned char,sizeof out> before{};
    std::memcpy(before.data(),&out,sizeof out);
    check(a::decode_scene1_sources(rom,boot,q,out)==expected,"wrong authentication error");
    check(std::memcmp(before.data(),&out,sizeof out)==0,"auth failure modified output");
}
}
int main(int argc,char** argv) {
    if(argc!=3) {std::cerr<<"Usage: verify_private_sources ORIGINAL_SFC BOOT\n";return 2;}
    try {
        const auto rom=load(argv[1]); const auto boot=load(argv[2]);
        const auto rom_hash=fixed_exchange::sha256(rom);
        const auto boot_hash=fixed_exchange::sha256(boot);
        const auto revision=boot.size()==a::original_boot_size?
            m::Ps1SourceRevision::original_slps02530_c15799c0:
            m::Ps1SourceRevision::ui_integrated_2c8fb04e;
        // Compute reference scalars only in memory from these same authenticated
        // source buffers. No game-derived golden scalar/table literals are saved.
        const auto byte=[&](std::size_t at){return std::uint32_t{rom.at(at)};};
        const auto word=[&](std::size_t at){return byte(at)|(byte(at+1U)<<8U);};
        const auto pointer=[&](std::size_t at){return std::size_t{0x20000U}+(word(at)&0x7fffU);};
        const auto cap=[](std::uint32_t n){return n>255U?255U:n;};
        const std::array<std::uint32_t,3> levels{{1U,2U,8U}};
        unsigned actor_vectors=0U,composition_vectors=0U;
        for(std::uint32_t slot=0U;slot<3U;++slot) {
            for(const auto level:levels) {
                for(std::uint32_t stage_case=0U;stage_case<2U;++stage_case) {
                    auto declaration=declarations(level);
                    if(stage_case==1U) {declaration.armor_stage=3U;declaration.limit_stage=4U;}
                    a::ActorValues actor{};
                    check(a::build_scene1_actor(rom,boot,request(revision,slot),declaration,actor)==a::Error::none,"authenticated source build");
                    ++actor_vectors;
                    const auto& source=actor.source;
                    const auto p=pointer(0x20000U+2U*source.selection.pilot.value());
                    const auto u=pointer(0x20fc2U+2U*source.selection.unit.value());
                    const auto w=pointer(0x22f21U+2U*source.selection.weapon.value());
                    check(source.offsets.pilot_record==p && source.offsets.unit_record==u &&
                          source.offsets.weapon_record==w,"independent record selection");
                    const auto descriptor=word(p+0xbU);
                    const auto grow=[&](std::uint32_t raw,std::uint32_t group,unsigned shift) {
                        const auto pattern=(descriptor>>shift)&7U;
                        const auto start=pointer(0x22ab7U+2U*(group*8U+pattern));
                        auto value=raw;
                        for(std::uint32_t step=0U;step<level;++step)
                            value+=(byte(start+step/2U)>>(step%2U==0U?4U:0U))&15U;
                        return cap(value);
                    };
                    const sfc_prepared_input::PilotValues raw{
                        byte(p+0xfU),byte(p+0xdU),byte(p+0xeU),byte(p+0x10U),byte(p+0xaU)};
                    const sfc_prepared_input::PilotValues expected{
                        grow(raw.attack,2U,6U),grow(raw.piloting,0U,12U),
                        grow(raw.accuracy,1U,9U),grow(raw.reaction,3U,3U),raw.intuition};
                    const auto& got=actor.grown.pilot;
                    check(got.attack==expected.attack && got.piloting==expected.piloting &&
                          got.accuracy==expected.accuracy && got.reaction==expected.reaction &&
                          got.intuition==expected.intuition && actor.grown.sp==grow(byte(p+0x11U),4U,0U),
                          "independent in-memory growth calculation");
                    check(source.raw_pilot.attack==raw.attack && source.raw_pilot.piloting==raw.piloting &&
                          source.raw_pilot.accuracy==raw.accuracy && source.raw_pilot.reaction==raw.reaction &&
                          source.raw_pilot.intuition==raw.intuition && source.raw_sp==byte(p+0x11U),
                          "raw pilot remains unmodified");
                    const sfc_prepared_input::UnitValues expected_unit{
                        cap(byte(u+0x11U)+5U*declaration.armor_stage),
                        cap(byte(u+0x12U)+10U*declaration.limit_stage)};
                    check(actor.upgraded_unit.armor_raw==expected_unit.armor_raw &&
                          actor.upgraded_unit.limit==expected_unit.limit &&
                          source.raw_unit.armor_raw==byte(u+0x11U) && source.raw_unit.limit==byte(u+0x12U),
                          "independent mech calculation and preserved raw source");
                    check(source.weapon_base.power_tens==byte(w+5U) &&
                          source.weapon_base.accuracy_unsigned==byte(w+6U),"independent weapon scalar reads");
                    check(source.authenticated_boot_revision==revision,"actual BOOT revision");
                    if(level==8U && stage_case==0U) {
                        // Entire environment/adversary is intentionally SYNTHETIC.
                        // Mirror actor, morale100, five coefficients100, size100.
                        // These are not inferred Scene1 terrain or legality.
                        const sfc_prepared_input::ActorValues mirror{actor.grown.pilot,actor.upgraded_unit,100U};
                        const sfc_prepared_input::NeutralSfcInput in{
                            sfc_prepared_input::Profile::observed_neutral_sfc_values,
                            mirror,mirror,source.weapon_base,
                            {sfc_prepared_input::TerrainResolution::explicit_sfc_coefficients,100U,100U,100U,100U,100U},100U};
                        sfc_reference::PreparedCoreInput prepared{};
                        sfc_reference::CoreResult core{};
                        check(sfc_prepared_input::build_prepared_input(in,prepared)==sfc_prepared_input::BuildError::none,"synthetic environment composition");
                        check(sfc_reference::evaluate_prepared_core(prepared,core)==sfc_reference::Error::none,"synthetic neutral core");
                        check(prepared.weapon_base_power==byte(w+5U)*10U &&
                              prepared.weapon_accuracy==byte(w+6U),"exactly one power scale and unsigned accuracy");
                        ++composition_vectors;
                    }
                }
            }
        }
        const auto q=request(revision,0U);
        a::DecodedSources sentinel{};
        check(a::decode_scene1_sources(rom,boot,q,sentinel)==a::Error::none,"valid authenticated sentinel");
        auto broken=rom;broken.pop_back();expected_error(broken,boot,q,a::Error::wrong_rom_size,sentinel);
        broken=rom;broken[0x7fd5U]^=1U;expected_error(broken,boot,q,a::Error::invalid_rom_header,sentinel);
        broken=rom;broken.back()^=1U;expected_error(broken,boot,q,a::Error::wrong_rom_hash,sentinel);
        broken=rom;broken[0x20006U]^=1U;expected_error(broken,boot,q,a::Error::wrong_rom_hash,sentinel);
        auto bad_boot=boot;bad_boot.pop_back();expected_error(rom,bad_boot,q,a::Error::wrong_boot_size,sentinel);
        bad_boot=boot;bad_boot[0U]^=1U;expected_error(rom,bad_boot,q,a::Error::invalid_boot_header,sentinel);
        bad_boot=boot;bad_boot[0x10U]^=1U;expected_error(rom,bad_boot,q,a::Error::invalid_boot_header,sentinel);
        bad_boot=boot;bad_boot[0x18U]^=1U;expected_error(rom,bad_boot,q,a::Error::invalid_boot_header,sentinel);
        bad_boot=boot;bad_boot[0x1cU]^=1U;expected_error(rom,bad_boot,q,a::Error::invalid_boot_header,sentinel);
        bad_boot=boot;bad_boot.back()^=1U;expected_error(rom,bad_boot,q,a::Error::wrong_boot_hash,sentinel);
        auto wrong_revision=q;
        wrong_revision.sources.ps1=revision==m::Ps1SourceRevision::original_slps02530_c15799c0?
            m::Ps1SourceRevision::ui_integrated_2c8fb04e:m::Ps1SourceRevision::original_slps02530_c15799c0;
        expected_error(rom,boot,wrong_revision,a::Error::boot_revision_mismatch,sentinel);
        auto d=declarations(8U);d.parts=a::PartsState::known_present;
        a::ActorValues out{};
        check(a::build_scene1_actor(rom,boot,q,declarations(8U),out)==a::Error::none,"valid actor failure sentinel");
        std::array<unsigned char,sizeof out> before{};std::memcpy(before.data(),&out,sizeof out);
        check(a::build_scene1_actor(rom,boot,q,d,out)==a::Error::unknown_or_present_parts,"authenticated parts rejection");
        check(std::memcmp(before.data(),&out,sizeof out)==0,"build failure changed output");
        check(fixed_exchange::sha256(rom)==rom_hash && fixed_exchange::sha256(boot)==boot_hash,"input buffers changed");
        check(fixed_exchange::sha256(load(argv[1]))==rom_hash &&
              fixed_exchange::sha256(load(argv[2]))==boot_hash,"source files changed on re-read");
        std::cout<<"PASS "<<checks<<" checks; "<<(revision==m::Ps1SourceRevision::original_slps02530_c15799c0?"original":"UI")
            <<" BOOT; "<<actor_vectors<<" authenticated actor vectors, "<<composition_vectors
            <<" explicitly synthetic environment/core vectors; no game execution\n";
    } catch(const std::exception& e) {std::cerr<<"FAIL: "<<e.what()<<" after "<<checks<<" checks\n";return 1;}
}
