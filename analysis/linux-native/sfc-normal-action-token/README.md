# Normal first-menu action candidate, stage 1

Private prototype additions; no new license grant. Existing dependencies retain
only their existing notices. `native_ready` is false. No runtime file is changed.

## Implemented boundary

The noncopyable Recognizer borrows the single production Lifetime and an
independently authenticated original BOOT. It owns an actor/origin candidate
from the real cursor selection at 80010D9E through the finite first-menu Attack
choice and original call at 80011372 to 80011BA5. No PST, accepted-fixture hash,
fixed RNG ring, guest observer, saved game, or card payload is an input.

Every accepted pair uses the existing functional VM pre-dispatch 80069AD4 and
handler-return 80069AF4 boundary. It verifies current source bytes, CPU/VM
identity, exact original operand semantics, raw return, complete live call
stack, fixed CPU stack pointer, root/actor record and occupancy agreement.
The root comprises 74 actor records of 16 bytes and the 64-by-64 occupancy map.
Signed cursor scroll offsets are decoded explicitly. The original actor's full
16-byte record must remain equal; this is deliberately conservative.

The bounded graph accepts the four no-callback EB probes, the first menu,
its input loop and waits, the actual logical mapping for Attack, and the
original nested returns. 53/00/02/00 is checked against its initialized dynamic
callee 800994D0 and its two operand increments. A display row alone is never
an Attack decision. The primary actor slot becomes bound only after 89/01/00.

The endpoint is `attack_selection_pending`, with the original return 80011375
still on the VM stack. There is no consume, allow-battle, publication, damage,
or RNG API. A further command at 80011BA5 currently discards the candidate.
The completed first-menu test therefore cannot enable a battle.

## Revocation and failure

- Cancel, unknown valid routes, callback-present probes, other actors, changed
  root/record, and changed Lifetime lineage revoke the candidate.
- A host caller must invalidate before ordinary card operations, campaign
  replacement, movement, reset or restore. Boot/progress/operation/encounter
  generations also detect a missed notification before continuation.
- Errors preserve both the complete host View and caller Receipt. The eventual
  native wrapper must fail-stop on Error; keeping the old View after an error
  does not authorize ignoring it or resuming through another route.
- Neither accepted nor rejected notifications mutate guest RAM, Session RNG,
  publications or completed-battle counts. Save/cancel/load all preserve RNG.
- No snapshot/serialization or reconstruction from the public diagnostic View
  is supported. A new authentic selection starts a fresh serial.

The finite supported route is an experimental ownership boundary, not a rule
that SFC forbids ordinary movement, cancellation, target-present events or
other legal menus. Unsupported routes cannot be labelled SFC-resolved by
silently using a PS1 result. Current production battle rejection stays in place.

## Remaining connection work

This stage uses a conservative root/nonalias predicate and synthetic legal
root addresses. Full native backend/root geometry and each handler's dynamic
write domain still need composition with the production wrapper. Real menu
execution is not yet verified. The next finite stage must retain the original
root while proving weapon/target writers, 119C0 cursor-only control, the
MAP_EFF main call/return, target-response selection and the actual battle
handoff. Unknown callbacks are not an accepted escape hatch.

The companion child contract authenticates renderer handlers that do not
write actor/campaign state or call the main VM within their qualified storage
domain. An ownership token can preserve that result with current script
identity, storage nonaliasing and actual original main call/return. It need
not promise renderer termination or replace original waits. A nonreturning
wait leaves a pending candidate and grants no admission. No new whole-renderer
scheduler proof is imposed by this stage.

## Verification

Run `sh public/sfc-normal-action-token/run_tests.sh` from the workspace root.
Original BOOT and SFC ROM are read-only inputs. The test creates and removes
only synthetic temporary reservation roots under this directory's `.build`;
its injected deterministic entropy is test-only.

- 2038 checks pass independently at O0, O2/NDEBUG, and ASan+UBSan.
- 57 source checks plus the frozen 300 first-menu and 333 attack-source checks
  pass before and after compilation.
- Tests cover the complete pending route, all five first-menu input results,
  repeated waits, cancellation, callback rejection, stack/operand/return
  mutations, source and dynamic-callee corruption, root bounds, actor changes,
  signed scrolling, explicit invalidation, successful/failed save and load,
  whole-ring equality and zero battle publication.
- No game execution, resource extraction, guest logging, source card reads,
  new seed generation for a real root, or external publication occurred.
