# Explicit SFC prepared-input builder

New self-authored C++17 arithmetic only. This module converts explicit typed,
neutral SFC values into the fourteen inputs of the sibling `sfc-core` module.
**No game integration yet.** No ID lookup, ROM parser, RAM access, game hook,
RNG, resource/HP/save writer, allocation, or file I/O exists in the library.
No historical project program is invoked or linked; tests link only these two
new self-authored C++ modules.

## Contract

`srw3::sfc_prepared_input::build_prepared_input(input, output) noexcept`
returns `BuildError::none` on success. Every rejection leaves output unchanged.
The caller must explicitly choose `Profile::observed_neutral_sfc_values` and
`TerrainResolution::explicit_sfc_coefficients`. Unknown tags are rejected,
including a zero-initialized input's unresolved tags.

Input types distinguish pilot values, machine values, weapon **base** values,
terrain coefficients, morale, and target size. There is no game ID, level,
weapon-stage, bonus increment, machine-upgrade-stage, or special-status input.
This does not choose an initial-level, growth, parts, or upgrade policy.

- Pilot attack/piloting/accuracy/reaction/intuition: 0..255 each.
- Machine armor_raw and limit: 0..255. They must already be resolved SFC values;
  armor is still in SFC raw tens scale, not PS1 effective armor.
- Morale: 0..200 for each actor.
- Weapon power_tens: explicit SFC record+5 scalar, 0..255. Its base power is
  power_tens×10. For power550, pass55; passing550 is rejected.
- Weapon accuracy_unsigned: 0..255, preserving the SFC unsigned convention.
- Five terrain factors: 0..100 each; explicitly resolved SFC coefficients.
- Target size: one of the documented coefficients80/100/120/140. A zero or an
  arbitrary percentage is rejected.

All integer fields use uint32_t so byte narrowing does not occur before local
validation. Callers still need checked conversion from wider/signed external
data. The explicit resolution tag is a caller declaration, **not proof of a
live map/terrain association**. Numerically valid but incorrectly identified
source values cannot be detected here. ID and terrain selection need a separate
verified adapter; do not turn an unknown terrain/status into neutral inputs.

## Observed neutral preparation

- pilot_attack_scaled = attacker.attack×10, with no limit cap on attack.
- weapon_base_power = weapon.power_tens×10, with no upgrade contribution.
- defense_value = defender.armor_raw×10 + min(defender.piloting,defender.limit)
  + min(defender.reaction,defender.limit).
- attacker_accuracy = min(attacker.accuracy,attacker.limit) + attacker.intuition.
- defender_evasion = min(defender.piloting,defender.limit)
  + min(defender.reaction,defender.limit) + defender.intuition.
- The explicitly supplied terrain/morale/size/weapon-accuracy values fill the
  other core fields without rank decoding, averaging, or clamping.

The historical preparation also has a concentration-like +50 flag with a255
cap. This builder implements only the explicitly neutral profile. It neither
implements that spirit nor decides how a PS1 status maps to it. Final outcome,
critical/heat, shield and other special modifiers remain outside this module.
Observed formulas are not an automatic adoption of disputed product behavior.

## Documented linked fixtures

All fourteen prepared fields are checked before passing them to `sfc-core`:

| Fixture | Damage core | Hit core |
| --- | ---: | ---: |
| Amuro/Gundam/beam rifle L8 synthetic mirror | 650 | 57 |
| Previously documented enemy→GM space input | 325 | 99 |
| Previously documented GM→enemy space input | 357 | 86 |

The last two use already documented source-derived values, not newly observed
game state. Their final hit/critical/shield result is still unresolved.
Names identify tests only; the implementation has no name/ID lookup table.

## Tests

Run `sh run_tests.sh` with the existing g++. It builds only the new modules in
`.build/`, at -O0, -O2/-DNDEBUG, and AddressSanitizer+UBSan. LeakSanitizer alone
is disabled because this executor cannot run it under ptrace. ASan and UBSan
halt on errors; leak validation is not claimed.

Each build checks the three named fixtures, all65536 stat/limit pairs for the
cap formulas, 10000 deterministic synthetic preparations, every field's limits
and overflow rejection, unsupported size/profile/terrain rejection, input
immutability, output atomicity, and linkage to the existing core.
These are mathematical tests, not natural-game coverage. ARM execution is not
tested. `validation.json` records counts, identities and exact file hashes.

## Sources and remaining work

- [SFC preparation §3](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/sfc/REPORT_ja.md): $009B18/$009BA7/$009C66, raw scales and separate limit caps.
- [Saved SFC coefficient evidence](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/sfc/evidence.json): size80/100/120/140.
- [Named Amuro fixture](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/integration/amuro-pure-fixture/fixture.py).
- [Documented space inputs](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/integration/combat-boundary/live-adapter/evidence.json).
- [Integration gates](../sfc-core/INTEGRATION_GATES.md): identity, live mappings, result ownership, RNG, resources, menus, upgrades and save/load.

Only saved text/numeric evidence is used. The old live adapter and Redux
experiments remain stopped; this new numeric builder does not execute them.
