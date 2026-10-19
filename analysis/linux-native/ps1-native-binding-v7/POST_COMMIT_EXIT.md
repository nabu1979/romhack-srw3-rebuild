# v7: authenticated commit ends action; a separate watcher retains input lock

## Evidence and purpose

Parent runtime run020 reached calculation1, branch1, commit1, then its first
fixed failure enum was source_dynamic_script. That run did not capture the
first failed guest instruction, so no exact failed site is asserted. Original
static routes already documented in POST_COMMIT_FOLLOWUP.md prove that common
post-commit/tail processing may call10B6C and its04 at operand10B7A, jumping
normally to801C0000 without changing VM depth. These original instructions must
continue; none is replaced or bypassed by v7.

The parent later reports a fixed120-frame-input normal/Square comparison
(run021/022) with matching authoritative lethal-hit damage474, player HP/EN/
morale3000/225/104, captured target HP/EN/morale0/96/102, removal, resource rows,
and final VM operand80010D03/depth0. Display remainder differs474/0. This is a
single reported result comparison, not local v7 gameplay qualification.

## Explicit lifetimes

1. Action ownership is pending_ or started_. It admits the existing fixed calc,
   one-shot local predicate choice, finite shared continuation, and original
   commit entry/tail/VM normal return. Those contracts are unchanged.
2. After the same-token commit normal return, exit_watch_ starts and both action
   flags become false. Adapter receives the exact commit receipt through its
   existing watch_exit API. Commit count increments once. No predicate override,
   repeated calculation, or repeated commit authority survives.
3. During exit watch, original dispatch and return notifications still require
   valid source/native/table identity, exact paired occurrence and native SP/RA,
   saved registers and opcode. Epoch/root and the full captured base prefix must
   remain unchanged; current VM depth must stay at or above that base. The input
   adapter must remain locked in its confirmed phase with the same token.
4. Deeper postlude VM stack changes belong to unchanged original instructions;
   they are not classified with the old action scope's finite push/pop whitelist.
   External current and return bodies remain explicitly external in Proof. An
   invalid known BOOT body, invalid address/count, missing native proof, changed
   base identity, unpaired return or below-base escape still invalidates the
   watcher. There is no broad executable-source allowlist or guest write.
5. Only operand11E95 can reacquire the fixed outer exit. At its dispatch and
   paired return, current and active return bodies must again satisfy the
   existing pinned source rule (enemy outer five remain opaque identities).
   Adapter independently validates original08/69F18, GP+40D=1, full prefix,
   SP/RA/saved registers, F000, depth base-minus-one and restored prefix tail.
   The binding additionally verifies same token, occurrence and commit receipt.
6. This receipt increments completed, meaning shared battle-script exit only.
   Input stays locked until the next independently authenticated51/52 prompt,
   then requires fresh release and Square. It never asserts map/menu readiness
   and never invokes legacy finish().

## No false provenance and no token re-import

The input adapter's fixed_battle_exit bool means fixed terminal script/native
identity, not the provenance of whichever postlude instruction is currently
running. It therefore retains its original fixed proof on every notification.
The separate live pinned checks occur only at the terminal candidate and its
return. External postlude is never declared pinned to make common() succeed.

The VM_RETURN exit-watch path exits before the old input_.confirmed() import.
Without that explicit branch, merely clearing started_ would accidentally turn
its retained committed token into a new pending action. Ordinary postlude51/52,
D0 and commit-hook calls cannot consume that old token or authorize another
predicate choice. Cancellation/restore/root change drops watcher authority;
it cannot retract an already completed original guest commit.

## Tests and limits

Synthetic tests cover player and opaque-enemy full routes, external04 jump,
ordinary external calls (including a confirmation hook), nested original
push/pop, exact terminal and next-battle fresh input. Negative cases change
base identity, native source proof or epoch, cross below base without the owned
terminal, present an invalid terminal flag/provenance/return, or duplicate the
terminal return. Existing calc/publication/branch/
commit/source negatives remain. CPU registers and RAM are checked unchanged
by every binding call. Test counts and modes are in manifest.json.

No pure-input API, source pin, generated site, C ABI, guest-value audit, game
RAM/CPU mutation or output-skip scope is added. Existing result16-byte equality
still covers calc through original89/0A join only; original shared processing
and commit may change game data normally. v7 does not invent a post-commit
result freeze, nor treat watcher failure as successful rearm. Actual v7 runtime
and subsequent-battle result comparisons remain for the parent.
