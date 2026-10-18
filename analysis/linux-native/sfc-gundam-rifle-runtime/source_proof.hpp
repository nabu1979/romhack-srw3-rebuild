#pragma once
#include "../sfc-gundam-rifle-source/gundam_rifle_source.hpp"
namespace srw3::rifle_runtime {
// Prepared PS1 fields are separate projections of the authenticated rifle
// record. In particular, source byte2 low6 is not range and selector bit8 is
// not the primary result context bit (the latter comes from context_low2).
struct PreparedRifleSource {
    std::uint32_t context_low2=0,selector_bit8=0,absorption_bit9=0;
    std::uint32_t source_byte2_low6=0,base_en=0,range_lower=0,range_upper=0;
};
// Immutable initial-role/source evidence. Current neutral/role continuity and
// stationary qualification are deliberately absent from this result.
class SourceProof {
    bool verified_=false;
    PreparedRifleSource rifle_{};
    friend bool verify_source_proof(const std::vector<std::uint8_t>&,
        const std::vector<std::uint8_t>&,const gundam_rifle_source::Request&,SourceProof&);
public:
    bool verified() const noexcept { return verified_; }
    const PreparedRifleSource& prepared_rifle() const noexcept { return rifle_; }
    bool initial_player_critical_bit_absent() const noexcept { return verified_; }
    bool working_hit_unchanged_if_current_neutral() const noexcept { return verified_; }
};
bool verify_source_proof(const std::vector<std::uint8_t>& rom,
    const std::vector<std::uint8_t>& boot,const gundam_rifle_source::Request&,SourceProof&);
}
