# Scoped VSync wait compression v1

This is a separate experimental optimization for the already tested visual v6
game bridge and host v4 scope. It compresses only the pinned PsyQ wait loop while
that host scope is active. It does not enable global idle skipping, change game
script delays, remove instructions, or bypass the original HP/EN commit or tail.

## Contract

- The only accepted sequence is FD010 → FD058 → FD010. Four consecutive whole
  passes must have identical register/HI/LO/load-timing state, identical positive
  quantum, unchanged VSync count, exactly one stack-word decrement, one store,
  and no MMIO. Unknown or unsafe boundaries erase the evidence.
- Every application checks the registered native range and exact pinned original
  bytes FCFE8..FD080. The signature is generated privately from the pinned BOOT;
  this directory contains no game instruction-byte array or generated shard.
- Both hardware and software pending interrupts, exceptions, deferred switches,
  interpreter/precise execution, replay, netplay, self-check, time freeze,
  nonidentity cycle scaling, unpublished charges, cache isolation, overlay flush
  callbacks, and custom memory word accessors refuse compression.
- The stack must be aligned ordinary 2 MiB RAM above resident text, owned by the
  current CPU's SR binding, and neither an overlay-watched nor executable page.
  The instruction-cache fetches must already be warm or cache emulation disabled.
- The limit is the minimum of the mask-blind internal device distance (minus
  service lag) and the next service deadline. Compression ends strictly before
  that limit, preserves a positive timeout, and cannot invoke device service.
  The last real loop still performs exit/timeout judgment and IRQ delivery.
- The adapter calls the original RAM word accessor once with the final timeout,
  preserves the equivalent guest-store count, and advances exactly the measured
  whole-loop cycles. CPUState and its load-absorption pipeline are unchanged.
  The no-overlay-flush gate prevents that RAM write from adding cycle charges.
- Begin/end/cancel/restore reset host-only evidence. Audio finalization remains
  the unchanged v4 catch-up/drop/flush path. No optimization survives the lease.

Architectural state and event effects are the equivalence target. Existing host
debug write rings, fingerprints, card-capture history and instruction-entry
counts are not identical to executing every omitted iteration. They are not
fabricated or used as an equality oracle. This is not a diagnostic replay mode.
No new guest recording is added. With the existing explicit host-audit opt-in,
one `applications=N` line is emitted when the lease ends; N counts successful
host optimization applications and contains no PC, input, RAM, or cycle values.

## Prepare

```
python public/visual-skip-wait-v1/prepare_wait.py \
  --source-root private/psxrecomp-bullseye \
  --boot private/project/disc/SLPS_025.30 \
  --generated private/project/generated \
  --output-root private/psxrecomp-visual-wait-v1 \
  --private-root private
```

All identities and anchors are checked before output creation. Existing output,
in-place patching, and an output outside the chosen private directory are refused.
The original runtime and all previous visual revisions remain untouched.

## O2 relink delta

From the emitted runtime replace main.cpp, interrupts.c, psx_cycles.c, memory.c.
Add wait_plan.cpp and wait_runtime.cpp. The v6 title bridge, its five game shard
objects, debug_server.c, audio code, and coordinator object are unchanged from the
O2 v6/v4 build. No existing shared header layout or declaration is changed;
new declarations reside only in wait_runtime.h and wait_plan.h.

Run `sh public/visual-skip-wait-v1/run_tests.sh` for pure planner equivalence,
actual-adapter fakehost, deadline, memory-guard, source restoration and audit
format tests. The parent owns native compilation and the fixed-battle trial.
Required real acceptance: applications > 0, begin1/end1/cancel0, held composed
presentation followed by resume, same ordinary battle result, and measured host
CPU/wall interval. No performance result is established by the unit tests.
