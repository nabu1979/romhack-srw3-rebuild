#include "player_callers.h"
#include "no_animation.h"
#include <limits>

namespace srw3::native_no_animation {
namespace {
constexpr auto maximum = std::numeric_limits<std::uint64_t>::max();
constexpr std::uint32_t vm_return = 0x80069af4u;
bool usable(std::uint64_t n) noexcept { return n && n != maximum; }
bool same(Context a, Context b) noexcept {
    return a.epoch == b.epoch && a.battle == b.battle &&
           a.request == b.request && a.root_generation == b.root_generation;
}
bool context_valid(Context c) noexcept {
    return usable(c.epoch) && usable(c.battle) && usable(c.request) && usable(c.root_generation);
}
bool full_source(SourceProof p) noexcept {
    return usable(p.generation) && p.input_vm && p.original_result &&
           p.original_branch && p.original_shared_commit;
}
bool stack(std::uint32_t sp) noexcept {
    return (sp & 3u) == 0 && sp >= 0x80000000u && sp <= 0x801fffe0u;
}
bool vm_address(std::uint32_t address) noexcept {
    return address >= 0x80000001u && address < 0x80200000u;
}
} // namespace

void Machine::cancel() noexcept {
    if (phase_ != Phase::disabled) phase_ = Phase::cancelled;
    call_ = {};
    publication_ = {};
    commit_saved_ = {};
    commit_sp_ = 0;
    // Preserve consumed/anti-replay identity. Cancellation cannot undo an arm
    // already taken and must never prevent the original guest from continuing.
}

bool Machine::reject() noexcept { cancel(); return false; }

bool Machine::on_timeline(std::uint64_t epoch) noexcept {
    if (phase_ == Phase::disabled) return false;
    if (!usable(epoch) || epoch < epoch_) {
        cancel(); phase_ = Phase::disabled; return false;
    }
    if (epoch == epoch_) return true;
    cancel();
    epoch_ = epoch;
    battle_floor_ = 0;
    last_occurrence_ = 0;
    input_generation_floor_ = 0;
    return true;
}

bool Machine::begin(const ConfirmedSquare& r) noexcept {
    if (phase_ == Phase::disabled || !context_valid(r.context)) return reject();
    if (!on_timeline(r.context.epoch)) return false;
    if (r.context.battle <= battle_floor_) return reject();
    // A rejected new-battle receipt cannot be repaired and replayed in place.
    battle_floor_ = r.context.battle;
    cancel();
    if (!full_source(r.source) || !r.confirmed_owner || !r.packet_valid ||
        !r.identity_mapping || !r.eligible || r.synthetic != 0 ||
        r.prompt_floor == maximum || !usable(r.release_generation) ||
        !usable(r.press_generation) || r.release_generation <= r.prompt_floor ||
        r.release_generation <= input_generation_floor_ ||
        r.press_generation <= r.release_generation ||
        r.raw_generation != r.press_generation || r.mapped_generation != r.press_generation ||
        r.release_raw != 0xffffu || r.release_mapped != 0xffffu ||
        r.press_raw != 0x7fffu || r.press_mapped != 0x7fffu ||
        !usable(r.confirmation_occurrence)) return false;
    std::uint64_t input_end = r.confirmation_occurrence;
    if (r.route == InputRoute::player_52) {
        if (r.base_depth != 1 || !native_route::known_player_return(r.prefix[0]) ||
            r.confirmation_return != 0x5003u || r.choice_occurrence || r.choice_return) return false;
    } else if (r.route == InputRoute::enemy_51) {
        if (r.base_depth != 6 || r.prefix[5] != 0x800173b1u ||
            r.confirmation_return != 0x5002u || r.choice_return != 0x5001u ||
            !usable(r.choice_occurrence) || r.choice_occurrence <= r.confirmation_occurrence) return false;
        input_end = r.choice_occurrence;
    } else return false;
    if (input_end <= last_occurrence_) return false;
    for (unsigned i = 0; i < r.base_depth; ++i) if (!vm_address(r.prefix[i])) return false;
    for (unsigned i = r.base_depth; i < r.prefix.size(); ++i) if (r.prefix[i]) return false;
    context_ = r.context;
    prefix_ = r.prefix;
    base_depth_ = r.base_depth;
    source_generation_ = r.source.generation;
    input_generation_floor_ = r.press_generation;
    last_occurrence_ = input_end;
    dispatch_sp_ = 0;
    calculation_occurrence_ = branch_occurrence_ = commit_occurrence_ = 0;
    branch_consumed_ = false;
    original_decision_ = animation_expected_ = false;
    phase_ = Phase::await_calculation;
    return true;
}

bool Machine::source(const SourceProof& p) const noexcept {
    return full_source(p) && p.generation == source_generation_;
}

bool Machine::common(const View& v) const noexcept {
    if (base_depth_ != 1 && base_depth_ != 6) return false;
    for (unsigned i = 0; i < base_depth_; ++i) if (v.prefix[i] != prefix_[i]) return false;
    return v.authenticated && same(v.context, context_) && v.context.epoch == epoch_ &&
           source(v.source) && usable(v.occurrence) && v.zero == 0 &&
           v.gp == 0x8013bcf0u && stack(v.sp) &&
           v.depth >= base_depth_ && v.depth <= 32;
}

bool Machine::same_publication(const View& v) const noexcept {
    return v.publication == publication_;
}

bool Machine::dispatch(const View& v, ContinuationProof continuation,
                       PassiveAnimationProof animation) noexcept {
    if (call_.role != Role::none || !common(v) || v.site != 0x80069aecu ||
        v.ra != vm_return || v.v0 != v.dispatcher || v.occurrence <= last_occurrence_ ||
        !vm_address(v.operand) || v.opcode > 0xffu || v.subcommand > 0xffu)
        return reject();
    Call call;
    if (phase_ == Phase::await_calculation) {
        if (v.operand != 0x80011e50u || v.opcode != 0x89u || v.subcommand != 4 ||
            v.dispatcher != 0x800934f4u || v.subhandler != 0x8009426cu || v.depth != base_depth_ ||
            v.sp < 0x800007d8u) return reject();
        call.role = Role::calculation;
        call.return_value = 0x6001u;
        dispatch_sp_ = v.sp;
        calculation_occurrence_ = v.occurrence;
        phase_ = Phase::calculating;
    } else if (phase_ == Phase::await_test) {
        if (v.operand != 0x80011e52u || v.opcode != 0xd0u || v.subcommand != 2 ||
            v.dispatcher != 0x800b9e28u || v.subhandler != 0x800b9ed4u ||
            v.depth != base_depth_ || v.flag_id != 1 || !same_publication(v)) return reject();
        call.role = Role::test;
        call.return_value = 0x6003u;
        branch_occurrence_ = v.occurrence;
        phase_ = Phase::testing;
    } else if (phase_ == Phase::await_branch) {
        if (v.operand != 0x80011e56u || v.opcode != 0xf0u || v.subcommand != 0 ||
            v.dispatcher != 0x800c1a58u || v.depth != base_depth_ || !same_publication(v)) return reject();
        call.role = Role::branch;
        call.return_value = animation_expected_ ? 0x6002u : 0xf000u;
        phase_ = Phase::branching;
    } else if (phase_ == Phase::await_join ||
               (phase_ == Phase::passive_animation &&
                (v.operand == 0x80011e65u || animation.fixed_join))) {
        const bool rejoin = phase_ == Phase::passive_animation;
        if (v.operand != 0x80011e65u || v.opcode != 0x89u || v.subcommand != 0x0au ||
            v.dispatcher != 0x800934f4u || v.subhandler != 0x80097a58u ||
            v.depth != base_depth_ ||
            (rejoin ? (!original_decision_ || !animation_expected_ ||
                       !animation.verified || !animation.fixed_join) :
                      !same_publication(v))) return reject();
        // Original animation can legitimately change the calculated records.
        // Capture the new join-local publication; only the fixed join itself
        // remains immutable. This is not an assertion about animation output.
        if (rejoin) publication_ = v.publication;
        call.role = Role::join;
        call.return_value = 0x6001u;
        phase_ = Phase::joining;
    } else if (phase_ == Phase::passive_animation) {
        if (!original_decision_ || !animation_expected_ || !animation.verified ||
            (v.opcode == 0x89u && (v.subcommand == 4 || v.subcommand == 5)))
            return reject();
        call.role = Role::passive_animation;
    } else if (phase_ == Phase::shared_continuation) {
        if (v.operand == 0x80011eefu) {
            if (v.opcode != 0x89u || v.subcommand != 5 ||
                v.dispatcher != 0x800934f4u || v.subhandler != 0x800957a8u ||
                v.depth != base_depth_ + 1u || v.return_slot != 0x80011e8au) return reject();
            call.role = Role::commit;
            call.return_value = 0x6001u;
            commit_occurrence_ = v.occurrence;
            phase_ = Phase::committing;
        } else {
            const bool interactive=(v.opcode==0x70u&&v.subcommand==5)||v.opcode==0x52u||(v.opcode==0x51u&&v.subcommand!=0);
            const bool dialogue=continuation.dialogue==DialogueSite::withdrawal_16519&&
                (base_depth_==1||base_depth_==6)&&v.opcode==0x52u&&v.subcommand==0&&v.operand==0x80016519u&&
                v.dispatcher==0x8006b608u&&v.subhandler==0x8006b64cu&&v.depth==base_depth_+4&&v.return_slot==0x80011e6eu;
            // A dedicated source-bound dialogue receipt is not generic interactive permission.
            if((v.opcode==0x89u&&(v.subcommand==4||v.subcommand==5))||!continuation.verified||
               (interactive&&!dialogue)||(continuation.dialogue!=DialogueSite::none&&!dialogue))return reject();
            call.role=dialogue?Role::withdrawal_dialogue:Role::continuation;
            if(dialogue){call.return_operand=v.operand;call.return_depth=v.depth;call.return_slot=v.return_slot;}

        }
    } else return reject();
    if (v.sp != dispatch_sp_) return reject();
    call.occurrence = v.occurrence;
    call.sp = v.sp;
    call.opcode = v.opcode;
    call.operand = v.operand;
    call.dispatcher = v.dispatcher;
    call.subhandler = v.subhandler;
    call.subcommand = v.subcommand;
    call.saved = v.saved;
    call.return_operand = call.role == Role::branch ?
        (animation_expected_ ? 0x80011e57u : 0x80011e64u) : v.operand;
    call.return_depth = v.depth;
    call.return_slot = v.return_slot;
    last_occurrence_ = v.occurrence;
    call_ = call;
    return true;
}

bool Machine::choose(const View& v, bool original) noexcept {
    if (phase_ != Phase::testing || call_.role != Role::test || branch_consumed_ ||
        !common(v) || v.occurrence != call_.occurrence || v.site != 0x800b9efcu ||
        v.sp != call_.sp - 48u || v.ra != 0x800b9ef8u ||
        v.saved_ra_16 != 0x800b9e5cu || v.saved_ra_40 != vm_return ||
        v.operand != 0x80011e52u || v.opcode != 0xd0u || v.subcommand != 2 ||
        v.dispatcher != 0x800b9e28u || v.subhandler != 0x800b9ed4u ||
        v.depth != base_depth_ || v.flag_id != 1 || (v.v0 != 0 && v.v0 != 0x40u) ||
        v.saved != call_.saved || !same_publication(v)) {
        return reject();
    }
    branch_consumed_ = true;
    original_decision_ = original;
    animation_expected_ = original && v.v0 == 0;
    phase_ = original ? Phase::original_selected : Phase::selected;
    return true;
}

Decision Machine::choose_true_arm(const View& v) noexcept {
    return choose(v, false) ? Decision::true_arm_once : Decision::original;
}

bool Machine::choose_original(const View& v) noexcept {
    return choose(v, true);
}

bool Machine::checked_return(const View& v) const noexcept {
    const bool owner = call_.role != Role::none && common(v) && v.site == vm_return &&
        v.occurrence == call_.occurrence && v.sp == call_.sp && v.ra == vm_return &&
        v.opcode == call_.opcode && v.saved == call_.saved;
    if (!owner) return false;
    if(call_.role==Role::withdrawal_dialogue)
        return v.original_return_verified&&v.operand==call_.return_operand&&v.depth==call_.return_depth&&
            v.return_slot==call_.return_slot&&v.v0>=0x5003u&&v.v0<=0x500fu&&(v.v0&1u);
    if (call_.role == Role::continuation || call_.role == Role::passive_animation)
        return v.original_return_verified && vm_address(v.operand);
    return v.v0 == call_.return_value &&
        v.operand == call_.return_operand && v.depth == call_.return_depth &&
        (v.depth == base_depth_ || v.return_slot == call_.return_slot);
}

bool Machine::returned(const View& v) noexcept {
    if (!checked_return(v)) return reject();
    switch (call_.role) {
    case Role::calculation:
        if (phase_ != Phase::calculating) return reject();
        publication_ = v.publication; // Original output only; no flag interpretation.
        phase_ = Phase::await_test;
        break;
    case Role::test:
        if (phase_ != (original_decision_ ? Phase::original_selected : Phase::selected) ||
            !branch_consumed_ || !same_publication(v)) return reject();
        phase_ = Phase::await_branch;
        break;
    case Role::branch:
        if (phase_ != Phase::branching || !same_publication(v)) return reject();
        phase_ = animation_expected_ ? Phase::passive_animation : Phase::await_join;
        break;
    case Role::passive_animation:
        if (phase_ != Phase::passive_animation || !original_decision_ || !animation_expected_)
            return reject();
        break;
    case Role::join:
        if (phase_ != Phase::joining || !same_publication(v)) return reject();
        phase_ = Phase::shared_continuation;
        break;
    case Role::withdrawal_dialogue:
    case Role::continuation:
        if (phase_ != Phase::shared_continuation) return reject();
        break;
    case Role::commit:
        if (phase_ != Phase::commit_returning) return reject();
        phase_ = Phase::commit_completed; // Not proof of outer battle/menu return.
        publication_ = {};
        break;
    default: return reject();
    }
    call_ = {};
    return true;
}

bool Machine::commit_enter(const View& v) noexcept {
    if (phase_ != Phase::committing || call_.role != Role::commit ||
        !common(v) || v.site != 0x800957a8u || v.occurrence != call_.occurrence ||
        v.sp != call_.sp - 24u || v.ra != 0x80093528u || v.saved_ra_16 != vm_return ||
        v.operand != 0x80011eefu || v.opcode != 0x89u || v.subcommand != 5 ||
        v.dispatcher != 0x800934f4u || v.subhandler != 0x800957a8u ||
        v.depth != base_depth_ + 1u || v.return_slot != 0x80011e8au || v.saved != call_.saved)
        return reject();
    commit_sp_ = v.sp;
    commit_saved_ = v.saved;
    phase_ = Phase::commit_entered;
    return true;
}

bool Machine::commit_tail(const View& v) noexcept {
    if (phase_ != Phase::commit_entered || call_.role != Role::commit ||
        !common(v) || v.site != 0x80095da4u || v.occurrence != call_.occurrence ||
        v.sp != commit_sp_ || v.ra != 0x80093528u || v.v0 != 0x6001u ||
        v.saved_ra_16 != vm_return || v.operand != 0x80011eefu || v.opcode != 0x89u ||
        v.depth != base_depth_ + 1u || v.return_slot != 0x80011e8au || v.saved != commit_saved_)
        return reject();
    phase_ = Phase::commit_returning;
    return true;
}

PublishedCalculation Machine::published_calculation() const noexcept {
    // Only an observed original calculation on the still-owned candidate route.
    // No new state, event, source proof or transition is manufactured here.
    if (!calculation_occurrence_ || original_decision_) return {};
    switch (phase_) {
    case Phase::testing: case Phase::selected: case Phase::await_branch:
    case Phase::branching: case Phase::await_join: case Phase::joining:
    case Phase::shared_continuation:
        return {true, context_, calculation_occurrence_, publication_};
    default: return {};
    }
}

Status Machine::status() const noexcept {
    return {phase_, context_, branch_consumed_, call_.role != Role::none,
            calculation_occurrence_, branch_occurrence_, commit_occurrence_,
            original_decision_};
}
} // namespace srw3::native_no_animation
