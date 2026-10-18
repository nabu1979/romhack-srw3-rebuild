# Bounded host component sampling, v2

Only the four fixed host sampling gaps change from frozen v1:
64 / 1024 / 4096 / 4096 becomes 256 / 4096 / 4096 / 16384.
The original five instrumented objects, C ABI, ticket/lifecycle/error handling,
4096-per-category cap and 32,770 total-clock bound are unchanged. This is a
measurement revision, not an optimization. No new guest data or observer path
is accessed, and no game, GPU/SPU/CD or guard work is removed.

## Fixed Square result

The same ordinary_hits one-frame Square trial completed with begin/end/cancel
1/1/0, held present sequence 1 then resumed sequence 2, original SFC publications
325/357 and one commit tail, next prompt GM 575/900 EN 80/80, and exit 0. Before,
after and completed images are byte-identical to sampling-v1. They also match
the earlier CD-wait-v2 trial. Relative to the immediately preceding unprofiled
CD-wait-v3 trial, stats/menu match while the animated map box differs.

| Fixed category | Calls | Selected/completed | Selected CPU ns | Maximum ns |
|---|---:|---:|---:|---:|
| sw_draw | 409,010 | 1,573 | 3,773,599 | 112,447 |
| fallback_route | 7,262,199 | 1,778 | 4,239,888 | 1,062,041 |
| mmio_sync | 2,866,639 | 701 | 637,548 | 28,152 |
| static_validation | 19,789,320 | 1,222 | 1,029,457 | 79,519 |

All category cap/incomplete/error counts are zero. Call counts exactly match
v1. There were 10,550 clock reads, below the unchanged 32,770 bound. Whole-scope
owner-thread CPU was 6.434516535 seconds. The external unchanged harness observed
6.547870395–6.548090798 seconds wall and 6.61 seconds aggregate process CPU.
These endpoints include all process threads and resumed presentation, use
50/100 ms detection polling and 10 ms CPU ticks, and are not exactly the internal
thread-only scope boundaries. No speed improvement or regression is established.

A separate 4096 empty-bracket calibration measured 530,760 ns total, about
129.6 ns per pair, maximum 20,641 ns, zero failures. These are raw host calibration
values. No floor is subtracted from samples. Clock cost, host bookkeeping,
cache effects and occasional long calls remain in selected-call durations.
A single sampled fallback call is about one quarter of that category's sample
sum, showing why a small collection of long calls can materially affect averages.

## Interpretation limit

This revision removes the prefix truncation seen in v1 and samples throughout
this completed scope, but does not establish an exclusive CPU partition.
`fallback_route` still includes native/overlay callees and an IRQ pump; it is
not interpreter-only time. `mmio_sync` includes nested device work. Fixed samples
are inclusive, rates differ, and output retains sums/maxima rather than a full
latency distribution. Do not sum them, estimate exact CPU shares, or interpret
large call counts as measured cost. A sampled average multiplied by all calls
would also multiply timing overhead and can be misleading for short guards.
The CPU bottleneck remains undetermined.

Next source-only investigation: inspect static_validation's existing clean-page
fast path and live generation/page invalidation contracts. Its 19.8 million
calls make it a candidate to inspect, not a measured dominant cost. Any proposed
change must preserve every live safety decision, including restore/DMA/overlay
writes, without skipping guards or converting them into periodic checks.
No such optimization is included in this revision. Performance conclusions
require a diagnostic-off, otherwise matched trial.

## Reproduction and preservation

From repository root:

```sh
python3 public/visual-skip-component-sampling-v2/prepare.py \
  --output private/visual-component-sampling-v2
public/visual-skip-component-sampling-v2/run_tests.sh
python3 public/visual-skip-component-sampling-v2/build_o2.py \
  --prepared private/visual-component-sampling-v2 \
  --output private/visual-component-sampling-native-o2-v2
python3 public/visual-skip-component-sampling-v2/run_trial.py \
  --binary private/visual-component-sampling-native-o2-v2/SRW3_UI_Native_Prototype \
  --run private/visual-component-sampling-v2-square001 --port 4554 --square
```

Preparation/build/run require new absent output paths. Tests use the prepared
private path above. The patcher verifies the entire frozen v1 authored manifest
and the original core header, applies one exact gap-line replacement, and proves
byte reversal. Three other core/adapter files are copied unchanged. The builder
replaces only component_sampling.cpp's object, reuses 462 objects, and links 463.
The core is included once inside that TU; its new header/source appear in the
actual dependency file. Existing five hooks and C ABI stay byte-identical.

Thirteen unchanged v1 pure suites pass against the new gaps under O0/O2/NDEBUG,
UBSan and ASan. Exact clock caps, abandoned/stale tickets, lifecycle and overflow
are retained. C ABI, errno, other-thread inactivity, opt-out zero clocks and
single fixed terminal-summary tests pass. ASan disables LeakSanitizer under this
environment's ptrace; leak checking is not claimed. All protected old binaries,
objects, sources and headers match after build and game execution.

New binary SHA:
127c13471e46612728e8343e1b387949a56947843b4dece3afc85fd5be1179c0

The original state and fixture remain unchanged. Only the existing normal-control
allowlist is used, with SDL dummy drivers and synthetic Square. Listening and
physical-button behavior are not validated. The quit request received busy/frozen
rather than a positive acknowledgement; the process then exited normally with
no forced termination. Game images/generated code stay private. v1 and all older
frozen packages remain unchanged.
