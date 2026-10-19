# Partial HP-drain application: static follow-up

2026-10-19 UTC. Read-only source audit after the frozen same-binary three-trial
comparison in visual-skip-hp-drain-v1. The observed total was 20 added original
calls and one completed side; the planned 40/two-side expectation failed.
Neither the side nor a rejected predicate was logged. No runtime, original
source, gate, saved fixture or prior frozen document is changed here.

## Findings

1. The ordinary slot-5 caller remains the same across sides. The walker at
   68B0C assigns return 68B14; CC748 saves that RA and the slot pointer. Both
   pre-drain branches establish S0=80150000 and converge on CC7C4. CD43C saves
   and restores its callee-saved registers. CC7C4 assigns RA=CC7CC before the
   normal D0B98 call. No source-backed alternative caller constant was found.
   The generated dispatch table maps all D0B98 continuation entries, including
   its return block, to the same function. That source span is within the
   existing semantic native-image qualification.
2. FA/E6 does not yield merely because it returns through CPS. Outer FA at
   61A80 advances the instruction pointer by two and returns its consumer's
   V0. E6's common terminal at 6468C/64690 returns that pointer; neither sets
   task delay +25. The task loop at 60030/60038 immediately continues when
   delay is zero. F5 advances its pointer. FF at 61C0C actually retires the
   task, sets delay +25 to one and returns zero; 5C5F4 then stores primary
   zero. Therefore E6, F5 and FF execute within that ordinary task pass before
   slot 5, under the previously admitted task/IRQ ownership contract.
3. A successfully consumed pending start does not leave its ID as 8: original
   5C2BC writes the empty sentinel FF. Failed allocation does not execute E6.
   This is not evidence to remove the pending-start check.
4. Both retained prefixes establish counts 1/1. First-side D7 and E6 are
   separate acknowledged tasks; second-side D7 precedes E6 in the final task.
   The differing helper13 position does not explain a protected write under
   flags 3/2: its nonhealing branch returns without publishing. D7B60 clears
   queues/completion bytes and changes the phase; D8D34 clears other counters.
   No supported change to q244/q268, all-FF or task-retired admission follows.
5. The suspected restoration of opposite-side HP from 575 to 900 was not found
   in the inspected direct stores. The extra second-prefix 7C/00 is a palette
   operation: 5F84C destinations start at 8019C000 plus twice a bounded index,
   distinct from A428/D948. The inspected 70/06 path passes CE858 buffers based
   at 801B7E00 with A00 stride, also distinct from the normal descriptors.
   These identified copies do not justify a different display-HP constant.

## What remains unknown

The aggregate native result does not tell whether the first or second side
missed replay, whether its earliest completed queue step reached the new native
hook, or which exact current predicate rejected it. The negative searches and
specific destination bounds above are not a new complete proof that every
indirect resource writer preserves both display descriptors. Opposite-side HP
preservation therefore remains a qualification checked at runtime, not a value
inferred from this aggregate result.

No admission constant or safety guard is weakened. A possible next diagnostic
would classify only the already-computed first nonzero-queue predicate per
side, preserve the original short-circuit order, and emit a bounded terminal
host-category summary. No additional guest read, address/value logging, clock
or new execution has been performed by this package. Such a companion is
separate from this frozen audit and does not constitute an optimization.
