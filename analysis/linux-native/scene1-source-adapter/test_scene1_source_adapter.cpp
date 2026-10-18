#include "scene1_source_adapter_test_seam.hpp"
#include "../sfc-fixed-exchange/sha256.hpp"
#include <array>
#include <cstring>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <type_traits>

using namespace srw3;
namespace a=scene1_source_adapter;
namespace m=scene1_actor_mapping;
namespace {
unsigned checks=0;
void check(bool value,const char* message) {
    ++checks;
    if (!value) throw std::runtime_error(message);
}
void put16(std::vector<std::uint8_t>& b,std::size_t at,std::uint32_t n) {
    b.at(at)=static_cast<std::uint8_t>(n & 255U);
    b.at(at+1U)=static_cast<std::uint8_t>((n>>8U) & 255U);
}
void pointer(std::vector<std::uint8_t>& b,std::size_t at,std::size_t target) {
    put16(b,at,static_cast<std::uint32_t>(0x8000U | (target-0x20000U)));
}
m::Scene1LookupRequest request(std::uint32_t slot=0U) {
    return {{m::Ps1SourceRevision::ui_integrated_2c8fb04e,m::SfcSourceRevision::original_1edfef0c},
        {m::Ps1SceneSelector{1U},m::Ps1RobotStatId{1U},m::Ps1PilotStatId{181U},
         m::Ps1WeaponStatId{slot+1U},m::Ps1MountSlot{slot}}};
}
a::ArithmeticDeclarations declarations() {
    return {a::NeutralState::explicitly_neutral,a::NeutralState::explicitly_neutral,
        a::PartsState::explicitly_absent,a::StageSemantics::explicitly_sfc_armor_limit,
        0U,1U,0U,0U};
}
constexpr std::array<std::size_t,5> starts{{0x22df5U,0x22b9dU,0x22c97U,0x22c33U,0x22ebdU}};
constexpr std::array<std::size_t,5> slots{{0x22adbU,0x22abdU,0x22ac9U,0x22ae9U,0x22af9U}};
constexpr std::array<std::size_t,3> weapons{{0x23485U,0x234b5U,0x242e9U}};
std::vector<std::uint8_t> synthetic() {
    // Self-authored invented scalar/stream contents. No copied game table.
    std::vector<std::uint8_t> b(0x24400U,0U);
    pointer(b,0x20006U,0x20182U); pointer(b,0x21010U,0x215dcU);
    const std::array<std::uint32_t,3> ids{{52U,56U,362U}};
    for(std::size_t i=0;i<3U;++i) {
        pointer(b,0x22f21U+2U*ids[i],weapons[i]);
        put16(b,0x215f2U+2U*i,ids[i]);
        b[weapons[i]+5U]=static_cast<std::uint8_t>(7U+i);
        b[weapons[i]+6U]=static_cast<std::uint8_t>(230U+11U*i);
    }
    b[0x20191U]=10U; b[0x2018fU]=20U; b[0x20190U]=30U;
    b[0x20192U]=40U; b[0x2018cU]=50U; b[0x20193U]=60U;
    put16(b,0x2018dU,0x3289U);
    b[0x215edU]=11U; b[0x215eeU]=22U;
    for(std::size_t i=0;i<40U;++i) pointer(b,0x22ab7U+2U*i,0x22b07U);
    // Five next-distinct markers make exact 50-byte stream extents. Markers
    // are metadata only, with no attempt to reproduce the real 40-entry table.
    constexpr std::array<std::size_t,5> markers{{5U,6U,7U,8U,10U}};
    for(std::size_t i=0;i<5U;++i) pointer(b,0x22ab7U+2U*markers[i],starts[i]+50U);
    for(std::size_t i=0;i<5U;++i) {
        pointer(b,slots[i],starts[i]);
        std::fill_n(b.begin()+static_cast<std::ptrdiff_t>(starts[i]),50U,
                    static_cast<std::uint8_t>(((i+1U)<<4U)|(i+2U)));
    }
    return b;
}
template<class Output,class F> void failure(F fn,a::Error expected,const char* message) {
    static_assert(std::is_trivially_copyable<Output>::value,"scalar-only output");
    Output output{};
    // Seed from a successful synthetic result, preserving valid field/enum
    // representations while ensuring a zero-clear cannot pass this test.
    const auto seed=synthetic();
    if constexpr (std::is_same<Output,a::DecodedSources>::value) {
        check(a::test_only::decode_unverified(seed,request(2U),output)==a::Error::none,
              "valid source sentinel");
    } else {
        auto d=declarations(); d.displayed_level=8U;d.armor_stage=3U;d.limit_stage=4U;
        check(a::test_only::build_unverified(seed,request(2U),d,output)==a::Error::none,
              "valid actor sentinel");
    }
    // Snapshot the exact object representation, including padding.
    std::array<unsigned char,sizeof(Output)> before{};
    std::memcpy(before.data(),&output,sizeof output);
    check(fn(output)==expected,message);
    check(std::memcmp(before.data(),&output,sizeof output)==0,"failure changed output");
}
void decode_failure(const std::vector<std::uint8_t>& b,a::Error e,const char* message,
                    m::Scene1LookupRequest q=request()) {
    const auto copy=b;
    failure<a::DecodedSources>([&](auto& out){return a::test_only::decode_unverified(b,q,out);},e,message);
    check(b==copy,"decoder changed input");
}
void declare_failure(a::ArithmeticDeclarations d,a::Error e) {
    const auto b=synthetic(); const auto q=request();
    failure<a::ActorValues>([&](auto& out){return a::test_only::build_unverified(b,q,d,out);},e,"declaration error");
}
std::uint32_t cap(std::uint32_t x) {return x>255U?255U:x;}
void test_matrix() {
    const auto b=synthetic(); const auto original=b;
    for(std::uint32_t slot=0U;slot<3U;++slot) {
        const auto q=request(slot);
        a::DecodedSources decoded{};
        check(a::test_only::decode_unverified(b,q,decoded)==a::Error::none,"decode mapped tuple");
        check(decoded.authenticated_boot_revision==m::Ps1SourceRevision::unknown,"seam claimed auth");
        check(decoded.offsets.weapon_record==weapons[slot],"weapon record");
        check(decoded.weapon_base.power_tens==7U+slot &&
              decoded.weapon_base.accuracy_unsigned==230U+11U*slot,"unsigned weapon bases");
        for(std::uint32_t level=1U;level<=99U;++level)
        for(std::uint32_t armor=0U;armor<=7U;++armor)
        for(std::uint32_t limit=0U;limit<=7U;++limit) {
            auto d=declarations(); d.displayed_level=level; d.armor_stage=armor; d.limit_stage=limit;
            a::ActorValues out{};
            check(a::test_only::build_unverified(b,q,d,out)==a::Error::none,"build matrix");
            const std::array<std::uint32_t,5> got{{out.grown.pilot.attack,out.grown.pilot.piloting,
                out.grown.pilot.accuracy,out.grown.pilot.reaction,out.grown.sp}};
            const std::array<std::uint32_t,5> base{{10U,20U,30U,40U,60U}};
            for(std::size_t i=0;i<5U;++i) {
                const auto hi=static_cast<std::uint32_t>(i)+1U;
                const auto lo=hi+1U;
                const auto expected=cap(base[i]+((level+1U)/2U)*hi+(level/2U)*lo);
                check(got[i]==expected,"high nibble first/exact L terms/cap");
                check(out.source.growth[i].stream_file_offset==starts[i] &&
                      out.source.growth[i].verified_stream_size==50U,"growth metadata");
            }
            check(out.grown.pilot.intuition==50U,"unchanged intuition");
            check(out.upgraded_unit.armor_raw==11U+5U*armor &&
                  out.upgraded_unit.limit==22U+10U*limit,"single mech application");
            check(out.source.raw_unit.armor_raw==11U && out.source.raw_pilot.attack==10U,
                  "raw bases preserved");
        }
    }
    check(b==original,"matrix modified input");
}
void test_lookup() {
    const auto b=synthetic();
    auto q=request(); q.sources.ps1=m::Ps1SourceRevision::unknown;
    decode_failure(b,a::Error::lookup_unsupported_revision,"unknown PS1",q);
    q=request(); q.sources.sfc=m::SfcSourceRevision::unknown;
    decode_failure(b,a::Error::lookup_unsupported_revision,"unknown SFC",q);
    q=request(); q.actor.pilot=m::Ps1PilotStatId{151U};
    decode_failure(b,a::Error::lookup_undocumented_tuple,"alias rejected",q);
    q=request(); q.actor.weapon=m::Ps1WeaponStatId{2U};
    decode_failure(b,a::Error::lookup_undocumented_tuple,"wrong weapon slot",q);
    q=request(); q.actor.scene=m::Ps1SceneSelector{2U};
    decode_failure(b,a::Error::lookup_undocumented_tuple,"wrong scene",q);
    q=request(); q.actor.robot=m::Ps1RobotStatId{65536U};
    decode_failure(b,a::Error::lookup_numeric_field_out_of_range,"wide ID rejected",q);
    q=request(); q.actor.scene=m::Ps1SceneSelector{65536U};
    decode_failure(b,a::Error::lookup_numeric_field_out_of_range,"wide scene",q);
    q=request(); q.actor.pilot=m::Ps1PilotStatId{65536U};
    decode_failure(b,a::Error::lookup_numeric_field_out_of_range,"wide pilot",q);
    q=request(); q.actor.weapon=m::Ps1WeaponStatId{65536U};
    decode_failure(b,a::Error::lookup_numeric_field_out_of_range,"wide weapon",q);
    q=request(); q.actor.mount_slot=m::Ps1MountSlot{std::numeric_limits<std::uint32_t>::max()};
    decode_failure(b,a::Error::lookup_numeric_field_out_of_range,"no narrowing",q);
    q=request(); q.sources.ps1=m::Ps1SourceRevision::original_slps02530_c15799c0;
    a::DecodedSources out{};
    check(a::test_only::decode_unverified(b,q,out)==a::Error::none,"original metadata lookup");
}
void test_bad_sources() {
    auto b=synthetic(); put16(b,0x20006U,0x0182U);
    decode_failure(b,a::Error::invalid_bank04_pointer,"low-half pointer");
    b=synthetic(); pointer(b,0x21010U,0x215ddU);
    decode_failure(b,a::Error::selected_record_offset_mismatch,"unit target mismatch");
    b=synthetic(); pointer(b,0x20006U,0x20183U);
    decode_failure(b,a::Error::selected_record_offset_mismatch,"pilot target mismatch");
    b=synthetic(); pointer(b,0x22f89U,0x23486U);
    decode_failure(b,a::Error::selected_record_offset_mismatch,"weapon target mismatch");
    b=synthetic(); put16(b,0x2018dU,0U);
    decode_failure(b,a::Error::selected_growth_offset_mismatch,"descriptor mismatch");
    b=synthetic(); pointer(b,slots[0],starts[0]+1U);
    decode_failure(b,a::Error::selected_growth_offset_mismatch,"growth target mismatch");
    b=synthetic(); put16(b,slots[0],0U);
    decode_failure(b,a::Error::invalid_bank04_pointer,"growth low-half");
    b=synthetic(); pointer(b,0x22ab7U,0x22df6U);
    decode_failure(b,a::Error::invalid_growth_extent,"selected stream overlaps next");
    b=synthetic(); pointer(b,0x22ab7U,0x22f21U);
    decode_failure(b,a::Error::invalid_growth_extent,"growth outside section");
    b=synthetic(); put16(b,0x215f2U,0x8034U);
    decode_failure(b,a::Error::conditional_mount,"selected conditional mount");
    b=synthetic(); put16(b,0x215f6U,0x816aU);
    decode_failure(b,a::Error::conditional_mount,"other conditional mount");
    b=synthetic(); put16(b,0x215f8U,52U); put16(b,0x215faU,0U);
    decode_failure(b,a::Error::selected_mount_not_unique_at_exact_slot,"duplicate selected mount");
    b=synthetic(); put16(b,0x215f2U,56U); put16(b,0x215f4U,52U);
    decode_failure(b,a::Error::selected_mount_not_unique_at_exact_slot,"wrong exact slot");
    b=synthetic(); put16(b,0x215f2U,0U);
    decode_failure(b,a::Error::selected_mount_not_unique_at_exact_slot,"empty mount list");
    b=synthetic(); for(std::size_t i=0;i<24U;++i) put16(b,0x215f2U+2U*i,i==0U?52U:7U);
    decode_failure(b,a::Error::missing_mount_terminator,"bounded terminator");
    put16(b,0x215f2U+2U*23U,0U);
    a::DecodedSources final_slot{};
    check(a::test_only::decode_unverified(b,request(),final_slot)==a::Error::none,
          "terminator at final bounded slot accepted");
    // Bounds of pointer slots, pointed records, mount list, streams, and weapon.
    const std::array<std::size_t,10> cutoffs{{0U,0x20007U,0x20182U,0x21011U,0x215f3U,
        0x22ab8U,0x22df6U,0x22f8aU,0x23485U,0x2348bU}};
    for(const auto n:cutoffs) {
        b=synthetic(); b.resize(n);
        decode_failure(b,a::Error::source_bounds,"truncated source");
    }
    // Exact upper supported level needs all 50 bytes; no read follows them.
    b=synthetic(); for(std::size_t i=0;i<5U;++i) std::fill_n(b.begin()+static_cast<std::ptrdiff_t>(starts[i]),50U,255U);
    auto d=declarations(); d.displayed_level=99U;
    a::ActorValues out{}; check(a::test_only::build_unverified(b,request(),d,out)==a::Error::none,"L99 max stream");
    check(out.grown.pilot.attack==255U && out.grown.sp==255U,"growth clamp");
    b[0x215edU]=250U; b[0x215eeU]=250U; d.armor_stage=7U;d.limit_stage=7U;
    check(a::test_only::build_unverified(b,request(),d,out)==a::Error::none,"max mech");
    check(out.upgraded_unit.armor_raw==255U && out.upgraded_unit.limit==255U,"mech clamp");
}
void test_declarations() {
    for(auto s:{a::NeutralState::unresolved,a::NeutralState::known_non_neutral,static_cast<a::NeutralState>(99U)}) {
        auto d=declarations(); d.pilot_state=s; declare_failure(d,a::Error::unknown_or_non_neutral_pilot);
        d=declarations(); d.unit_state=s; declare_failure(d,a::Error::unknown_or_non_neutral_unit);
    }
    for(auto p:{a::PartsState::unresolved,a::PartsState::known_present,static_cast<a::PartsState>(99U)}) {
        auto d=declarations();d.parts=p;declare_failure(d,a::Error::unknown_or_present_parts);
    }
    auto d=declarations();d.stage_semantics=a::StageSemantics::unresolved;
    declare_failure(d,a::Error::unresolved_stage_semantics);
    d=declarations();d.stage_semantics=static_cast<a::StageSemantics>(99U);
    declare_failure(d,a::Error::unresolved_stage_semantics);
    for(auto n:{1U,0x80000000U,0xffffffffU}) {d=declarations();d.unsupported_special_flags=n;declare_failure(d,a::Error::unsupported_special_flags);}
    for(auto n:{0U,100U,0xffffffffU}) {d=declarations();d.displayed_level=n;declare_failure(d,a::Error::outside_level_domain);}
    for(auto n:{8U,256U,0xffffffffU}) {
        d=declarations();d.armor_stage=n;declare_failure(d,a::Error::invalid_stage);
        d=declarations();d.limit_stage=n;declare_failure(d,a::Error::invalid_stage);
    }
}
void test_authentication_gate() {
    std::vector<std::uint8_t> rom,boot;
    const auto q=request();
    auto run=[&](a::Error expected) {
        failure<a::DecodedSources>([&](auto& out){return a::decode_scene1_sources(rom,boot,q,out);},expected,"public auth gate");
    };
    run(a::Error::wrong_rom_size);
    rom.resize(a::original_sfc_size+512U);run(a::Error::wrong_rom_size);
    rom.resize(a::original_sfc_size);run(a::Error::invalid_rom_header);
    rom[0x7fd5U]=0x20U;rom[0x7fd7U]=11U;put16(rom,0x7fdeU,65535U);
    run(a::Error::wrong_rom_hash);
    const std::vector<std::uint8_t> abc{'a','b','c'};
    check(fixed_exchange::sha256(abc)=="ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad","SHA-256 standard vector");
}
void test_prepared_composition() {
    const auto b=synthetic();auto d=declarations();d.displayed_level=2U;d.armor_stage=3U;d.limit_stage=4U;
    a::ActorValues out{};
    check(a::test_only::build_unverified(b,request(1U),d,out)==a::Error::none,"composition source");
    // Wholly synthetic explicit environment, adversary and morale. This is
    // neither a game-state reader nor evidence for Scene1 terrain or status.
    const sfc_prepared_input::NeutralSfcInput input{
        sfc_prepared_input::Profile::observed_neutral_sfc_values,
        {out.grown.pilot,out.upgraded_unit,110U},{{1U,2U,3U,4U,5U},{6U,70U},90U},
        out.source.weapon_base,
        {sfc_prepared_input::TerrainResolution::explicit_sfc_coefficients,80U,90U,100U,10U,20U},120U};
    sfc_reference::PreparedCoreInput prepared{};
    check(sfc_prepared_input::build_prepared_input(input,prepared)==sfc_prepared_input::BuildError::none,"prepared accepts bounded actor values");
    check(out.grown.pilot.attack==13U && out.upgraded_unit.armor_raw==26U &&
          out.upgraded_unit.limit==62U,"no double growth/upgrade");
    check(prepared.weapon_base_power==80U && prepared.weapon_accuracy==241U,
          "prepared multiplies power_tens once and retains unsigned accuracy");
    out.declarations=d;
    check(a::test_only::build_unverified(b,request(1U),out.declarations,out)==a::Error::none,
          "declarations alias output safely");
    check(out.grown.pilot.attack==13U && out.upgraded_unit.armor_raw==26U,
          "repeated build starts from immutable raw source");
}
}
int main() {
    try {test_matrix();test_lookup();test_bad_sources();test_declarations();test_authentication_gate();test_prepared_composition();}
    catch(const std::exception& e) {std::cerr<<"FAIL: "<<e.what()<<" after "<<checks<<" checks\n";return 1;}
    std::cout<<"PASS "<<checks<<" checks; 19008 synthetic level/stage/weapon cases; no game execution\n";
}
