# Ordinary Wait revocation and finite enemy join

Private authored source/host regression, 2026-10-19. No new license grant.
Frozen v7, original game sources, cards and native runs are unchanged.

## Existing behavior, now directly tested

At second-menu selection 11841, the frozen v7 recognizer reads the original
mapped menu value. Wait is value18. It discards the movement candidate before
original 51/03 executes. The original mapper then writes logical19, and the
11204 branch selects11263. The host changes neither guest memory nor Session
RNG. The two original post-movement mark modes are tested. Subsequent Wait,
turn/event and enemy commands cannot resurrect the discarded candidate.

This is an unsupported SFC-admission path, not a prohibition on the original
game's legal Wait action. Original Wait is permitted to proceed after host
ownership is released. Its script calls12779 and1714E; the latter contains event
logic. This package does not emulate that event system or claim all Wait/turn
helpers are side-effect-free. No owned combat result has been installed.

## Finite ordinary enemy connection

The original script has an ordinary branch that sets logical1 at17355 and saves
it with D1/00. The selected branch17359→1737F calls1741E, which restores that
value before calling17383. That helper saves its received value, branches through
1738C/17395, restores it at173AA, and calls11BA5 from173AC. The long-call return
is173B1. With logical1,11BA5 branches to11C4F. One finite branch continues through
11C5A to11C79. These are conditional source edges, not a claim that all enemy AI
chooses this branch or that logical1 survives arbitrary intervening paths.
Logical2 instead takes11E95 and is not this ordinary profile.

The actual selected-counter writer89/02/01 at11D89 uses the original menu page,
index, list row and slot encoding to write C0AD. Synthetic original-MIPS tests
verify it changes the secondary slot and preserves C0AC. No host weapon choice
is made. A later normal-selection receipt must bind this real writer and its
actual return, the actor pair, original confirmation and common producer caller.

At11E4F,89/04 dispatches through934F4 and table122770 to9426C. The current
production wrapper unconditionally terminates at its admission hook. The
source preparer puts that hook after the existing slice check and before the
first original producer instruction. Thus this known ordinary path cannot
silently execute its old PS1 calculation after a failed SFC admission. The
corresponding commit command is11EEE→957A8. This is a finite ordinary-route
fact; MAP/special alternate producers and all campaign entrances are not covered.
An unsupported battle rejection is not a completed battle.

## Validation

Run `sh public/sfc-normal-wait-turn-source/run_tests.sh` from the repository root.
27 source/hash checks, four original-MIPS tests under Python and Python-O, and
1,316 host checks each under O0, O2/NDEBUG and ASan+UBSan pass. Tests read pinned
sources and use authored synthetic RAM/temp reservation state only. They do not
read saves, execute a game or add logging. The old fixture helper is included
unchanged; its renamed original main is never invoked. The warning suppression
is limited to its main-only implicit-return rule. Sanitizer leak detection is
disabled consistently with the existing environment.

This regression adds no runtime hook or battle capability. A source-qualified
normal counter receipt, production-Lifetime borrowing adapter and original
publication/commit/cleanup integration are the next implementation boundary.
