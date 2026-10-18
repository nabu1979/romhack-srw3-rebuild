# SFC reference arithmetic for the Linux port

This is a new self-authored C++17, pure host-side arithmetic module. It has no
game hook, game-memory access, emulator dependency, file I/O, allocation, RNG,
HP commit, save writer, or presentation logic. No old project program was run
to develop or test it. **There is no game integration yet.**

Its purpose is a small, independently testable Linux/ARM-compatible numeric
boundary before any live conversion or battle connection is attempted. Only
fixed-width integer arithmetic and value structures are used; it is not tied
to x86 instructions, MIPS addresses, host endianness, or an in-game code span.
Actual ARM compilation/execution remains untested.

## Public contract

Namespace: `srw3::sfc_reference` in `sfc_core.hpp`.

- `evaluate_prepared_core(const PreparedCoreInput&, CoreResult&) noexcept`
  accepts fourteen explicit prepared scalar values, validates every numeric
  field, and returns damage core and internal hit core.
- `evaluate_resolved_ordinary(const ResolvedOrdinaryInput&, OrdinaryResult&)
  noexcept` accepts already-resolved hit/defend/doubled flags and a current-HP
  value. The caller must explicitly select
  `FinalProfile::observed_sfc_neutral_ordinary`. Unknown profiles and values
  outside the stated domain are rejected.
- Both return `Error::none` on success. Every error leaves output unchanged.
  Inputs are const; there are no global mutable variables in the library.
- The library deliberately has no game ID, slot, level, raw upgrade stage,
  terrain code, or raw status fields. It cannot infer their meaning. A future
  adapter must verify those mappings and reject unknown associations before
  calling this module. Values that happen to fit numerically are not proof of
  a correct SFC preparation.
- `weapon_base_power` means unupgraded SFC base power. No weapon-stage or
  stage-increment parameter exists. This does **not** prove the caller supplied
  base power or complete weapon-upgrade removal from the game, menus, AI,
  forecasts, payment, display, or saved state.

### Prepared input domain

| Field | Inclusive range |
| --- | --- |
| pilot_attack_scaled, weapon_base_power | 0..2550 |
| weapon_terrain_percent, attack_terrain_percent, defense_terrain_percent | 0..100 |
| attack_morale, defense_morale | 0..200 |
| defense_value | 0..3060 |
| tile_damage_percent, tile_hit_percent | 0..100 |
| weapon_accuracy | 0..255 |
| attacker_accuracy | 0..510 |
| defender_evasion | 0..765 |
| size_percent | 0..140 |

All input fields use uint32_t so narrow-field overflow cannot silently wrap
inside the API. The boundary caller must validate conversions from wider or
signed external representations. For example, PS1's observed 120% joint
terrain value is rejected rather than silently treated as an SFC percentage.

### Formula, including truncation points

All division below is integer floor division on nonnegative operands:

1. `weapon = base_power * weapon_terrain / 100`
2. `attack = (pilot_attack_scaled + weapon) * attack_morale * attack_terrain`
3. `defense = defense_value * defense_morale * defense_terrain`
4. `damage = (max(0, attack - defense) / 10000) * tile_damage / 100`
5. `hit = max(0, weapon_accuracy + attacker_accuracy - defender_evasion)`
6. `hit = hit * size / 100`, then `hit = hit * tile_hit / 100`
7. `hit_core = min(255, hit)`

The core result is bounded to damage 0..10200 and hit 0..255. Hit core is not
a percentage to display and is not a hit/miss result. Weapon terrain 0 removes
the weapon term, not the pilot term. A core damage of 0 is preserved here.

For SFC preparation, `pilot_attack_scaled = attack_byte * 10` and
`defense_value = armor_raw * 10 + min(piloting, limit) + min(reaction, limit)`.
Supplying unchanged PS1 effective armor or attack stats is not an SFC port.

### Explicit historical ordinary-final profile

The ordinary-final reference accepts core 0..10200 and current HP 0..65535.
It applies defense floor-half first. A miss returns zero and skips hit-only
stages. On a hit, the single doubled branch (critical OR heat) doubles once
and caps at 9999; otherwise no global 9999 cap is imposed. A hit's zero becomes
one, then damage is capped to current HP. Equality sets the lethal marker.
The returned flags are historical **SFC reference flags, not PS1 result flags**.

The result contains stages and the damage amount, not new HP. The caller must
not treat this as authority to alter HP, set PS1 flags, consume resources, or
commit a battle. Heat and natural critical must be resolved outside this API;
their PRNG sequence, draw ownership, and activation semantics are not tested.
Shield/special behavior must not be represented as a neutral profile.

Some observed edge behavior has not been adopted as product policy, especially
ordinary core10200 versus doubled9999, defense rounding order, and HP0 marker
behavior. This module retains observed behavior for regression. It neither
declares these bugs nor silently fixes them. Product decisions and expectations
must remain separate from historical-reference expectations.

## Verified fixture boundaries

| Documented input | Prepared values | Expected core |
| --- | --- | --- |
| Synthetic Amuro/Gundam/beam rifle L8 mirror | attack340, weapon550, defense240; factors/morale100; accuracy100+277-320 | damage650, hit57 |
| Documented enemy to GM space input | attack170, base350, attacker95%, defender value187 at90%, morale/tile100; accuracy130+221-252 | damage325, hit99 |
| Documented GM to enemy space input | attack160, base420, attacker90%, defender value173 at95%, morale/tile100; accuracy120+219-253 | damage357, hit86 |

The space weapon coefficients and size are 100 in both directions. These last
two are previously documented source-derived prepared inputs, not newly run
game observations. They have no known complete final-rule mapping; the tests
do not invent hit/critical/shield outcomes for them.

The documented narrow source associations are PS1 robot/pilot/weapon
211/170/784 to SFC 115/20/178, and PS1 224/322/825 to SFC 135/(161,169)/51.
SFC pilot161 and169 point to one ability record; campaign identity is not
selected. Only space semantic PS1 slot3 to SFC slot1 is established for these
fixtures. The exact SFC tile class remains nonunique; the documented same-label
candidates agree on damage/hit coefficients100/100. Existing level1..4 rows
are historical evidence; this module does not perform level lookup or growth.

## Tests and limitations

Run `sh run_tests.sh` using existing g++ (no download or installation). This
builds only the new code into `.build/`, then tests:

- `-O0 -g`
- `-O2 -DNDEBUG` (tests do not use disabled C/C++ assert)
- `-O1 -fsanitize=address,undefined`, with both checks configured to halt

LeakSanitizer alone is disabled in the last run because it reports that it
cannot operate under this executor's ptrace. AddressSanitizer and UBSan remain
enabled. Leak detection is not claimed. The library does not allocate memory.

Each configuration verifies:

- 18 saved SFC core CPU observation vectors plus the three documented inputs
  above; historical CPU execution is not repeated.
- 74 saved final observations projected onto explicit resolved inputs. This
  does not revalidate original PRNG/draw-count behavior.
- Rejection of three artificial raw-u16 final observations (32767/32768/65535)
  outside the supported prepared-core domain, plus all per-field max+1 and
  UINT32_MAX invalid values and unknown final profiles.
- 20,000 deterministic synthetic core cases against a separately expressed
  signed arithmetic oracle, repeated-call determinism, and output bounds.
- 652,864 resolved-final combinations: all core values0..10200, all eight
  hit/defend/doubled combinations, and eight HP boundaries. These are synthetic
  mathematical tests, not 652,864 game battles or complete state coverage.
- Error output remains unchanged. Input immutability is checked for core
  fixtures and is also enforced by the typed const API.

The saved goldens are the external numeric anchor; the second formula and
synthetic enumeration strengthen regression coverage but cannot establish
that the original game's every path is represented.

## Remaining integration decisions

1. All actor/weapon identity and mount mappings, initial-level policy, general
   growth, all terrain semantics, parts and machine-upgrade preparation.
2. Shield/spirits/special-status eligibility and full final-rule precedence.
3. Hit/critical RNG ownership, saveable state, and separation from animation
   draws; preview/AI must not consume battle RNG.
4. Single ownership of HP/resources/rewards and semantic-to-PS1 result flags;
   paired display/commit fields must not cause double application.
5. Weapon-upgrade effects in every consumer, purchase/payment/menu/display
   removal, forecast invalidation, and a preserved-save compatibility policy.
6. Shared preview/counter/AI results versus actual result producer; explicit
   unsupported-path behavior rather than silent mixed-rule fallback.
7. Product adoption or correction of the separately documented unusual edge
   cases; no unreviewed new balance rules.

This independent host interface does not resume, modify, or bypass stopped
standalone-live-stat-adapter/Redux/native observer experiments. No old memory
placement, observer, runtime harness, or game patch is invoked or linked.

## Sources

`source_provenance.json` pins source paths and Git blob identities. References:

- [SFC core model](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/sfc/sfc_rules.py), original prepared core $009D1E..$009E1A
- [Stored core observations](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/sfc/core-runtime/bsnes_results.json)
- [Pure observed model](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/integration/amuro-pure-fixture/pure_model.py)
- [Amuro fixture](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/integration/amuro-pure-fixture/fixture.py)
- [Stored final observations](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/integration/combat-boundary/sfc-final/final-runtime-results.json)
- [Documented space inputs](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/integration/combat-boundary/live-adapter/evidence.json)
- [Historical connection-design warning](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/integration/combat-port/connection-design/README.md)
- [Weapon-upgrade exclusion](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/integration/WEAPON_UPGRADE_EXCLUSION.md)
- [Product versus original behavior](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/requirements/RECONSTRUCTION_PRINCIPLES.md)
