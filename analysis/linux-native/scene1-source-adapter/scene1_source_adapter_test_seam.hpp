#pragma once
#ifndef SCENE1_SOURCE_ADAPTER_TESTING
#error "Unauthenticated synthetic test seam requires explicit test build"
#endif
#include "scene1_source_adapter.hpp"
namespace srw3::scene1_source_adapter::test_only {
// NO source authentication. Never an application admission path. Only compiled
// under SCENE1_SOURCE_ADAPTER_TESTING for synthetic malformed-buffer tests.
Error decode_unverified(const std::vector<std::uint8_t>& synthetic_rom,
                        const mapping::Scene1LookupRequest& request,
                        DecodedSources& output);
Error build_unverified(const std::vector<std::uint8_t>& synthetic_rom,
                       const mapping::Scene1LookupRequest& request,
                       const ArithmeticDeclarations& declarations,
                       ActorValues& output);
}
