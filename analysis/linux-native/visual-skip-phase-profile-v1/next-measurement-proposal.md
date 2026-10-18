# Proposed next measurement: one main-only terminal summary

Proposal only. No new runtime implementation has been made.

Use the existing `psx_interrupt_check_path_diag()` getter in `interrupts.h:71`
and `interrupts.c:1084..1092` at scope begin/end. It copies six already-maintained
host cumulative counters: check entry, fast SR rejection, fast no-pending return,
mid/slow bookkeeping, delivery evaluation, and delivered IRQ count.

Take only two emulation-thread CPU timestamps, one at each boundary. Print one
fixed terminal summary with the six differences, total CPU ns and validity.
Do not enable post_load_probe, g_plp_cycle_diag, a PC sampler, or any old observer.
Do not add counters or clocks at every IRQ call. A new explicit opt-in must gate
only this report. Counter rewind / invalid clock / non-normal scope termination
must invalidate the result rather than produce an unsigned delta.

## Source-backed question

The ordinary no-pending fast path in `interrupts.c:1254..1280` updates the
last-check cache only when generic idle-skip is enabled. The following CPS
dispatcher-entry check (`interrupts.c:2239..2248`) consults that cache before
calling the original IRQ checker again. Source analysis already proved repeated
same-cycle checks on the dedicated native wait edges; it does not establish that
all unrelated edges are duplicates or safe to remove.

The six counters would distinguish heavy fast-return bookkeeping from frequent
real evaluation/delivery across the *whole* scope at essentially no hot-path
measurement cost. They cannot prove CPU cost or directly identify duplicate calls.
If fast returns are infrequent, stop this line of optimization. If frequent, first
prove a narrowly scoped cache/dedup change preserves original periodic maintenance,
device/service state, IRQ checks, resume ownership, re-entry, and all existing
guards. Then compare a single isolated change with the same ordinary feature
test. No check is removed merely because its call count is large.

This targets removable host redundancy. The remainder may still be legitimate
guest computation/rendering and must not be discarded to improve a timing number.
