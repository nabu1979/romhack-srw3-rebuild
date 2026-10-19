# PS1 original no-animation runtime binding, first integration

Authored local candidate. No new license grant. No game execution was performed
for this package. All writes were confined to this directory.

## Link

Compile `native_binding.cpp`, `native_source.cpp`, `native_bridge.cpp` with
`../ps1-native-input-v1/native_input.cpp` and
`../ps1-native-no-animation-v1/no_animation.cpp`. Include those directories,
`../ps1-native-route-recipe-v1`, and the existing runtime include directory.
There are no external-library dependencies. The only exported C callbacks are
`srw_native_skip_note`, `srw_native_skip_confirm`,
`srw_native_skip_player_confirm`, and `srw_native_skip_branch`.

The bridge obtains a **const** RAM/CPU view and existing host timeline serial.
It does not invoke guest read/write callbacks, run original guest functions,
change guest RAM/CPU/PC, begin an output scope, or suppress presentation. The
recipe alone interprets callback `1` as its documented local Circle OR or local
D0/02 predicate choice. Unsupported inputs return `0`.

## Ownership

- The six original decoder notifications authenticate completed P1 packets.
  Invalid completed packets also advance publication generation and disarm.
- Original VM dispatch/return notifications supply monotonic occurrences;
  logical notification sites never come from CPS `CPUState.pc`.
- The input adapter owns the complete actual release/press and original normal
  confirmation receipt. No receipt fields are fabricated by this bridge.
- The receipt's original base depth is retained: player 1, enemy 6. Original
  continuation from input confirmation to calculation keeps that prefix.
- Original 89/04 normal return precedes the one permitted D0/02 choice. Original
  F0 and 89/0A return, unchanged common continuation, 89/05 entry/tail/VM return
  are tracked. Result bytes are opaque and compared only where the pure branch
  API requires them; no new result interpreter is introduced.
- The actual original 05/06/07 push and 08 pop stack effects are checked at VM
  returns. Other ordinary calls must retain their complete dispatch VM stack.
  Native SP/RA/callee-saved restoration and paired occurrence are mandatory.
- Epoch changes discard receipts and start host root generation 1, so starting
  from an already loaded save does not require a future root-reset callback.
  Actual VM root-reset notifications replace ownership. Regression, overflow,
  malformed decode, reentry, source failure, and cancellation fail closed.
- **First-version boundary:** commit completion is not map/menu readiness.
  `Adapter::finish` is never called. The consumed input remains locked. A
  separately qualified original battle-script exit plus independently
  authenticated next prompt is required for subsequent-battle rearming.

## Source proof scope and cost

`make_source_pins.py` accepts only BOOT SHA-256
`2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319`.
It emits only addresses, lengths, and hashes, never original game byte arrays.

The finite current-build code envelope is 80054830..8011DC07 (824,280 bytes).
Four immutable spans (824,232 bytes) retain fixed SHA-256. Three 16-byte BIOS
caller windows each accept only original or source-derived OpenBIOS SHA-256;
see `OPENBIOS_VARIANTS.md`. First pinning waits for a known prompt-dispatch
candidate, rather than fixing an uninitialised cold-boot image. It is checked
once per epoch, and rechecked immediately before an
armed Square action and a pending original-branch choice. Other notifications
use the runtime dirty-span/native-range guard on the four immutable spans;
the 48 variant bytes are separately SHA-checked. The patched BIOS helpers are
not asserted to be native. A native/hash failure remains
invalid for that epoch. In particular, the runtime's mutable reference image
cannot alone authorize a local action after a reference blessing.

Small fixed checks on related notifications cover the opcode table, original
51/52/89/D0 subtable rows, and shared prompt/battle script. VM notifications
also check the current operand and live return-slot 256-byte original script
blocks. There is no 120-KB catch-all data/table hash: mutable data was not
silently classified as source. Full original subtable/constant semantics of
every common continuation are not newly reconstructed; continuation proof is
unchanged compiled native-handler identity and actual VM ownership, as required
by the parent contract. Ordinary result calculation remains the existing
original implementation, not a reconstructed substitute.

This is a conservative **current-input/build admission envelope**, not a
transitive semantic equivalence proof or evidence that every game scenario is
supported. It relies on the pinned, reversible notification recipe and the
existing native runtime's memory/dirty-guard implementation. If actual runtime
admission rejects, classify the failing source region before changing guards.
No runtime performance or all-scenario validation is claimed.

## Audit and tests

`PSX_SRW_NATIVE_SKIP_AUDIT=1` emits only fixed-label event counts at admission,
branch, commit, and first failure boundaries. No addresses, registers, RAM
values, result bytes, or timeline IDs are logged.

`sh run_tests.sh` passed O0, O2, NDEBUG, UBSan, and ASan (leak checking disabled
for the executor's ptrace environment), each with **1,276 checks**. Tests link
only authored pure modules, bridge and fake runtime symbols. They cover both
player/enemy input→original result→branch→common commit paths, negative ownership
cases, packet invalidation, stale epoch refusal, stack push/pop, no-write
invariants, SHA-256 known vectors, static original BOOT pin acceptance, source
mutation refusal, and C ABI default rejection. The private BOOT is read only
as static bytes and never executed or copied into a public artifact.
