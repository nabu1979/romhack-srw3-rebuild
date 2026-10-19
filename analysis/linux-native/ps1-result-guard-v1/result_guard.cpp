#include "result_guard.h"

namespace srw3::ps1_result_guard {
namespace {
constexpr std::uint32_t ram_base = 0x80000000u, ram_size = 0x200000u;
constexpr std::uint32_t gp = 0x8013bcf0u, operand = 0x8013bf78u;
constexpr std::uint32_t depth_address = 0x8013bf98u, vm_stack = 0x80150d08u;
constexpr std::uint32_t calculation_operand = 0x80011e50u;
constexpr std::uint32_t animation_operand = 0x8001845fu;
constexpr std::uint32_t vm_ra = 0x80069af4u;

bool same_context(Context a, Context b) noexcept {
    return a.epoch == b.epoch && a.battle == b.battle &&
           a.request == b.request && a.root_generation == b.root_generation;
}

struct Read {
    Memory memory;
    bool ok;
    explicit Read(Memory m) noexcept
        : memory(m), ok(m.bytes != nullptr && m.size == ram_size) {}
    bool range(std::uint32_t address, std::uint32_t count) noexcept {
        const bool valid = ok && count != 0u && count <= ram_size &&
            address >= ram_base && address <= ram_base + ram_size - count;
        if (!valid) ok = false;
        return valid;
    }
    std::uint32_t u(std::uint32_t address, unsigned count = 4) noexcept {
        if ((count != 1 && count != 2 && count != 4) || !range(address, count)) {
            ok = false;
            return 0;
        }
        std::uint32_t value = 0;
        for (unsigned i = 0; i < count; ++i)
            value |= std::uint32_t(memory.bytes[address - ram_base + i]) << (8u * i);
        return value;
    }
    Publication publication() noexcept {
        Publication result;
        for (unsigned i = 0; i < 8; ++i) {
            result.secondary[i] = static_cast<unsigned char>(u(0x8013c108u + i, 1));
            result.primary[i] = static_cast<unsigned char>(u(0x8013c110u + i, 1));
        }
        return result;
    }
};

bool same_records(const Publication& a, const Publication& b) noexcept {
    return a.primary == b.primary && a.secondary == b.secondary;
}

bool dispatch_tables(Read& r) noexcept {
    return r.u(0x8011de2cu) == 0x800934f4u &&
           r.u(0x80122770u) == 0x8009426cu &&
           r.u(0x8011ddc8u) == 0x800d46d4u &&
           r.u(0x80123194u) == 0x800d5638u && r.ok;
}
} // namespace

bool Guard::reject() noexcept {
    invalidate();
    return false;
}

void Guard::invalidate() noexcept {
    phase_ = Phase::closed;
    calculation_occurrence_ = animation_occurrence_ = 0;
    dispatch_sp_ = 0;
    saved_ = {};
    publication_ = {};
    // Retain anti-replay floors. Reset/restore must not resurrect a receipt.
}

bool Guard::begin_battle(Context context, const Prefix& prefix,
                         bool confirmed_route) noexcept {
    const bool newer = context.epoch > epoch_floor_ ||
        (context.epoch == epoch_floor_ && context.battle > battle_floor_);
    if (!context.epoch || !context.battle || !context.request ||
        !context.root_generation || !newer) return reject();
    // Consume the context even if its route fails, so retry cannot reuse it.
    epoch_floor_ = context.epoch;
    battle_floor_ = context.battle;
    invalidate();
    if (!confirmed_route || prefix[5] != 0x800173b1u) return false;
    context_ = context;
    prefix_ = prefix;
    phase_ = Phase::ready;
    return true;
}

bool Guard::common(const Observation& o, unsigned expected_depth) const noexcept {
    if (!o.registers || !o.source.vm_and_animation_native ||
        !o.source.original_result_path || !same_context(o.context, context_)) return false;
    const auto& g = *o.registers;
    if (g[0] != 0 || g[28] != gp || (g[29] & 3u) != 0) return false;
    Read r(o.memory);
    if (!r.range(g[29], 0x20u) || r.u(depth_address) != expected_depth) return false;
    for (unsigned i = 0; i < prefix_.size(); ++i)
        if (r.u(vm_stack + 4u * i) != prefix_[i]) return false;
    return dispatch_tables(r) && r.ok;
}

bool Guard::calculation_owner(const Observation& o) const noexcept {
    if (!common(o, 6)) return false;
    Read r(o.memory);
    return r.u(operand) == calculation_operand && r.u(gp + 0x28cu) == 0x89u &&
           r.u(calculation_operand - 1u, 1) == 0x89u &&
           r.u(calculation_operand, 1) == 4u && r.ok;
}

bool Guard::calculation_dispatch(const Observation& o, std::uint32_t target,
                                 bool confirmed_calculation_route) noexcept {
    if (phase_ != Phase::ready || !confirmed_calculation_route ||
        o.site != 0x80069aecu || !o.occurrence || !calculation_owner(o)) return reject();
    const auto& g = *o.registers;
    Read r(o.memory);
    // The wrapper allocates 24 bytes, then the original calculator allocates
    // 0x7C0. Validate the entire native frame without unsigned underflow.
    if (target != 0x800934f4u || g[2] != target || g[31] != vm_ra ||
        g[29] < ram_base + 0x7d8u ||
        !r.range(g[29] - 0x7d8u, 0x7f8u)) return reject();
    dispatch_sp_ = g[29];
    calculation_occurrence_ = o.occurrence;
    for (unsigned i = 0; i < 8; ++i) saved_[i] = g[16 + i];
    saved_[8] = g[30];
    phase_ = Phase::calculating;
    return true;
}

bool Guard::calculation_return(const Observation& o, std::uint32_t value) noexcept {
    if (phase_ != Phase::calculating || o.site != vm_ra ||
        o.occurrence != calculation_occurrence_ || !calculation_owner(o)) return reject();
    const auto& g = *o.registers;
    if (g[29] != dispatch_sp_ || g[31] != vm_ra ||
        value != normal_calculation_return || g[2] != value) return reject();
    for (unsigned i = 0; i < 8; ++i)
        if (g[16 + i] != saved_[i]) return reject();
    if (g[30] != saved_[8]) return reject();
    Read r(o.memory);
    if (r.u(dispatch_sp_ - 8u) != vm_ra) return reject();
    if (!fixed_both_hit_nonlethal(static_cast<std::uint16_t>(r.u(0x8013c110u, 2)),
                                static_cast<std::uint16_t>(r.u(0x8013c108u, 2))))
        return reject();
    const auto result = r.publication();
    if (!r.ok) return reject();
    publication_ = result;
    phase_ = Phase::published;
    return true;
}

bool Guard::same_publication(const Observation& o) const noexcept {
    Read r(o.memory);
    const auto current = r.publication();
    return r.ok && same_records(publication_, current);
}

bool Guard::animation_dispatch(const Observation& o, std::uint32_t target) noexcept {
    if (phase_ != Phase::published || o.site != 0x80069aecu ||
        o.occurrence <= calculation_occurrence_ || !common(o, 7)) return reject();
    const auto& g = *o.registers;
    Read r(o.memory);
    if (target != 0x800d46d4u || g[2] != target || g[31] != vm_ra ||
        g[29] != dispatch_sp_ || r.u(operand) != animation_operand ||
        r.u(gp + 0x28cu) != 0x70u || r.u(animation_operand - 1u, 1) != 0x70u ||
        r.u(animation_operand, 1) != 5u || r.u(vm_stack + 24u) != 0x80011e61u ||
        !r.ok || !same_publication(o)) return reject();
    animation_occurrence_ = o.occurrence;
    phase_ = Phase::animation;
    return true;
}

bool Guard::qualify(const Observation& o, bool authenticated_animation_route) noexcept {
    if (phase_ != Phase::animation || !authenticated_animation_route ||
        o.site != 0x800d5660u || o.occurrence != animation_occurrence_ ||
        !common(o, 7)) return reject();
    const auto& g = *o.registers;
    Read r(o.memory);
    if (g[29] != dispatch_sp_ - 24u || g[31] != 0x800d4708u ||
        r.u(g[29] + 16u) != vm_ra || r.u(operand) != animation_operand ||
        r.u(gp + 0x28cu) != 0x70u || r.u(animation_operand - 1u, 1) != 0x70u ||
        r.u(animation_operand, 1) != 5u || r.u(vm_stack + 24u) != 0x80011e61u ||
        !r.ok || !same_publication(o)) return reject();
    phase_ = Phase::qualified;
    return true;
}

bool Guard::has_publication() const noexcept {
    return phase_ == Phase::published || phase_ == Phase::animation ||
           phase_ == Phase::qualified;
}

const Publication* Guard::publication() const noexcept {
    return has_publication() ? &publication_ : nullptr;
}

} // namespace srw3::ps1_result_guard
