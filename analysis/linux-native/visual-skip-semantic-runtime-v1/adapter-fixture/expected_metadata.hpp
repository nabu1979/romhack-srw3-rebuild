#pragma once
#include "fixture_support.hpp"
#include <cstdint>
#include <cstddef>
namespace semantic_metadata {
inline bool sdk_patches_match(const unsigned char*) noexcept {return adapter_fixture::sdk_ok;}
inline bool dispatch_matches(const unsigned char*) noexcept {return adapter_fixture::metadata_ok;}
inline bool copied_helper_matches(const unsigned char*) noexcept {return adapter_fixture::metadata_ok;}
inline bool matches(const unsigned char*,std::uint32_t,std::size_t) noexcept {
 return adapter_fixture::metadata_ok;
}
}
