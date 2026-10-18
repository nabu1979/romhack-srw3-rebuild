#include "wait_plan.h"
#include <algorithm>
#include <limits>

namespace srw3::visual_wait {
bool operator==(const Cpu& a, const Cpu& b) noexcept {
    return a.gpr == b.gpr && a.hi == b.hi && a.lo == b.lo &&
        a.read_absorb == b.read_absorb && a.read_absorb_which == b.read_absorb_which &&
        a.read_fudge == b.read_fudge && a.ld_which == b.ld_which &&
        a.ld_absorb == b.ld_absorb && a.muldiv_done == b.muldiv_done &&
        a.gte_done == b.gte_done;
}
namespace {
std::int64_t signed_word(std::uint32_t word) noexcept {
    return word < 0x80000000u ? std::int64_t(word) : std::int64_t(word) - 0x100000000ll;
}
bool valid(const Observation& o) noexcept {
    if (!o.scope || o.conditions != all_conditions || !o.distance ||
        (o.pc != anchor && o.pc != inner)) return false;
    // Restrict the stack to ordinary KSEG0 RAM above the pinned resident text.
    const auto sp = o.cpu.gpr[29];
    if ((sp & 3u) || sp < 0x8013c800u || sp > 0x801fffe0u ||
        o.timeout_address != sp + 16u || o.timeout_address == counter_address ||
        o.timeout <= 1u || o.timeout > 0x7fffffffu || o.cpu.gpr[0] != 0u ||
        o.cpu.gpr[3] != 0xffffffffu ||
        signed_word(o.vsync) >= signed_word(o.cpu.gpr[4])) return false;
    if (o.pc == anchor && o.cpu.gpr[2] != 1u) return false;
    if (o.pc == inner && o.cpu.gpr[2] != o.timeout) return false;
    return o.cpu.read_absorb_which < 33 && o.cpu.read_fudge < 33 && o.cpu.ld_which < 33;
}
}
void Planner::reset() noexcept { *this = Planner{}; }
Plan Planner::observe(const Observation& o, Decision* decision) noexcept {
    auto finish=[&](Decision d, Plan p=Plan{}) noexcept {if(decision)*decision=d;return p;};
    if (!valid(o)) { reset(); return finish(Decision::invalid_observation); }
    if (anchored_ && o.scope != previous_.scope) reset();
    if (!anchored_) {
        if (o.pc == anchor) { previous_ = o; anchored_ = true; return finish(Decision::anchor_armed); }
        return finish(Decision::waiting_anchor);
    }
    const bool same_wait = o.timeout_address == previous_.timeout_address &&
        o.cpu.gpr[29] == previous_.cpu.gpr[29] &&
        o.cpu.gpr[4] == previous_.cpu.gpr[4] && o.vsync == previous_.vsync &&
        o.stores > previous_.stores && o.stores - previous_.stores == 1u &&
        o.mmio == previous_.mmio && o.timeout + 1u == previous_.timeout &&
        o.cycle > previous_.cycle;
    if (o.pc == inner) {
        if (saw_inner_ || !same_wait) {reset();return finish(Decision::bad_inner);}
        saw_inner_ = true;
        return finish(Decision::inner_seen);
    }
    const auto elapsed = o.cycle - previous_.cycle;
    Decision pass_decision=Decision::ready;
    const bool pass = [&]() noexcept {
        if(!saw_inner_){pass_decision=Decision::inner_missing;return false;}
        if(!same_wait){pass_decision=Decision::wait_changed;return false;}
        if(!(o.cpu == previous_.cpu)){pass_decision=Decision::cpu_unstable;return false;}
        if(!(elapsed > 0 && elapsed <= max_quantum)){pass_decision=Decision::quantum_invalid;return false;}
        return true;
    }();
    if (!pass) {
        reset(); previous_ = o; anchored_ = true; return finish(pass_decision);
    }
    const auto q = static_cast<std::uint32_t>(elapsed);
    streak_ = q == quantum_ ? std::min(streak_ + 1u, stable_passes) : 1u;
    quantum_ = q;
    previous_ = o;
    saw_inner_ = false;
    if (streak_ < stable_passes) return finish(Decision::learning);
    if (o.distance <= q) return finish(Decision::deadline_short);
    // Strictly before every event, including masked DMA and SPU samples.
    std::uint32_t k = (o.distance - 1u) / q;
    k = std::min(k, o.timeout - 1u); // Leave timeout/exit judgment to real code.
    k = std::min(k, max_advance / q);
    const auto cycles = k * q;
    if (!k || o.cycle > std::numeric_limits<std::uint64_t>::max() - cycles ||
        o.stores > std::numeric_limits<std::uint64_t>::max() - k) return finish(Decision::arithmetic_reject);
    Plan result{o.scope, o.cycle, o.stores, o.timeout_address, o.timeout, k, cycles};
    reset();
    return finish(Decision::ready,result);
}
}
