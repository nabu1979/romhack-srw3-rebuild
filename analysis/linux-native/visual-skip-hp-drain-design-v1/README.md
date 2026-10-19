# Fixed HP-display drain candidate

2026-10-19. Source review and synthetic tests only. This directory does not
change or run the runtime. The implementation is a separate revision.

The original, stackless D0B98 can be repeated only after its genuine CPS return,
selecting original caller JAL CC7C4 before the existing return-edge IRQ check.
This executes the original queue consumer, including its memory/cycle/IRQ sites,
without replaying scene rendering, text, timers, tasks or an entire frame.

The proposed fixed owner permits at most 20 additional calls per side, after
one normal call for the original 325/357 publication. Admission additionally
binds the current original caller frame, side/mode, all three completion bytes,
count fields, result remainder, task retirement and exact queue/display path.
Before any extra call, an unsupported ordinary occurrence keeps its original
continuation. After replay begins, an unexpected trajectory or owner is a
fail-stop; it never retries original animation or repairs a queue.

See audit.md for the full footprint, alternate descriptor selection, original
observer/IRQ/callback qualifications, and remaining runtime adapter obligations.
Shorter frame history is intentional. Full device time, effect-RNG history and
intermediate rendered-state equality are not claims of this candidate.

## Pure original-code differential

Run `python public/visual-skip-hp-drain-design-v1/run_pure.py` from the project.
The runner hashes the supplied private original shard and BOOT, verifies
instruction comments, extracts the untouched leaf to an ephemeral /tmp input,
and compiles it with an authored synthetic-memory harness. No generated game
code or game bytes are stored in this public directory.

Each O0, O2 and ASan+UBSan run checks:

- All 65,536 unsigned queue values against an independent recurrence for one
  original call, plus the side/alternate/heal/clamp/EN999 matrix, including overfull HP.
- Natural queue termination and endpoint arithmetic; original 325/357 each
  require 21 calls. All-u16 maxima are 40 for HP/attacker EN and 79 for receiver EN.
- 34 complete 2MiB memory comparisons after completed natural draining.
- 568 interruptions at individual original IRQ-check boundaries, resuming the
  original CPS target and comparing every RAM byte and every GPR after return.
- Two synthetic foreign-writer counterexamples, explaining why queue/refill
  and descriptor changes must not be accepted as equivalent.

Original loads/stores, timing-call sites, branch checks and return remain in the
extracted body. Timing hooks are fakes counting source operations, not a model
of real hardware events or CPU cycles. These tests do not prove runtime event
interleavings, pending-IRQ dispatch implementation or source ownership.
UBSan shift-base is disabled only because the unchanged generated C expresses
LUI with a signed left-shift literal; no generated expression is rewritten.

The scalar model is test-only and is not proposed as a replacement consumer.
The fixed descriptor endpoint examples are 900−325=575 and 800−357=443. No
new dynamic guest data was captured. Performance remains unmeasured.

Synthetic interrupted tests compare RAM/GPR only. They do not model runtime
load-delay/interlock/deferred-cycle state, actual IRQ device writes, or cleanup
attributes across a real runtime longjmp. The accumulated test hook hash is
not used as a sequence-equivalence assertion.
