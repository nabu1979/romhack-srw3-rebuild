#pragma once
#include <cstddef>
#include <cstdint>
namespace srw_semantic_fields {
struct Reader {const void* context{};bool(*read)(const void*,std::uint32_t,std::uint8_t*,std::size_t){};};
enum class Reject {none,unreadable,vm_owner,stack,profile,descriptor,publication,text_pointer,text_encoding,metadata};
struct Result {Reject reason{};explicit operator bool()const noexcept{return reason==Reject::none;}};
// Pure current-entry checks. Source identity, allocator/callback closure and
// host lifecycle are supplied separately; this does not create a certificate.
Result qualify(const Reader&,const std::uint32_t* gpr)noexcept;
}
