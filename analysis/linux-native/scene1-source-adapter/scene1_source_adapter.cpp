#include "scene1_source_adapter.hpp"
#include "../sfc-fixed-exchange/sha256.hpp"
#include <algorithm>

namespace srw3::scene1_source_adapter {
namespace {
struct DecodeFailure { Error error; };
void require(bool yes, Error error) { if (!yes) throw DecodeFailure{error}; }
class Reader {
public:
    explicit Reader(const std::vector<std::uint8_t>& b) : bytes(b) {}
    const std::uint8_t* span(std::size_t at, std::size_t size) const {
        require(at <= bytes.size() && size <= bytes.size()-at,
                Error::source_bounds);
        return size == 0U ? nullptr : bytes.data()+at;
    }
    std::uint32_t u8(std::size_t at) const { return *span(at,1U); }
    std::uint32_t u16(std::size_t at) const {
        const auto* p = span(at,2U);
        return std::uint32_t{p[0]} | (std::uint32_t{p[1]} << 8U);
    }
    std::uint32_t u32(std::size_t at) const {
        const auto* p = span(at,4U);
        return std::uint32_t{p[0]} | (std::uint32_t{p[1]} << 8U) |
               (std::uint32_t{p[2]} << 16U) | (std::uint32_t{p[3]} << 24U);
    }
    std::size_t pointer(std::size_t at) const {
        const auto word = u16(at);
        require(word >= 0x8000U, Error::invalid_bank04_pointer);
        const auto target = std::size_t{0x20000U} + (word & 0x7fffU);
        (void)span(target,1U);
        return target;
    }
private:
    const std::vector<std::uint8_t>& bytes;
};
Error lookup(const mapping::Scene1LookupRequest& request,
             mapping::SfcCombatSource& selected) {
    switch (mapping::lookup_scene1_actor(request,selected)) {
        case mapping::LookupError::none: return Error::none;
        case mapping::LookupError::unsupported_source_revision:
            return Error::lookup_unsupported_revision;
        case mapping::LookupError::numeric_field_out_of_range:
            return Error::lookup_numeric_field_out_of_range;
        case mapping::LookupError::undocumented_tuple:
            return Error::lookup_undocumented_tuple;
    }
    return Error::lookup_undocumented_tuple;
}
Error authenticate(const std::vector<std::uint8_t>& rom,
                   const std::vector<std::uint8_t>& boot,
                   mapping::Ps1SourceRevision requested,
                   mapping::Ps1SourceRevision& actual) {
    if (rom.size() != original_sfc_size) return Error::wrong_rom_size;
    const Reader r(rom);
    if (r.u8(0x7fd5U) != 0x20U || r.u8(0x7fd7U) != 11U ||
        r.u16(0x7fdcU)+r.u16(0x7fdeU) != 65535U)
        return Error::invalid_rom_header;
    if (fixed_exchange::sha256(rom) != mapping::original_sfc_sha256)
        return Error::wrong_rom_hash;
    if (boot.size() != original_boot_size && boot.size() != ui_boot_size)
        return Error::wrong_boot_size;
    const Reader b(boot);
    constexpr std::array<std::uint8_t,8> magic{{'P','S','-','X',' ','E','X','E'}};
    if (!std::equal(magic.begin(),magic.end(),boot.begin()) ||
        b.u32(0x18U) != 0x80010000U ||
        std::size_t{b.u32(0x1cU)} != boot.size()-0x800U ||
        b.u32(0x10U) != (boot.size() == original_boot_size ? 0x80054274U : 0x8013c000U))
        return Error::invalid_boot_header;
    const auto hash = fixed_exchange::sha256(boot);
    if (hash == mapping::original_ps1_sha256) {
        if (boot.size() != original_boot_size || b.u32(0x10U) != 0x80054274U)
            return Error::invalid_boot_header;
        actual = mapping::Ps1SourceRevision::original_slps02530_c15799c0;
    } else if (hash == mapping::current_ui_ps1_sha256) {
        if (boot.size() != ui_boot_size || b.u32(0x10U) != 0x8013c000U)
            return Error::invalid_boot_header;
        actual = mapping::Ps1SourceRevision::ui_integrated_2c8fb04e;
    } else {
        return Error::wrong_boot_hash;
    }
    return actual == requested ? Error::none : Error::boot_revision_mismatch;
}

DecodedSources decode(const std::vector<std::uint8_t>& rom,
                      const mapping::SfcCombatSource& selected,
                      mapping::Ps1SourceRevision actual) {
    const Reader r(rom);
    DecodedSources result{};
    result.selection=selected;
    result.authenticated_boot_revision=actual;
    const auto p=r.pointer(0x20000U+2U*selected.pilot.value());
    const auto u=r.pointer(0x20fc2U+2U*selected.unit.value());
    const auto w=r.pointer(0x22f21U+2U*selected.weapon.value());
    const auto slot=selected.mount_slot.value();
    constexpr std::array<std::size_t,3> expected_weapons{{0x23485U,0x234b5U,0x242e9U}};
    require(slot < expected_weapons.size() && p == 0x20182U && u == 0x215dcU &&
            w == expected_weapons[slot], Error::selected_record_offset_mismatch);
    result.offsets={p,u,w};
    unsigned matches=0U;
    bool exact_slot=false;
    bool terminated=false;
    for (unsigned i=0U;i<24U;++i) {
        const auto word=r.u16(u+0x16U+2U*i);
        if (word == 0U) { terminated=true; break; }
        require((word & 0x8000U) == 0U, Error::conditional_mount);
        if ((word & 0x3ffU) == selected.weapon.value()) {
            ++matches;
            if (i == slot) exact_slot=true;
        }
    }
    require(terminated,Error::missing_mount_terminator);
    require(matches == 1U && exact_slot,
            Error::selected_mount_not_unique_at_exact_slot);
    result.raw_pilot={r.u8(p+0xfU),r.u8(p+0xdU),r.u8(p+0xeU),
                      r.u8(p+0x10U),r.u8(p+0xaU)};
    result.raw_sp=r.u8(p+0x11U);
    result.raw_unit={r.u8(u+0x11U),r.u8(u+0x12U)};
    result.weapon_base={r.u8(w+5U),r.u8(w+6U)};
    result.growth_descriptor=r.u16(p+0xbU);
    constexpr std::array<std::uint32_t,5> groups{{2U,0U,1U,3U,4U}};
    constexpr std::array<unsigned,5> shifts{{6U,12U,9U,3U,0U}};
    constexpr std::array<std::size_t,5> expected_slots{{0x22adbU,0x22abdU,0x22ac9U,0x22ae9U,0x22af9U}};
    constexpr std::array<std::size_t,5> expected_streams{{0x22df5U,0x22b9dU,0x22c97U,0x22c33U,0x22ebdU}};
    // Read pointer metadata only to bound each selected 50-byte stream by the
    // next distinct stream (or weapon-table boundary). No table is exported.
    std::array<std::size_t,40> stream_starts{};
    for (std::size_t i=0U;i<stream_starts.size();++i) {
        stream_starts[i]=r.pointer(0x22ab7U+2U*i);
        require(stream_starts[i] >= 0x22b07U && stream_starts[i] < 0x22f21U,
                Error::invalid_growth_extent);
    }
    for (std::size_t i=0U;i<groups.size();++i) {
        const auto pattern=(result.growth_descriptor >> shifts[i]) & 7U;
        const auto pointer_slot=0x22ab7U+2U*std::size_t{groups[i]*8U+pattern};
        const auto start=r.pointer(pointer_slot);
        require(pointer_slot == expected_slots[i] && start == expected_streams[i],
                Error::selected_growth_offset_mismatch);
        auto end=std::size_t{0x22f21U};
        for (const auto next:stream_starts) if (next > start && next < end) end=next;
        require(end-start == 50U,Error::invalid_growth_extent);
        (void)r.span(start,50U);
        result.growth[i]={groups[i],pattern,pointer_slot,start,50U};
    }
    return result;
}
Error validate_declarations(const ArithmeticDeclarations& d) {
    if (d.pilot_state != NeutralState::explicitly_neutral)
        return Error::unknown_or_non_neutral_pilot;
    if (d.unit_state != NeutralState::explicitly_neutral)
        return Error::unknown_or_non_neutral_unit;
    if (d.parts != PartsState::explicitly_absent) return Error::unknown_or_present_parts;
    if (d.stage_semantics != StageSemantics::explicitly_sfc_armor_limit)
        return Error::unresolved_stage_semantics;
    if (d.unsupported_special_flags != 0U) return Error::unsupported_special_flags;
    if (d.displayed_level < 1U || d.displayed_level > 99U)
        return Error::outside_level_domain;
    if (d.armor_stage > 7U || d.limit_stage > 7U) return Error::invalid_stage;
    return Error::none;
}
Error calculate(const std::vector<std::uint8_t>& rom, const DecodedSources& source,
                const ArithmeticDeclarations& declarations, ActorValues& output) {
    const auto validation=validate_declarations(declarations);
    if (validation != Error::none) return validation;
    const Reader r(rom);
    std::array<sfc_growth_input::PackedGrowthSpan,5> streams{};
    for (std::size_t i=0;i<streams.size();++i) {
        const auto& g=source.growth[i];
        streams[i]={r.span(g.stream_file_offset,g.verified_stream_size),g.verified_stream_size};
    }
    ActorValues result{};
    result.source=source;
    result.declarations=declarations;
    const sfc_growth_input::NeutralGrowthInput growth{
        sfc_growth_input::Profile::observed_neutral_sfc_growth,
        declarations.unsupported_special_flags,declarations.displayed_level,
        source.raw_pilot,source.raw_sp,{streams[0],streams[1],streams[2],streams[3],streams[4]}};
    if (sfc_growth_input::build_grown_pilot(growth,result.grown) !=
        sfc_growth_input::GrowthError::none) return Error::growth_builder_rejected;
    const sfc_mech_input::NeutralMechInput mech{
        sfc_mech_input::Profile::observed_neutral_sfc_mech,
        sfc_mech_input::PartsState::explicitly_absent,
        sfc_mech_input::SpecialState::explicitly_neutral,source.raw_unit,
        declarations.armor_stage,declarations.limit_stage};
    if (sfc_mech_input::build_upgraded_unit(mech,result.upgraded_unit) !=
        sfc_mech_input::MechError::none) return Error::mech_builder_rejected;
    output=result;
    return Error::none;
}
}

Error decode_scene1_sources(const std::vector<std::uint8_t>& rom,
                           const std::vector<std::uint8_t>& boot,
                           const mapping::Scene1LookupRequest& request,
                           DecodedSources& output) {
    mapping::SfcCombatSource selected{};
    auto error=lookup(request,selected);
    if (error != Error::none) return error;
    auto actual=mapping::Ps1SourceRevision::unknown;
    error=authenticate(rom,boot,request.sources.ps1,actual);
    if (error != Error::none) return error;
    try { const auto result=decode(rom,selected,actual); output=result; }
    catch (const DecodeFailure& failure) { return failure.error; }
    return Error::none;
}
Error build_scene1_actor(const std::vector<std::uint8_t>& rom,
                        const std::vector<std::uint8_t>& boot,
                        const mapping::Scene1LookupRequest& request,
                        const ArithmeticDeclarations& declarations,
                        ActorValues& output) {
    DecodedSources source{};
    const auto error=decode_scene1_sources(rom,boot,request,source);
    if (error != Error::none) return error;
    try { return calculate(rom,source,declarations,output); }
    catch (const DecodeFailure& failure) { return failure.error; }
}

#ifdef SCENE1_SOURCE_ADAPTER_TESTING
namespace test_only {
Error decode_unverified(const std::vector<std::uint8_t>& rom,
                        const mapping::Scene1LookupRequest& request,
                        DecodedSources& output) {
    mapping::SfcCombatSource selected{};
    const auto error=lookup(request,selected);
    if (error != Error::none) return error;
    try {
        // Explicit unknown marker: a synthetic seam never asserts BOOT auth.
        const auto result=decode(rom,selected,mapping::Ps1SourceRevision::unknown);
        output=result;
    } catch (const DecodeFailure& failure) { return failure.error; }
    return Error::none;
}
Error build_unverified(const std::vector<std::uint8_t>& rom,
                       const mapping::Scene1LookupRequest& request,
                       const ArithmeticDeclarations& declarations,
                       ActorValues& output) {
    DecodedSources source{};
    const auto error=decode_unverified(rom,request,source);
    if (error != Error::none) return error;
    try { return calculate(rom,source,declarations,output); }
    catch (const DecodeFailure& failure) { return failure.error; }
}
}
#endif
} // namespace srw3::scene1_source_adapter
