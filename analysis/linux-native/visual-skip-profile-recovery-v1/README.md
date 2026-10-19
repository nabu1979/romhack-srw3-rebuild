# PS1 fixed host-category CPU profile recovery v1

New additive composition, prepared on 2026-10-19. No additional license grant.
This package is private project work despite the existing `public/` directory
name. Original third-party notices in copied sources are preserved unchanged.
Nothing was published, pushed, or uploaded.

## Result and precise scope

The exact saved `visual-skip-cpu-profile-v1` source transformations and profiler
are applied to the current verified PS1-only wait-recovery composition. The old
four component source hashes and all original authored-profile hashes match.
Both original source pin tables are retained and checked. The saved files are
byte-for-byte verified against Git blobs at repository commit
`46a4de17cc1400cca7d75da91dd0191d1cf69164`.

This is not a reproduction of the missing historical coordinator. The recovered
wait-v2 recipe is verified and re-run in memory, including its original runtime,
BOOT, dispatch, shard, admission and authored dependency pins. Its 32 outputs
must exactly match `private/wait-recovery-v1-host-validation-02`. New coordinator
identities and the retained wait provenance are recorded separately in the new
manifest. No historical source pin was dropped or silently replaced.

The saved preparation module's pure patch functions are selected from its pinned
AST. Its historical top-level coordinator preparation is not invoked. A minimal
build-list anchor satisfies its old metadata transformation; that synthesized
runtime.cmake is not emitted or installed. The only supported build integration
is the new additive `profile-target.cmake`.

Prepared output: `private/profile-recovery-v1`, 39 files plus its manifest.
Only main.cpp and its host include differ from the 32-file baseline; seven
component/profiler files are added. All game, wait, admission and coordinator
sources remain byte-identical. Guest guards and bounded admission reads are
unchanged. No new guest reads, memory logging, addresses, input values, function
names, guest cycle traces, phase query, sampler or histogram are introduced.

The original phase-profile package and static review are retained as historical
reference only. That query's old underlying sampler also maintains address
histograms, so it is not part of this recovery. No phase request was made.

## Measurement contract

The old implementation remains unchanged: per-owning-thread exclusive CPU
intervals for GPU GP0, productive SPU catch-up, CD advance, host audio pump, and
the unclassified remainder; bounded counters for GPUSTAT and timer reads. The
stack holds at most 32 entries and counters saturate. Bad/stale/unwound brackets,
overflow and clock errors invalidate attribution. Other threads remain inactive.

The profile begins after quiet is enabled and ends before it is disabled. The
pre-existing begin/end/cancel acceptance counters remain separate. This uses
`CLOCK_THREAD_CPUTIME_ID`, not wall time, audio worker CPU, or GPU-worker CPU.
An unclassified interval does not establish VM or guest arithmetic cost.

Diagnostics default to OFF. Both environment variables must equal exactly `1`:

```
PSX_SRW_VISUAL_SCOPE_AUDIT=1
PSX_SRW_VISUAL_CPU_PROFILE=1
```

One fixed `[srw-visual-cpu]` summary is emitted at a completed accepted scope
boundary. No accepted scope produces no summary. There are two CPU-clock reads
per bracket, which can materially distort millions of cheap CD/GP0 calls. The
raw numbers and diagnostic elapsed time must not be reported as product speed.
Check validity, calls and clock counts before interpreting component proportions.
The saved historical overhead log is not a new calibration on this executor.

## Build integration, owned by the parent

No runtime or game build was executed by this work. No active target, source,
binary, save, input, or build directory was modified.

After the current output-only and wait recovery target fragments, set
`SRW_PROFILE_RECOVERY` to the absolute new overlay and include
`profile-target.cmake`. Keep `SRW_WAIT_RECOVERY` pointing to the verified wait
baseline. The fragment verifies 39 output hashes and original component hashes.

Replace exactly five translation units:

1. wait-recovery runtime/main.cpp
2. original runtime/src/gpu.c
3. original runtime/src/spu.c
4. original runtime/src/cdrom.c
5. original runtime/src/timers.c

Add one C++17 translation unit: runtime/visual_cpu_profile.cpp.
The target source count grows by one. Include new runtime/game directories
first. The old per-source compile definitions, options and flags are retained,
including main.cpp's existing renderer compile branch. Target libraries and
global settings do not change. All wait/game/coordinator objects can be reused.
Never link original and replacement versions of one source together.

## Host verification

```
sh public/visual-skip-profile-recovery-v1/run_host_tests.sh
```

Tests write only under `private/profile-recovery-v1/host-tests` and disable Python
bytecode writes. Seven source/safety/CMake tests pass under Python normal and
optimized modes. Unchanged saved core and C/C++ adapter tests pass under O0,
O2, NDEBUG, UBSan and ASan+UBSan: 58 core checks, 11 adapter-off checks and
28 adapter-on checks in each mode. Leak detection alone is disabled under the
supervisor. The nine opt-in value pairs, default-off silence, fixed output labels,
initial clock failure, thread isolation, actual host longjmp abandonment and
stale-ticket invalidation pass. Source reversal restores the exact original
component bodies and recovered main/host include. Synthetic CMake configuration
checks source count, definition/flag/include preservation and duplicate rejection.
No game/runtime objects are compiled by that synthetic configuration.

Results: `private/profile-recovery-v1/host-validation.json` and
`private/profile-recovery-v1/host-tests.log`.

To prepare a separate absent private output from the same pinned inputs:

```
python -B public/visual-skip-profile-recovery-v1/prepare.py --output "$PWD/private/NEW_PROFILE_OVERLAY"
```

Existing output, protected input overlap, symlink-resolved mismatches and paths
outside the private root fail before writes. No original file is rewritten.

## Still untested

Real runtime compilation/link, a current ordinary PS1 battle, accepted fresh
Square, begin1/end1/cancel0, wait applications, visible presentation hold/resume,
original HP/EN/ammo result, next menu, subsequent noncarry, rejected paths, audio
cleanup and physical input all remain parent-owned native acceptance. Old saved
native results and the current parent timing report are not reproduced here.


## Native recovery observation, 2026-10-19

After the host-only preparation above, the main writer linked the separate
profile candidate (SHA256
`0d29247804afc5e318baeb53d14606265a861d32554ffbc397bbb6dbb379f58f`).
The source count is468: five replacements and one profiler addition relative
to the verified467-TU wait candidate. It completed the fresh copied slot07
nonlethal enemy attack/counter, begin1/normal_end1/cancel0, and matched the same
next-menu status regions. No other game/build process ran during measurement.

`native-validation.json` records52.148s owning-thread CPU over52.689s observed
quiet wall interval. Exclusive classified times: GPU7.471s, SPU1.557s,
CD5.357s, audio0.395s, unclassified37.368s. All23,132,672 clock calls are
measurement overhead as well as observations; incomplete/errors are0.
This supports CPU work, not long process-wide sleep, as the principal activity
of this particular diagnostic run. It does not identify the unclassified
work, prove overlay fallback cost, or provide uninstrumented performance shares.
The unchanged audit-OFF candidate remains the performance comparison baseline.
