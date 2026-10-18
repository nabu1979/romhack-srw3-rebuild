# Ordinary movement to the second menu: original-source contract

This private prototype stage reads authenticated original BOOT code only. It
contains authored checks and derived control-flow facts, not game payloads,
cards, seed values or captured guest memory. No new license is granted.

## Established boundaries

- The first menu's Move result reaches 111EB, then calls 11A8C at 111F1.
  The cursor helper is the existing 119C0 with logical selector zero. Its
  cancel result reaches 11AC0 without running movement. Directional input
  remains the original PS1 handler; confirm performs 88/02 then 88/03.
- 88/00 copies the selected actor's coordinates to BFA4/BFA5. 88/02 parameter
  zero writes destination BF90/BF91 from cursor plus scroll coordinates.
  88/03 returns 5001 or 5003 after advancing the operand once. Ineligible
  movement returns through 11AB2 to **11A94**, not 11A96.
- 88/04 calls the original path planner and binds BF00 to 80168618. Calling
  the planner is not completion. Its actual return, bounded terminator,
  directions and destination must be checked by the candidate caller.
- The first 88/05 clears origin occupancy to FF. A nonterminal path element
  advances BF00 once and publishes byte deltas: 8/+X, 4/-X, 2/+Y, 1/-Y.
  88/06 returns raw zero while interpolation is active; only return 6001
  adds those deltas to the same selected actor's coordinates. There is no
  per-step occupancy insertion. Generic stationary occupancy checks would
  wrongly reject this ordinary intermediate state.
- Terminal 88/05 sets destination coordinates, inserts the actor into an
  empty destination cell, and applies the original cost-grid EN subtraction
  to the active work record and its roster record. Sentinel FF skips that
  subtraction. The final wait is **11B2D**, followed by the real return to
  11ABE; logical result one then passes 111F4 to 111F9 and the second menu.
- Second-menu construction at 11824 uses the same 994D0 constructor as the
  first menu, with its distinct extra parameter. It advances the operand
  twice and returns 6001. Ordinary waits can return zero here as well.
  Attack reaches 11282 and calls 11BA5 with return site 1128D. This lineage
  is distinct from the first-menu return 11375.
- Second-menu cancellation calls 88/08. On the empty-destination route it
  restores coordinates from BFA4/BFA5, removes destination occupancy and
  restores origin occupancy. It also ORs **04000000** into actor word zero,
  and restores the original cost with the original work-EN 999 cap branch.
  The final helper 799E0 writes two renderer-record coordinate pairs and
  stack locals, with no nested calls; those arrays must not alias actor,
  occupancy or energy storage. Cancellation is not RAM unchanged.

`check_routes.py` evaluates 95 command positions through the original MIPS
primary/subdispatcher/callee. `verify_sources.py` also evaluates the original
main continuation for 145 distinct accepted raw/operand cases, including
raw-zero waits and signed script branches. Five tests run with normal Python
and `-O`; the frozen evaluator's own 17 regression tests remain a dependency.
797 source/main assertions pass. The evaluator records opaque callees; it
is not a proof of all their memory effects.

## Minimal implementation contract

The next recognizer may preserve one candidate across an authenticated
first-menu Move, original path execution, and the second-menu Attack. It
must own origin and current coordinates separately, preserve the actual
movement-completed fact even when coordinates coincide, and use actual
before/after returns plus the existing VM call stack. It must retain the
same Lifetime generation, selected actor, record, map and energy roots.

The first finite implementation supports a bounded one-hot path to an empty
cell, including a zero-distance path. It checks full occupancy, exact selected
record changes and original energy updates. Occupied destinations, mixed
path bits, unbounded paths, unknown callbacks and special movement effects
remain unsupported candidate paths. These limits do not redefine legal game
operations or SFC movement rules. A normal original operation may continue
after candidate invalidation; actual battle still has no SFC authority and
must not silently fall through as an SFC-applied exchange.

This connects ownership around existing **PS1 movement and movement cost**.
It does not replace movement numerics with SFC rules. Full SFC gameplay
remains the final project requirement. Source-qualified stationary or moved
origin is also not complete display-buffer geometry, encounter mapping,
lethal resolution or general battle admission.

## Remaining integration work

Use the existing production card before/after ABI; add no guest logger.
Capture memory only as functional guard input. Verify live code, root and
scratch nonalias geometry, actual path and exact actor changes at the
corresponding returns. Card begin/load, cancellation, source changes and
unrelated actor/menu paths revoke the candidate. The production Session and
card RNG rules remain unchanged. New pure lease tests alone do not establish
that the normal UI or second-menu attack has run successfully.
