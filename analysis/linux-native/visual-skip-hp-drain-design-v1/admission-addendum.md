# Drain admission source addendum

2026-10-19 UTC. Read-only verification requested after the independent audit.
This note records source evidence for proposed live gates and reviews the
original-leaf synthetic test's scope. It does not activate a native seam,
change game/runtime sources, or report new guest observations. The earlier
`audit.md` remains unchanged by this addendum.

## Confirmed phase and publication predicates

The established entry guard requires `(P & 0x19E) == 0`, where P is 80151450.
Original D716C toggles only bit 4 hexadecimal, with its P store at D7190.
The retained helper 2 executes that phase transition before the later D7/E6
publication. Therefore the first completed HP publication has relevant mask
value 4. Original first-side normal cleanup clears that bit and sets side bit
2 at D7D0C..D7D18. The second helper 2 toggles bit 4 again, giving relevant
mask value 6 for the second completed HP publication.

These are masked-value claims. The source does not justify requiring the
entire P word to equal 4 or 6: bit 0 and unrelated preserved fields were not
excluded by the installed entry gate. The proposed gate should preserve the
established normal-mode exclusions and check the correct phase, rather than
invent additional whole-word constants from an old fixture.

Both retained main prefixes execute 70/0E with 1/1 operands. D700C reads the
operand bytes and writes S+1913 and S+1914 at D7020 and D702C. The generated
literal-store inventory contains only those two writers at those decimal
offsets; the admitted task/alias closure remains necessary beyond literal
search. E6/E7 read the totals and update their separate completion bytes.
D7B60 resets the three queues and completion bytes at D7BF0..D7C0C, but does
not clear these total bytes. The next main executes its own count setup.

Accordingly, at a proposed replay boundary require the current 1/1 totals,
all three completion bytes FF, selected result remainder zero and consumed
pending EN. The retained SFC result +2 is 325 first and 357 second. A completed
drain alone does not prove any of these publisher predicates.

## ID8 retirement and pending-start exclusion

Outer task FF is original 61C0C. It calls 5EF44 for descendants, then 5EE90
for the current task. 5EEB0 and 5EEB4 write zero to primary +16 and secondary
+20. Its flag update at 5EF28 clears activation along with other selected
flags. FF then writes primary delay +25 to **1** at 61C2C and sets its return
value to zero at 61C30. The task executor's 5C5F4 writes that returned zero
back to primary +16 before the task pass returns.

Thus an HP publisher completed before scene slot 5 has inactive ID8 and
primary/secondary zero, under the original fixed task ownership. It need not
have every byte zero; requiring primary delay zero would contradict FF's
real endpoint. The record address is 8018201C + 8*40 = 8018215C.

No pending ID8 replacement follows from the retained tape's causal relation:

1. Every private publish/palette operation is clear signal 31, enqueue explicit
   ID8, then VM69 acknowledgment wait. The next ID8 enqueue is after that wait.
2. Slot 3 processes due pending starts before running task scripts. A successful
   5C288 start consumes its queue entry and installs its primary stream.
3. The final HP task executes its original E6, signal F5 and FF retirement in
   the same interpreter pass. There is no intervening ordinary VM callback.
4. Slot 5 runs afterward in that ordinary walker pass. The main cannot queue
   another ID8 between those slots. HP is the final private ID8 body per side.
5. Under the admitted allocation mode, retained dynamic starts select 32..63;
   fixed helper starts use their classified other IDs. The installed task
   contract excludes unrelated pending starts and descendants of private ID8.

A new live guard should still inspect all 32 pending entries' ID bytes at
T+520+16*i+1 and reject any ID8. Record-primary zero by itself never establishes
that the queue is empty. Do not apply the initial setup-only task allowlist
unchanged at this later phase, because original helper tasks have legitimately
started since initial admission.

## Display HP/EN origin and exact fixed trajectory

The actually linked `public/sfc-owned-trial/owned_trial.cpp` defines the fixed
actor order with HP 800/900, EN 91/80, and normal descriptors A428/D948.
Its raw snapshot checks robot HP/EN, and `prepared()` checks both generated
prepared actor buffers at offsets 16 hexadecimal (HP), 1A (maximum HP) and
18 (EN) before admitted publication. Those values are live qualifications,
not substitutions from the saved preconfirmation state.

Original source supplies the display mapping:

- 947B0/947C4 selects the descriptor table cell at index 8*i for the current
  actor and places it in the constructor's caller frame; 947D0 supplies the
  current prepared actor buffer.
- 94C70 obtains that descriptor in S2 at 94C78 and preserves the prepared
  actor pointer in S3 at 94C80.
- 94E0C to 94E14 copies prepared HP +16 hexadecimal to descriptor +14 decimal.
- 94E18 to 94E20 copies prepared maximum HP +1A to descriptor +16 decimal.
- 94E24 to 94E2C copies prepared EN +18 hexadecimal to descriptor +18 decimal.

Consequently A428 begins with HP/max 800/800 and EN91; D948 begins with
900/900 and EN80. Under the retained nonhealing result flags 3/2, zero EN
costs, exact source amounts and no other display-HP writer, the completed-call
trajectory checks are:

| Current side | Nonzero HP queue Q | Selected display HP | Other display HP |
|---|---|---|---|
| First, relevant P=4 | Source-bounded suffix of 325 | D948 HP = 575 + Q | A428 HP = 800 |
| Second, relevant P=6 | Source-bounded suffix of 357 | A428 HP = 443 + Q | D948 HP = 575 |

Both maximum HP fields and EN91/80 remain fixed in this narrow profile.
Current Q should match the exact original recurrence suffix once replay is
armed; a merely decreasing Q does not detect every unowned write. Initial
unsupported states can use the unchanged normal continuation before replay.
After arming, any owner, side, publication or trajectory mismatch needs the
reviewed fail-stop policy. A missed acceleration opportunity is not itself an
ownership failure, and it must not trigger a synthetic queue repair.

## Review of the original-leaf synthetic tests

The inspected `test_original.c` executes the unchanged privately supplied leaf
against synthetic 2 MiB RAM. Its ordinary comparisons cover every unsigned
16-bit queue input, the selected side/alternate/clamp/heal/sentinel combinations,
finite full-RAM differentials and preservation of registers outside 2..7.
The 568 interruption cases compare every GPR, HI/LO, return PC and all RAM
against that same leaf without the synthetic interruption. No false RAM/GPR
comparison was found in the inspected nonwriting escape mechanism.

The following limits must accompany those results:

- They test original continuation targets and the original leaf, not a proposed
  CC7C4 target selector, original caller JAL replay or live admission adapter.
- The fake IRQ hook writes only the resume PC and long-jumps; it does not model
  a guest handler, callback writes, scheduler context restoration or devices.
- The synthetic CPU structure has no load-delay, interlock or cycle-defer state.
  Full GPR/RAM equality therefore is not full CPU-state equality.
- The hooks count original cycle/IRQ/fetch sites. The accumulated sequence hash
  is not asserted or compared, and these counters are not real timing evidence.
- Long-jump bypasses the generated cleanup-attribute callback in the test;
  that callback is a counter hook, so runtime defer-depth restoration is untested.
- The initial inspected healing model used unsigned maximum-minus-HP, whereas
  the original compares that difference as signed. That issue was corrected
  before this addendum was frozen: the model now uses the signed difference,
  and the matrix includes HP65535 with maximum60000. The updated recorded
  O0/O2/sanitized results pass with 76,108 completed calls, 34 full-RAM finite
  drain comparisons and 568 interrupted RAM/GPR comparisons. The correction
  does not remove the synthetic IRQ/timing limits above.

Recommended independent adapter tests use the actual prepared selector and
caller JAL edge: ordinary decline remains unchanged; exact publication arms;
every replay executes one original body; queue zero ends replay; fixed bounds
hold; each guarded-field mutation after arming stops; selected IRQ/CPS target
stays consistent through synthetic escape. These remain host tests, not live
performance or behavior observations.

## Source anchors

Generated shards 118 (5C288/5C578), 119 (5EE90/5EF44), 120 (61C0C),
122 (ordinary walker), 136 (947B0..947D8), 137 (94C70/94E0C..94E2C),
155/156 (caller/drain), and 159 (D700C/D716C/D7B60).
Authored source: current `owned_trial.cpp`, `field_guard.cpp`, `tape.py`,
task-v2 guard, task-relation and publication contracts. The current native
object map confirms the named original owned-trial source is linked. This
addendum describes source preconditions, never claims current gate passage.
