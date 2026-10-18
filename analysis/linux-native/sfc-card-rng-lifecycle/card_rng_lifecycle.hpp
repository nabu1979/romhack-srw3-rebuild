#pragma once
// Private prototype additions; no new license grant.
#include "../sfc-seed-contract/reset_seed.hpp"
#include <array>
#include <cstddef>
#include <cstdint>
#include <vector>

namespace srw3::card_rng {
constexpr bool runtime_connected = false;
constexpr std::size_t record_size = 64;
using RecordBytes = std::array<std::uint8_t,record_size>;
// Explicit Linux candidate: next seed = last reset warmup word + 1, modulo 2^16.
// This is NOT the SFC's free-running foreground counter cadence.
enum class Policy : std::uint32_t { reserve_warmup_plus_one_v1 = 1 };
enum class Error {
    none, source, unverified_source, memory, null_data, record_size,
    header, policy, reserved, checksum, generation, seed_width,
    already_started, not_started, invalid_rng, owner_busy, unknown_card_operation,
    directory, lock, record_io, entropy, temporary, write, file_sync, replace,
    durability_uncertain
};
struct BootRecord {
    Policy policy=Policy::reserve_warmup_plus_one_v1;
    std::uint64_t generation=0; // Last durable reservation; zero never serialized.
    std::uint32_t next_seed=0;  // Wide until validated, never a ring snapshot.
};
class Source {
public:
    bool verified() const noexcept { return verified_; }
private:
    bool verified_=false;
    std::array<std::array<std::uint32_t,64>,3> tables_{};
    friend Error authenticate_source(const std::vector<std::uint8_t>&,Source&) noexcept;
    friend Error prepare_boot(const Source&,const BootRecord*,std::uint32_t,struct PreparedBoot&) noexcept;
};
struct PreparedBoot {
    BootRecord reservation{};
    sfc_resolution::RngState rng{};
    std::uint32_t warmup_draws=0;
};
Error authenticate_source(const std::vector<std::uint8_t>&,Source&) noexcept;
Error encode_record(const BootRecord&,RecordBytes&) noexcept;
Error decode_record(const std::uint8_t*,std::size_t,BootRecord&) noexcept;
// existing==nullptr means explicit first boot; first_seed is then required.
// Existing records ignore first_seed completely (no extra entropy dependency).
// All rejecting pure operations leave output unchanged.
Error prepare_boot(const Source&,const BootRecord* existing,std::uint32_t first_seed,PreparedBoot&) noexcept;

class Session {
public:
    Session() noexcept = default;
    Session(const Session&)=delete;Session& operator=(const Session&)=delete;
    Session(Session&&)=delete;Session& operator=(Session&&)=delete;
    bool started() const noexcept { return started_; }
    std::uint64_t generation() const noexcept { return generation_; }
    // Product exchange owner must use this one ring, not maintain a second copy.
    const sfc_resolution::RngState& rng() const noexcept { return rng_; }
    sfc_resolution::RngState* owned_rng() noexcept { return started_?&rng_:nullptr; }
private:
    bool started_=false;
    std::uint64_t generation_=0;
    sfc_resolution::RngState rng_{};
    friend struct PosixStarter;
};
enum class CardOperation { save, load, cancel, import, rebind, new_campaign };
// No mutation, I/O, initialization, reset, entropy, or draws. Gate must run
// BEFORE a progress-replacing guest operation, not after guest RAM was changed.
// Caller proves the actual owner's idle/cleanup boundary; this is not that proof.
Error permit_card_operation(const Session&,CardOperation,bool owner_idle) noexcept;

// Existing directory FD, private owned state directory, serialized emulation
// thread. Dedicated filenames only; card paths and per-slot identities absent.
// Cooperating processes are excluded while reserving, not for the whole game.
// Every error leaves Session unchanged. An error after successful rename reports
// durability_uncertain: replacement may already exist, so disk is NOT unchanged.
// On success exactly one boot is published, after file+directory fsync succeed.
enum class StorageStep { lock, read_record, entropy, temporary, write, file_sync, replace, directory_sync };
struct StorageHooks {
    void* context=nullptr;
    // Optional test injection: false fails BEFORE the named syscall/phase.
    bool (*allow)(void*,StorageStep)=nullptr;
    // Optional test entropy; production nullptr uses Linux getrandom(2).
    bool (*entropy_word)(void*,std::uint16_t&)=nullptr;
};
Error start_boot_posix(int directory_fd,const Source&,Session&,const StorageHooks& = {}) noexcept;
constexpr const char* record_name="srw3-sfc-boot-v1.bin";
constexpr const char* lock_name="srw3-sfc-boot-v1.lock";
constexpr const char* temporary_name="srw3-sfc-boot-v1.pending";
} // namespace srw3::card_rng
