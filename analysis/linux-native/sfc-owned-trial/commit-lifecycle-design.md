# Fixed SFC-owned trial: original commit lifetime

2026-10-18. Implementation contract from read-only inspection of the pinned UI
BOOT and generated AOT source. This document is authored material; it contains no
game code or extracted game-data table. It does not report a new game run.

## Scope and result

Add only a lifetime transition around the **existing, single** `800957A8` commit.
Do not change combat arithmetic, admission inputs, selected actions, resources,
animation, or guest commit ownership. The existing manual PS1 attack/counter
choice remains the explicit project exception.

- Existing stage 7: both SFC-owned packets have been published.
- New stage 8: the original commit has entered for this exchange.
- New stage 9: its normal return tail has been reached and the owner is finished.
- Stage 9 is terminal for this trial. Do not return the bridge to stage 0.
- Preserve `admit`'s single-use condition, including `last_ticket == 0` before the
  first admission. No second battle is enabled by this change.
- Keep savestate and rewind blocked through stages 8 and 9. There is no title RNG
  persistence or active-continuation restore in this implementation.
- Do not add a logger, observer, frame callback, guest call, or polling loop.
  Existing feature rejection reporting is sufficient.

The claimed milestone is **original commit normal-tail completion**, not outer
script completion, arrival at the next prompt, exactly-once certification of all
game writers, or permission to save the whole machine.

## Static route and source identity

The reviewed UI BOOT SHA-256 is
`2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319`.
The existing source-preparation hashes remain mandatory.

The route is indirect, not a direct generated `jal 800957A8`:

1. Main VM opcode table at `8011DC08`, index `89`, selects `800934F4`.
2. `800934F4` reads the subopcode at the pointer stored in `8013BF78`.
3. Its subopcode table is `80122760`; index 4 selects `8009426C`, and index 5
   selects `800957A8`. The respective table entries are `80122770` and
   `80122774`.
4. The subdispatcher uses an indirect call with return address `80093528`.
   Its own 0x18-byte frame saves the outer VM return address at SP+0x10.
5. On this fixed script route, the commit opcode is at `80011EEE`, its subopcode
   operand is `80011EEF`, and that operand is 05. The calculation opcode is at
   `80011E4F`, with operand 04 at `80011E50`.
6. The outer VM's handler-return continuation is `80069AF4`.

`800957A8` has a 0x208-byte frame, seven static CPS call occurrences to five
distinct targets, no indirect calls, no CPS split exit, and one normal `jr RA`.
The two-side loop finishes at `80095D1C..80095D2C`. The tail then:

- performs the original map-unit state writes at `80095D64` and `80095D74`;
- sets V0 to 6001 at `80095D6C`;
- restores RA, FP and S7..S0 at `80095D78..80095D9C`;
- restores SP by adding 0x208 at `80095DA0`;
- latches the `jr RA` target at `80095DA4`, executes the nop delay slot at
  `80095DA8`, flushes deferred cycles, checks interrupts, assigns the guest PC,
  and returns to the CPS dispatcher.

Private source references, for local review only:

- `private/project/generated/SLPS_025.30_full_136.c:23316..23515`:
  `800934F4` and continuation `80093528`.
- `private/project/generated/SLPS_025.30_full_137.c:10222..14253`:
  the complete `800957A8` body.
- The latter file at lines 13947..14251: loop completion and normal tail;
  line 14164: final map store; line 14231: restored SP; lines 14238..14251:
  latched return, delay slot and CPS handoff.

The original `80093528` continuation is shared with other 89 subcommands. A
return PC alone is therefore not an exchange identity or a commit-completion
test. Neither is result+4 equal to zero. Result+2 remains populated after commit.

## Hook ABI and exact placement

Use two nonthrowing C ABI entries, with signatures equivalent to:

- `int srw_sfc_owned_commit_enter(CPUState*) noexcept`
- `int srw_sfc_owned_commit_finish(CPUState*, unsigned latched_return) noexcept`

The inactive return value may be 0, consistent with existing bridge entries, but
**neither return value authorizes skipping any original commit instruction**.
When enabled, any failure uses the existing fail-stop route. No PS1 fallback is
permitted after either packet publication.

### Entry

In `block_800957A8`, insert after the existing slice check with cost 28 and before
the first original guest instruction, SP -= 0x208. Do not insert at the C function
top, because CPS continuations also enter that function.

### Finish

In the unique normal return tail, insert **after** the original target latch,
delay slot and deferred cycle flush, and **immediately before** the existing
`psx_check_interrupts_at` using that target. Pass the actual local
`_jt_80095DA4` as the second argument.

Retain the original interrupt check, PC assignment and C return without changes.
Do not recompute the original return target from a bridge-modified register.
The bridge does not modify any guest register.

## Entry guard and CommitProof

All validation and construction of a prospective host state happen before
publishing stage 8. On rejection, the pure API leaves its output state unchanged;
the native bridge stops before the commit's first guest instruction.

1. Require stage 7, a semantically valid owner in `published_1`, ticket 1 and the
   original source/rules/mapping binding. Both cached packet results must remain
   the admitted nonlethal results. Record the complete owner identity in the
   commit proof; passing that cached identity later is not itself proof of a
   valid live caller.
2. Require the established backend restrictions and both lifetime blockers.
   The exclusion scope must reject nested/concurrent bridge entry. No event
   pump, allocation-dependent guest publication, or synchronous guest call is
   added.
3. Let S be the current SP. Require S to equal the admitted entry SP, be aligned
   and in guest RAM, with the complete frame interval `[S-0x208, S+0x18)` valid.
   Require both the admitted caller RA and current RA to be `80093528`.
   Require the subdispatcher's saved outer RA at `[S+0x10]` to be `80069AF4`.
   At this entry the original subdispatcher also supplies GPR2=`800957A8` and
   GPR3=`80122760`; these can be required as narrow caller assertions.
4. Require the current VM operand pointer at `8013BF78` to be `80011EEF`, the
   opcode/subopcode pair to be 89/05, and the pinned table association above.
   Store this operand identity in CommitProof. Do not infer it from a screen.
5. Revalidate the admitted roots and the BFFC/C0AC participant/action selection,
   the map-slot-to-robot-row relation, robot ID and pilot-row relation, and pilot
   ID at the admitted addresses. Bind the two result addresses and the primary
   descriptors to their original fixed associations. Do not select a target
   from globals after the outer map loop has moved on to another enemy.
6. Require each result+0 to equal its cached PS1 flags and result+2 to equal its
   cached damage. The nonlethal profile has no kill, absorb, defend, linked,
   omitted-counter or special-effect result. A display-consumed result+4 check
   may be required as an additional fixed-route assertion, never as a
   replacement for this lifetime protocol.
7. Require the raw actor HP endpoints still to equal the admitted HP. This is
   distinct from descriptor HP, which animation has consumed. Preserve the
   existing zero-EN/special-effect commit-input assumptions; do not compare
   animated descriptor HP against its pre-animation value.
8. Capture S, return addresses, S0..S7 and FP, the resolved actor/root/result
   addresses, current map-unit flags, current raw resources needed for any
   explicitly proved endpoint assertion, and the before-finish RNG. Capture
   only named fields with a documented use, not a broad late RAM snapshot.

Do **not** call the prepublication `unchanged()` helper here: its stage range
ends at 6 and its whole-record immutability belongs to calculation/publication,
not the animation/commit lifecycle. In particular, do not assume an entire
map-unit, robot, pilot or resource row stays byte-identical across commit.

The initial admission's ammo-8 guard remains unchanged. This lifetime patch must
not invent a second ammo consumer or silently broaden that admission guard.
The selected minimal implementation does not add an ammo-delta assertion.
The existing ammo path is nevertheless part of the required native closure:
`95A94` calls `79FC4`, which calls `7CC54`; the raw decrement is within `79FC4`.
Do not add an unsupported late pre-animation ammo-equality assertion merely by
copying `raw_snapshot()`. Endpoint resource validation, if subsequently added,
must be separately source-proved and must not change writer ownership.

## Finish guard and terminal transition

The tail bridge performs no guest writes and must not change timing or return
registers. It validates a prospective host state before assigning it:

1. Require stage 8, a valid commit proof, the same ticket and binding, and owner
   phase `published_1`. Require the live backend and blockers still valid.
2. Require current SP equal to the recorded S, current RA and `latched_return`
   both equal to the recorded return and `80093528`, and V0 equal to 6001.
   Require S0..S7 and FP to equal the entry values. Verify the saved outer RA and
   the captured caller/script identity have not changed.
3. Revalidate roots and actor IDs at the **captured** addresses, and the two
   result+2 values. Do not demand that fields legitimately written by commit
   remain unchanged. Do not derive destinations from a later reused global.
4. For each captured actor, require raw HP equal to its admitted HP minus the
   opposite direction's cached damage. Both remain positive. Require bit
   0x20000000 present in each captured map-unit+4 after the original final
   stores. Do not require the whole flag word to equal its precommit value.
5. Require authoritative RNG unchanged since P0's complete-pair commit. Call
   `owner::finish` on a temporary owner with the bound identity. It must retain
   RNG, binding and last_ticket=1, enter idle, and clear only its transaction.
6. Assign that finished owner and terminal stage 9. Keep a terminal marker;
   never replace the whole state with a fresh initialized object. The bridge
   remains single-use and save/rewind remain blocked.

The normal guest tail then continues unchanged. An idle owner is not sufficient
to establish a safe snapshot of the CPU/RAM/native continuation, and no snapshot
permission is added here.

## Interruption, duplicates and failures

- A normal CPS return to a helper, slice return or interrupt is not completion.
  Stage 8 remains live until this exact normal tail succeeds.
- A repeated commit entry, tail without entry, duplicate tail, wrong ticket,
  stale caller, early publication phase, changed target, changed frame or
  impossible endpoint is rejected. The native bridge fail-stops; it never
  clears the state and retries the original commit.
- Retain the existing reset/restore/backend mismatch failure behavior. Do not
  infer permission to reseed or restore from an idle owner or a cleared flag.
- With two semantic hooks and no observer, an abandoned path that never returns
  to either hook cannot be detected immediately. It remains uncompleted and
  blocked; a later incompatible bridge operation fails. Do not add a timeout or
  claim synchronous detection of every abandoned continuation.
- A tail rejection is after original guest effects. There is no rollback claim.
  Earlier checks and pinned native code establish the intended path; the tail
  checks detect invariant failures and stop without further recovery writes.
- C++ exceptions, including allocation failures during validation, must not
  cross the C ABI.

## Source/backend coverage

The source preparation must pin the entire original `800957A8` function and
assert one entry anchor and one final return anchor. Pin `800934F4`, its table
entries, and the fixed script pair on which the new caller proof depends.
`800934F4` has length 0x44 and is absent from the current 17-range native gate.

The direct commit callees are `800817EC`, `800B627C`, `80095DAC`, `80079FC4`,
and `8007CEA4`. Existing ranges cover the first two. The additional closure has
been checked against the generated declarations and dispatch span table:

| Physical start | Hex byte length | Static direct callees |
| --- | --- | --- |
| 934F4 | 44 | Indirect subopcode dispatcher, restricted to its pinned table |
| 79FC4 | 10C | B627C, 7CC54 |
| 7CC54 | D4 | 697BC, B61D4, B81A4 |
| 7CEA4 | 36C | 7D210, 697BC |
| 7D210 | 1CC | 697BC |
| B61D4 | A8 | None |

The five added commit helpers have no indirect call or CPS split exit. Their
remaining callees are already within the existing 26-function builder closure.
The source shards are 127 for 79FC4, 129 for 7CC54/7CEA4/7D210, and 147 for
B61D4. The subdispatcher is in shard136.

For a coalesced table, preserve the existing ranges, add `934F4/44`,
`79FC4/10C`, `7CC54/D4`, and `7CEA4/538`, and extend the existing
`B627C/EB4` interval to `B61D4/F5C`. This yields 21 intervals. Keep an independent
test of all six individual function extents rather than testing only the
coalesced table against itself.

### Excluded kill helper versus required surviving-hit helper

- `95DAC` is excluded by this profile: `95960` masks result flags with 0008,
  and `95964` branches to `95980` when that kill bit is zero. Only the opposite
  branch reaches the `95970` call to `95DAC`. Both fixed cached results have no
  kill flag, and commit entry must verify the live result flags still match.
- **`7CEA4` is not excluded by nonlethality.** `95C60` masks result flags with
  0002; `95C64` skips the call on a miss. `95C84` reads the receiving raw HP;
  `95C8C` skips when that HP is zero. Thus a hit with a surviving receiver takes
  the `95C98` call to `7CEA4`. Ordinary-hit and critical-hit fixtures require
  this callee and its closure. The later pilot/unit bookkeeping is also why
  whole precommit records must not be declared immutable at finish.

These branch proofs require the fixed nonlinked/nonlethal associations and the
live entry checks above. They do not license omitting either callee when the
profile is generalized.

## Required tests

1. Pure lifecycle: stage7 -> 8 -> 9 for ordinary, both-critical and both-miss
   packets; finish exactly once; RNG/binding/ticket retained; second admission
   still rejected; stage9 remains terminal.
2. Failure atomicity: individually mutate each identity, actor/root, result,
   ticket, SP/RA, saved-register, script, return-target and endpoint field.
   Reject with destination state unchanged and no bridge RAM/GPR/RNG mutation.
3. Sequence: entry before P1, duplicate entry, tail before entry, duplicate tail,
   wrong exchange, interrupted/incomplete commit, and stale/reset context.
   Normal helper continuation must not run entry or finish again.
4. Preparation: exact hash/anchor/count checks; wrong, missing and duplicate
   anchors rejected. After removing only the inserted bridge calls/declarations,
   the original commit body must be byte-identical. Check the original final
   stores, register/SP restoration, latch, delay, flush, interrupt check,
   PC assignment and return order explicitly.
5. Synthetic CPS/ABI fixture: entry after slice only; original map stores and
   epilogue execute once and in order; finish sees restored registers and the
   actual latched target; original return is never suppressed. Inactive mode
   has the original stores, calls, CPU state and handoff sequence.
6. Runtime mock: exception/reentry/backend rejection stays inside the C ABI;
   lifetime blockers remain enabled at both new hooks and stage9. No file read
   or initialization is added to inactive behavior.
7. Range tests: cover added native/forced-interpreter ranges, endpoints and
   neighboring gaps, and their statically derived function coverage.

These are synthetic/source tests. Parent-coordinated isolated relink and any
later game validation remain separate; preserve existing recorded evidence and
do not describe this design document as live completion evidence.
