# MAP_EFF effect-3 renderer child: bounded static contract

2026-10-18. Newly authored private analysis; no new license grant. Original BOOT
and the existing ISO resource are read-only. No renderer/game execution, new
runtime capture, asset extraction, guest patch, or admission relaxation occurs.

## Completion chain

The effect-3 main VM enqueues a renderer task at resource offset 143C. That task
sets up five interpolation slots and spawns children at 149C, 14AF, 14C1, 14D3,
and 14E5, with four six-tick delays between enqueue operations. All five slots
have count 16. The root clears shared signal bits 1 and 2 before enqueueing.

Each child has a local, one-tick-delayed FB/0A interpolation loop. The original
handler decrements the slot's byte count once per positive-count visit; when
it sees zero on a later visit it advances. There are sixteen decrements, not a
claim that total animation time is sixteen frames. Children 1 through 3 then
terminate. Child 4 sets bit 2 before termination. Child 0 waits for bit 2, delays
30 ticks, sets bit 1, and terminates. The root waits for bit 1, sets bit 0 at
1499, and terminates at 149B. The original main-VM 69/00 waits for this bit 0
and clears it. Thus successful completion has an explicit original dependency
chain, rather than enqueue return being mistaken for completion.

F5 uses 800618A4: high bit set calls 8005C4B4 (OR signal mask), clear calls
8005C4E8 (AND complement). F6 uses 800618F8 and 8005C550: high bit set waits for
presence, clear waits for absence. Both operate on renderer signal word
80153554 with original table masks. Child 4's terminal FF is at 14F8, not 14F6.
The region after that byte belongs to the next main-VM script.

## Reachable operation effects

The renderer dispatch is at 8011CF5C; FB subdispatch is at 8011DAA0. Reviewed
reachable handler spans are pinned in source-pins.json.

- BF/C0 update renderer display-number fields; C3 sets its display flag.
- ED resolves renderer-parent coordinates and detaches the local renderer
  parent relationship. A malformed parent chain can loop; a valid bounded,
  acyclic renderer parent chain is a necessary precondition.
- FA/BA updates renderer flag bits. It does not call the main VM or modify an
  actor. Its reachable handler is 80063E6C, not a sound callback.
- FB/00 with argument 1 derives visual coordinates from the effect-queue actor.
  It writes renderer X/Y plus display scratch 8013C118/8013C11C and scroll copies
  at gp+1C8/gp+1C9. Those are real writes, so it is not a read-only helper.
  It reads actor position/flags but does not write that actor's record.
- FB/09 with arguments 0..4 and count 16 reads target-coordinate/map metadata
  and initializes X/Y/count in 80151460 + 12*slot. The high-80/high-40 branches
  are not selected by these operands. Actor records are read, not written.
- FB/0A moves the renderer X/Y toward its own initialized slot and decrements
  that slot count. Its two calls to 80067664 reach a literal return/no-op.
- F0 enqueues child renderer records through 8005F2B4; FF cleans up renderer
  descendants and the renderer record through 8005EF44/8005EE90. No reachable
  script operation here dispatches an arbitrary main-VM callback.

This is a source-specific store/call review. It is not an assertion that every
possible corrupted pointer is safe, nor a blanket rule that all FB operations
are visual-only. Renderer record/queue/slot storage must be in bounds and
nonaliasing with actor, campaign, script, host-state and VM-stack storage.
Map/actor reads must also be in bounds before they occur: some original helpers
read before their own coordinate checks. Existing geometry checks remain needed.

## Conditions for a full child-completion guarantee

- Authenticate the current script buffer, exact main call stack, and the entire
  finite root/child code, not only the on-disc filename or prior file hash.
- Establish original task allocation success and sufficient capacity for the
  root and five children. 8005F2B4 silently reaches its return when full; a call
  alone is not a successful allocation receipt.
- Establish correct renderer ownership and acyclic parent links, bounds and
  nonaliasing. No other task may mutate these five interpolation slots or
  impersonate the shared signal bits during the lease.
- Maintain ordinary scheduler progress, and distinguish a zero-result 69/00
  wait from a completed wait. Do not force completion, set bits artificially,
  skip the main call stack, or admit a battle merely because endpoints match.
- Keep original actor/mount/target ownership and metadata checks. This analysis
  closes the child-script mutation/completion structure, not all attack-menu
  ownership or runtime eligibility.

Under those conditions the child loops are finite. This is a conditional visual
completion argument, not a new requirement to re-prove the whole renderer
scheduler before ordinary action ownership can advance.

An action token that leaves the original task untouched can preserve actor
ownership using authenticated current scripts, storage nonaliasing, exact
original main call/return and actor/slot agreement. It does not promise that
the renderer will complete: if the original wait does not return, the token
remains pending and grants no admission. Renderer allocation success and
absence of all other signal writers are only required for the stronger complete
visual-termination claim; they are not automatically new product requirements.
The reviewed child handlers do not write actor/campaign state or invoke the
main VM within their qualified storage domain. Production battle rejection
remains until the full action-token path is implemented.

## Verification

verify_sources.py authenticates the exact input and ISO extent, checks dispatch
and handler identities, then traverses the root and five child scripts without
writing their bytes out. It confirms the finite counter-loop/signal structure.
148 checks pass. Three tests (original, modified child rejected, truncated asset
rejected) pass both normally and with Python -O. This is static verification;
it is not a new runtime test or proof of allocator/scheduler ownership.
