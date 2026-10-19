# Context-group rejection: source audit after bounded classification

2026-10-19 UTC. This is read-only analysis after the frozen
visual-skip-hp-drain-classify-v1 trial. No extra diagnostic, guard change,
guest execution or capture was performed for this package.

## Result and evidence boundary

The trial recorded one first-nonzero opportunity in context and one accepted.
The underlying replay result remained 20 extra original calls / one completed
side. There is no source-backed exact failed member or identified side yet.
No alternate admission constant is justified. In particular display HP575
is after the rejected group and must not be changed on this evidence.

A first-opportunity category does not show every later failure: after an
initial decline the ordinary consumer may already have changed the queue
before subsequent qualification. Neither a later reason nor a raw value is
recorded. The bounded counts are not a complete guest trace.

## Caller and task closure revisited

The 68AF8 frame walker loads a callback from the current slot and links its
call to 68B14. CC748 saves RA and S0 in its 24-byte frame. Both paths to the
HP call establish S0=80150000. Its optional CD43C call saves and restores S0,
S1 and the other callee-saved registers. The slot-5 call links to CC7CC; the
original HP leaf is stackless and does not write those caller registers.
This supports the existing frame constants but does not prove that every
live invocation belongs to that frame or that IRQ/device state is identical.

The retained prefix does not add a hidden P-bit4 toggle. Helper12 advances a
text stage; helper2 is invoked unconditionally by the replacement tape after
E7 acknowledgment on each side. Its 70/13 handler toggles bit4 before its
scene-mode branch. The branch does not bypass that effect.

The final E6 publisher returns its original task operand. F5 signals without
introducing a task delay; real FF retires the task and returns zero before
the slot-3 task pass returns. Successful pending allocation writes its empty
ID sentinel. Task8 retirement is still a necessary admission condition.
Inspected resource-reload helpers preserve the task count and array base.
Slot3 registration at 5B144 and slot5 registration at CC534 have teardown
roots downstream of restored cleanup, outside both retained HP prefixes.
No legitimate side-specific alternative to those identities was found.

## Phase/scene exclusions retained

P bits 0x80/0x100 hold a two-bit path selector, not the simple side flag.
The reviewed writers are the result setup tail in 9426C, alternate 70/48,
and another control object's 7F/0B. The admitted retained prefix/helper2/
ordinary second reload does not contain these writers. Initial qualification
rejects nonzero 0x180; second-push qualification repeats that exclusion.
70/20 and the ordinary D8D0C reload preserve these selector bits.

Scene bit 0x100000 selects the alternate D4100 pipeline. It is not a generic
ordinary-text-progress flag. The explicit 70/44 setter is absent from the
retained graph. Normal CC274(0) initialization clears it; reviewed ordinary
D3DEC and 70/13, 70/1E, 70/1F do not set it. This gives no source justification
to admit that bit in the ordinary fixed profile.

These are conclusions within the existing qualified script/callback/alias
contract, not a proof against every possible indirect writer in the game.

## The support group includes runtime state

The linked memory.c is the wait-v2 source whose hash is recorded below. Its
plain-word query is nonmutating and rejects a foreign CPU status pointer,
cache isolation, host/DMA store depth, overlay-flush callback, invalid range/
alignment/RAM size, text-image overlap, watched pages or previously executed
pages. The six query results feed supported and therefore the context group.
host_unavailable=0 does not show whether those six queries succeeded.

All six constant addresses meet alignment/range bounds and occupy ordinary
RAM pages 0x157, 0x15A and 0x15D, beyond the pinned BOOT text end. That does
not establish their live watch/execute bits. Code-page watches and executed-
page bookkeeping are existing runtime state. We read their implementations,
not their live contents. The ordinary store path can clear prior execute
page evidence and can advance watched-page generations; those guards must
not be removed by assuming the addresses are always plain data.

## Disposition

The extra/absent helper2 hypothesis, delayed ordinary FF hypothesis, simple
second-reload count/base overwrite, and proposed HP575 reset were not supported
by the inspected sources. The remaining exact live context predicate is not
established. Keep the current fallback-before-replay and fail-stop-after-arming
contracts. No new runtime revision is justified by this source audit. Further measurement would need a separately agreed bounded plan;
none is added automatically.

source-validation.json records original source/body hashes, instruction-comment
matches against the unchanged private BOOT, and the relevant authored/runtime
input hashes. It contains no original game bytes or generated C body. Existing
frozen trial, partial-success=false and diagnostic packages remain unchanged.
