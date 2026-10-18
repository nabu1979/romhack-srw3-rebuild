# SPDX-License-Identifier: MIT
"""Pure proof gate for one source-matched SFC policy40 counter profile.

This is not a general AI implementation, game hook, state reader, ammo writer,
RNG source, or permission to use the profile. The caller must independently
establish the fixed neutral preparation recorded in the companion evidence.
Unknown inputs and profiles outside this narrow proof are rejected. No inference
from a PS1 manual weapon choice is implemented.
"""
from dataclasses import dataclass

SOURCE_SHA256 = '1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34'
FIXED_PREPARATION = 'gm115_pilot20_l2_vs_dra_c135_pilot161_alias169_l4_neutral_space_v1'


class UnknownInput(ValueError):
    pass


class UnsupportedProfile(ValueError):
    pass


@dataclass(frozen=True)
class Input:
    source_sha256: str
    preparation_profile: str
    policy: int
    incoming_damage_core: int
    gm_current_hp: int
    target_current_hp: int
    manhattan_distance: int
    spray_current_ammo: int


@dataclass(frozen=True)
class Proof:
    weapon_id: int
    normalized_spray_ammo: int
    damage_core: int
    hit_core: int
    ai_score: int
    consumes_ammo: bool = False
    advances_rng: bool = False


def _integer(value, label, high):
    if type(value) is not int:
        raise UnknownInput(label + ' must be a known integer')
    if not 0 <= value <= high:
        raise UnsupportedProfile(label + ' outside bounded source domain')
    return value


def prove_fixed_spray_counter(value: Input) -> Proof:
    """Prove spray178 wins if this exact source/default-policy profile holds.

    No other weapon's current ammo or current EN is needed for this dominance
    proof: all three costs are zero, and both competitors score strictly lower.
    FF is accepted only as an explicitly supplied source uninitialized marker;
    the function reports its normalized value8 without writing source state.
    Ammo0/1 or distance>3 is outside the proof, not an instruction to guess a
    fallback. The caller must reject/route those cases separately.
    """
    if type(value) is not Input:
        raise UnknownInput('Expected explicit Input value')
    if value.source_sha256 is None or value.preparation_profile is None:
        raise UnknownInput('Source identity and preparation profile are required')
    if value.source_sha256 != SOURCE_SHA256 or value.preparation_profile != FIXED_PREPARATION:
        raise UnsupportedProfile('Unrecognized source or fixed neutral-space preparation')
    policy = _integer(value.policy, 'policy', 255)
    core = _integer(value.incoming_damage_core, 'incoming_damage_core', 65535)
    hp = _integer(value.gm_current_hp, 'gm_current_hp', 65535)
    target = _integer(value.target_current_hp, 'target_current_hp', 65535)
    distance = _integer(value.manhattan_distance, 'manhattan_distance', 255)
    ammo = _integer(value.spray_current_ammo, 'spray_current_ammo', 255)
    if (policy, core, hp, target) != (0x40, 325, 900, 800):
        raise UnsupportedProfile('Outside reviewed fixed policy/core/HP inputs')
    if not 1 <= distance <= 3:
        raise UnsupportedProfile('Spray range not proven for this profile')
    normalized = 8 if ammo == 255 else ammo
    if normalized < 2:
        raise UnsupportedProfile('Policy40 requires at least two spray rounds')
    return Proof(178, normalized, 357, 86, 307)
