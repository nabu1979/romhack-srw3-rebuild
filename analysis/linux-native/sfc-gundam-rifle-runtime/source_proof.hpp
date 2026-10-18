#pragma once
#include "../sfc-gundam-rifle-source/gundam_rifle_source.hpp"
namespace srw3::rifle_runtime {
// Immutable initial-role/source evidence. Current neutral/role continuity and
// stationary qualification are deliberately absent from this result.
class SourceProof {
    bool verified_=false;
    friend bool verify_source_proof(const std::vector<std::uint8_t>&,
        const std::vector<std::uint8_t>&,const gundam_rifle_source::Request&,SourceProof&);
public:
    bool verified() const noexcept { return verified_; }
    bool initial_player_critical_bit_absent() const noexcept { return verified_; }
    bool working_hit_unchanged_if_current_neutral() const noexcept { return verified_; }
};
bool verify_source_proof(const std::vector<std::uint8_t>& rom,
    const std::vector<std::uint8_t>& boot,const gundam_rifle_source::Request&,SourceProof&);
}
