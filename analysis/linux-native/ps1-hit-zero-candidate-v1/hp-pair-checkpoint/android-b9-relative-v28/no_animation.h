#ifndef SRW_PS1_NATIVE_NO_ANIMATION_V1_H
#define SRW_PS1_NATIVE_NO_ANIMATION_V1_H

#include <array>
#include <cstdint>

// Newly authored local host-only candidate. No new license grant.
namespace srw3::native_no_animation {
using Prefix = std::array<std::uint32_t, 6>;
using SavedRegisters = std::array<std::uint32_t, 9>; // S0..S7, FP
using Publication = std::array<unsigned char, 16>; // opaque 8013C108..8013C117

struct Context {
    std::uint64_t epoch{}, battle{}, request{}, root_generation{};
};
struct SourceProof {
    std::uint64_t generation{};
    bool input_vm{}, original_result{}, original_branch{}, original_shared_commit{};
};
enum class InputRoute { unknown, player_52, enemy_51 };

// A receipt from the input owner AFTER its original confirmation return(s).
// Neither a Square-down callback nor synthetic Circle alone is a receipt.
struct ConfirmedSquare {
    Context context{};
    SourceProof source{};
    std::uint32_t base_depth{}; // player=1, enemy=6; never synthesize missing frames
    Prefix prefix{}; // first base_depth words authenticated; remaining words zero
    InputRoute route{InputRoute::unknown};
    std::uint64_t prompt_floor{}, release_generation{}, press_generation{};
    std::uint64_t raw_generation{}, mapped_generation{};
    std::uint64_t confirmation_occurrence{}, choice_occurrence{};
    std::uint32_t release_raw{0xffffu}, release_mapped{0xffffu};
    std::uint32_t press_raw{0xffffu}, press_mapped{0xffffu};
    std::uint32_t synthetic{}, confirmation_return{}, choice_return{};
    bool packet_valid{}, identity_mapping{}, eligible{}, confirmed_owner{};
};

// Values read by a native runtime adapter; this type contains no guest pointer,
// write operation, callback, saved game data, or output-suppression capability.
struct View {
    Context context{};
    SourceProof source{};
    bool authenticated{}; // original event, readable memory, exact tables/code
    bool original_return_verified{}; // actual unchanged native return, not value prediction
    std::uint64_t occurrence{};
    std::uint32_t site{}, zero{}, gp{}, sp{}, ra{}, v0{};
    std::uint32_t operand{}, opcode{}, subcommand{}, dispatcher{}, subhandler{};
    std::uint32_t depth{}, return_slot{}; // return_slot is VM stack[base_depth]
    Prefix prefix{};
    SavedRegisters saved{};
    Publication publication{};
    std::uint32_t saved_ra_16{}, saved_ra_40{}, flag_id{};
};

// Only for audited ordinary VM calls between shared 89/0A and 89/05.
// The caller must prove the actual original continuation and its whole VM
// stack ownership. This is not permission to label arbitrary calls safe.
enum class DialogueSite { none, withdrawal_16519 };
struct ContinuationProof {
    bool verified{};
    DialogueSite dialogue{DialogueSite::none};
};
// Read-only ownership of an original animation call. Unlike ContinuationProof,
// this does not claim that external scripts or deeper animation frames are
// pinned. The adapter must authenticate the original native dispatch/return,
// timeline/root/input token and immutable base prefix for every event.
// fixed_join separately proves reacquisition of the pinned 80011E65 89/0A
// script; it must never be inferred merely from an external operand value.
struct PassiveAnimationProof {
    bool verified{}, fixed_join{};
};
enum class Phase {
    empty, await_calculation, calculating, await_test, testing,
    selected, original_selected, await_branch, branching, passive_animation,
    await_join, joining,
    shared_continuation, committing, commit_entered, commit_returning,
    commit_completed, cancelled, disabled
};
enum class Decision { original, true_arm_once };
struct Status {
    Phase phase{Phase::empty};
    Context context{};
    bool branch_consumed{}, call_active{};
    std::uint64_t calculation_occurrence{}, branch_occurrence{}, commit_occurrence{};
    bool original_decision{}; // consumed one-shot decision, never MAP admission
};

struct PublishedCalculation {
    bool valid{}; Context context{};
    std::uint64_t calculation_occurrence{}; Publication publication{};
};

class Machine {
public:
    Machine() noexcept = default;
    Machine(const Machine&) = delete;
    Machine& operator=(const Machine&) = delete;
    Machine(Machine&&) = delete;
    Machine& operator=(Machine&&) = delete;

    bool begin(const ConfirmedSquare&) noexcept;
    // Call for EVERY VM dispatch/return after begin; no nested dispatch allowed.
    bool dispatch(const View&, ContinuationProof = {}, PassiveAnimationProof = {}) noexcept;
    bool returned(const View&) noexcept;
    // Called once after the original ANDI and original BEQ predicate latch at
    // B9EFC, before its delay slot/branch. true_arm_once means use the original
    // not-taken arm (B9F04), not a guest register/flag/PC write.
    Decision choose_true_arm(const View&) noexcept;
    // Same exact authenticated branch boundary, but intentionally preserve the
    // original latched predicate. true records ownership, not override permission.
    // The original setting may already select the no-animation arm.
    bool choose_original(const View&) noexcept;
    bool commit_enter(const View&) noexcept; // 957A8 before its prologue
    bool commit_tail(const View&) noexcept;  // 95DA4 after restored SP/registers
    void cancel() noexcept;
    // Same epoch is a no-op; a greater epoch cancels. Regression/zero/MAX locks
    // this object disabled. Call on each observed runtime timeline change.
    bool on_timeline(std::uint64_t) noexcept;
    Status status() const noexcept;
    PublishedCalculation published_calculation() const noexcept;

private:
    enum class Role { none, calculation, test, branch, passive_animation, join, continuation, withdrawal_dialogue, commit };
    struct Call {
        Role role{Role::none};
        std::uint64_t occurrence{};
        std::uint32_t sp{}, opcode{}, operand{}, dispatcher{}, subhandler{}, subcommand{};
        std::uint32_t return_value{}, return_operand{}, return_depth{}, return_slot{};
        SavedRegisters saved{};
    } call_;
    bool reject() noexcept;
    bool choose(const View&, bool original) noexcept;
    bool common(const View&) const noexcept;
    bool same_publication(const View&) const noexcept;
    bool checked_return(const View&) const noexcept;
    bool source(const SourceProof&) const noexcept;
    Phase phase_{Phase::empty};
    Context context_{};
    Prefix prefix_{};
    Publication publication_{};
    std::uint64_t epoch_{}, battle_floor_{}, source_generation_{}, last_occurrence_{};
    std::uint64_t input_generation_floor_{};
    std::uint64_t calculation_occurrence_{}, branch_occurrence_{}, commit_occurrence_{};
    std::uint32_t base_depth_{}, dispatch_sp_{}, commit_sp_{};
    SavedRegisters commit_saved_{};
    bool branch_consumed_{}, original_decision_{}, animation_expected_{};
};
} // namespace srw3::native_no_animation
#endif
