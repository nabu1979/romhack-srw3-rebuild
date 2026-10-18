#ifndef SRW3_RIFLE_OWNER_SYNTHETIC_TEST
#error This arithmetic test double must never be linked into production
#endif
#include "gundam_rifle_owner.hpp"
namespace owner_test { int synthetic_outcome=1; }
namespace srw3::gundam_rifle_arithmetic {
// Deliberately fake arithmetic for pure sequencing tests. No source
// authentication is claimed and no game data is embedded.
Error evaluate_declared(const std::vector<std::uint8_t>&,const std::vector<std::uint8_t>&,
 const source::Request&,const source::LiveFacts&,const source::AdmissionMoment&,
 const ResolutionDeclarations&,sfc_resolution::RngState& rng,Output& out){
    Output next{};auto r=rng;const bool hit=owner_test::synthetic_outcome!=0;
    const bool lethal=owner_test::synthetic_outcome==2;
    next.packet.sfc_response_flag=0x400;
    auto& p=next.packet.primary;p.ps1_flags=hit?(lethal?14u:2u):0u;
    p.resolution.hit=hit;p.resolution.natural_critical=lethal;
    p.arithmetic.damage_result=hit?(lethal?800u:725u):0u;p.arithmetic.lethal=lethal;
    p.resolution.draw_count=hit?2u:1u;
    for(unsigned i=0;i<p.resolution.draw_count;++i){sfc_resolution::RngDraw draw{};if(sfc_resolution::step_rng(r,draw)!=sfc_resolution::Error::none)return Error::packet;}
    rng=r;out=next;return Error::none;
}
}
