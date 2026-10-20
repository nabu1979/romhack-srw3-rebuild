# Original MAP observation readiness — 2026-10-20

## Bounded outcome

No saved restart point was identified in this review that is already demonstrated to allow an actual weapon-type2 MAP attack through ordinary controls. No new game execution, state mutation, RNG search or campaign progression was performed. Verified v6 remains unchanged.

This is an evidence gap, not proof that every present actor or every saved state lacks a MAP weapon. The existing local run/checkpoint records and backup manifests chiefly document fixed episode-one ordinary battles. No later-story MAP-ready fixture is documented in the reviewed records.

## Existing evidence checked

- `recovery-build-20261019/player-route-validation.json`: episode-one White Base versus Dopp, ordinary mega particle cannon selection; the recorded route is not a MAP attack.
- Private preserved `run013-player-continue/weapons.png`, opened visually: one-page White Base menu lists 30mm machine gun, missile, twin main gun and mega particle cannon. The screenshot alone does not decode their type fields or inventory every other unit.
- Existing run005/player-slot06/enemy-slot07 checkpoint references and the0642/0711UTC backup manifests preserve ordinary attack/counter, defeat and defensive-action fixtures, with subsequent ordinary encounters. No MAP-ready fixture is identified there.
- `skip-method-comparison-20261019/PS1_MAP_WEAPON_REPORT.md` statically identifies type2 examples and the original MAP script route. Existence of those weapon records is not evidence that a saved playable unit can currently select one.

## Clarification from bounded static review

Absence of an authenticated readable MISS/zero text entry does not imply absence of visual or sound effects. The existing MAP flow differentiates true miss from a hit with zero final damage.

- True miss skips enqueue at80097620→800979B0. Hit-zero can proceed from80097630 to8009786C and choose a visual effect, while the zero guards in numbers/gauge wrappers omit those components.
- Pure hit/critical/blocked/through/guard visual roots are +16A0/+16D1/+1702/+172C/+1761 in authenticated MAP_EFF. They place effect imagery at the queued actor coordinates; the reviewed roots do not themselves move the actor's map coordinates.
- Hit/critical/through request SE via61/05/0F, blocked via61/05/0B; guard has bank setup and FD/01 sound dispatch. These are static sound-start request paths, not verified audible output.
- Empty queue cleanup61/03 stops/releases existing sound; it is not a verified miss-specific sound-start call.

The dedicated true-miss avoidance motion/SE remains unconfirmed in this bounded shared route. No conclusion is drawn against the owner's observed original-game presentation. Other effect/weapon-specific context may matter and has not been exhaustively traced.

## Smallest missing prerequisite

A preserved ordinary-play restart immediately before a type2 MAP weapon can be selected, with a valid target in its area and sufficient resources. Its game version/hash and ordinary input route should be known. A miss or hit-zero outcome must then be observed and classified; it must not be fabricated by editing result flags or RNG.

With such a fixture, the limited comparison should align immutable result flags/final damage, enqueue decision, effect entry, sound-start requests and visible/audible presentation. Ordinary hit is the control. If miss/zero cannot be reached easily, report those missing observations rather than broadening to a random search or long campaign play.

No new adapter implementation or fallback state-machine change is authorized by this readiness check. Original saves remain intact; any later allowed execution uses copies.
