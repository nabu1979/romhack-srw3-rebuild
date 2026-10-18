#pragma once
#ifndef GUNDAM_RIFLE_SOURCE_TESTING
#error Synthetic parser seams are not part of the production API.
#endif
#include "gundam_rifle_source.hpp"
namespace srw3::gundam_rifle_source::test_only {
struct SyntheticAudit { SourceAudit values; };
Error inspect_role_synthetic(const std::vector<std::uint8_t>&, std::uint32_t& policy);
// Uses an unverified synthetic scene1 seam. The nested revision stays unknown.
// Neither seam can create a production Qualification or authenticated source.
Error parse_synthetic(const std::vector<std::uint8_t>&, const std::vector<std::uint8_t>&,
                      const Request&, SyntheticAudit&);
Error check_declared_subset(const SyntheticAudit&, const Request&, const LiveFacts&,
                            const AdmissionMoment&);
}
