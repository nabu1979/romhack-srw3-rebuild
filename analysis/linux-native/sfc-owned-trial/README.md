# SFC-owned fixed chosen-action native trial

This is an opt-in, one-exchange development profile, `sfc_owned_ps1_selected_actions_fixed_v1`. The owner explicitly chose to retain PS1's battle-by-battle manual counter choice. Both selected normal actions are resolved with the source-derived SFC hit/critical/final arithmetic. This does not implement SFC's four global counter-policy settings or weapon AI. No production seed, campaign-level profile or savestate format is selected here.

## Implementation

- `owned_trial.cpp` is a failure-atomic, guest-read-only admission and sequencing layer. It composes the existing growth/mech/prepared/core, resolution kernel, owned packet and exchange-state components. Cached historical core values are ignored; the source-derived actor values are used to rebuild both cores.
- `runtime_bridge.cpp` supplies the C ABI and opt-in input/backend checks. It can only set helper return v0 to zero, then publish a checked result flags halfword and s2 damage. The original generated stores write display/commit amounts and restore the original callee-save frame.
- `prepare_owned_source.py` verifies exact BOOT, two generated shards and dispatch identity and constructs additive private copies. See [source preparation](source-preparation.md). The original generated sources, normal build and dispatch are not edited by this script.

The first four semantic splice sites are 8009426C admission before guest SP changes, 8009461C and 80094D38 helper bypass after their original JAL/delay-slot/flush, and 80095194 publication before any PS1 result arithmetic. Publication goes to the same main-body 80095758 stores and epilogue. The overlapping alias's identical tail is verified but untouched. Two further lifecycle-only hooks bracket the original800957A8 commit: entry after its slice check, and its unique final return after register/SP restoration, latched return, delay slot and deferred flush. No host bridge calls a CPS guest function synchronously.

## Admission and ownership

The fixed domain is enemy map62/robot224/pilot322/weapon825/slot1 versus map7/robot211/pilot170/weapon784/slot2, levels4/2, morale100, HP800/900, EN91/80, the documented positions/space mode, raw status exactly0000FFFF and linkFF, no parts/variant/mech upgrades, and the existing selected PS1 stages3/0. The original weapon selection stays PS1; SFC weapon base values do not inherit those PS1 stages.

Pointer inputs must be aligned canonical KSEG0 addresses wholly in 2 MiB RAM. Addresses are range-checked before subtraction; no mirror mask accepts an out-of-range pointer. Both raw actors, selected actions and resource rows, pointer roots, selected self-relative mount entries, descriptor pointers and map conditions are captured before any guest change. Runtime additionally compares the selected static PS1 records and entire three pointer tables to the hash-pinned UI BOOT. Both result records reject bit15 at admission because that bit survives the fixed caller prefix; lower historical bits are cleared/replaced by the original code and are checked as exact1/0 at publication. Original descriptor contents need not already be cleared at admission; the original caller owns their clearing and construction.

SFC source is size/SHA-256 checked before decoding. Capability `unit+7` must be00, weapon attributes0040/0120 are read at `weapon+0`, SFC status is explicitly0, enemy raw0100 and friendly raw0 use the documented first-scenario role/actor/level agreement. This is not a translation of PS1 FFFF to SFC FFFF. Working hit99/86 and natural-critical thresholds3/1 are checked through the composed source-derived arithmetic.

Both directions are resolved on a local RNG copy in order before admission. The doubled upper bound is computed through the finalizer and must be strictly below the opposing current HP for both sides. Both cached packets are stored together. Official RNG remains unchanged until publication0, which commits the complete pair's after-state once. Publication1 does not draw or commit again.

The token requires E0 → B0 → P0 → E1 → B1 → P1, exact caller and nested frame pointers, saved RA, descriptor/result pointer table, action arguments, linkFF, neutral prepared fields and exact pre-publication flags1/0. Every failed pure operation preserves its destination objects, guest RAM/GPR and authoritative RNG. An active runtime rejection terminates the dedicated trial with exit86. It never resumes PS1 arithmetic or mixes a fallback with a published SFC packet.

Prepared-field checks distinguish HP, maximum HP, EN, morale, weapon ID/power/selector, EN cost, source-byte and exception mismatches using field-name-only rejection reasons. Effective selected weapon `+0x39` is the static record's byte2 masked with0x3f (1/0), copied by800B8668; subsequent800B86CC..800B8714 halfword stores change only byte `+0x38`. It is not remaining ammunition. The actual selected GM ammunition remains independently guarded as8 in the raw resource row. The opposing effective machine's exception trait word is at `+0x1a4`, matching the existing core trial.

The original descriptor builders, result queues, animation, HP/EN/ammo commit and map return remain the owners of those effects. A published packet diagnostic is not a claim that animation or HP/resource commit has completed. No commit is added or made idempotent, and no HP is written by the bridge.

## Original commit lifetime

The six-site protocol advances stage7 (pair published) → stage8 (original commit entered) → stage9 (original normal tail reached). The last hook calls `owner::finish` once, retaining the committed RNG, binding and last ticket while clearing the owner's transaction. Stage9 is terminal, never stage0; another admission stays rejected and save/rewind remain blocked.

The commit proof binds the admitted ticket, caller SP/RA, the fixed VM89/05 script and dispatch tables, participant/action selection, captured roots/actor/result/primary-descriptor addresses, and S0..S7/FP. Entry requires raw HP still at the admitted endpoints and result flags/damage matching the sealed cached packets. Finish checks original restored registers and saved frame slots, actual latched return, V0=6001, unchanged RNG, result fields, positive HP after the opposite packet, neutral EN inputs, and both final map flag bits. It does not require animated descriptor HP or whole actor/resource records to remain unchanged. No optional ammunition endpoint assertion or extra consumer is added.

Intermediate CPS transfers and slice returns never finish the owner. An abandoned path remains active and blocked until another semantic hook can reject it; there is no observer or timeout. A tail rejection occurs after original guest effects and does not roll them back. The one completion line means original commit normal-tail completion, not outer VM/map return, exactly-once certification of every writer, or a safe whole-machine snapshot. See [commit lifecycle contract](commit-lifecycle-design.md).

## Runtime restrictions and fixtures

The bridge requires static native code, registered clean native ranges covering the caller, descriptor/result/commit functions, link reader, all26 functions in both effective builders' transitive static CPS-call closure, and six added caller/commit dependencies. The21 coalesced checked ranges are in `backend_ranges.hpp`; conditional builder paths remain conservatively included. The hit-and-survive7CEA4 path is included; kill-only95DAC is excluded by the guarded absence of result bit8. It requires no forced-interpreter overlap, precise-slice0, lockstep/replay0, recording0, render-pass0, DMA0, no active exception/cache isolation, no overlay-flush callback, and the exact normal `psx_write_half` callback. PGXP, COSIM and overlay-DLL builds are rejected at compile time.

A single host exclusion guard rejects callback/concurrent reentry. All failure-prone calculation and guest-address checks precede the flag store. The write uses the runtime store barrier and normal memory callback; no direct RAM mutation bypasses the runtime. The bridge changes no guest HI/LO, unrelated GPR, saved-frame or load/timing bookkeeping. Skipped helpers do not accrue invented guest cycles; this is not a cycle-equivalence claim.

On admission, existing title APIs block savestate load/save and rewind; pending state operations are cancelled by the existing runtime implementation. Every later hook verifies those blocks remain active. They stay blocked until this private process ends because there is no attached whole-runtime SFC owner serializer. Loading the authorized starting fixture before admission is allowed. Reentry after the single issued exchange is rejected. Ordinary campaign saving, active restore, soft reset, rewind and unrestricted subsequent battles are outside this trial.

Explicit environment configuration is required:

```
SRW_SFC_OWNED_TRIAL=fixture-v1
SRW_SFC_OWNED_ROM=/private/path/to/owned-original.sfc
SRW_SFC_OWNED_BOOT=/private/path/to/UI/BOOT
SRW_SFC_OWNED_RNG_FIXTURE=/private/path/to/explicit-160-byte-wire.rng
```

With the opt-in absent, all hooks return inactive without touching CPU/RAM or loading files. An invalid opt-in or missing/malformed input is a trial failure. After initialization the opt-in cannot be removed to obtain a fallback. The RNG input's SHA-256 is printed once and labelled `fixture-v1`. No default seed is invented. Parent-provided synthetic fixtures in `../sfc-owned-fixtures` cover ordinary hits, both critical, and both miss. Their expected results are325/357,650/714 and0/0 respectively. Those are test expectations, not embedded replacement damage values.

Only a short fixture-identification line, two publication-result lines, one original-commit completion line, or an explicit rejection line is printed to stdout. There is no observer stream, callback logger or Redux path.

## Verification and remaining boundary

Run `sh run_tests.sh` for the pure layer and source-preparation tests; `python3 test_runtime_bridge_mock.py` separately checks the actual C ABI bridge against stubbed runtime symbols.

Native O0/O2/ASan+UBSan pass the self-authored synthetic phase/admission tests, including all64 RNG pointers, normal/critical/miss, nonlethal bounds, two-direction local rejection, malformed pointers/stack, raw-snapshot field drift, unsupported actions, stale flags, reverse/duplicate publication and the other caller800974D8. Source-preparation tests verify exact insertion order, unchanged original stores, no invented cycle calls, same-body continuation and compile-time backend exclusions. The mock bridge confirms disabled full-CPU/RAM immutability and early fail-stop behavior; it does not exercise real live publication or callback reentry.

Real generated-shard compile, x86/ARM game execution, visible result agreement, exact actual resource-writer counts, map return and normal-build restoration are parent-owned validation stages. The files and pure tests in this directory alone do not prove those live outcomes. No game was executed and no original/private generated source was patched by the implementation worker.
