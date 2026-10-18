# PS1 resolved outcomes → SFC ordinary-final adapter

This new, self-authored C++17 module is a **pure value adapter** for the
explicit hybrid profile `ps1_resolved_sfc_ordinary_v1`. PS1 has already resolved
hit and natural critical; the existing SFC reference finalizer owns the ordinary
damage arithmetic. This is not full SFC battle resolution or runtime integration.

No game program, saved observer, Redux experiment, game hook, emulator, or
private game input is executed or loaded by this module or its tests. The
adapter has no RAM/CPU-state interface, address handling, I/O, allocation, RNG,
HP/resource commit, save writer, or presentation behavior. Its implementation
depends only on [the existing SFC finalizer](../sfc-core/sfc_core.hpp).

## Reviewed boundary

The contract is [final-integration-plan.md §2](../final-integration-plan.md).
Source pointers and local dependency hashes are in `source_provenance.json`.
Only synthetic scalar fixtures are added here. No new dynamic game evidence
is claimed.

Namespace: `srw3::sfc_final_adapter`.

`Error evaluate(const Input&, Result&) noexcept`:

1. Validates every field before calling the finalizer.
2. Calls `sfc_reference::evaluate_resolved_ordinary` exactly once for a valid
   input, including a miss whose core was not produced.
3. Returns semantic PS1 result values and separately named diagnostic stages.
4. Leaves every output field unchanged on every rejection, including failure
   returned by the arithmetic dependency. An error is never a zero-damage
   success or an implicit fallback to another ruleset.

All narrow external fields are represented as `uint32_t` so values beyond
their u8/u16 domains can be rejected before narrowing. A caller must validate
signed or wider external representations before converting them into this API.

## Input contract

| Input | Accepted domain |
| --- | --- |
| `profile` | `Profile::ps1_resolved_sfc_ordinary_v1` only |
| `neutral_evidence` | `NeutralEvidence::declared_neutral_fixture` only |
| `spirit_projection` | `SpiritProjection::ps1_unit_work_plus_8_heat_mercy_soul` only |
| `ps1_result_flags` | u16, with no bits outside `0x003f`; restrictions below |
| `ps1_action` | **Defender/opponent** action: weapon slots 0..17, FC defend, FD evade |
| `ps1_linked_index` | u8, FF only |
| `projected_spirit_bits` | Zero or heat bit 17 `0x00020000` |
| `unsupported_effects` | Zero only |
| `current_hp` | 0..65535, the resolved target's explicit current HP |
| `core_damage` | Optional 0..10200; required on a hit; validated if present on a miss |

The supported weapon-action range 0..17 is an intentionally narrow adapter
domain, not a claim about the complete game's maximum weapon-slot range.
FB, FE, FF and all other action bytes are rejected. The action is not the
attacker's selected weapon.

The spirit input is an explicit projection from PS1 `UNIT_WORK+8`, not that
entire raw word and not an SFC status word. The named projection schema covers
heat bit 17, mercy bit 22, and soul bit 27 (`0x08420000`). Only heat is supported;
mercy, soul, and every unknown bit are rejected. Known unsupported and unknown
bits share `Error::unsupported_spirit_bits` in this version. The adapter never
masks away a caller's unsupported bits to make them acceptable.

The neutral-evidence tag and `unsupported_effects=0` are **caller declarations
for a bounded synthetic fixture**, not independent proof that a live unit lacks
shield, barrier, absorption, evasion, skill, or status interactions. Constructing
these declarations correctly remains a separate extractor/eligibility contract.
In particular, a zero return from one historical special helper does not prove
future neutrality. The existing fixed enemy has shield eligibility, as explained
in the reviewed integration plan.

## Outcome and flag mapping

| PS1 field | Adapter meaning |
| --- | --- |
| flags bit 0 | Opaque context bit, preserved exactly |
| flags 2 | Already-resolved hit |
| flags 4 | Already-resolved natural critical; contradictory on a miss |
| flags 8 | Old provisional kill marker; discarded and recomputed |
| flags & 30 = 00 | Ordinary weapon actions 0..17 |
| flags & 30 = 20 | FC defend action; `defend=true` |
| flags & 30 = 30 | FD evade action; `defend=false` |
| flags & 30 = 10 | Unsupported, rejected |

All bit/mask values in this table are hexadecimal. Action/mode disagreements
are rejected. Evade mode does not halve damage or re-resolve the supplied hit.
Flags 40/80/100/200/400 and every higher unknown bit are rejected.

The adapter supplies `doubled = natural_critical || heat` to the existing
finalizer. Thus natural critical plus heat selects one doubled branch. It does
not compound them. `resolution_origin=ps1_resolved`, `hit`, `natural_critical`,
and `heat` remain separate output metadata; heat alone never fabricates PS1
natural-critical flag 4.

Output flags preserve context bit 0 and action mode, then rebuild hit 2,
natural-critical 4 and lethal 8 from their meanings. This is equivalent to
clearing old kill 8 and then setting it only when the new result is lethal.
The defender action byte is preserved unchanged. The implementation never
reads or copies `OrdinaryResult::sfc_reference_flags`; SFC miss 20, doubled 10,
defend 100 and lethal 8000 are not PS1 result flags.

## Arithmetic and missing core

There is no second final formula in the adapter. The linked finalizer retains
its observed ordinary behavior:

- Floor-half for defend before other damage steps
- Miss returns zero and nonlethal without hit-only stages
- Critical OR heat doubles once with a 9999 cap on that branch only
- Hit zero becomes one, then current HP caps damage
- Equality with current HP is lethal
- An ordinary, non-doubled core 10200 can remain 10200

These are historical reference semantics, including artificial HP 0 boundaries;
they do not authorize attacking dead units or settle broader product policy.

On a miss with no core, the adapter supplies an internal zero placeholder to
the existing finalizer. The public result explicitly says `core_present=false`,
`core_trace=omitted_on_miss`, and `after_defend=nullopt`. It never reports that
placeholder as a calculated core or defense-stage observation. Hit-only stages
are absent and zero. When the caller supplies a real core 0, `core_present=true`,
`core_trace=provided`, and `after_defend` contains a real zero. A missing core on
a hit is an error.

The diagnostic stages are value traces only. They are not authority to write
HP, publish a result record, debit a resource, or call a continuation.

## Synthetic difference fixtures

HP is 20000 unless listed. Every row is an explicitly constructed scalar test,
not a newly observed game battle.

| Input | Expected result |
| --- | --- |
| core 651, defend, natural critical | damage 650; defense rounds before doubling |
| core 651, natural critical + heat | damage 1302, one doubling |
| core 651, heat only | damage 1302, PS1 critical 4 remains clear |
| core 3, defend + critical | damage 2 |
| core 1, defend + critical | damage 1 |
| core 0, ordinary hit | damage 1 |
| core 10200, ordinary / doubled | damage 10200 / 9999 |
| core 650, HP 649 / 650 / 651 | damage 649 / 650 / 650; lethal true / true / false |
| core 0, hit, HP 0 | damage 0, lethal true |
| miss, absent core, HP 0, flags 1 | damage 0, nonlethal, flags 1, no core trace value |
| miss, absent core, old flags 9 | output flags 1; stale kill removed |
| core 1, hit, HP 100, old flags A | damage 1, flags 2; stale kill removed |
| core 201, FD evade mode 30, resolved hit | damage 201; mode 30 preserved |

## Reproduce tests

Run `sh run_tests.sh` with the already-installed C++17 `g++`. No installation
or network access is needed. Build outputs stay in ignored `.build/`.

The suite runs debug `-O0 -g`, optimized `-O2 -DNDEBUG`, and
`-O1 -fsanitize=address,undefined`. Tests use explicit checks, not disabled
`assert`. LeakSanitizer alone is disabled because this executor does not support
it under ptrace; ASan and UBSan remain enabled and halt on errors. Leak detection
is not claimed.

The real-finalizer test executable verifies:

- 21 named synthetic difference cases
- 48 missing-core miss combinations, their rejected hit counterparts, and
  their accepted explicit-zero hit counterparts
- All 65536 result flag words, with 36 accepted combinations when action is matched
- All 1024 combinations of u8 defender action and four action-mode values,
  with 20 accepted pairs
- All 256 linked-target bytes, accepting only FF
- All 32 individual spirit/effect bits, unknown tags, width overflow, every
  documented special rejection, and present-but-out-of-domain miss cores
- 1,468,944 synthetic combinations: every core 0..10200 × eight HP boundaries
  × three supported action modes × six valid hit/critical/heat states
- Complete input immutability and complete output-field equality on rejection

A second executable links a recording **test double**, not the real finalizer.
It proves exactly one dependency call, no dependency call for rejected inputs,
faithful input/stage delegation, no copying of deliberately poisoned SFC flags,
and unchanged output even if a failed dependency writes its private scratch
result. It is a boundary test, not additional arithmetic/game evidence.

`tests.log` and `validation.json` record verified results. Native tests cannot
establish game-path eligibility, runtime publication, CPS/alias coverage,
resource ownership, RNG equivalence, save semantics, or device performance.
The real-finalizer suite was also cross-compiled with ARM64 GCC 14
(`-O2 -DNDEBUG`) and ran it with Debian QEMU user-mode. All 14,892,088 checks
passed; see `aarch64-tests.log`. This validates target-ABI compilation and
synthetic execution under emulation, not physical-device performance or game
integration. The separate 43-check recording-double executable was not run
on ARM64; it passed all three native configurations.

## Remaining integration work

The adapter is deliberately not wired into BACC, a core return, an outer battle
producer, a result record, or a commit routine. No existing source outside this
new directory was changed for this task. Runtime work still needs the reviewed
miss-without-core path, eligibility of both exchange directions, stable binding
to the target/current HP, special-helper side-effect policy, overlapping
main/alias boundary coverage, atomic damage/flag publication, and single
ownership of HP/resources. Full SFC hit/critical RNG, seed/init, stream ownership,
and save/load support are separate unresolved work.
