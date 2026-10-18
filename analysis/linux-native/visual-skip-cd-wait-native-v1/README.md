# Experimental CD retry prefix compression

Private-use source-bound implementation for the existing fixed GM/Dra-C SFC
and visual-wait-v3 combined binary. It compresses only repeated quiet CD retry
iterations while the current battle's visual scope is active. Other iterations
execute unchanged. Original GPU/CD/SPU commands, events and animation cleanup
are retained. This is not a general interpreter optimization or a claim of
complete animation-skip support.

## Source and lifetime contract

The pinned shard173 gets one call immediately after the original IRQ check on
the taken CD retry backedge. No original instruction, store, CPS return or branch
is removed. The full VSync/query and retry text are checked against private
BOOT-derived signatures; registration, dirty spans and warm instruction-cache
tags are checked. Original172, derived wait-v3 shard172, shard173, dispatcher,
timing/cache/memory/debug implementations and headers are hash pinned.

Only the exact native hook can submit observations. Every intervening IRQ
boundary checks a 19-edge path sequence, owner and safety; a different, unsafe
or reentrant boundary discards learning. Four full stable traversals after a
seed are required. All GPR/COP0 and timing/load-delay fields, fixed stack/global
witnesses and exact logical store/MMIO/IRQ deltas must recur. Only V1 and the
retry word follow the proven increment. The actual time quantum is learned.
Generic IRQ callbacks cannot apply a plan. Scope/reset boundaries clear it.

The old VSync wait uses a distinct detector and source site. Its shard172 stays
byte-identical to the frozen wait-v3 input. The new shard173 hook does not touch
SFC admission/publication, visual game notifications or HP/EN commit hooks.

## Preservation and refusal

The six-TU internal API in the sibling `visual-skip-cd-wait-v1` exposes pure
budget snapshots. The plan stops strictly before Timer1 count change, CD command
or read/IRQ publication, published mask-blind device service, sparse watchdog/
PC maintenance, the 1000th GPUSTAT poll and the IRQ maintenance threshold.
CD-DA playback/end, XA end, lid transitions, deferred data, queued commands,
warm routes and accelerated consumer hold refuse. SIO overdue shift/ACK/IRQ
states refuse. They are not assumed to appear in the cached device horizon.

Before the first mutation, the adapter rereads all source/memory/host tickets,
checks counts and overflow and requires exact observation equality. Thereafter
all commit halves are infallible under this emulation-thread contract. Logical
GPU/IRQ counters and the normal RAM counter store are committed; original
canonical cycle advance/MMIO sync/cycle advance preserves the end sync lag.
Device service retains its existing order. No event boundary is crossed and no
catch-up processing is dropped. A refusal has no guest/device side effects.

Unusual accessors, callbacks, replay/lockstep, precise execution, netplay,
exception/deferred switches, scaling, pending IRQ, generic VSync HLE, watched or
executable stack and nonstandard memory are rejected. An armed parity trace and
explicit debug captures/range observers reject through a read-only internal
getter. No debug command, guest-value log or probe is added. Always-on diagnostic
write/fingerprint histories can differ because fewer host helper calls occur;
the implementation does not synthesize those histories.

## Tests

`./run_tests.sh` runs source/roundtrip checks, fake-host coordinator tests,
read-only observer tests and compiled original-path recurrence at O0/O2/NDEBUG,
UBSan and ASan. ASan leak detection is disabled under the ptrace supervisor.
Only the original generated-C recurrence test excludes shift-UB instrumentation:
the untouched generator uses signed high-half shifts. Other undefined/address
checks remain enabled. Authored planner/adapter tests do not use that exclusion.

The original recurrence test privately extracts seven unmodified generated
functions, original slow load-timing/cache helpers and dispatcher-entry helper.
Synthetic RAM/MMIO preserves normal CPS returns and compiler cleanup guards.
It verifies a 151-cycle default-timing fixed point, all 32 cache fetches, 19 IRQ
boundaries, 5 stores and 3 MMIO reads, then compares full CPU and whole-RAM
endpoints against a 37-iteration closed recurrence. The three default MMIO
sync offsets are 25/29/42 and endpoint lag is 109. These are test results,
not hardcoded runtime assumptions. Device-event differential tests remain in
the sibling API package; the recurrence fixture itself uses quiet MMIO stubs.

## Prepare and O2 build

```
python public/visual-skip-cd-wait-native-v1/prepare_native.py \
 --source-root private/psxrecomp-visual-wait-v3 \
 --boot private/project/disc/SLPS_025.30 \
 --generated private/project/generated \
 --output-root private/visual-cd-wait-native-v1 --private-root private
python public/visual-skip-cd-wait-native-v1/build_o2.py \
 --prepared private/visual-cd-wait-native-v1 \
 --output private/visual-cd-wait-native-o2-v1a
```

Outputs must be new absent private directories. The build replaces 10 objects:
gpu, timers, psx_cycles, interrupts, cdrom, sio, load_accel, debug_server,
wait_runtime and shard173. It adds cd_wait_runtime and cd_wait_plan, reusing
450 original O2 objects for 462 linked objects. Prepared includes are first.
No existing shared header or CPU layout changes. The original fixed-SFC kernel
object remains pinned to its historical source snapshot; a later shared-kernel
change is not silently repinned. Old binaries, objects, source/header files,
original save and RNG fixture are checked before and after build/trial.

The only new output is one fixed five-count terminal line when the already
opt-in PSX_SRW_VISUAL_SCOPE_AUDIT=1 is set. Counts are backedges/admissible/
planned/applications/refused. They reveal no guest values or PCs and are not
CPU-time proportions. Native application and performance require separate
successful trial evidence; pure tests alone establish neither.
