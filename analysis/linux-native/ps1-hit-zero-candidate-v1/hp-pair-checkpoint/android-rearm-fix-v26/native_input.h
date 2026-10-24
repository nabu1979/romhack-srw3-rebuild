#ifndef SRW_PS1_NATIVE_INPUT_H
#define SRW_PS1_NATIVE_INPUT_H
#include <array>
#include <cstddef>
#include <cstdint>

namespace srw3::ps1_input {
struct Timeline { std::uint64_t epoch{}, root{}; };
struct Memory { const unsigned char* bytes{}; std::size_t size{}; };
// Runtime assertions, all false by default. They must be established from the
// current native/source identity, not from a save-state's matching values.
struct SourceProof {
    bool input_vm_handlers_native{};
    bool fixed_prompt_scripts{};
    bool serialized_native_notifications{};
    // Additional v2 proof, required only while watching/holding a battle exit:
    // original 11E8A..11E94 tail and native 05/08/11 handlers remain unchanged.
    bool fixed_battle_exit{};
};
struct View {
    const std::uint32_t* g{}; // 32 original GPRs; never CPUState.pc as a hook ID.
    Memory memory{};
    Timeline timeline{};
    SourceProof source{};
    std::uint64_t occurrence{}; // Actual VM dispatch serial, reused at its return.
    std::uint32_t site{};       // Logical original notification/instruction site.
};
// One completed P1 publication, supplied by the existing six-event original
// input decoder tracker. Invalid publications must also be delivered, and an
// interrupted/reentrant decoder must call invalidate_packet(). Zero RAM banks
// alone cannot establish any of these assertions.
struct Packet {
    Timeline timeline{};
    std::uint64_t generation{};
    std::uint32_t raw_word{};
    std::array<std::uint16_t, 6> banks{}; // raw E2/E4/E6, mapped F2/F4/F6.
    std::uint32_t status{0xff}, id{};
    bool owner_checked{}, native_decode{}, completed{}, valid_branch{};
};
enum class Profile { none, enemy51, player52 };
enum class Phase { idle, prompt, player_wait, confirm_return, enemy_choice, confirmed, closed, disabled, await_next_prompt };
struct Token {
    Timeline timeline{};
    std::uint64_t serial{}, request_occurrence{};
    Profile profile{Profile::none};
    unsigned depth{};
    std::array<std::uint32_t, 6> prefix{};
    // Authenticated input receipt; raw/mapped words use native active-low
    // button order (release FFFF, Square-only 7FFF), not the game bank order.
    std::uint64_t prompt_floor{}, release_generation{}, press_generation{};
    std::uint64_t raw_generation{}, mapped_generation{};
    std::uint64_t confirmation_occurrence{}, choice_occurrence{};
    std::uint32_t release_raw{0xffffu}, release_mapped{0xffffu};
    std::uint32_t press_raw{0xffffu}, press_mapped{0xffffu};
    std::uint32_t synthetic{}, confirmation_return{}, choice_return{};
    bool packet_valid{}, identity_mapping{}, eligible{}, confirmed_owner{};
};
struct Snapshot {
    Phase phase{};
    Profile profile{};
    std::uint64_t generation{}, prompt_floor{};
    bool armed{}, locked{};
    Token token{};
};
struct CompletionProof {
    bool same_original_battle{};
    // Includes original post-commit cleanup / outer return and map/menu
    // readiness. The 89/05 commit tail alone is insufficient.
    bool original_normal_completion{};
};
// Authenticated downstream receipt, not a predicted return or a loose map flag.
// The binding obtains this from the same-token branch owner's fully verified
// original 89/05 VM return, including its native entry/tail proof.
struct ExitProof {
    std::uint64_t commit_occurrence{};
    std::uint32_t commit_return{};
    bool original_commit_completed{};
};
struct ExitReceipt {
    Token token{};
    std::uint64_t commit_occurrence{}, exit_occurrence{};
    std::uint32_t return_operand{}, return_depth{};
};

class Adapter {
public:
    Adapter() noexcept = default;
    Adapter(const Adapter&) = delete;
    Adapter& operator=(const Adapter&) = delete;
    Adapter(Adapter&&) = delete;
    Adapter& operator=(Adapter&&) = delete;
    void reset(Timeline) noexcept;
    void begin_packet() noexcept; // P1 decode start: hide old banks, keep release arm.
    void publish(const Packet&) noexcept;
    void invalidate_packet() noexcept; // Actual packet/sequence failure also disarms.
    void invalidate() noexcept;
    // Source observation loss only: retain a previously proven terminal receipt.
    // This never authorizes the failing frame or unlocks an issued token.
    void suspend_observation_preserving_exit() noexcept;
    void dispatch(const View&, std::uint32_t latched_target) noexcept;
    void returned(const View&, std::uint32_t observed_return) noexcept;
    void enemy_enter(const View&) noexcept; // Existing 8006A72C notification.
    // The only action permissions. A true result permits exactly one local OR:
    // enemy: S0 |= 0x20 at original 8006A7A8; player: A0 |= 0x20 at the admitted
    // 8006B6B4 block after its cost8 slice check. No pad/synthetic/PC write.
    bool allow_enemy51(const View&, std::uint32_t original_synthetic) noexcept;
    bool allow_player52(const View&) noexcept;
    // No token before the authenticated original return (and enemy choice).
    const Token* confirmed() const noexcept;
    // v2: begin watching only after a same-token verified original commit.
    // Existing dispatch/returned then authenticate 11E95/08's actual F000
    // outer pop. Lock remains until a later independently authenticated prompt;
    // that dispatch opens a new floor and still requires release then Square.
    bool watch_exit(const Token&, ExitProof) noexcept;
    const ExitReceipt* exited() const noexcept;
    // Caller must bind original completion to this exact issued token. A
    // cancellation alone never rearms a battle after the local OR permission.
    bool finish(const Token&, CompletionProof) noexcept;
    Snapshot snapshot() const noexcept;
private:
    struct Call {
        bool valid{}, enemy_entered{}, sampled{};
        std::uint64_t occurrence{};
        std::uint32_t operand{}, opcode{}, sub{}, target{}, sp{};
    } call_;
    struct ExitCall {
        bool valid{};
        std::uint64_t occurrence{};
        std::uint32_t sp{};
        std::array<std::uint32_t,9> saved{};
    } exit_call_;
    Timeline timeline_{};
    Packet packet_{};
    Token token_{};
    ExitReceipt exit_{};
    Phase phase_{Phase::idle};
    Profile profile_{Profile::none};
    std::array<std::uint32_t, 6> prefix_{};
    unsigned depth_{};
    std::uint64_t serial_{}, last_occurrence_{}, generation_{}, sampled_generation_{}, prompt_floor_{}, release_generation_{};
    bool packet_valid_{}, armed_{}, locked_{};
    bool exit_watching_{}, exit_done_{};
    bool sync(Timeline) noexcept;
    bool common(const View&) noexcept;
    bool sample(const View&, bool eligible, std::uint32_t synthetic) noexcept;
    bool owner(const View&, bool callback) noexcept;
};
} // namespace srw3::ps1_input
#endif
