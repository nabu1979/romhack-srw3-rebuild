// New private-authored reconstruction, semantic-core-recovery-v1.
// No new license grant. Not the missing historical owner implementation.
#pragma once
#include <array>
#include <cstddef>
#include <cstdint>

namespace srw::semantic_skip {
inline constexpr std::uint32_t kOwnerRecoveryVersion = 1;
inline constexpr std::size_t kFirstCapacity = 280, kSecondCapacity = 322;
inline constexpr std::array<std::uint64_t, 2> kOwnedAddresses{{0x801606dau, 0x801636dau}};

struct Bytes {
  const std::uint8_t* bytes{};
  std::size_t size{};
  constexpr Bytes() noexcept = default;
  constexpr Bytes(const std::uint8_t* p, std::size_t n) noexcept : bytes(p), size(n) {}
  template<std::size_t N> constexpr Bytes(const std::array<std::uint8_t, N>& a) noexcept
      : bytes(a.data()), size(N) {}
};
struct ReadSpan { std::uint64_t address{}; std::uint8_t* bytes{}; std::size_t size{}; };
struct WriteSpan { std::uint64_t address{}; const std::uint8_t* bytes{}; std::size_t size{}; };
struct Memory {
  void* context{};
  std::uint64_t base{};
  std::size_t size{};
  bool (*read)(void*, const std::array<ReadSpan, 2>&) noexcept{};
  bool (*write)(void*, const std::array<WriteSpan, 2>&) noexcept{};
};
struct Token {
  std::uint64_t timeline{}, battle{};
  friend constexpr bool operator==(Token a, Token b) noexcept {
    return a.timeline == b.timeline && a.battle == b.battle;
  }
  friend constexpr bool operator!=(Token a, Token b) noexcept { return !(a == b); }
};

// These are assertions by the integration, not checks proved by this owner.
// Every flag defaults false. Current, coherent source/lifecycle evidence is
// required; synthetic fixture success cannot provide any flag in a real run.
struct InstallProof {
  bool evaluated_visual_lease{}, current_entry{}, source_identity{},
      permitted_finite_tape{}, task_writer_closure{}, resource_ownership{},
      serialized_callbacks{}, ordinary_store_path{};
};
struct PhaseProof {
  bool exact_retirement_seam{}, original_vm_prefix{}, no_live_vm_references{},
      no_live_or_pending_tasks{}, quiet_producers{}, ordinary_store_path{},
      retained_control_flow{};
};
struct TerminalProof {
  bool original_cleanup_finished{}, original_result_commit_finished{},
      output_release_boundary_verified{}, no_new_producers{}, serialized_owner{};
};
struct RearmProof {
  bool previous_output_lease_ended{}, new_prompt_qualified{}, fresh_square_request{}, original_result_owner{},
      serialized_owner{};
};
struct InstallRequest {
  Token token{};
  std::array<std::uint64_t, 2> addresses{};
  std::array<Bytes, 2> original{}, replacement{};
  InstallProof proof{};
};
enum class State { empty, installed, completed, failed };
enum class Outcome { refused, installed, already_installed, restored, already_restored,
                     terminal, rearmed, timeline_changed, unchanged, failed };
enum class Disposition { continue_original, continue_owned, continue_restored, stop_dispatch };
enum class Reject { none, reentry, timeline, token, state, proof, shape, memory,
                    read, original_bytes, owned_bytes, write, readback, not_released };
struct Result { Outcome outcome{}; Disposition disposition{}; Reject reason{}; };

// Single serialized host owner; no allocation, guest calls, or implicit restore.
// The integration must act on stop_dispatch immediately. It may never replay
// an original entry after the write callback has been entered, even on false.
class Owner {
 public:
  explicit Owner(std::uint64_t timeline) noexcept : timeline_(timeline) {}
  Owner(const Owner&) = delete;
  Owner& operator=(const Owner&) = delete;
  State state() const noexcept { return state_; }
  std::uint64_t timeline() const noexcept { return timeline_; }
  Token token() const noexcept { return token_; }
  bool terminal_verified() const noexcept { return terminal_; }
  Result install(const InstallRequest&, const Memory&) noexcept;
  Result phase(Token, const PhaseProof&, const Memory&) noexcept;
  // New APIs. Historical adapters never called these and remain single-use.
  Result finish_battle(Token, const TerminalProof&, const Memory&) noexcept;
  Result rearm(Token next, const RearmProof&) noexcept;
  // Caller must authenticate genuine host timeline advancement before this call.
  // It deliberately has no Memory argument and never touches restored guest RAM.
  Result change_timeline(std::uint64_t next) noexcept;
 private:
  using Image = std::array<std::uint8_t, kSecondCapacity>;
  State state_{State::empty};
  std::uint64_t timeline_{}, retired_battle_{}, armed_battle_{};
  Token token_{};
  bool busy_{}, terminal_{};
  Memory memory_{};
  std::array<Image, 2> original_{}, replacement_{};
  Result fail(Reject) noexcept;
  Result refuse(Reject) const noexcept;
  void clear_images() noexcept;
  bool compatible(const Memory&) const noexcept;
  bool read_images(const Memory&, std::array<Image, 2>&) noexcept;
  bool write_images(const Memory&, const std::array<Image, 2>&) noexcept;
  static bool equal_images(const std::array<Image, 2>&, const std::array<Image, 2>&) noexcept;
};
}
