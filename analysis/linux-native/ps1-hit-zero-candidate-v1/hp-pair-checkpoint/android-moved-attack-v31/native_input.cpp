#include "player_callers.h"
#include "native_input.h"
#include <limits>

namespace srw3::ps1_input {
namespace {
constexpr auto maximum = std::numeric_limits<std::uint64_t>::max();
constexpr std::uint32_t gp = 0x8013bcf0u, operand = 0x8013bf78u;
constexpr std::uint32_t depth = 0x8013bf98u, stack = 0x80150d08u;
constexpr std::uint32_t enemy = 0x80011d56u, choice = 0x80011d5fu;
constexpr std::uint32_t player = 0x80011dcbu, wait = 0x80011dc8u;
struct Read {
    Memory memory; bool ok;
    explicit Read(Memory m) noexcept : memory(m), ok(m.bytes && m.size == 0x200000u) {}
    bool range(std::uint32_t a, unsigned n) noexcept {
        if (!ok || !n || n > 0x200000u || a < 0x80000000u || a > 0x80200000u - n) {
            ok = false; return false;
        }
        return true;
    }
    std::uint32_t u(std::uint32_t a, unsigned n = 4) noexcept {
        if ((n != 1 && n != 2 && n != 4) || !range(a, n)) { ok = false; return 0; }
        std::uint32_t value = 0;
        for (unsigned i = 0; i < n; ++i) value |= std::uint32_t(memory.bytes[a - 0x80000000u + i]) << (i * 8);
        return value;
    }
};
bool equal(Timeline a, Timeline b) noexcept { return a.epoch == b.epoch && a.root == b.root; }
bool equal(const Token& a, const Token& b) noexcept {
    return equal(a.timeline,b.timeline) && a.serial == b.serial && a.request_occurrence == b.request_occurrence &&
        a.profile == b.profile && a.depth == b.depth && a.prefix == b.prefix &&
        a.prompt_floor == b.prompt_floor && a.release_generation == b.release_generation && a.press_generation == b.press_generation &&
        a.raw_generation == b.raw_generation && a.mapped_generation == b.mapped_generation &&
        a.confirmation_occurrence == b.confirmation_occurrence && a.choice_occurrence == b.choice_occurrence &&
        a.release_raw == b.release_raw && a.release_mapped == b.release_mapped &&
        a.press_raw == b.press_raw && a.press_mapped == b.press_mapped && a.synthetic == b.synthetic &&
        a.confirmation_return == b.confirmation_return && a.choice_return == b.choice_return &&
        a.packet_valid == b.packet_valid && a.identity_mapping == b.identity_mapping &&
        a.eligible == b.eligible && a.confirmed_owner == b.confirmed_owner;
}
bool menu(Read& r, Profile profile) noexcept {
    const unsigned id = profile == Profile::enemy51 ? 11u : 10u;
    return r.u(0x8013c12cu,1) == id && r.u(0x80156168u + id,1) == 0 && r.u(0x80152660u,1) == 0 && r.ok;
}
bool prefix(Read& r, unsigned d, const std::array<std::uint32_t,6>& p) noexcept {
    if (!d || d > p.size() || r.u(depth) != d) return false;
    for (unsigned i = 0; i < d; ++i) if (r.u(stack + i * 4) != p[i]) return false;
    return r.ok;
}
bool script(Read& r, Profile p) noexcept {
    if (p == Profile::enemy51)
        return r.u(enemy-1,1) == 0x51 && r.u(enemy,1) == 1 && r.u(enemy+1,1) == 0 &&
            r.u(0x8011e028u) == 0x8006a72cu && r.ok;
    return p == Profile::player52 && r.u(player-1,1) == 0x52 && r.u(player,1) == 0 &&
        r.u(player+1,1) == 0 && r.u(player+2,1) == 0x10 && r.u(0x8011e054u) == 0x8006b64cu &&
        r.u(0x80011dceu,2) == 0x2d && r.u(0x80011dd0u,2) == 4 && r.u(0x80011dd2u,2) == 0xfff5 && r.ok;
}
bool mapping(Read& r) noexcept {
    for (unsigned i = 0; i < 16; ++i) if (r.u(0x80156010u+2*i,2) != (0xffffu ^ (1u<<i))) return false;
    return r.ok;
}
bool fresh(const Packet& p) noexcept {
    return p.banks[0] == 0x80 && p.banks[1] == 0x80 && p.banks[3] == 0x80 && p.banks[4] == 0x80 &&
        (p.banks[0] & p.banks[1] & ~p.banks[2]) == 0x80 &&
        (p.banks[3] & p.banks[4] & ~p.banks[5]) == 0x80;
}
}

void Adapter::invalidate() noexcept {
    if (phase_ != Phase::disabled) phase_ = Phase::closed;
    call_ = {}; armed_ = false; packet_valid_ = false;
    exit_call_ = {}; exit_ = {}; exit_watching_ = exit_done_ = false;
    // token_/locked_ survive: an issued local OR cannot be undone or rearmed.
}
void Adapter::suspend_observation_preserving_exit() noexcept {
    if (phase_ != Phase::await_next_prompt || !locked_ || !exit_done_ ||
        exit_watching_ || exit_call_.valid || !equal(exit_.token,token_) ||
        !equal(token_.timeline,timeline_)) { invalidate(); return; }
    // Preserve historical completion, not current observations. Counters remain
    // monotonic; a later full-proof prompt still requires a fresh release/press.
    call_ = {}; packet_ = {}; packet_valid_ = armed_ = false;
    prompt_floor_ = generation_; release_generation_ = 0;
}
bool Adapter::sync(Timeline t) noexcept {
    if (phase_ == Phase::disabled) return false;
    if (!t.epoch || !t.root || t.epoch == maximum || t.root == maximum) {
        invalidate(); phase_ = Phase::disabled; return false;
    }
    if (t.epoch < timeline_.epoch || (t.epoch == timeline_.epoch && t.root < timeline_.root)) {
        invalidate(); return false;
    }
    if (!equal(t,timeline_)) {
        if (t.epoch != timeline_.epoch) generation_ = sampled_generation_ = last_occurrence_ = 0;
        timeline_ = t; packet_ = {}; call_ = {}; token_ = {}; prefix_ = {};
        exit_call_ = {}; exit_ = {}; exit_watching_ = exit_done_ = false;
        profile_ = Profile::none; depth_ = 0; phase_ = Phase::idle;
        packet_valid_ = armed_ = locked_ = false; prompt_floor_ = generation_; release_generation_ = 0;
    }
    return true;
}
void Adapter::reset(Timeline t) noexcept { if (equal(t,timeline_)) invalidate(); else (void)sync(t); }
void Adapter::begin_packet() noexcept { packet_valid_ = false; }
void Adapter::invalidate_packet() noexcept { packet_valid_ = false; armed_ = false; }
void Adapter::publish(const Packet& p) noexcept {
    if (!sync(p.timeline)) return;
    if (!p.generation || p.generation == maximum) {
        invalidate_packet(); if (p.generation == maximum) { invalidate(); phase_ = Phase::disabled; } return;
    }
    if (p.generation <= generation_) { invalidate_packet(); return; }
    if (generation_ && p.generation != generation_ + 1) armed_ = false;
    generation_ = p.generation; packet_ = p;
    packet_valid_ = p.owner_checked && p.native_decode && p.completed && p.valid_branch &&
        p.status == 0 && p.id == 0x41 && p.raw_word <= 0xffffu &&
        p.banks[1] == std::uint16_t(~p.raw_word) && p.banks[4] == p.banks[1];
    if (!packet_valid_ || (p.banks[1] != 0 && !fresh(p))) armed_ = false;
}
bool Adapter::common(const View& v) noexcept {
    if (!sync(v.timeline)) return false;
    if (!v.source.input_vm_handlers_native || !v.source.fixed_prompt_scripts ||
        !v.source.serialized_native_notifications || !v.g || v.g[0] || v.g[28] != gp ||
        ((exit_watching_ || exit_done_) && !v.source.fixed_battle_exit) ||
        !v.memory.bytes || v.memory.size != 0x200000u) { invalidate(); return false; }
    return true;
}
void Adapter::dispatch(const View& v, std::uint32_t target) noexcept {
    if (!common(v)) return;
    if (v.site != 0x80069aecu || !v.occurrence || v.occurrence == maximum || v.occurrence <= last_occurrence_) {
        invalidate(); return;
    }
    last_occurrence_ = v.occurrence;
    if (call_.valid || exit_call_.valid) { invalidate(); return; }
    // Confirmed-token continuation is owned by the independent branch adapter.
    // v2 separately observes the precise outer script pop after its commit.
    if (locked_ && phase_ == Phase::closed) return;
    if (locked_ && phase_ == Phase::confirmed) {
        if (!exit_watching_) return;
        Read r(v.memory);
        if (r.u(operand) != 0x80011e95u) return;
        if (!v.source.fixed_battle_exit || r.u(gp+0x28c) != 8 || r.u(0x80011e94u,1) != 8 ||
            target != 0x80069f18u || v.g[2] != target || r.u(0x8011dc08u+4*8) != target ||
            v.g[31] != 0x80069af4u || (v.g[29]&3u) || !r.range(v.g[29],0x20u) ||
            !prefix(r,depth_,prefix_) || r.u(0x80011e92u,1) != 0x11 || r.u(0x80011e93u,1) != 1 ||
            r.u(gp+0x40du,1) != 1 || v.occurrence <= exit_.commit_occurrence || !r.ok) {
            invalidate(); return;
        }
        exit_call_.valid = true; exit_call_.occurrence = v.occurrence; exit_call_.sp = v.g[29];
        for (unsigned i=0;i<8;++i) exit_call_.saved[i] = v.g[16+i];
        exit_call_.saved[8] = v.g[30]; return;
    }
    Read r(v.memory);
    Call c; c.occurrence = v.occurrence; c.operand = r.u(operand); c.opcode = r.u(gp+0x28c);
    c.sub = r.u(c.operand,1); c.target = target; c.sp = v.g[29];
    c.valid = v.g[31] == 0x80069af4u && v.g[2] == target && c.opcode <= 255 &&
        r.u(c.operand-1,1) == c.opcode && r.u(0x8011dc08u+4*c.opcode) == target &&
        !(c.sp&3u) && r.range(c.sp,0x20u) && r.ok;
    if (!c.valid) { invalidate(); return; }
    const auto d = r.u(depth);
    Profile p = Profile::none;
    if (c.operand == enemy && c.opcode == 0x51 && c.sub == 1 && target == 0x8006a5ccu &&
        d == 6 && r.u(stack+20) == 0x800173b1u) p = Profile::enemy51;
    if (c.operand == player && c.opcode == 0x52 && c.sub == 0 && target == 0x8006b608u &&
        d == 1 && native_route::known_player_return(r.u(stack))) p = Profile::player52;
    if (p != Profile::none && (!script(r,p) || !menu(r,p))) p = Profile::none;
    if (phase_ == Phase::await_next_prompt) {
        // Unrelated original VM activity is not a fresh battle prompt.
        if (p == Profile::none) return;
        if (!exit_done_ || !locked_ || !equal(exit_.token,token_) || v.occurrence <= exit_.exit_occurrence || !r.ok) {
            invalidate(); return;
        }
        // No map-ready assertion and no legacy finish(): this independently
        // authenticated new prompt is the second half of the exit contract.
        locked_ = false; phase_ = Phase::idle; token_ = {};
        exit_ = {}; exit_call_ = {}; exit_watching_ = exit_done_ = false;
    }
    if ((phase_ == Phase::idle || phase_ == Phase::closed) && !locked_) {
        if (p == Profile::none) return;
        if (serial_ >= maximum-1) { invalidate(); phase_ = Phase::disabled; return; }
        ++serial_; profile_ = p; depth_ = d; prefix_ = {};
        for (unsigned i=0;i<d;++i) prefix_[i] = r.u(stack+4*i);
        prompt_floor_ = generation_; release_generation_ = 0; armed_ = false; token_ = {}; phase_ = Phase::prompt;
    }
    bool route = false;
    if (phase_ == Phase::prompt) route = p == profile_ && prefix(r,depth_,prefix_);
    else if (phase_ == Phase::player_wait)
        route = profile_ == Profile::player52 && c.operand == wait && c.opcode == 0x0a &&
            target == 0x80069fe4u && r.u(wait,2) == 1 && prefix(r,depth_,prefix_) && menu(r,profile_) && script(r,profile_);
    else if (phase_ == Phase::enemy_choice)
        route = profile_ == Profile::enemy51 && c.operand == choice && c.opcode == 0x51 && c.sub == 2 &&
            target == 0x8006a5ccu && r.u(0x8011e02cu) == 0x8006ae90u &&
            prefix(r,depth_,prefix_) && menu(r,profile_) && script(r,profile_);
    if (!route || !r.ok) { invalidate(); return; }
    call_ = c;
}
bool Adapter::owner(const View& v, bool callback) noexcept {
    if (!common(v)) return false;
    Read r(v.memory);
    if (!call_.valid || v.occurrence != call_.occurrence || !prefix(r,depth_,prefix_) ||
        !script(r,profile_) || !menu(r,profile_) ||
        r.u(call_.operand-1,1) != call_.opcode || r.u(call_.operand,1) != call_.sub ||
        r.u(0x8011dc08u+4*call_.opcode) != call_.target ||
        (callback && r.u(operand) != call_.operand) || !r.ok) { invalidate(); return false; }
    return true;
}
void Adapter::enemy_enter(const View& v) noexcept {
    if (!common(v)) return;
    if (profile_ != Profile::enemy51 || phase_ != Phase::prompt) return;
    if (!owner(v,true)) return;
    Read r(v.memory);
    if (v.site != 0x8006a72cu || call_.enemy_entered || v.g[31] != 0x8006a600u ||
        call_.sp < 24u || v.g[29] != call_.sp-24u || r.u(v.g[29]+16u) != 0x80069af4u || !r.ok) {
        invalidate(); return;
    }
    call_.enemy_entered = true;
}
bool Adapter::sample(const View& v, bool eligible, std::uint32_t synthetic) noexcept {
    if (call_.sampled) return false;
    call_.sampled = true;
    if (!packet_valid_ || !equal(packet_.timeline,timeline_) || packet_.generation <= prompt_floor_) {
        armed_ = false; return false;
    }
    if (packet_.generation <= sampled_generation_) return false; // Same publication polling is inert.
    sampled_generation_ = packet_.generation;
    Read r(v.memory); bool banks = true;
    for (unsigned i=0;i<3;++i) banks = banks && r.u(0x801557e2u+2*i,2) == packet_.banks[i] &&
        r.u(0x801557f2u+2*i,2) == packet_.banks[i+3];
    if (!eligible || synthetic || !banks || !mapping(r) || !r.ok) { armed_ = false; return false; }
    if (packet_.banks[1] == 0 && packet_.banks[4] == 0) { armed_ = true; release_generation_ = packet_.generation; return false; }
    const bool accept = armed_ && fresh(packet_); armed_ = false;
    if (!accept) return false;
    token_ = {timeline_,serial_,call_.occurrence,profile_,depth_,prefix_};
    token_.prompt_floor = prompt_floor_; token_.release_generation = release_generation_;
    token_.press_generation = token_.raw_generation = token_.mapped_generation = packet_.generation;
    token_.confirmation_occurrence = call_.occurrence;
    token_.press_raw = token_.press_mapped = 0x7fff;
    token_.synthetic = synthetic; token_.packet_valid = token_.identity_mapping = token_.eligible = true;
    locked_ = true; phase_ = Phase::confirm_return; return true;
}
bool Adapter::allow_enemy51(const View& v, std::uint32_t synthetic) noexcept {
    if (!common(v)) return false;
    if (phase_ != Phase::prompt || profile_ != Profile::enemy51) return false;
    if (!owner(v,true)) return false;
    Read r(v.memory);
    if (v.site != 0x8006a7a8u || !call_.enemy_entered || call_.sp < 64u || v.g[29] != call_.sp-64u ||
        v.g[31] != 0x8006a600u || r.u(v.g[29]+32u) != 0x8006a600u ||
        r.u(call_.sp-8u) != 0x80069af4u || v.g[2] != synthetic || !r.ok) { invalidate(); return false; }
    return sample(v,v.g[19] == packet_.banks[3] && v.g[16] == (v.g[19] | synthetic),synthetic);
}
bool Adapter::allow_player52(const View& v) noexcept {
    if (!common(v)) return false;
    if (phase_ != Phase::prompt || profile_ != Profile::player52) return false;
    if (!owner(v,true)) return false;
    Read r(v.memory);
    if (v.site != 0x8006b6b4u || call_.sp < 24u || v.g[29] != call_.sp-24u ||
        v.g[31] != 0x8006b63cu || r.u(v.g[29]+16u) != 0x80069af4u || v.g[5] != 0 || !r.ok) {
        invalidate(); return false;
    }
    // 52/00 has no synthetic-input read. V0 is not the enemy synthetic value.
    return sample(v,v.g[4] == packet_.banks[4],0);
}
void Adapter::returned(const View& v, std::uint32_t value) noexcept {
    if (!common(v)) return;
    if (exit_call_.valid) {
        Read r(v.memory);
        bool valid = v.source.fixed_battle_exit && phase_ == Phase::confirmed && locked_ && exit_watching_ &&
            v.site == 0x80069af4u && v.occurrence == exit_call_.occurrence &&
            v.g[29] == exit_call_.sp && v.g[31] == 0x80069af4u && v.g[2] == value && value == 0xf000u &&
            depth_ > 0 && r.u(depth) == depth_-1u && r.u(operand) == prefix_[depth_-1u] &&
            r.u(0x80011e94u,1) == 8 && r.u(0x8011dc08u+4*8) == 0x80069f18u &&
            r.u(gp+0x40du,1) == 1;
        for (unsigned i=0;i+1<depth_;++i) valid = valid && r.u(stack+4*i) == prefix_[i];
        for (unsigned i=0;i<8;++i) valid = valid && v.g[16+i] == exit_call_.saved[i];
        valid = valid && v.g[30] == exit_call_.saved[8] && r.ok;
        if (!valid) { invalidate(); return; }
        exit_.exit_occurrence = exit_call_.occurrence;
        exit_.return_operand = prefix_[depth_-1u]; exit_.return_depth = depth_-1u;
        exit_call_ = {}; exit_watching_ = false; exit_done_ = true;
        phase_ = Phase::await_next_prompt; return;
    }
    if (phase_ == Phase::await_next_prompt) {
        if (v.occurrence == exit_.exit_occurrence) invalidate(); // Duplicate owned outer return is not a new completion.
        return;
    }
    if (locked_ && (phase_ == Phase::confirmed || phase_ == Phase::closed)) return;
    if ((phase_ == Phase::idle || phase_ == Phase::closed) && !call_.valid) return;
    if (!owner(v,false)) return;
    Read r(v.memory);
    if (v.site != 0x80069af4u || v.g[29] != call_.sp || v.g[31] != 0x80069af4u || v.g[2] != value ||
        (call_.opcode != 0x0a && r.u(call_.sp-8u) != 0x80069af4u) || !r.ok) { invalidate(); return; }
    const Call c = call_; call_ = {};
    if (phase_ == Phase::confirm_return) {
        if (c.occurrence != token_.request_occurrence ||
            (profile_ == Profile::player52 ? value != 0x5003u : value != 0x5002u)) { invalidate(); return; }
        token_.confirmation_return = value;
        phase_ = profile_ == Profile::player52 ? Phase::confirmed : Phase::enemy_choice;
        token_.confirmed_owner = profile_ == Profile::player52;
    } else if (phase_ == Phase::enemy_choice) {
        if (c.operand != choice || value != 0x5001u) { invalidate(); return; }
        token_.choice_occurrence = c.occurrence; token_.choice_return = value;
        token_.confirmed_owner = true; phase_ = Phase::confirmed;
    } else if (phase_ == Phase::player_wait) {
        if (c.operand != wait || (value != 0 && value != 0xd002u)) { invalidate(); return; }
        if (value == 0xd002u) phase_ = Phase::prompt;
    } else if (phase_ == Phase::prompt) {
        if (profile_ == Profile::enemy51 && value == 0) return;
        if (profile_ == Profile::player52 && value == 0x5007u) { phase_ = Phase::player_wait; return; }
        // Ordinary Circle/Cross retain original behavior and never issue a token.
        invalidate();
    } else invalidate();
}
const Token* Adapter::confirmed() const noexcept { return phase_ == Phase::confirmed && locked_ ? &token_ : nullptr; }
bool Adapter::watch_exit(const Token& token, ExitProof proof) noexcept {
    const auto input_end = token_.choice_occurrence ? token_.choice_occurrence : token_.confirmation_occurrence;
    if (phase_ != Phase::confirmed || !locked_ || !token_.confirmed_owner || !equal(token,token_) ||
        !proof.original_commit_completed || proof.commit_return != 0x6001u ||
        !proof.commit_occurrence || proof.commit_occurrence == maximum || proof.commit_occurrence <= input_end ||
        proof.commit_occurrence != last_occurrence_ || exit_watching_ || exit_done_ || exit_call_.valid) return false;
    exit_ = {}; exit_.token = token_; exit_.commit_occurrence = proof.commit_occurrence;
    exit_watching_ = true; return true;
}
const ExitReceipt* Adapter::exited() const noexcept {
    return phase_ == Phase::await_next_prompt && exit_done_ && locked_ ? &exit_ : nullptr;
}
bool Adapter::finish(const Token& token, CompletionProof proof) noexcept {
    if (phase_ == Phase::disabled || !locked_ || !proof.same_original_battle || !proof.original_normal_completion ||
        !equal(token,token_) || !equal(token.timeline,timeline_)) return false;
    call_ = {}; token_ = {}; profile_ = Profile::none; prefix_ = {}; depth_ = 0;
    exit_ = {}; exit_call_ = {}; exit_watching_ = exit_done_ = false;
    armed_ = locked_ = false; phase_ = Phase::idle; return true;
}
Snapshot Adapter::snapshot() const noexcept { return {phase_,profile_,generation_,prompt_floor_,armed_,locked_,token_}; }
} // namespace srw3::ps1_input
