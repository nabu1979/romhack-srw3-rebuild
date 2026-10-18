# Terminal host IRQ-check frequency and scope CPU cost

Private experimental companion over frozen wait-v3. It implements no speed
optimization and changes no guest instruction, event, GPU, CD or SPU processing.

## Measurement

Requires both exact environment values:

`PSX_SRW_VISUAL_SCOPE_AUDIT=1 PSX_SRW_VISUAL_IRQ_COST=1`

At quiet=true publication, read emulation-thread CPU time and copy the six
already-maintained host counters through `psx_interrupt_check_path_diag`. At
quiet=false entry, copy them again and read CPU time once more. There are exactly
two clock calls and two getter calls per measured interval, no per-IRQ additions.

The measured quiet interval includes initial output flushing and final SPU
catch-up/output flushing. It excludes pre-quiet SPU catch-up, post-quiet wait
summary formatting, host reanchoring and this companion's terminal formatting.
Other existing active-scope diagnostics remain part of measured CPU cost.

After the existing transition determines normal end or cancel, print exactly one
fixed line with valid, normal_end, cpu_ns, entry, fast_sr, fast_none, bookkeeping,
eval, delivered, clocks and errors. Cancellation, counter rewind, invalid clock
or repeated begin invalidates the result. An inactive/invalid lease produces no
new report. Opt-out does no counter or clock reads.

The getter copies host counts only. No PC, address, guest cycles, registers,
memory or controller values are accepted or printed. No old post-load probe,
guest sampler or global diagnostic flag is enabled. Existing counter meanings
come from `interrupts.c:1078..1092`; bookkeeping/eval/delivered overlap and must
not be added as partition members. Entry excludes paths returning before the
original counter increment, including the initial frozen-time guard.

## Tests and exact source preservation

Run `sh public/visual-skip-irq-cost-v1/run_tests.sh`.

O0/O2/UBSan cover normal end, cancellation, each counter rewind, clock failure,
backwards time, re-entry, inactive operations, exact opt-in, errno preservation,
thread-local isolation and recovery. The adapter checks exactly two clocks and
two counter reads. Output validation rejects extra fields. Patcher tests reverse
every insertion to the frozen original and verify all other outputs are identical.

Prepare a separate absent private directory:

```
python public/visual-skip-irq-cost-v1/prepare_cost.py \
 --source-root private/psxrecomp-bullseye \
 --boot private/project/disc/SLPS_025.30 \
 --generated private/project/generated \
 --output-root private/psxrecomp-visual-irq-cost-v1 --private-root private
```

Only existing main.cpp (through its host include) is changed; one new
visual_irq_cost.cpp is added. Two new private headers and a CMake source entry
are added. IRQ, cycles, memory, wait planner and every guest shard are unchanged.

## Isolated build and actual run

`private/build_visual_irq_cost_o2_v1.py` compiled main and the companion at O2,
linked450 objects with448 reused /1 replaced /1 added, and verified all old
source/object/binary/state hashes and unchanged existing headers before/after.

Binary: `private/visual-irq-cost-native-o2-v1/SRW3_UI_Native_Prototype`

SHA256: `6e878334a003d0bdc8eb6aa8ca2eb28aafe19e550e4467048e5cfa342634bb20`

The one ordinary Square run in `private/visual-irq-cost-square001` reported:

- valid1 / normal_end1 / clocks2 / errors0
- quiet-interval thread CPU6.811428894 seconds
- entry31,864,090; fast_none27,277,819; fast_sr0
- bookkeeping8,457; eval8,457; delivered4,223
- begin1 / normal_end1 / cancel0 and128499 wait applications
- observed presentation hold at seq1, normal release to2, later completed image3
- next counterattack prompt visually confirmed: GM HP564/900, EN80/80
- exit0 after one quit request, with no forced termination; original inputs intact

The quit transport reply was `emu busy or frozen`; only the process exit is
confirmed. Before/after-present images match the earlier v3 images exactly.
Audio uses SDL dummy, so audible cleanup remains untested.

Approximately85.6% of counted IRQ entries take the no-pending fast return. This
is a **frequency ratio, not a CPU proportion**. It makes duplicated fast-return
bookkeeping worth a source proof, but does not establish which calls are
duplicates or safe to remove. No such optimization is included. The application
count differs from previous runs, so the CPU interval is not a controlled speed
comparison or evidence of identical full internal execution.
