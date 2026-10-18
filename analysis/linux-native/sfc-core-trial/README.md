# Fixed-exchange Linux core-only prototype

This is an opt-in implementation experiment for one copied episode1 state, not
a generally enabled battle-system port. PS1 hit/critical/RNG, shield and later
modifiers remain PS1 behavior. The source-derived SFC damage core alone is
substituted; no claim is made that SFC final results are integrated.

## Integration

The private AOT shard128 is backed up and given one C ABI call after the existing
8007BACC slice/yield check. The returned value replaces only gpr17/s1. All
original builders AND original arithmetic have run; original tail, s2 division
constant, epilogue, CPS return80095284, outer result writers and commit remain.
No guest code bytes, generated game C or original assets are included here.

runtime_bridge.cpp is disabled unless SRW_FIXED_CORE_TRIAL_ROM explicitly names
the owned SFC source. That input is size/SHA-256 checked, then decoded through
the new growth/mech/prepared/core components. Historical325/357 are not embedded
as implementation results. Live prepared morale is passed to the core.

trial_gate.cpp checks the fixed tuple, positions, current levels/morale, mode,
tile, raw status, no mech upgrades/parts/variant, original weapon stages, weapon
routing, raw/prepared HP/EN, descriptor EN, selected ammo and tail exceptions.
Only the documented two directions qualify. Prediction callers and rejected
profiles retain the original value. A rejection disqualifies this experiment;
it is not success with reduced coverage. The wrapper allows each direction once
per process and rejects subsequent matching actual calls. This is not general
session/restore lifetime handling.

## Backend and limits

The wrapper requires registered clean reference ranges for8007B598/8009510C/
800957A8/800B3E88, no forced interpreter overlap, precise-slice/lockstep disabled,
and no PGXP/COSIM build. The UI BOOT hash is checked externally before building/
running this privately fixed source. A function interpreted without entering
BACC could bypass the host call. Therefore both direction applications AND the
expected visible outcome are required for qualification. This is not a promise
of mixed-interpreter support. No feature is enabled in normal configuration.

The existing one-shot association diagnostic is removed. This implementation's
stderr reports only feature application/rejection, not a new guest observation
stream. No Redux/callback/breakpoint code is used.

## Evidence and release boundary

The earlier original-PS1 fixed diagnostic established the core-only ownership
path: analysis/sfc-ps1-rules/integration/gm-native-diagnostic/README.md.
Its old observer and media generator were read as documentation, not executed.
This Linux implementation must establish its own result. Visible HP agreement
does not independently prove helper neutrality or writer invocation counts.

The first build failed because C++ tokenized 0x37e+selector as a numeric literal.
Whitespace/U suffix fixed this own-code error; failed log is retained privately.
No game ran on that failed build. The SP upper bound was then corrected using
the actual nested frame sizes: caller801FF7C0−1F8−408=801FF1C0; the largest
checked stack offset is5D0. Host tests precede the runtime experiment.

## First native execution

The opt-in x86-64 experiment applied both directions once, with no rejection. Source-derived core325/357 led to visible GM575/900 and enemy443/800, EN80/91, then the next prompt retained GM575. Process exit0. Selected feature log and executable/state/image hashes are recorded. No full-state equivalence, helper-neutrality, ammo write count, or final SFC RNG claim is made. The earlier baseline visible values were GM564/enemy474.

## ARM64 execution and normal-build restoration

The same opt-in fixed exchange passed under Debian QEMU aarch64 user-mode: two directions applied once, core325/357, visible GM575/900 and enemy443/800, EN80/91, map return and next enemy prompt retaining GM575, exit0. The ARM pure guard also passed456 synthetic cases. This is instruction/ABI validation, not handheld speed/display/audio/controller acceptance. See aarch64-validation.json and tests/aarch64.log.

The normal generated source and both CMake files were restored byte-for-byte. Native normal runtime was rebuilt; its new hash differs because the runtime embeds build date/time, so byte identity is not claimed. Trial/association symbols were absent. ARM normal binary was restored from its verified baseline copy. Private trial binaries remain separate. See restoration.json.

The ARM quit request returned an emu-busy/frozen error response, followed by process exit0 observed by the harness. The exit is recorded separately from command acknowledgment; no quit retry was made.

## Reproducing the private source splice

prepare_trial_source.py checks the owned UI BOOT and this pinned generated shard, then creates a new private shard copy and a CMake component fragment. It never edits the original project. The fragment belongs after psx-runtime target creation; the generated shard copy is for a separate trial project. It is not a PortMaster installer and does not compile or execute anything. The output contains game-derived source and must remain private. The guarded source-copy preparation and wrong-input/existing-directory failures were checked; the freshly prepared copy has not independently been rebuilt. The earlier runtime results above belong to the actual trial builds, not this preparation check.
