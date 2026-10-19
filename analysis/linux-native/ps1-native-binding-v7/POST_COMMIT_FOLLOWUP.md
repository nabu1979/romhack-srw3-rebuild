# Separate follow-on: original post-commit external cleanup

This is the preserved v6 read-only finding. v7 implements the separately
specified passive watcher in POST_COMMIT_EXIT.md.

The parent reports run020 reached calculation1, branch1, commit1 and then first
source_dynamic_script. Its harness stopped before a poststate. The exact first
failed notification therefore remains unknown.

Static original script routes prove that external cleanup can be ordinary:

- Post-commit05 operands11EF7 and11F05 call121F4. Its06 operand12230 calls10B6C.
- Common tail05 operand11E8D calls138F2, whose06 operand138F9 calls10B6C.
- Tail05 operand11E90 calls138DE, whose06 operand138ED also calls10B6C.
- At10B79, original04 operand10B7A adds001AF486 and jumps to801C0000.
  Native handler69D98 preserves VM depth and returnsF000.

These facts do not identify run020's exact path. They do show that rejecting
all external current script after commit is stricter than the original cleanup.
The bridge does not undo original commit when its token is cancelled, and it
continues no output-skipping operation after commit. The failure currently loses
the separate outer-exit/rearm proof while guest processing remains original.

A later design can separate two lifetimes:

1. Result/skip-action ownership ends after original89/05 native entry, native
   tail and VM normal return are authenticated. No later predicate override,
   calculation substitution or repeated commit is authorized.
2. Input remains locked with the immutable same-token commit receipt. A distinct
   exit watcher observes ordinary original cleanup and can reacquire only the
   known fixed11E95/08 outer-pop boundary, then the next independent prompt and
   fresh release/press. No map-ready claim is synthesized.

Input-v2 already has much of this distinction: while locked after watch_exit,
ordinary dispatch/returns are ignored and only the exact outer08 is validated.
Binding currently adds the rejection via sync's external-source rule and its
tracked stack/interactive checks. Simply setting tracked=false is incorrect:
VM_RETURN would re-import input_.confirmed() and set pending=true for the same
old receipt. A future implementation needs an explicit exit-watch-only state
and must prevent that receipt from ever becoming another action owner.

Potential continuity requirements for that later watcher are unchanged root/
epoch, original native VM frame/return pairing, full retained base prefix while
inside the battle, and rejection if depth crosses below the base without the
exact owned terminal pop. Current external provenance must remain external;
no external body is certified or changed. The terminal source, handler, flag,
SP/RA/saved registers, occurrence, depth and restored operand must be checked
again before Adapter emits its exit receipt. A later new prompt remains an
independent admission with a new release floor.

The precise treatment of ordinary nested postlude stack mutations must be
specified separately from the old action-scope finite push/pop restrictions.
No such guard change, broad source exception, new observation, game execution
or lifecycle API change is included in v6.
