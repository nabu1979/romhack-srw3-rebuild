# Gundam player-first rifle: original resource-commit contract

2026-10-18. Read-only static audit of the authenticated UI BOOT and existing generated C. This is a source-level contract for a new independent profile, not a runtime implementation or a native execution result. No save was parsed, game run, observer/logger added, original input changed, GitHub write made, or license grant added.

## Result

For the exact direct, unsupported-specials-excluded pair, one completed invocation of original `800957A8` makes **one** rifle-ammo subtraction for player map10, including a miss or a primary kill. It makes no weapon-resource call for enemy action FB. This follows from the two-iteration loop and the original action branch, not from displayed damage or the saved ammunition count.

That local control-flow fact becomes an exactly-once exchange guarantee only when a new owner admits a current capture, allows one original commit entry, validates its unique return, rejects reentry/replay/restore, and keeps all resource writes original. No host/SFC second subtraction is allowed. Endpoint verification alone is not an exactly-once mechanism.

The minimum accepted current rifle count is **1**; the source-bound domain is **1..10**, with expected immediate commit endpoint `current - 1`. Zero would wrap to255 in the original byte store. FF is a literal PS1 byte here, not the SFC lazy-initialization marker, and is rejected rather than repaired to10.

## Fixed identity and evidence boundary

- Player: scenario1/map1, map10/roster row0/robot1/pilot181, PS1 rifle2/mount1, action1. SFC correspondence remains scenario0/unit39/pilot3/weapon56/mount1.
- Target: map62/row22/robot224/pilot322, action FB; player stationary, Manhattan distance4. Same-type actors are not substitutes.
- Rifle source: PS1 managed group1 maps to resource index0; SFC managed group0; both maximum ammunition10 and base EN0. The mount is unconditional. A weapon mount index is not a resource-map index.
- Current resource-cell address is `[8013BD3C] + 266 + 18*10 + 0`. The actual root, selected action, row, IDs, source mount, current count, and capture/owner epoch must be tied together at the live admission boundary and rechecked before original commit.
- The frozen `../sfc-gundam-rifle-source/` authenticates and checks a held declaration subset. Its success does not authenticate live provenance, authorize publication, or close this owner/commit contract. It remains unchanged.
- Approved prior facts say slot10 is the original confirmation wait, with count10; slot11 is after display/map reconstruction and before commit, also with count10. Neither supplies future callsite values or proves that a new trial has consumed ammunition. No broader save fields were read for this audit.

## Original commit: count proof and necessary branches

`800957A8..80095DA8` initializes loop index0, then advances it exactly once per iteration at `80095D1C..80095D2C` while index<2. The selected actor bytes are `8013BFFC/BFFD`; actions are `8013C0AC/C0AD`. The result pointers are primary `8013C110`, secondary `8013C108`. Each loop iteration has one direct callsite to `80079FC4`, at `80095A94`, and there is no loop back to this call within an iteration.

Before these iterations, `80095818..80095878` resolves linked/substitute targets. `800817EC` reads actor+8, and the fallback can follow actor+6 when actor+4 bit4 is set. Consequently the direct-actor proof requires both actors' link byte FF and bit4 clear; the narrow profile also retains its separate no-carrier/no-support/no-embark restrictions. Do not let a replacement row silently inherit the player's resource ownership.

At `80095918..80095948`, when the resolved actor is the selected actor, zero current raw HP skips to `80095BC0`. The player therefore needs positive raw HP at commit entry, in addition to valid admission. With no substitutions and distinct rows, the primary damage/kill operation affects the target, not the player's ability to reach its own ammunition call.

The exact nonweapon test at `80095A7C..80095A88` is `((action + 5) & 255) < 3`. It recognizes precisely FB, FC and FD. Action1 falls through; FB branches to `80095BC0`. FE, FF and arbitrary action bytes are not safe alternatives: they are outside this profile and must be rejected before the original code indexes a weapon record.

- **Miss:** this call is not conditional on result hit bit2 or nonzero damage. An admitted shot with zero damage still consumes one round.
- **Primary nonlethal:** primary reaches the call once; secondary FB skips it.
- **Primary kill:** result bit8 calls `80095DAC` at `80095970`, then rejoins `80095A68`, before the same one ammunition call. The kill helper sets target raw HP0 at `80095E04`; it does not call `80079FC4`. On the second iteration the direct target's HP0 causes the earlier skip; FB would independently skip the weapon call. Neither path repeats the primary shot.
- **Cancel or rejected admission:** these are not executions of this committed-shot branch. They must not be modeled as a shot followed by a host refund. The normal menu/Cross path and a rejected owner must leave resources and SFC RNG untouched.

The primary result's bit8 and damage must still be mutually consistent with the separate player-first packet/cleanup contract. A contradictory kill flag is not legitimized by the ammunition proof. FB must retain a proven zero-damage secondary packet; an unsupported nonweapon result could otherwise still affect original HP processing before its ammunition skip.

## `80079FC4`: one byte subtraction, separate EN suppression

The original helper separates two arguments:

1. Actor is masked with7F at `80079FDC..80079FE0` and remains player10.
2. Weapon/action is split at `80079FD4..80079FD8`: bit80 becomes an EN-suppression flag; low7 remains selected mount1.

`80095A98`, the delay slot of the commit call, adds bit80 to the action. It does **not** suppress ammunition. After rebuilding the map, `8007A02C..8007A034` skips the ammunition store only when the selected map entry is FF. Group1's mount1 entry is0, so `8007A03C..8007A068` computes the exact player resource cell and stores its old byte minus1. No zero check or saturation occurs. The helper's only subsequent raw EN store, `8007A0A8`, is skipped by the nonzero flag at `8007A06C`.

The group mapping is original, not a new shadow builder:

- `8007CC54` follows the actual map slot to its roster robot, source record, pilot row and raw weapon-stage bytes; it passes the actor and a stack-local18-byte map to `800B81A4` at `8007CD04`.
- `800B81E4..800B81FC` initializes that output map to FF. An accepted managed mount gets `group - 1` at `800B8424..800B8428`; group0 leaves FF. Authenticated unconditional rifle group1 therefore yields selected map0.
- The builder's refill request is **actor argument bit80**, examined at `800B8200..800B8220`. It is unrelated to the weapon EN-suppression bit. The builder's two raw ammunition fill stores, `800B8324` and `800B8408`, require this refill flag. Actor10 and62 have it clear, and `80079FC4` has already masked its actor before rebuilding.
- Ordinary `800B627C` rebuilds, including those inside the commit loop, forward the actual actor to `800B81A4` with a null output map at `800B6E94`. They do not gain the refill flag. Its actorFF form, used by the kill helper and the absorption-side temporary build, exits at `800B6E24` before that builder call. FF does not request a phantom actor127 refill through this route.

The builder also changes globals and prepared data. Calling it again merely to inspect a map is not a pure read and is not part of this design. Verify the selected static mapping and live binding without introducing a second guest builder invocation.

## EN is a separate contract

Skipping helper EN does not skip the later original descriptor writers. In each iteration let j=1-i. `80095BC0..80095C4C` uses descriptor[j] and performs both:

- `80095C0C`: selected actor[j]'s raw robot EN minus descriptor[j]+16, read as unsigned16.
- `80095C4C`: resolved actor[j]'s raw robot EN minus descriptor[j]+1A, read as unsigned8.

The primary descriptor is `8015A428`, the secondary `8015D948`. Under direct/no-substitute binding, both stores address the same raw robot row for j; over the two iterations both actors receive these deductions. The stores are reached after the nonweapon/zero-HP skips too. They are halfword subtraction stores without a protective clamp here. Enemy FB, a miss, or a dead target is not grounds to omit their guards.

Descriptor+18 is not read by these two final stores, but it is coupled to the preparation chain: `80095098..800950AC` adds prepared selected weapon EN at+36 to descriptor+16 and copies the sum to+18. `80094344/50/5C/68` initially clears descriptor+16/+18/+1A/+1B across the original descriptor set. Later special-effect processing can set +1A/+1B, notably `80095474/7C`; zero base weapon EN does not establish zero final extra EN.

### FB descriptor: skipped attack does not remove defensive cost ownership

The own-action FB path in descriptor builder `80094C70` has two independent skips:

- `80094D10..80094D1C` sends FB to94DCC, bypassing its own barrier-helper call94D38.
- `80094FF8..8009500C` sends FB to950E4, bypassing the selected-weapon fields and the EN addition/copy at950A8/950AC. The earlier s5!=FF branch94FE0 also skips this selected-weapon block; it is not a license to admit an unsupported support descriptor.

The builder's common state-copy stores at94E14..94E38 are descriptor+0E/+10/+12/+14, not the cost fields+16/+18. Thus, with original initialization and stable FB selection, its own builder does not introduce a weapon cost into+16/+18. It also does not clear a later received effect cost merely because it has action FB.

The opposing primary result function saves its defending descriptor pointer at stack+1FC (original a1). If the primary enters the original special/barrier path and helper953BC returns nonzero, the threshold/damage branches converge before `80095474/7C`, which write that defending descriptor's+1B and+1A. Cost therefore can be attached to the enemy's FB descriptor by the player's incoming shot. The branch is not gated by the defender choosing a weapon, and a barrier fully stopping damage still reaches the cost-store path. Primary-special qualification/bypass and actual zero descriptor values must establish that these stores do not introduce cost in this profile.

The new observed-source sequence is **E0/B0/P0/E1/producer-return**, not a fabricated B1/P1 sequence. Original evasion preparation is reached for both directions, while the FB action omits the second barrier/publication path. Resource ownership must therefore validate all four final descriptor cost fields at the proven producer return as well as P0 and commit boundaries; it cannot wait for nonexistent B1/P1 hooks. The independent owner must bind this return and its no-counter completion rather than relax the phase machine to accept missing arbitrary hooks.

The narrow zero-EN contract therefore requires, before publication, at the complete producer return, and at original commit entry/finish:

- Authenticated rifle base EN0 and prepared selected rifle EN0.
- Current neutral raw/effective status, no parts/support/variant, and exact effective special-ability exclusions. Source capability0 alone is insufficient to establish these live facts.
- Zero+16, zero+18 and zero+1A on all four relevant descriptors (`8015A428`, `801557C0`, `8015D948`, `80156278`), preserving their pointer ownership. +1B belongs to the separate special-effect/descriptor contract and cannot be overwritten to force neutrality.
- For the direct pair, actual raw EN at the immediate commit return equals its current admitted/commit-entry EN for both actors. No positive EN minimum follows from base cost0; any narrower initial-state EN restriction belongs to the profile, not an invented weapon cost.

The original absorption branch at `800959AC..80095A30` checks selected prepared weapon flag0200 and opposing prepared capability0020; it may turn damage into healing. Neutral admission must exclude the active combination rather than assume rifle EN0 excludes it. An SFC result inserted after uncontrolled PS1 special writers would not repair those side effects.

## Resource endpoints and legitimate changes

Use two different comparisons, with one owner token:

1. Admission/publication to original commit entry: the captured current resource cell, roots, actor/row/IDs, selected slot and source binding must still be the admitted ones. This catches unexpected display/rebuild/refill changes before irreversible commit. A capture containing all18 row bytes may be checked here as a fail-closed stability test; that is not a claim of perpetual row invariance.
2. Original commit entry to its unique `80095DA4` return: player resource map0 is exactly n-1; the independently managed player map1 and target map0 are unchanged under this direct, no-refill, FB profile. They are not ammunition-eligibility inputs for the rifle. Validate only explicitly bound cells with justified writer coverage; do not fill an entire18-byte expected row from the source maximum or claim all18 bytes unchanged through animation, removal or later map/turn processing.

The direct commit/helper/map-builder trace identifies only the selected map0 decrement for these finite cells. The two builder refill stores are excluded as above, and the enemy has no weapon call. This is an immediate-commit endpoint contract, not a blanket statement about every event/cleanup/recovery path. Any mismatch stops the trial; it is never repaired by host resource writes.

Whole actor/robot/pilot snapshots are explicitly **not** invariant after commit. Examples of legitimate original writes include:

- Target HP processing at `80095A64` or kill helper `80095E04`.
- Hit-related morale processing through `80095C94..80095D18`.
- Kill counter/morale changes in `80095DAC`, including other actors' morale; this helper uses temporary actorFF preparation without a resource refill.
- Original map flag20000000 set on both selected actors at `80095D64/74`.
- The weapon889-specific global counter at `80095AD4..80095BB8`, which is excluded by rifle weapon2 identity. It must not be generalized as absent for all weapon actions.

Subsequent player-first death removal, rewards/experience, scripted returns and map recovery need their own validated lifecycle. This resource audit does not infer them from an immediate count endpoint.

## Minimum owner/native obligations for implementation

The existing saber/lethal owners are architectural references only. Their opposite actor order, weapon domains, fixed HP/EN, packet context and cleanup tail cannot be copied as Gundam facts.

- New immutable profile/source binding, exact role order10→62, selected actions1/FB, unique current-capture epoch, no concurrent/nested bridge entry, and single active exchange. Bind resource root/address/count to the original actor and mount, not a caller-provided `eligible=true`.
- Live bounded, non-aliasing roots/rows and original table/mount ownership; positive player/target HP at admission and positive player HP at commit entry; no support/link/substitution or carrier route. Keep ordinary stationary action legality and response proof as separate prerequisites.
- Authenticated original BOOT/source bytes and clean code/table mappings for the relevant commit/resource chain. The standard native/backend gate must reject dirty or interpreter-forced semantic hook ranges, overlays/autocompile, replay/recording/rewind, exception/isolate modes and unowned callbacks. Pin and cover the added resource helpers, not just the old publication addresses, so modified helper code cannot evade the arithmetic proof.
- Commit entry only once after a complete player-first publication: original89/05 dispatch to957A8, exact current VM operand and caller/frame, original result/descriptor pointers, unchanged selections and current precommit resources. Static script/caller constants must be established for this new path; slot10's wait and slot11's inner display return stack are not those live commit values.
- Preserve the original call/delay-slot/CPS flow. Original helper and commit stores remain the only writers; no synchronous guest helper call, shadow decrement, restore-to-maximum or missed-shot refund.
- Unique return validation at95DA4 after its delay slot/restoration: same token, frame, latched return and original return class6001; compare the explicit ammunition/EN endpoints and published records. Mark the commit consumed once and reject a duplicate entry or finish. Never re-run commit to investigate an endpoint mismatch.
- Block save/rewind while the host exchange is live, or implement and verify full host/guest transactional serialization and restore invalidation first. A guest save alone cannot restore an exactly-once host token/RNG/resource obligation.

Native success remains unverified. Required future acceptance cases include count1→0 and10→9; miss/hit/primary-kill with one consumption each; secondary FB with none; cancel/no admission with none; stale actor/root/slot/count, count0/FF/>10, descriptor EN drift, duplicate commit, dirty helper code, support/link and restore/replay rejection. Pure synthetic tests can check guards/state transitions but cannot establish original writer execution.

## Source pins and audit method

The original PS-X EXE is1232896 bytes, load address80010000, SHA-256 `2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319`, re-read unchanged after inspection. A self-authored Python standard-library decoder was used in memory to read bounded instructions and hash spans; no game CPU was executed and no decoder/game-byte artifact was written. Existing generated C was inspected for matching control flow and original stores.

Bounded BOOT code-span hashes (end exclusive):

|CPU span|SHA-256|
|---|---|
|800957A8..80095DAC|b248219f1c6c86a77487dbf863acdb151ebb26fd76826b6bfc47ebaed6002dd1|
|80079FC4..8007A0D0|7bec608b735213a191b2f10100ae2052ab0a2aa45ce2ec5da6c7073749f9df47|
|8007CC54..8007CD28|01ed70614ceca99c36d4b7536accc85012d6aeabc42dc11a2a0447f66edd2f8d|
|800B81A4..800B84B8|a12471264632ebdf5f158a1099e68beeef906ab1f61eaa80ab8c212382e599be|
|800B627C..800B6EE8|5e2df876327873f7be47ba0aad188d33522c16c1b87c5390a82eefef48f4f35b|
|80095DAC..800961A0|14e28340780f3a76294a136354165ca5b0337303b4a84fc4d935ad9c173025e9|

References: `../campaign-mapping-review/gundam-normal-setup-slot10.md`, `gundam-player-first-candidate.md`; frozen `../sfc-gundam-rifle-source/README.md`; `../gm-saber-counter-candidate/README.md`; read-only `../sfc-gm-saber-trial/runtime_owner.cpp`, `runtime_bridge.cpp`, `publication-flags-audit.md`; `../sfc-owned-lethal-trial/admission-turn-audit.md`; `../special-effect-contract/README.md`.

Only this new authored analysis file is a deliverable. It contains no original instruction listing, BOOT/ROM/save/RAM payload, generated C, image, full table, new guest reader or runtime hook.
