# Source-bound native VSync wait v2

Experimental fixed-battle optimization. Frozen wait-v1, wait decision companion
v1, host v4, and game admission-v3 remain unchanged. No guest execution was
performed by this implementation task; the parent owns native validation.

## Why v1 could not learn

The completed fixed-battle decision trial reached both candidate boundaries but
all candidates were unsafe before the planner. Almost all refusals had the
host dirty-interpreter flag set. Original dirty_ram_dispatch sets that flag over
its entire nested call tree, including its call to psx_dispatch_game_compiled
and ordinary static-native callees. It does not by itself identify the execution
backend of the instruction at a native edge.

A separate source issue is duplicate interrupt checks: the native CPS edge and
the dispatcher entry can both check the same continuation without another guest
instruction. The v1 detector treats those duplicates as a broken whole loop.

## Strong, narrow origin proof

The prepared original generated shard172 changes only two host IRQ calls:

- after the original FD028 branch and its delay slot, continuation FD058;
- after the original FD068 branch and its delay slot, continuation FD010.

The original cycle flush, every guest instruction, branch, delay slot, native
validity guard, CPS PC assignment and return remain intact. The two original
host calls are replaced by a dedicated entry with the identical resume-PC
wrapper behavior. Removing those two replacements and the single declaration
include restores the original shard byte for byte. The base patcher pins its
original hash and the BOOT/instruction signature before creating any output.

The new entry calls the unchanged original IRQ core with a local native-origin
argument. Ordinary psx_check_interrupts and all original at/dispatcher wrappers
pass zero, including nested invocations. No global permit, counter or TLS scope
can leak authority through a return, exception or longjmp. An unrecognized PC,
nonzero pending batch, or live local-charge pointer cannot acquire origin.
The original IRQ core still performs its existing flush, safety handling,
interrupts, host maintenance and return behavior in the same order.

Only a valid dedicated native-origin candidate may enter Planner or apply a
plan. The dirty-wrapper flag is allowed solely for this source-proven native
call or for checking an immediately preceding identical native observation.
Precise execution, dirty-safe interpreter pump PC, exceptions, pending hardware
and software interrupts, deferred switch, replay, netplay, dirty/native text,
cache state, overlay callback, custom memory hooks and all other v1 restrictions
remain excluded. The wrapper flag itself is never cleared or rewritten.

## Generic boundary behavior

Every active generic boundary remains a safety check. It can never learn a loop,
produce a Plan, write the timeout, or advance time. Only a candidate exactly
identical to the immediately preceding trusted native Observation preserves
learning without doing anything. Equality requires the same CPUState owner and covers scope, conditions, PC, cycle,
store/MMIO counts, timeout address/value, VSync value, every snapshotted GPR,
HI/LO, all 33 load-absorption slots and selectors, load fudge, arithmetic
completion timestamps and the conservative event distance. Safety, source,
cache and ordinary-memory checks are repeated before equality.

A different PC, unsafe boundary, changed field, missing preceding native proof,
restore/reset or scope boundary clears both the proof and Planner. This is not
an exception for a generic execution path. After an application the cycle and
store/timeout state have changed, so a following generic check cannot reapply
and normally just clears evidence. The old Planner algorithm itself is reused
byte for byte from the diagnostic companion.

## Preserved event and audio behavior

The nearest mask-blind device/service deadline and strict-before limit are
unchanged. Revalidation and the final original word-accessor write, equivalent
store-count update, cycle advancement and applications count are byte-identical
to the previous adapter. No SPU/CD finalization or output-resume path changes.
Host diagnostic instruction/write histories remain outside architectural
identity, as documented in wait-v1; no fictitious history is created.

The existing exact test opt-in adds only four fixed decision counters:
native_edge, untrusted, duplicate, duplicate_changed. No PC, input, guest value,
clock or token is printed. These diagnostics make this build unsuitable as the
sole clean performance comparator.

## Prepare and three-object relink

```
python public/visual-skip-wait-v2/prepare_wait.py \
  --source-root private/psxrecomp-bullseye \
  --boot private/project/disc/SLPS_025.30 \
  --generated private/project/generated \
  --output-root private/psxrecomp-visual-wait-v2 --private-root private
```

Use a new absent output directory. The emitted changed translation units are:

1. runtime/src/interrupts.c
2. runtime/src/wait_runtime.cpp
3. generated/SLPS_025.30_full_172.c

Recompile these against the new runtime/include directory. The changed
wait_runtime.h declares the dedicated wrapper and the internal four-argument
note function. Existing main includes it only for unchanged boundary/reset
functions; no existing shared layout, public IRQ ABI or CPUState changes.
The wait_plan.cpp object from wait decision companion v1 is byte-identical and
reusable. Reuse all other runtime, host, game admission-v3, coordinator and game
shard objects. Keep the prior native binary and original shard172 unchanged.

## Validation and remaining acceptance

`sh public/visual-skip-wait-v2/run_tests.sh` checks the actual adapter with a fake
host, including native execution inside a dirty wrapper plus duplicate checks,
generic-only and invalid-origin refusal, unsafe/changed duplicates, restore,
all captured state fields and no double application. The dedicated wrapper is
compiled as C and tested for normal/nested calls, wrong PC, pending charges and
longjmp. Source tests restore the complete original IRQ body and shard, verify
exact changed-output sets and the unchanged mutation/read sites, and reject
unapproved inputs or output reuse. O0, O2, NDEBUG, UBSAN and ASAN+UBSAN pass.

These tests prove neither actual guest applications nor acceleration. The next
fixed-battle test still requires begin1/normal_end1/cancel0, applications>0,
held/resumed composed presentation, the expected original result/next prompt,
and a bounded host CPU/wall comparison. The loaded animation's complete unknown
input-wait coverage remains a separate production requirement documented by the
game admission-v3 experiment.

## First native result (2026-10-18)

The fixed x86-64 run now completed begin1/normal_end1/cancel0 with 136,356
compression applications and exit0. The complete 640x480 composed images
before omission and after restoration each match the diagnostic baseline
pixel for pixel. The later counter-prompt statistics also match.

Observed active time was roughly 8.02 seconds (7.95 child CPU seconds), versus
14.03 seconds (14.03 CPU seconds) in the diagnostic baseline. One-second polling,
concurrent builds/QEMU, and diagnostic overhead prevent treating this as a
controlled performance result. Eight seconds is still an incomplete omission
experience. Audible output was not captured with the dummy audio driver; full
architectural equivalence and broad battle coverage are not established.
See native-validation.json for identities and counters.

A subsequent sequential comparison disabled both scope audit and CPU profiling.
The same normal one-frame Square was followed by a composed screenshot request
seven seconds later, after the known admission delay. Both requests were
observed pending until restoration. The remaining interval was 12.637 seconds
for the diagnostic-baseline binary with diagnostics off and 5.924 seconds for
v2 (CPU 12.79 and 6.00 seconds); complete pre/post images were equal. This is
one remaining-interval comparison, not full animation duration or handheld
performance. Earlier requests at one second were premature and are explicitly
excluded. See clean-timing-validation.json and clean-timing-exclusions.json.
