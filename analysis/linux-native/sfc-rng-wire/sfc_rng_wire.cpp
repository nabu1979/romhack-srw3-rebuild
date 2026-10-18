// SPDX-License-Identifier: MIT
#include "sfc_rng_wire.hpp"
#include <algorithm>

namespace srw3::sfc_rng_wire {
namespace {
constexpr std::array<std::uint8_t,8> magic{{'S','R','W','3','R','N','G',0}};
bool pointer_ok(std::uint32_t p) noexcept { return p <= 126u && !(p & 1u); }
void put16(Bytes& b, std::size_t p, std::uint32_t v) noexcept {
    b[p] = static_cast<std::uint8_t>(v);
    b[p+1] = static_cast<std::uint8_t>(v >> 8u);
}
void put32(Bytes& b, std::size_t p, std::uint32_t v) noexcept {
    put16(b,p,v); put16(b,p+2,v >> 16u);
}
std::uint32_t get16(const std::uint8_t* b, std::size_t p) noexcept {
    return static_cast<std::uint32_t>(b[p]) |
           (static_cast<std::uint32_t>(b[p+1]) << 8u);
}
std::uint32_t get32(const std::uint8_t* b, std::size_t p) noexcept {
    return get16(b,p) | (get16(b,p+2) << 16u);
}
}
Error encode(const sfc_resolution::RngState& state, Bytes& out) noexcept {
    if (!pointer_ok(state.byte_pointer)) return Error::invalid_pointer;
    Bytes next{};
    std::copy(magic.begin(),magic.end(),next.begin());
    put16(next,8,1); put16(next,10,32); put32(next,12,wire_size);
    put32(next,16,1); // Algorithm 1: 64-u16 XOR ring, taps 0x6e/0x30.
    put32(next,20,state.byte_pointer);
    for (std::size_t i=0;i<state.words.size();++i) put16(next,32+2*i,state.words[i]);
    out = next;
    return Error::none;
}
Error decode(const std::uint8_t* data, std::size_t size,
             sfc_resolution::RngState& out) noexcept {
    if (!data) return Error::null_data;
    if (size != wire_size) return Error::wrong_size;
    if (!std::equal(magic.begin(),magic.end(),data)) return Error::wrong_magic;
    if (get16(data,8) != 1u) return Error::unsupported_version;
    if (get16(data,10) != 32u) return Error::wrong_header_size;
    if (get32(data,12) != wire_size) return Error::wrong_total_size;
    if (get32(data,16) != 1u) return Error::unsupported_algorithm;
    const auto p = get32(data,20);
    if (!pointer_ok(p)) return Error::invalid_pointer;
    for (std::size_t i=24;i<32;++i)
        if (data[i]) return Error::nonzero_reserved;
    sfc_resolution::RngState next{};
    next.byte_pointer = p;
    for (std::size_t i=0;i<next.words.size();++i)
        next.words[i] = static_cast<std::uint16_t>(get16(data,32+2*i));
    out = next;
    return Error::none;
}
}
