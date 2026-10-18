# Wait decision companion v1

Separate experimental diagnostic layer over frozen wait-v1 and host admission-v1.
It does not change wait admission, loop compression, memory writes, cycle
advancement, deadline limits, audio finalization, or the title/game recipe.
The parent owns the next native test. No guest has been executed by this work.

The existing exact opt-in `PSX_SRW_VISUAL_SCOPE_AUDIT=1` adds one fixed-format
`[srw-visual-wait-decisions]` summary when an active host scope is released.
It contains only saturating counts of fixed implementation decisions. It never
prints a PC, input, RAM value, GPR, clock, token, address, timeout or native byte.
Counting is off without the exact opt-in. No per-boundary text output occurs.
The original `applications=N` line is retained unchanged.

## Scope of classification

Runtime counts distinguish arrival at either existing candidate edge, other
boundaries, safety/capability refusal, ordinary-stack/native/cache guards,
planner waiting, a ready plan, and final revalidation refusal. The `safe` refusal
also classifies an already-relevant host dirty-interpreter flag, without a new
guest read. That flag can stay set over a static-native call nested in the dirty
interpreter dispatcher; it must not be described as proof that the observed
instruction itself executed in the interpreter. Its refusal remains unchanged.

Planner counts classify the existing invalid/learning/pass-mismatch/deadline/
overflow decisions. `observe` accepts an optional output pointer to a host enum;
this does not change its state layout or accepted observations. Differential
fixtures compare every returned Plan with frozen wait-v1. The actual adapter
still obtains exactly the same guest snapshots and invokes every original
side-effectful accessor in the same short-circuit position.

## Source-derived duplicate-check candidate

The original native FD010 body checks interrupts with continuation FD058, then
CPS-returns. FD058 similarly checks continuation FD010. The original dispatcher
can perform its entry interrupt check at the same continuation before executing
another guest instruction. The ordinary fast-no-IRQ path with idle_skip=0 need
not update the old check-dedup bookkeeping, so those two checks can both reach
the new scoped wait seam. Frozen Planner treats a repeated inner observation as
an invalid second inner edge and resets learning. A repeated anchor can then
reset the pass again. A pure fixture reproduces applications=0 for this exact
sequence with unchanged old/new Plan outputs.

Static anchors: original generated shard172 FD010/FD058 edges, generated
dispatcher entry, runtime interrupts.c fast-none path and
psx_check_interrupts_dispatch_entry. This is a strong source-level candidate,
not an assertion about which branch caused the native square003 result. The
fixed counts distinguish it from safety/capability refusal before the planner.
No duplicate suppression or guard relaxation is part of this revision.

## Prepare and relink

```
python public/visual-skip-wait-admission-v1/prepare_wait_admission.py \
  --source-root private/psxrecomp-bullseye \
  --boot private/project/disc/SLPS_025.30 \
  --generated private/project/generated \
  --output-root private/psxrecomp-visual-wait-decisions-v1 --private-root private
```

All original and previous authored pins remain required. The output must be a
new separate private directory; `--overlay-only` is available for source tests.
Compared with the current host-admission/wait runtime, only these TUs change:

- runtime/src/wait_runtime.cpp
- runtime/src/wait_plan.cpp

Recompile both against the new runtime/include directory. New wait_decisions.h
and the changed observe declaration in wait_plan.h are private helper interfaces;
no CPUState/runtime shared layout or existing C ABI changes. No other current TU
includes wait_plan.h. Reuse main/interrupts/memory/psx_cycles and all game v3
objects unchanged. This is a diagnostic build and not a performance comparator.

## Validation

Run `sh public/visual-skip-wait-admission-v1/run_tests.sh`.
Tests compare old/new Plan fields over normal, invalid, changed and duplicated
sequences; run the actual adapter with fakehost services; verify exact-opt-in
fixed output vocabulary; check original usable conjunction order, guest read/
accessor sites and byte-identical mutation suffix; and enforce new-output/source
identity. O0, O2, NDEBUG, UBSAN and ASAN+UBSAN are tested. No test fabricates an
actual guest application or proves acceleration.
