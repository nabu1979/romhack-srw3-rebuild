#pragma once
#include "../sfc-save-codec/sfc_save_codec.hpp"
#include <array>
#include <cstddef>
#include <cstdint>

// Personal prototype. No additional license grant. No live restore API.
namespace srw3::sfc_snapshot_preflight {
namespace codec = sfc_save_codec;
constexpr std::uint32_t magic=0x50535842u, version=10, title_tag=0x16;
constexpr std::uint32_t checkpoint_pc=0x80069ad4u;
constexpr std::size_t header_bytes=36, section_count=20, max_bundle_bytes=4u*1024u*1024u;
constexpr bool runtime_connection_ready=false, atomic_restore_implemented=false;
// These are section identifiers, not host struct layouts.
enum class Tag : std::uint32_t {
    cpu=1, ram=2, spad=3, irq=4, timer=5, clock=6, gpu=7, vram=8,
    spu=9, spuram=10, cdrom=11, dma=12, sio=13, dirty=14, mdec=15,
    icache=16, game_start=18, cputim=20, spucd=21, title=22,
};
constexpr std::array<Tag,section_count> order{{Tag::cpu,Tag::ram,Tag::spad,
    Tag::irq,Tag::timer,Tag::clock,Tag::gpu,Tag::vram,Tag::spu,Tag::spuram,
    Tag::cdrom,Tag::dma,Tag::sio,Tag::mdec,Tag::icache,Tag::dirty,
    Tag::game_start,Tag::spucd,Tag::cputim,Tag::title}};
enum class Domain : std::uint32_t { unknown=0, reset_devices_ntsc_2m_v1=1 };
struct BuildKey {
    std::uint32_t bios_checksum=0, entry_pc=0, codegen_hash=0, abi_tag=0,
                  implementation_key=0, layout_cookie=0;
};
struct Expected {
    Domain domain=Domain::unknown;
    BuildKey build{};
    codec::Expected title{};
    // Independently verified original code words at checkpoint_pc. Never take
    // these or the build/title identities from the untrusted incoming bundle.
    std::array<std::uint32_t,8> checkpoint_code{};
};
enum class Error : std::uint32_t {
    none=0, invalid_expected, null_data, truncated, too_large,
    bad_magic, unsupported_version, incompatible_build, wrong_section_count,
    unknown_section, duplicate_section, section_order, unsupported_flags,
    section_length, trailing_bytes, title_invalid, unsupported_title_state,
    invalid_checkpoint, unsupported_payload, invalid_cpu_timing,
};
struct Diagnostic { Error error=Error::none; std::uint32_t tag=0; std::size_t offset=0; };
// Offsets into the same immutable caller-owned input, never native pointers.
// This is not an authorization token; inspect_candidate always reparses input.
struct Section { Tag tag=Tag::cpu; std::size_t offset=0, length=0; };
struct Framing { std::array<Section,section_count> sections{}; std::size_t bytes=0; };
struct Candidate {
    Framing framing{};
    codec::State title{};
    std::uint64_t clock=0;
    std::array<std::uint32_t,3> roots{};
};
// Independent boolean/error decision; reason text/capacity never affects it.
Error check_header(const std::uint8_t*,std::size_t,const Expected&,
                   char* reason=nullptr,std::size_t reason_capacity=0) noexcept;
// Framing only. No device semantic, title or checkpoint approval is implied.
Error inspect_framing(const std::uint8_t*,std::size_t,const Expected&,Framing&,
                      Diagnostic* =nullptr) noexcept;
// Strict, deliberately tiny synthetic wire subset: reset-shaped devices plus
// source-qualified native idle/terminal checkpoint shape. No causal reachability,
// scheduler continuation, host configuration, resource preparation, ownership
// lease or atomic commit is proved. Success is NOT permission to run a loader.
Error inspect_candidate(const std::uint8_t*,std::size_t,const Expected&,Candidate&,
                        Diagnostic* =nullptr) noexcept;
// All rejected operations leave output objects unchanged (Diagnostic/reason are
// reporting-only exceptions). Input must be readable and immutable for the call,
// and remain immutable while any reported offsets are used. Output/reporting
// buffers must not overlap the input or Expected. No I/O/allocation,
// host callbacks, RNG draws, game invocation or writes to runtime state occur.
const char* error_name(Error) noexcept;
} // namespace srw3::sfc_snapshot_preflight
