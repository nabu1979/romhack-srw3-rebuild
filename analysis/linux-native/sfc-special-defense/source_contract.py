# SPDX-License-Identifier: MIT
"""Self-authored value rules for bounded SFC special-defense source slices.

These functions do not emulate a CPU, advance an RNG, inspect live state,
commit resources, or authorize a runtime path. All random words are explicit
synthetic inputs. This is static-semantics evidence, not a game-execution oracle.
"""
from dataclasses import dataclass


def uint(value, maximum, name):
    if type(value) is not int or not 0 <= value <= maximum:
        raise ValueError(name + ' outside bounded unsigned domain')
    return value


@dataclass(frozen=True)
class PreHit:
    hit_value: int
    result_bits: int
    special_draws: int


def pre_hit_slice(capability, morale, hit_value, attacker_status,
                  defender_status, evasion_raw=None):
    """02DA6C..DAAD / 02DBE2..DC23, before the separate mod100 draw.

    Status arguments are complete SFC u16 words, not PS1 projections.
    Other bits have no effect in this slice; they are not globally neutral.
    """
    for v, n in [(capability, 'capability'), (morale, 'morale'),
                 (hit_value, 'hit_value')]:
        uint(v, 255, n)
    uint(attacker_status, 65535, 'attacker_status')
    uint(defender_status, 65535, 'defender_status')
    eligible = bool(capability & 4) and morale >= 130
    if eligible:
        uint(evasion_raw, 65535, 'required evasion_raw')
    elif evasion_raw is not None:
        raise ValueError('No special-evasion draw on an ineligible slice')
    flags = 0
    if eligible and evasion_raw & 1:
        flags |= 0x4000
        hit_value = 0
    if attacker_status & 0x1000:
        hit_value = 100
    if defender_status & 0x0800:
        hit_value = 0
    return PreHit(hit_value, flags, int(eligible))


@dataclass(frozen=True)
class BeamTail:
    amount: int
    result_bits: int
    hp_operation: str


def beam_tail_slice(weapon_attributes, capability, current_en,
                    amount_after_minimum, current_hp, maximum_hp):
    """Beam-effect flag creation + final cap, with clean incoming result bits.

    Excludes primary weapon bit10 and all earlier hit/action/critical work.
    The valid-HP precondition avoids inventing behavior for damaged state.
    """
    uint(weapon_attributes, 65535, 'weapon_attributes')
    uint(capability, 255, 'capability')
    uint(current_en, 255, 'current_en')
    for v, n in [(amount_after_minimum, 'amount'), (current_hp, 'current_hp'),
                 (maximum_hp, 'maximum_hp')]:
        uint(v, 65535, n)
    if current_hp > maximum_hp:
        raise ValueError('Invalid current/max HP relationship')
    flags = 0
    if weapon_attributes & 0x20:
        if capability & 0x80 and current_en >= 20:
            flags |= 0x2000
        if capability & 0x08:
            flags |= 0x1000
    amount = 0 if flags & 0x2000 else amount_after_minimum
    if flags & 0x1000:
        amount = min(amount, maximum_hp - current_hp)
        return BeamTail(amount, flags, 'add')
    if amount >= current_hp:
        amount = current_hp
        flags |= 0x8000
    return BeamTail(amount, flags, 'subtract')


def selected_defense(core):
    """The selected-action floor half. No capability/pilot/RNG input."""
    return uint(core, 65535, 'core') // 2


def barrier_cost_slice(primary_flags, counter_flags, primary_cost, counter_cost):
    """02D53C..D57E result-to-cost slice; does not perform EN stores."""
    uint(primary_flags, 65535, 'primary_flags')
    uint(counter_flags, 65535, 'counter_flags')
    uint(primary_cost, 255, 'primary_cost')
    uint(counter_cost, 255, 'counter_cost')
    if primary_flags & 0x2000:
        counter_cost = min(255, counter_cost + 20)
    cancel_counter = bool(primary_flags & 0x8F00)
    if not cancel_counter and counter_flags & 0x2000:
        primary_cost = min(255, primary_cost + 20)
    return primary_cost, counter_cost, cancel_counter


def pair_special_eligibility(capability, weapon_attributes):
    """Source-only predicates; no inference about live PS1 preparedness."""
    uint(capability, 255, 'capability')
    uint(weapon_attributes, 65535, 'weapon_attributes')
    return {
        'random_evasion_capability': bool(capability & 4),
        'beam_nullification_capability': bool(capability & 0x80),
        'beam_absorption_capability': bool(capability & 8),
        'incoming_beam_attribute': bool(weapon_attributes & 0x20),
        'primary_weapon_10_effect_candidate': bool(weapon_attributes & 0x10),
    }
