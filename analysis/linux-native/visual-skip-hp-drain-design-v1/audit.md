# Original HP/EN drain: independent source audit

2026-10-19 UTC. Read-only audit of the existing generated source, prepared
semantic/voice-omission adapter and its source contracts. This authored note is
the only file written by this audit. No runtime or generated source was changed,
no guest was run, and no new logging, guest observation or media extraction was
performed. No game program body or asset bytes are included here.

## Finding

There is a narrow source-supported CPS replay boundary after a genuine completed
`800D0B98` drain. Selecting the existing caller JAL site `800CC7C4`, rather than
the normal continuation `800CC7CC`, can cause another fully charged original
drain while retaining the original stack, RA assignment, dispatcher, memory
operations and IRQ checks. This is substantially narrower than replaying the
whole scene callback or calling the guest synchronously from a host hook.

It is a change to presentation scheduling. It cannot establish identical guest
state/history, device time, random reseeding, audio envelopes or every rendered
frame. Its candidate correctness claim is the already-admitted fixed
ordinary-hit owner's publication endpoints, original waits/cleanup/commit and
normal continuation, with intermediate HP/EN presentation steps compressed.

No concrete protected-state writer was found in the existing admitted IRQ
callback closure that requires a new whole-BIOS proof. The current adapter's
fixed-origin callback, resource, task and normal-memory premises remain
necessary. The existing `srw_semantic_health()` check alone is insufficient:
it rechecks native/static/script/configuration identity, not current side,
publication state or drain occurrence ownership.

## 1. Complete direct memory footprint

Notation: `S = 80156CB8`, `P = 80151450`. Queue offsets below are decimal.

The leaf has 15 static load sites and 11 static store sites. Some sites are
mutually exclusive. Its addresses come from fixed literals and fixed offsets;
it does not dereference a guest-supplied descriptor or queue pointer.

| Item | Read | Write |
|---|---|---|
| Side/mode word P | Initial word at D0B9C, plus one branch-selected reread at D0BE4 or D0C2C | None |
| HP queue S+1904 | D0C58 and, when nonzero, D0C78 | Halfword at D0C84 |
| Selected result flags +0 | D0C88, when HP queue nonzero | None |
| Recipient display HP +14 | Damage path D0CC8; healing path D0CA0 | One of D0CBC/D0CC4/D0CE0/D0CE4 |
| Recipient maximum HP +16 | Healing path D0C9C only | None |
| Attacker EN queue S+1906 | D0CF0 and, when nonzero, D0D10 | Halfword at D0D1C |
| Attacker display EN +18 | D0D20, when its queue nonzero | D0D40 or D0D44, except sentinel 999 |
| Recipient EN queue S+1908 | D0D50 and, when nonzero, D0D70 | Halfword at D0D7C |
| Recipient display EN +18 | D0D80, when its queue nonzero | D0DA0 or D0DA4, except sentinel 999 |

There are no direct writes to result +2/+4, raw battle HP/EN, ammunition,
completion/count bytes, P, script operands, task records, signals, timers, scene
flags, GPU/SPU/CD registers, stack or callback tables. This classification is
about the original leaf's instructions; ordinary cycle/device/IRQ processing
can have its own admitted effects.

### Exact descriptor selection

Let left normal/alternate descriptors be `8015A428` / `801557C0`, and right
normal/alternate descriptors be `8015D948` / `80156278`.

| P bit 1 | Result flag record | Attacker EN descriptor | Recipient HP/EN descriptor |
|---|---|---|---|
| Clear | 8013C110 | Left: alternate when P&8, normal otherwise | Right: alternate when P&10, normal otherwise |
| Set | 8013C108 | Right: alternate when P&10, normal otherwise | Left: alternate when P&8, normal otherwise |

Masks 8 and 10 in this table are hexadecimal. Result selection and descriptor
selection are not governed by the same complete mask. The fixed candidate must
retain P&18 == 0; otherwise the drain can target alternate descriptors while
the D7/E6/E7 publishers still use their normal records. FA/FF operand 2 is a
concrete original writer of these alternate-selection bits and is excluded by
the existing normal-mode task graph.

For the fixed ordinary-RAM mapping these literal ranges, the result flags,
P and the three queue halfwords are disjoint. Runtime memory mapping/callback
substitution, malformed task/render/DMA pointers or an invalid stack can defeat
that statement outside the admitted profile. In particular, a new gate should
not assume the voice-omission gate's byte-writer check alone authenticates the
drain's halfword writer. Preserve or explicitly bind the original halfword
write path, ordinary RAM identity/size/mask, native source and unsupported-mode
refusals. Normal timed loads use the RAM fast path under the original non-record,
non-lockstep profile; do not replace them with host stores or untimed loads.

### Arithmetic and ordering

For each nonzero queue, the step is at least one. HP and attacker EN use the
queue shifted right by two; recipient EN uses the queue shifted right by three.
The queue is written first, then its associated descriptor is read/updated.
The order of the three channels is HP, attacker EN, recipient EN.

Damage clamps the recipient HP to zero. Healing, selected by result flag 0400,
adds and clamps to the descriptor maximum, using the original signed comparison
of the difference. EN queue consumption still occurs when display EN is the
999 sentinel, but the sentinel field is not overwritten. Ordinary EN damage
clamps to zero. A batch must execute these original cases, not substitute an
apparently equivalent generic subtraction.

Without interleaving/refill, a 16-bit HP or attacker-EN queue reaches zero in at
most 40 invocations; recipient EN takes at most 79. The fixed 325/357 HP amounts
each take 21 invocations. These are recurrence bounds, not charged-cycle or
performance bounds. After an already completed first drain, that fixed case
needs at most 20 additional calls per side; both EN costs are zero in the
admitted original-origin fixture.

## 2. Completed return and replay contract

The original function is a stackless leaf, 536 bytes, with no guest JAL/JALR,
no stack adjustment and no HI/LO write. Its only GPR destinations are v0/v1 and
a0/a1/a2/a3, registers 2 through 7. Its incoming ordinary dependencies are zero
register semantics, RA and the normal CPU/memory/timing context; it rebuilds
its descriptor and queue bases on every fresh entry. In particular, S0, GP,
SP, saved caller frame and RA must remain original.

The normal call sequence is:

1. CC748 has a 24-byte caller frame, saved RA at SP+20 and saved S0 at SP+16.
   It established S0=80150000 and tested S flag 0400 before reaching CC7C4.
   On the qualified ordinary slot-5 walker route, the saved RA is 80068B14,
   saved S0 is the slot cell 8015BD44, and the preserved S1 walker index is 5.
   These follow from 68AF0/68AF8/68B0C/68B14, not a saved-state observation.
2. CC7C4 executes its original JAL charge, assigns RA=CC7CC, runs its original
   delay slot/flush/IRQ check, and returns CPS PC D0B98 to the dispatcher.
3. D0B98 executes all its original blocks, loads and stores. Its single return
   block D0DA8 charges JR-RA, latches the target, executes the delay slot and
   flushes pending cycle charges before the return-edge IRQ check.
4. Normally the latched target is CC7CC. That continuation immediately issues
   the original call to CFAF8, assigning RA=CC7D4. It does not use the drain's
   v0 as a semantic result or inspect the old temporary argument registers.

The candidate seam may select CC7C4 only for this exact completed return,
with latched original RA CC7CC and a valid matching current owner. Select one
local target before the existing return-edge IRQ check and use that same target
for both the IRQ resume PC and final CPS PC. The check may suspend/long-jump;
do not recompute a conflicting target afterward, overwrite an escaped PC,
restore stale registers, or retain a global target for a different occurrence.

Reentering CC7C4 retains the original next JAL charge, delay slot and RA
assignment. Reentering the drain entry directly would need a separate charged
call-edge argument. Replaying CC748 would wrongly repeat render/text/timer and
other scene work. Replaying D0DA8 as if it were another drain would omit the
body. A plain C return from a sliced or interrupted block is not completion;
only this genuine return path qualifies.

The original compiler/runtime cycle machinery is part of the contract:
block slice admission, instruction fetch accounting, per-instruction interlock,
memory load charges, store barriers, block flush and IRQ dispatch remain. A
completed-call count cannot be used as a source-derived cycle/event horizon.
Generated source's optional precise slicing or dirty/native fallback must not
be mistaken for successful observation of the seam. Under the current owner
they are excluded or continue as original unaccelerated execution.

## 3. Interleavings and observers

### Ordinary frame work

The main-loop walker calls task slot 3 before scene slot 5. The normal D0B98
call is within scene slot 5. The leaf has no normal call to the walker, task
interpreter or VM. Replaying its return through CC7C4 therefore does not grant
another ordinary task/VM frame between drain calls. This is a property of the
retained ordinary route, not a global atomicity claim.

CFAF8 follows the completed batch once and observes the final display fields.
Its render primitive/output effects and the later CC748 text/timer tail still
occur once in that frame. Intermediate render values and opportunities to
advance text, tasks, timer and audio by entire frames are intentionally absent.
The existing visual-output suppression does not itself justify their omission;
the finite current script's separate dependency waits do.

The critical original wait is 70/3B at D895C. It tests only S+1543 and S+1904,
not EN queues, completion bytes or pending tasks. A zero HP queue can exist
before E6 has ever published. Never infer completed production from that wait
or from a zero queue. The current tape retains original task execution, F5/FF
retirement, VM69 acknowledgments, finite palette completion, genuine text FF,
61/09, helper9 retirement and original side/resource cleanup. A drain-only
batch must preserve those causal boundaries, including the second side's
distinct helper13 position. Do not make any of these waits return success.

Later same-side D7 calls are inert only while its completion byte is FF. 70/20
resets completion bytes, so the current no-late-publisher/task-retirement
contract is still essential. Pool compaction is not task retirement. Faster
HP completion must not be used to justify a previously uncertified late task,
pending record replacement or resource lifetime.

### IRQ, device and host work

Each original charged block and return check can run device maintenance and
IRQ work. The current installed adapter qualified the SDK IRQ/VBlank/DMA
targets, audio function table/hooks/resources, GPU queue/completion targets,
actual null-callback mark-ready BIOS events and no host frame hooks. Its
retained finite writers preserve those bindings. Those existing source-backed
premises can be reused; an unqualified entry-only table snapshot cannot.

The qualified GPU completion 696F4 writes timing/statistics under the admitted
GP binding and does not call the frame walker. The admitted audio/CD routes
change their ordinary state, not display publication queues. Normal DMA/GPU
buffer ownership must remain disjoint from queues/descriptors/scripts. Device
and audio histories still differ with the shortened presentation interval.

An arbitrary callback that drains/refills the queues or changes P/results in
the middle of a leaf is specifically unsafe. The leaf reads P more than once
and reads a nonzero queue again after computing its step. A reset between those
reads can make the halfword subtraction wrap; a side change can mix selectors;
a descriptor change between queue-store and descriptor-update can consume the
amount against a different state. Checks at the next completed return detect
some such damage too late. The admitted noninterference proof is required
across each call, not merely a post-call monotonicity check.

## 4. Minimum new qualification and stop behavior

The following are requirements for a proposed gate, not an implemented gate or
an assertion about current live values.

1. Require explicit feature opt-in and the same active installed semantic
   Square owner, battle/timeline, RAM and native source identity. Preserve
   existing single-use SFC ownership and save/rewind restrictions. An ordinary
   non-Square drain remains untouched.
2. Bind this genuine D0DA8 return to original RA CC7CC, original ordinary
   caller/stack/GP/S0 context, no exception/reentry/unsupported dispatch mode,
   and scene drain gate 0400. Require exactly the fixed side/mode/descriptor
   profile, including alternate bits 8/10 clear and flags 3/2.
3. Admit batch work only after the side's real publishers completed: count
   bytes 1/1; all three completion bytes FF; selected result remainder +4
   zero; pending attacker/recipient EN consumed; current queues bounded by
   their source-owned amounts. Preserve exact results +2 and ordinary pending
   fields. A current queue/display conservation relation is a useful additional
   check for the nonlethal 325/357 fixture.
4. Tie batching to the source-qualified task/VM phase and record ownership.
   Do not rerun the entry-only task allowlist unchanged during the battle:
   legitimate helper/palette/publisher tasks have since started. Use a
   source-derived phase relation or rely explicitly on the already-qualified
   immutable tape and finite writer closure, with new drain-boundary fields
   checked separately. Unknown publishers, replacements and relations refuse
   or stop according to whether this occurrence already owns mutations.
5. Bound completed repetitions and require the same side/owner/source binding
   on every proposed repetition. Stop replay on true queue zero. Never clear
   a queue, synthesize completion, modify pending amounts, alter the timer,
   or jump to side cleanup. If a count bound is exhausted with work remaining,
   do not call that success.
6. Any recognized same-timeline ownership failure after semantic script
   installation follows the existing fail-stop policy; it must not replay the
   original main or silently release an inconsistent scope. A genuine new
   timeline discards old host replay ownership and must not restore old CPU or
   script data into the new timeline. Do not carry a selected target across an
   escaped original IRQ/restore path.

Before a batch starts, a merely unsupported but otherwise valid presentation
phase can take its untouched original continuation. This is different from
ignoring corruption of the already installed semantic owner. Once batching is
active, a partially progressed original queue is still genuine guest state;
an early return to normal scheduling needs an explicit policy and preserved
dependency proof, not a blanket animation-entry fallback.

## 5. Unsafe generalizations

- Treating all nonzero queues as HP with the same quarter-step recurrence.
- Assuming zero queue or 70/3B success proves any publication happened.
- Calling the drain before its preceding invocation truly returned.
- Repeating a whole callback, decrementing S+1543 directly, or skipping text,
  palette, task-retirement, resource or CD waits.
- Admitting P alternate modes because the normal publishers still appear valid.
- Reusing a different caller RA, an IRQ invocation, stale side token or restored
  timeline merely because the code address matches.
- Hiding IRQ/refill/range hazards behind a bounded loop or post-call check.
- Claiming composed-image equality, final HP equality, fewer frames or pure
  recurrence tests prove complete guest equivalence or audible correctness.

## 6. Sources and checked identities

Original generated source under `private/project/generated/`:

| File | SHA-256 |
|---|---|
| SLPS_025.30_full_122.c | 864c863127580188b567a2af8e802f887bbc04ddced9f8423c84e864de443002 |
| SLPS_025.30_full_155.c | 92b3bbd8b6f336c65af0d915e2833c1217d5de2624cddc3dcf36ab14aaa61502 |
| SLPS_025.30_full_156.c | 9ceb52d31f726d2eb72f96b6cf6d454dcdb23eebe9ed8a62ee53158de0f2e760 |
| SLPS_025.30_full_159.c | 02bbaf37161cbbe1838ca0661655376f8e45417784266018efc22f5321c0d4d1 |

Direct anchors: CC748/CC7C4/CC7CC/CC81C, CFAF8, D0B98..D0DAC,
D895C. Existing callable table/source correspondence is retained from the
loaded-script review. BOOT identity remains
`2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319`.

Current composition reads:

- `public/visual-skip-voice-omit-v1/voice_omit.inc`:
  `b3e66668f7de95be5e05a432356c4afc0ed18ad7dafec2e643da753ce77fbaf7`.
- Prepared v2 `runtime/semantic_runtime.cpp`:
  `b6dcb28be9a458e3a88ae780c871b78d28a41c59ccfb4328b3637f126b3b2d79`.
- Linked IRQ source, `private/visual-cd-wait-native-v1/runtime/src/interrupts.c`:
  `1ee2f517622c133065967f3deac4ccccb68395e8404e7671abb1a95a0ae40b23`.
- Admitted cycle header, `private/psxrecomp-visual-wait-admission-v1/runtime/include/psx_cyc.h`:
  `ce8622933e7321b7dadc945cc4a0c03a2232c8df18421aaee8be31a6c61f36b2`.

The source origins above were checked against the current voice-omission native
object map. Supporting authored contracts: loaded-script publication,
publication-writer index, callback closure/entry guards, in-place scheduler,
phase scheduler and visual-terminal fields; semantic-runtime callback
integration/re-audit and task-relation review; current tape assembler and
task-v2 guard. Historical synchronous-call limitations are not silently applied
to this distinct original CPS return-edge proposal.

This is source-design evidence only. Pure tests, a prepared seam, current
live admission, native behavioral acceptance and performance each remain
separate evidence with their own scope.
