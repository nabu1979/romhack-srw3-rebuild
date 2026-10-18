# Explicit synthetic RNG fixtures for a fixed native trial

These three 160-byte RNG states are authored test vectors, not extracted source
state, a real campaign seed, or a proposed production RNG initialization.
`prepare.py` writes a new private directory only; it refuses an existing output.
The independently written Python equations produce scalar expectations.
`check.cpp` decodes the wire and checks the actual C++ packet implementation
against all six expected damage/pointer pairs. Native optimized check passed.
The first compile used a wrong result field name and failed; corrected to the
component's `damage_result` before any execution.

- ordinary_hits: 325 / 357 damage, GM575 / enemy443 HP, pointer8.
- both_critical: 650 / 714 damage, GM250 / enemy86 HP, pointer8.
- both_miss: zero / zero damage, GM900 / enemy800 HP, pointer4.

These values describe the documented neutral, nonlethal fixed exchange only.
Actual native game integration must separately verify visible damage, critical
and miss behavior, next prompt/map return, and component acceptance. Test setup
and pure packet results are not game integration success.

`build_native_trial.py` is a private, isolated relink helper: reads the normal
Ninja compilation database, compiles two verified prepared shard copies and
new authored components, reuses other normal objects, and writes a separate
executable. It leaves original sources, objects and binary unchanged. Its
normal executable hash is checked before/after. This is a development helper,
not a user-facing PortMaster build/install process. The reused execution
manifest describes the base execution profile, not a claim of unchanged game
behavior. Actual source-preparation manifest must accompany the build record.

`run_native_trial.py` uses a fresh private save directory and a verified copy of
the existing development state7. Only standard savestate-load, button input,
screenshot and quit controls are used. It does not add a runtime observer or
collect guest registers/memory. No in-trial save/load is requested. The source
state remains unchanged. Review captured frames to decide acceptance; elapsed
capture duration or exit0 alone is not success.

## 2026-10-18 native game verification

The isolated x86-64 executable completed all three fixed exchange fixtures and
returned to the map and next enemy manual-response prompt. Ordinary hit packets
were325/357 with visible GM575/900; critical packets650/714 with both visible
GM250/900 and enemy86/800; miss packets0/0 with visible GM900/900 and enemy800/800.
Ordinary enemy443 is the expected result, not a clearly captured screen result.
Each process exited0 after a quit request; the debug response itself said busy,
so it is not counted as an acknowledged quit. See native-validation.json.

An earlier run stopped with exit86 before publication because two prepared-field
guards used incorrect PS1 field interpretations. Those were corrected against
the existing generated/static source and the feature was rebuilt; the failed
run remains preserved privately. Original normal executable and state7 hashes
remained unchanged. The later ARM critical test is recorded below.
Full campaign mapping, production RNG/save lifecycle, range/cost integration,
exact resource-writer counts and animation skip remain incomplete.

The same four-site trial also completed the critical fixture on AArch64 under
official Debian QEMU user mode: visible GM250/900, enemy86/800, then next enemy
response prompt with GM250/900 and EN80/80, process exit0. See arm-run-validation.json.
The first attempt failed before game execution on a mods symlink; preserving the
symlink and copying the normal mods directory into the private output allowed
startup. This is not physical handheld validation or unrestricted campaign support.

## Six-site original commit lifecycle

The next isolated revision adds guards at the normal commit entry and tail,
keeping the original stores, continuations and register behavior. All three
x86-64 fixtures completed their original commit tail exactly once, returned to
the next manual-response prompt, and exited0. See lifecycle-native-validation.json.
The single-use terminal state continues to block save/rewind and a second
exchange; this is not a campaign-ready feature. The ARM64 build of the same
revision is recorded in arm-lifecycle-build-validation.json; its separate
normal-hit runtime test completed the original commit tail exactly once, showed
enemy443/800 and GM575/900, returned to the next manual-response prompt, and
exited0. See arm-lifecycle-run-validation.json. Physical handheld validation
remains unperformed.
