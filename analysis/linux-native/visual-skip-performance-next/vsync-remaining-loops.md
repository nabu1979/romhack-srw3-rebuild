# Remaining VSync loops: static triage

Reviewed 2026-10-18 against the approved runtime and unmodified generated shard
`SLPS_025.30_full_172.c`. No new runtime observations were used. This is not an
implemented accelerator or a claim of measured cost.

## What the original code does

The BOOT constants at `80124418` and `8012441C` select GPUSTAT `1F801814` and
Timer1 counter `1F801110` respectively.

- `800FCE94..800FCEB0` takes two Timer1 samples, stores the first at `SP+16`, and
  retries if the samples differ.
- `800FCFAC..800FCFCC` likewise obtains two equal Timer1 samples, with the first
  stored at `80124420`.
- These are stable-sample loops, not a wait until a specified future counter.
- `800FCF7C..800FCF90` reads GPUSTAT and loops while
  `(S0 XOR GPUSTAT) AND 80000000` is zero. A complete repetition has one MMIO
  read, six guest instructions and no guest store; V0 is zero at its taken edge.
- This latter loop is conditional on saved GPUSTAT interlace bit22 and bit31 not
  having changed already. `gpu_vblank_tick()` changes the sampled bit31 state.
- The VSync(1) branch returns before the RAM-counter wait and this GPU wait.
  Initial GPUSTAT/Timer1 samples still occur. Consequently the existing total
  GPUSTAT/timer read counts do not reveal how often either loop actually retries.

The already implemented RAM timeout loop `800FD010/800FD058` remains the only
proven compressed loop. Its read-free, event-free recurrence cannot simply be
applied to these MMIO loops.

## Why a cycle-only GPU jump would be wrong

`gpu.c:3910..3946` increments `gpustat_poll_count` on every GPUSTAT read. At 1000 it
resets that count and initializes/checks the legacy poll-VBlank configuration.
When enabled, that path can toggle LCF and raise an interrupt. The count still
changes when the legacy behavior is disabled; it is saved/restored and included
in `gpu_pass_state_hash` (`gpu.c:8112..8157`). Dropping reads would change state.

The memory MMIO path additionally synchronizes devices and updates MMIO/shadow
bookkeeping (`memory.c:1035..1037,1333..1338`). Final synchronization timing and
pipeline/read-absorption effects need an exact model, not just a similar GPR
value. Diagnostic histories cannot be claimed byte-identical after batching.

A possible future design would use a separately pinned native-origin seam only
at the original taken backedge; prove the exact address/mask/result/timing/cache
state; bound work strictly before all hardware/service events and the next poll
threshold; maintain omitted poll/access counts through an owned helper; and run
the actual final iteration and read. Active tracing/special accessors would need
explicit exclusion or equivalence. There is no implementation here, and no proof
that this conditional interlace loop contributes materially to the fixed battle.

## Why Timer1 is not the next extension

With `PSX_ENABLE_BLOCK_CYCLES`, counter reads do not themselves increment the
timer. That does not make their values constant across elapsed guest time.
`timers_cycles_to_irq()` (`timers.c:234..268`) bounds armed target/overflow IRQs,
not every count change or unarmed reset-at-target transition. Even a mask-blind
use of that query is insufficient for a stable-read proof.

A safe model would require clock source, fractional phase, reset/target behavior,
the exact read timing and both stored sample values. Equal samples already exit
immediately, making this a poor first candidate for substantial wait reduction.
Mode-register reads would additionally clear flags, though these loops use the
counter register.

## Priority

Do not expand the working accelerator merely because total MMIO read counts are
large. First classify the remaining held interval using the fixed host-backend
aggregate reviewed in phase-profile-review.md, if the parent accepts that
bounded query. Prefer completed-command/upload timing if GP0 dominates. If the
compiled category dominates, the conditional GPU wait is only one candidate;
source evidence above must precede any implementation.
