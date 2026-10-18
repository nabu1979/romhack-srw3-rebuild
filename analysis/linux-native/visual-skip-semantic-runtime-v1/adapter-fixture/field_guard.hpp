#pragma once
#include <cstdint>
#include <cstddef>
namespace srw_semantic_fields {
struct Reader {const void* context;bool(*read)(const void*,std::uint32_t,std::uint8_t*,std::size_t);};
inline bool qualify(Reader,const std::uint32_t*) noexcept {return false;}
}
