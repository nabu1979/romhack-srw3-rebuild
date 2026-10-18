#pragma once
#include "../sfc-gundam-rifle-source/gundam_rifle_source.hpp"
#include "../sfc-one-sided-packet/one_sided_packet.hpp"
namespace srw3::gundam_rifle_arithmetic {
namespace source=gundam_rifle_source;
enum class Error {none,source,qualification,range,prepare,core,packet,unresolved_modifier};
struct ResolutionDeclarations {
 bool player_critical_halving_explicitly_absent=false;
 bool no_hit_adjustment_explicitly_confirmed=false;
};
struct Output {
 sfc_reference::PreparedCoreInput prepared{};
 sfc_reference::CoreResult core{};
 sfc_one_sided::Output packet{};
 bool runtime_ready=false;
};
// Authenticates source and checks caller-declared facts again. This does not
// replace current capture, caller ownership, publication or cleanup contracts.
// No guest store or resource consumption. Failed calls preserve rng/output.
Error evaluate_declared(const std::vector<std::uint8_t>& rom,
 const std::vector<std::uint8_t>& boot,const source::Request&,
 const source::LiveFacts&,const source::AdmissionMoment&,const ResolutionDeclarations&,
 sfc_resolution::RngState&,Output&);
}
