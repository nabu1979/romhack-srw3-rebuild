# PS1 native no-animation selection, pure host module v1

This is a newly authored, unlinked host state machine. It does not build or run
the game, patch generated C, change a runtime hook, or access GitHub. Only this
directory is written. The existing flags-3/2 result guard is unchanged.
No new license grant is made. No game asset arrays, generated function bodies,
baseline input, save state, or guest-value log are included.

## What the module does

It returns one permission to select the game's existing no-animation true arm:

1. A fresh physical Square edge is confirmed by the original input owner.
2. The same battle's original 89/04 calculation returns normally.
3. D0/02 tests original flag ID 1. At B9EFC, the module can return
   `Decision::true_arm_once`, meaning preserve the original not-taken BEQ arm
   at B9F04. It does not supply a new flag value, register value or PC.
4. Original D0, F0, and shared 89/0A complete in order. Original shared
   continuations continue to execute, followed by original 89/05 commit and
   its wrapper return. The terminal state is `commit_completed`, not proof
   that the outer battle has returned to its menu.

The original persistent animation flag is never written by this module.
The original true arm still calls C1D34 to clear the original transient
condition bit; the host does not synthesize that write either. Ordinary Circle
cannot create a receipt and returns `Decision::original`, preserving the
game's existing branch decision. If the original flag was already true,
`true_arm_once` consumes the request once without implying a changed outcome.

This replaces no damage, hit/miss, critical, lethal, HP/EN, RNG, audio, rendering,
or guest scheduler logic. It starts no presentation-suppression scope. Result
bytes are used only as an opaque publication identity, so there is no 3/2 flag
filter or SFC damage formula in this separate module.

## API and trust boundary

`no_animation.h` is the integration contract. All methods consume const input
values. `View` has no guest pointer, callback, write API, logger, allocator or
runtime dependency. `Machine` owns bounded host state and is neither copyable
nor movable. The intended use is a single emulation-thread owner; this is not
a cross-thread synchronization primitive.

`SourceProof` is false by default, including a zero identity generation. Its
four booleans mean that the adapter actually verified the current input/VM,
original result calculation, original branch route and original shared commit
execution identities. They cannot be set from a successful synthetic test.
The source generation must stay identical throughout the receipt. Existing
visual-only title-health ranges are not sufficient result-path proof.

`View.authenticated` additionally means that its fields came from the actual
current native notification, all required reads and tables were validated,
the same original call is active, and the VM-stack ownership was verified.
For generic shared continuations, `ContinuationProof.verified` attests to the
unchanged original VM/handler/script and same-battle stack ownership. At their
return, `View.original_return_verified` attests to an actual normal native
return of that same occurrence. Neither field means that an observed return
number was copied into an expected number. Unknown proofs stay false.

The adapter must preserve its native reentrancy exclusion and deliver EVERY
VM dispatch/return after `begin`. A second dispatch while a call is active is
rejected, including a duplicate of the same occurrence. New dispatch serials
must increase. Missing notifications are not discoverable by this module.

### Confirmed Square receipt

`ConfirmedSquare` is consumed only after authentic original confirmation:

- Player: original opcode 52/00 confirmation returns 5003. A local synthesized
  Circle bit in A0 during the callback is merely a reservation, not acceptance.
- Enemy: original 51/01 returns 5002, then its separate 51/02 choice returns
  5001 with a later occurrence.
- Physical release and Square generations must be strictly ordered, newer
  than the prompt floor and any previously consumed edge in this timeline.
  Raw and mapped press generations must agree. Packet validity, identity
  mapping, eligibility and the input owner's confirmation proof are required.
- Native active-low release is FFFF and Square-only is 7FFF. This is not the
  game's byte-swapped packet word FF7F or its active-high bank value 0080.
  The adapter must perform the correct existing conversion. Synthetic input
  at the physical sample must be zero. Circle, held Square without a new
  release, mixed input, remapping, stale packets and unconfirmed returns fail.
- The input owner retains release evidence across the original player
  5007 / 0A / 52 polling loop. This module receives the final confirmed receipt
  and does not reproduce that input decoder.

`begin` must be called when that receipt reaches its authenticated original
89/04 dispatch, after unchanged pre-calculation VM continuations. Its first
subsequent `dispatch` is that calculation. The caller must not call `begin`
at an earlier raw-input callback then omit intervening dispatch notifications.

### Route-specific stack base

Player and enemy VM prefixes are not interchangeable:

- Player: `base_depth=1`, `prefix[0]=80011375`; unused receipt words are zero.
- Enemy: `base_depth=6`, authenticated six-word prefix with last word 800173B1.
- Calculation, D0, F0 and shared 89/0A use this base depth.
- Commit uses base+1 and `return_slot=80011E8A` at VM stack[base_depth].

The adapter supplies the actual prefix from the correct input/route owner;
it must never pad a player route with fabricated enemy frames. In a `View`,
only the first base-depth prefix words are compared; deeper stack ownership
remains a mandatory adapter proof for generic continuations.

## Exact guarded landmarks

All addresses below are PS1 addresses from the pinned original source.

- VM dispatch notification: 80069AEC after the original JALR link/delay slot,
  before transfer. GP is 8013BCF0 and RA is 80069AF4. VM return notification:
  80069AF4 after its slice check, before its first instruction.
- Calculation: operand 80011E50, opcode 89/sub04, dispatcher 800934F4,
  subhandler 8009426C. Original normal return is 6001, assigned at 80094BF4
  and preserved through the wrapper. Save the original dispatch SP and
  S0..S7/FP; require their restoration on the same occurrence's return.
- Capture the existing 16 bytes at 8013C108..8013C117 only at that return.
  These records are never reconstructed, interpreted as eligibility flags,
  or written back.
- D0: operand 80011E52, opcode D0/sub02, dispatcher 800B9E28,
  subhandler 800B9ED4, flag ID 1. At the original BEQ predicate site B9EFC,
  SP is original dispatch SP-48; RA is B9EF8; [SP+16] is B9E5C and
  [SP+40] is 80069AF4. Original V0 after ANDI is either 0 or 40. Require the
  same context, prefix, result publication and saved registers. Return one
  `true_arm_once` decision, then require the original D0 return 6003.
- F0: operand 80011E56, opcode F0/sub00, dispatcher 800C1A58. Its selected
  normal return is F000 and its live operand has become 80011E64. The module
  deliberately does not demand that the live operand still equal the entry
  operand or that its newly addressed byte still equal entry subcommand 00.
- Join: operand 80011E65, opcode 89/sub0A, dispatcher 800934F4,
  subhandler 80097A58, original return 6001.
- The same opaque publication is conservatively required through this join
  return. The direct original D0/F0/89-0A writes target stack/condition/operand
  or 80151450, not these records. This check is not a complete IRQ/callback
  writer-closure proof.
- Shared continuations: unchanged original calls execute fully. Require their
  verified identity and actual dispatch/return occurrence, native SP/RA,
  saved registers, GP and battle prefix. Do not predict return values or
  future live operands/depth. Interactive prompts, fresh calculation/commit
  calls at other sites and animation 70/05 cannot be admitted as generic
  continuations by this module.
- Commit: operand 80011EEF, opcode 89/sub05, dispatcher 800934F4,
  subhandler 800957A8, depth base+1, return slot 80011E8A. At original entry
  957A8, SP is dispatch SP-24, RA is 93528, [SP+16] is 69AF4. At original
  restored tail 95DA4, require that same inner SP/RA, V0=6001 and saved
  registers. Only the matching outer VM return 6001 records commit completion.
  Publication equality is not imposed inside the original commit, which may
  legitimately update original state. HP/EN correctness remains the original
  guest's responsibility, not a host prediction.

The same native dispatch SP is currently required across this route. This is
a conservative owner bound, not a claim of runtime compatibility with every
possible scene. All constants and structural contracts still need to match
the selected runtime's exact original identity checks.

## Cancellation, replay and continuation

A wrong context, root generation, source identity, event order, occurrence,
return, prefix, SP/RA or publication cancels the host state. `cancel()` clears
pending publications/calls but preserves one-shot consumption and replay
floors. A new battle needs a new confirmed physical edge and newer original
input occurrence. It cannot repair/reuse the same failed receipt.

`on_timeline` cancels on a greater epoch and resets the new timeline's floors.
Zero, exhausted or regressing epochs disable this object. Call it on timeline
changes even when no other notification occurs. A valid higher epoch may
begin a fresh battle after ordinary cancellation; a disabled object must not
be silently recreated to bypass a regression failure.

After the true arm has been selected, cancellation is not a rollback and
must not interrupt or divert original guest cleanup/commit. It only removes
further host authority and completion claims. An invalid or repeated branch
request returns `Decision::original`, never another force decision. The
adapter must invoke the branch hook once at its audited site and consume its
return atomically without guest reentry; it must not evaluate the branch twice.

`commit_completed` proves only the guarded original commit boundary. The
external route owner must still observe normal outer return/menu readiness
before reporting an entire battle complete.

## Validation and remaining work

Run `sh run_tests.sh`. Only this module and a synthetic host fixture are
compiled, in O0/O2/NDEBUG/UBSAN/ASAN+UBSAN modes. The fixture covers both
route-specific depths, varied opaque result records, original flag 0/40,
ordinary Circle, invalid or stale physical edges, source/context loss,
publication mutation, changed owners, missing/duplicate/reentrant events,
F0's live operand transition, arbitrary genuine continuation return values,
commit entry/tail/wrapper ownership, cancellation, restore and a new battle.
Every input View is byte-checked unchanged after the call. Tests do not load
or save a game, execute generated game code, or prove live gameplay behavior.

Runtime source closure, exact notification binding, input-owner integration,
player/enemy route compatibility, outer battle completion and any speedup
remain separate integration/guest-validation work. The companion binding
must not replace any unproved source assertion with a test-only true value.

Static evidence was re-read from the existing private BOOT (SHA-256
2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319)
and generated shards 136/137/148/151. The earlier independent result guard
contains the exact calculation return derivation. No input bytes or generated
function bodies are copied into this deliverable.
