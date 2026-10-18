# Fixed-pair lethal exchange: static contract

2026-10-18. Design only. No runtime hook, generated game-source change, new game
run, observer/logger, Redux trial, ROM/save modification or publication was made.
The supplied pure test is an authored executable specification, not connected
production code. Runtime validation remains a separate parent-owned step.
The separately authorized reusable pure component is now in
[`../sfc-lethal-contract`](../sfc-lethal-contract/README.md). Neither directory
changes an existing nonlethal profile. Pure execution results are recorded in
each directory's `validation.json`; no new license grant is made here.

## Main conclusion and correction

**First-hit lethality does not cancel the counter calculation or its RNG draws
in the reviewed neutral SFC ordinary exchange.** The counter can be calculated
but never executed. The earlier provisional suggestion “first kill implies
counter draw count zero and an omitted second packet” is withdrawn.

Keep the ordered two-resolution RNG model for this fixed, manually selected
attack/counter pair. Do not turn a first lethal result into a synthetic miss,
zero-draw packet, rollback, or reseed. The required changes are the explicit
lethal domain, the distinction between generated and normalized PS1 flags, and
the original-commit endpoint contract. The existing nonlethal profile must not
be silently reinterpreted to permit lethal outcomes.

Scope remains the existing enemy Dra-C/soldier (side 0) and GM/Hayato (side 1),
same weapons, levels, terrain, neutral effects and PS1 manual actions. Vary only
admitted **current HP**, with unchanged source-derived maximum HP and no new
actor/weapon/action mapping. A neutral declaration is still not live evidence.

## 1. SFC calculation order: direct source evidence

The original SFC identity is 1,572,864 bytes, SHA-256
`1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34`.
The bounded source spans and hashes are in `evidence.json`; no source bytes or
game tables are copied into this directory.

1. CPU 02D10C initializes both result words and working damages.
2. 02D13B invokes the first prepared core; D13F/D145 onward copy its damage and
   hit into first-direction working fields. D157 calls the action preparation;
   D15A calls ordinary resolution at 02DA6C.
3. On return, D15D loads the first result word. D160 tests mask 0300 and D163
   branches to D1AF when that mask is nonzero. D165 then selects mask 0C00;
   D168 continues when zero; otherwise D16A compares it with 0C00 and D16D
   skips the counter when unequal. **8000 is not part of either test.**
4. D16F..D1A9 prepare the reverse actor/receiver/weapon and reverse core, copy
   damage/hit, and initialize the reverse result with its own bounded field.
   D1AC calls 02DBE2. The first kill flag is neither cleared nor used to bypass
   this call in the neutral, valid-counter-weapon path.
5. Counter resolution DBE2..DD3A reads its own capability/status/reaction/limit,
   hit, weapon and original receiver HP. It does not read first result 0E84 or
   0E85. In the neutral domain, DC28 consumes the reverse hit draw; a hit without
   heat/threshold-wrap consumes the reverse critical draw at DC8D. Counter
   lethality can be calculated even if the first result was already lethal.
6. The later SFC phase distinguishes calculated results from executed costs:
   D254..D265 tests first result mask 8F00 before the reverse weapon-consumption
   helper. A first kill therefore suppresses that later reverse consumption,
   without undoing the earlier draws. This is supporting static evidence, not
   a complete SFC battle-animation/HP-commit implementation.

For this pair, both heat inputs are zero and natural-critical thresholds are
3/1, so each direction consumes one draw on miss and two on hit. Total draws
are 2, 3, or 4, independent of the current-HP boundary when all other inputs and
initial RNG are held constant. In particular, two hits with first kill still
consume four draws. The shared kernel's heat/wrap cases remain separate rules,
not newly enabled trial inputs.

This is newly established static caller evidence. The earlier saved 77 final
cases and 240 hit cases do not independently execute a first-kill full exchange;
this design does not relabel them as doing so.

## 2. PS1 generated packet versus accepted commit result

Reviewed UI BOOT SHA-256:
`2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319`.
The existing source-preparation identity checks remain required.

### Generation

- 8009426C prepares and calculates both selected normal directions. The loop
  advances at 94A00..94A10; the first-kill test occurs **after** the two-direction
  loop, at 94A14..94A28.
- At publication, use the existing packet's semantic flags: context bit 0,
  hit 2, natural critical 4, lethal 8. A positive-HP neutral lethal result must
  be a hit and its damage must equal the receiver's admitted current HP.
- Preserve the original stores at 95758/9575C: result +4 and +2 both receive the
  generated damage. Do not use kill as permission to omit either store.
- The original descriptor builder copies effective current HP to descriptor
  +0E (94E0C/94E14), and maximum HP to +10 (94E18/94E20). Lowering current HP
  must not lower maximum HP. Do not put zero into the descriptor before the
  original animation consumes the result.

### First-kill normalization

After both publications, 94A24 reads result0 kill bit 8. If set and the opposite
linked-target byte at caller SP+789 is FF, 94A50/94A54 clear **only bit 8** in
result1. They leave hit/critical and result1 +2/+4 alone. Thus:

- generated flags0 = packet0 flags
- generated flags1 = packet1 flags
- commit flags0 = generated flags0
- commit flags1 = generated flags1 & ~8 when first result is lethal; otherwise
  generated flags1

This normalization is owned by the unchanged PS1 caller. The bridge must expect
it at commit entry rather than restore the cached raw packet flags. The cached
SFC packet can still describe a lethal reverse calculation which never executes.
Do not erase that packet, suppress its draws, or call its damage an applied hit.

The ordinary no-hit cleanup at 94A68..94AF4 also clears some descriptor effect
bits and critical bit 4 for misses. A correctly produced neutral miss packet
already has no critical bit. This is not authorization to accept stale flags.

### Descriptor flag namespace

Result bit 8 is the killed-result bit. Descriptor bit 8 is **not** the same
contract: 94D78..94D88 store a barrier/effect classification in descriptor bits
3..5. Never copy result flags wholesale into descriptor flags. Keep their
existing builders and consumers; the result record determines the kill branch.
The reviewed D2C40/D2C4C script consumer checks hit then kill before its ordinary
HP-ratio branch, so killed hit must retain both result bits 2 and 8.

## 3. Original commit and its bounded lethal endpoints

For this unlinked, unsubstituted pair, preserve 800957A8 and 80095DAC as the
owners of actual HP/resource/bookkeeping writes. The bridge writes no raw HP.

- Commit loops side 0 then side 1.
- 95908..95948 resolve the acting unit and, when it is its original participant,
  test that actor's current raw HP. A zero actor HP branches to 95BC0 before
  damage/kill and selected-ammo handling. The common tail still runs; this is
  **not** a skip of every remaining side effect.
- 95960/95964 test the outgoing result kill bit. On a lethal executed result,
  95970 calls 95DAC; the helper zeros receiver raw HP at 95E04. Return at 95978
  jumps to 95A68, avoiding the normal subtract writer at 95A64.
- 95A68 onward handles the acting selected resource, including 95A94 -> 79FC4.
  A first-killed counter actor bypasses that ammo path through 95948. Common
  descriptor-related EN processing at 95BC0 onward remains; retain the existing
  zero-cost assumptions and do not infer all resource fields are untouched.
- 95DAC also rebuilds the target, increments the acting pilot's kill count at
  95E84, calls 7CEA4, and performs further pilot/morale bookkeeping over other
  occupied units. It is not just “store zero.” Whole pilot/unit/resource rows
  must not be declared immutable at finish.

Let H0/H1 be admitted current HP, D0/D1 generated capped damages, and L0/L1 the
computed lethal booleans. Both HP inputs must be positive at admission.

| First result | Counter result | Executed directions | Expected final raw HP (side0, side1) |
| --- | --- | --- | --- |
| survives | survives | 0 and 1 | (H0-D1, H1-D0) |
| survives | lethal | 0 and 1 | (0, H1-D0) |
| lethal | any, including computed lethal | 0 only | (H0, 0) |

“Survives” includes a miss with damage zero. A both-computed-lethal pair is not a
mutual kill: the first result takes priority in this unlinked fixed route.

Commit admission must capture the original actor/root/result addresses and
verify result flags with the normalization above, not the old packet equality.
Require both raw HP endpoints still equal H0/H1 before original commit begins.
At the finish hook require the applicable table row, retained RNG/binding/ticket,
restored frame/registers and original map flags, then finish once at terminal
stage9. Do not move to idle stage0 or enable a second battle/save/rewind.

### Additional participant guard

Commit target resolution has a separate substitution fallback at 9585C..95878:
when map-unit +4 has bit 4, it can take the alternate unit byte at +6 even after
817EC returned FF. A new lethal profile must explicitly reject this route or
prove its destination. For the fixed-pair design, require map flag bit 4 clear
on both actors, in addition to link FF and all existing actor/row bindings.
Do not generalize from “link FF” to “no possible alternate receiver.”

### Native coverage

95DAC covers [80095DAC,800961A0), length 03F4. Its generated body has three
static direct calls: B627C, 7CEA4 and 697BC; these already belong to the current
conservative native closure. It has one normal return and no indirect call.
Add the 95DAC function gate and its dispatch continuations, and extend the
current physical 957A8/0604 range to 957A8/09F8. Retain every other backend,
exclusion and no-fallback requirement. This is the minimal direct commit
closure addition, not proof that every new kill-animation/script path is covered.

## 4. Smallest proposed implementation boundary

1. Keep old nonlethal behavior and evidence intact. Add a distinctly named
   fixed-pair lethal profile/rules identity. Do not publish lethal transactions
   under `external_prepared_two_normal_nonlethal_v1`.
2. Admit bounded positive current HP separately from fixed maximum HP. Derive
   both normal SFC inputs/cores from the already checked source and neutral
   context before P0. Retain the original HP in both directional calculations.
3. Evaluate both packets on a local RNG copy in order. Validate both before any
   publication. Preserve the two-packet phase sequence E0/B0/P0/E1/B1/P1 and
   commit the full pair after-RNG at P0 exactly once. HP-dependent draw omission
   is specifically forbidden.
4. Seal generated packets, normalized commit flags and the executed-direction
   predicate separately. Only the original caller performs flag normalization.
   A new profile may keep the existing portable field layout if its profile
   validation explicitly distinguishes semantics, but no active-save support
   is granted by that observation.
5. Extend commit guards and native kill-helper coverage as above. Preserve the
   same single-use lifetime and fail-stop rejection behavior.
6. Before enabling a real first-kill fixture, prove the actual script/animation
   cancellation and map cleanup path for this pinned route. The result consumer
   kill branch and raw actor skip are proven here; the complete displayed-counter
   suppression, map-unit removal and outer VM return are **not yet proven**.

A stage9 HP result alone cannot certify map removal or a correctly suppressed
counter animation. Also, preserving original PS1 kill-count/morale/experience
bookkeeping is not a proof of SFC-faithful campaign rewards. Those effects need
separate comparison before calling the general port complete.

## 5. HP boundaries and parent-owned validation gates

The public fixed-pair arithmetic currently yields first damage 325 / critical
650 and reverse damage 357 / critical 714. These are already published derived
fixture results, not embedded substitute weapon stats. Use source recomputation
in the real adapter and place current HP around these boundaries:

- First kill: side1 HP 324/325/326 for ordinary and 649/650/651 for critical;
  side0 HP remains 800 initially.
- Counter kill: side0 HP 356/357/358 and 713/714/715, with side1 HP900 so the
  first attack survives even if critical.
- Both computed lethal: both current HP at the relevant damage thresholds.
  Expect both packets and draws, result1 kill normalization, only first kill.
- Miss first at low HP: counter still calculated and executed. Miss counter:
  first damage applies and counter consumes just its hit draw.
- Reject HP0 at admission, HP above its unchanged maximum, stale max/current
  substitution, linked/substituted actors, unsupported effects and unknown flags.

Pure contract test: `test_contract.cpp` uses artificial cores/HP and synthetic
RNG taps, checks all 64 start pointers, first/counter/both-computed lethal,
miss/crit/ordinary boundaries and unchanged RNG consumption across HP changes.
It calls the existing packet/final/kernel composition; it does not implement a
new combat formula, serialize owner state, read ROM, or drive a game.

Later integration tests must separately cover generated-vs-commit flags,
positive and zero HP endpoints, kill-helper closure endpoints, dead-counter ammo
nonconsumption, both +2/+4 lifetimes, displayed counter suppression, original
kill animation/cleanup and normal map return. The six-site lifecycle tests must
still reject all duplicate/stale/order violations. Do not add a logger to obtain
that evidence; use the parent-approved semantic hooks and existing harness.

## Sources and evidence limits

- Original private SFC ROM and pinned UI BOOT: bounded read-only source inspection.
- Pinned generated shards136/137; shard157 only for D2C40/D2C4C result consumer.
- [SFC final report](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/integration/combat-boundary/sfc-final/REPORT_ja.md), blob e251bb5ae61377946af1ded9b584c017dc552aff.
- [SFC hit/RNG report](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/sfc/hit-resolution/REPORT_ja.md), blob 941ad7773ddb7699e6d9fcff60f541edf25e71a2.
- [PS1 result boundary](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/ps1/result-boundary/REPORT.md), blob 6bbbcb8daad6f19afef83a4e2cf75c688462b26f.
- Existing local sfc-owned-packet, sfc-resolution-kernel, sfc-exchange-state and
  sfc-owned-trial contracts. No old runtime report is counted as a new lethal run.

## 6. Concrete future owner / bridge / splice change list

This is a plan only. No existing owner, bridge, hook or generated source is
changed by this directory or by the separate pure lethal contract component.

### Owner

- Keep `external_prepared_two_normal_nonlethal_v1` and its validation unchanged.
  Introduce an explicit sibling profile for two prepared normal packets with
  potential lethality. Both resolutions remain mandatory, ordered and replayed.
- Keep `PacketKind::resolved_ordinary` for both directions; no absent or
  canceled-counter packet is necessary for first kill in this domain.
- Keep admission-before-RNG-publication, P0 commits full after-RNG once, P1 only
  delivers the cached second packet, and `finish` only after both deliveries.
  Active restore remains closed. Any wire/profile extension needs tests proving
  old readers fail closed rather than treating the new domain as old nonlethal.
- The current owner stores resolution fields only. The bridge must additionally
  seal arithmetic/generated flags, normalized commit flags, admitted HP/max HP
  and expected applied endpoints. A separate pure replayable value contract can
  provide those fields without changing the existing owner prematurely.

### Trial and bridge

- Replace the single `hp` concept only in the new profile: `maximum_hp` remains
  source-fixed and `admitted_current_hp` is explicitly checked/captured. Raw HP
  and effective robot +16 use current HP; effective +1A uses maximum HP.
- In new admission, remove the doubled-upper-bound nonlethality qualification,
  not the neutral-source/field/mapping/backend checks. Require positive current
  HP no higher than maximum, map flag4 clear, linkFF, and existing selected
  actions/resources. Compute/seal both packets before the first guest write.
- Keep E0/B0/P0/E1/B1/P1. `prepare_publication` still emits each generated packet,
  and the bridge still uses the original result +4/+2 tail stores.
- Replace only the new profile's `issued_pair` nonlethal clauses with a replay
  check of its sealed complete contract. Distinguish generated packet flags
  from later normalized guest flags. Never mutate cached RNG/results to match
  a guest normalization.
- `commit_enter` accepts the normalized flags table and the original current
  HP values. `commit_finish` uses applied endpoints, allowing one receiver HP0
  and an unchanged first actor HP after first kill. Existing frame/caller/script,
  source/rules/ticket and terminal single-use conditions stay mandatory.
- No generic result+4==0 completion assertion: a computed but suppressed counter
  can retain its unused presentation amount. No whole-row immutability across
  the original kill helper. Named resource/kill-count assertions need their own
  source-proved expectations.

### Native range and source preparation

- Add the full pinned 95DAC function and all its CPS continuation owners to the
  source/dispatch audit; extend native 957A8/0604 to 957A8/09F8.
- Pin 94A14..94A58 (post-generation normalization), 95818..9588C (alternate-unit
  resolution), 95908..95980 (dead actor and kill dispatch) and the complete
  95DAC helper. Their original branches and stores must be unchanged.
- **No new splice is required merely to calculate lethal packets or normalize
  flags.** The existing six semantic sites remain the proposed first version.
  In particular do not insert a post-first-packet counter bypass, a second HP
  writer, a death logger, or a finish hook inside 95DAC.
- If complete presentation proof later requires additional native coverage,
  extend the pinned coverage from the actual script path. Do not claim the
  95DAC-only extension proves all animation/cleanup branches.

## 7. Reaching a lethal boundary by ordinary play

### What is and is not established

No state/save was rewritten, no low-HP game fixture was manufactured, and no
second-battle UI route was executed for this design. The arithmetic supports
short same-pair chains, but actual re-engagement through normal map commands
is still unverified. A success must start from the unchanged ordinary state,
carry the actual first commit and RNG into later battles, and reach the next
selection normally. A changed-HP save is not evidence of that route.

**Changing only the HP admission guard is insufficient.** Among this pair's
first ordinary exchanges from full HP, any hit that reduces HP also enters the
original receiving-pilot morale increment path. The selected GM ammunition
can also change even when its attack misses. Thus a changed-HP next exchange
cannot simply retain every literal from the initial `raw_snapshot`.

### Additional static commit evidence

- At `95C58..95C64`, the current direction's result hit bit2 controls the
  common-tail hit path. `95C68..95C8C` then tests **that direction's acting
  actor** raw HP using row index `SP+1D0+i`. It is not a receiver-HP test.
- `95C94` passes the opposing resolved unit (`SP+1D8+(1-i)`) to `7CEA4`.
  That helper starts its pilot list with the directly associated pilot:
  `7D248` gets the unit's robot row, `7D264` its pilot row, and `7D278`
  stores the encoded pilot index. It may also enumerate related pilots;
  no new multi-pilot domain is admitted here.
- `95CE4..95CF8` visits that list, reads pilot `+9`, and increments it when
  below 150. Therefore, with both actors alive and both attacks hitting,
  each fixed pair pilot goes from morale100 to101. A first-killed reverse
  actor has HP0 and does not perform this reverse hit-morale path even when
  its generated packet says hit.
- `95A94` calls the acting selected-ammo consumer `79FC4`. For an ordinary
  finite-ammo mapping, `7A024..7A068` resolves the selected resource index,
  reads its live byte, decrements it, and writes it back. The existing GM
  selected ammo8 guard must therefore become an admitted live finite count
  with an independently checked original endpoint, not a constant reset.
  First kill bypasses the reverse acting-ammo path. The common EN tail still
  runs; keep selected zero-EN/effect assumptions.
- `95D30..95D74` sets the per-unit word flag `0x20000000` for both original
  participants. A real next-turn or counter route must retain normal action
  availability/turn processing, not clear this flag in a fixture.

These spans are pinned in `evidence.json`. The earlier short message describing
the `95C84` guard as receiver HP was provisional and is corrected here: it is
acting-actor HP, while the morale list belongs to the opposing resolved unit.

### Conditional chains, not new runtime claims

Side ordering remains `(Dra-C, GM)`. At the initial morale100 values, existing
published source-derived cores are325/357. With both live morales101 they
recompute to328/361; at102 to332/364, using the existing prepared core inputs
and evaluator. These are conditional derived results, not replacement constants
to embed in the adapter. Different hit histories mean asymmetric live morales
and must be recomputed separately.

1. Both first-battle critical hits leave HP `(86,250)`, both pilots101 and
   selected GM ammo7. A subsequent first hit is lethal in the same neutral
   context; the reverse packet is still computed and can itself be lethal,
   but the applied endpoint is `(86,0)`. The GM's second counter ammo is not
   consumed. This is the shortest candidate chain for first-kill coverage.
2. Both first-battle ordinary hits leave `(443,575)` with both pilots101.
   If the next pair is also ordinary hits, it leaves `(82,247)` with both
   pilots102. A third first ordinary hit then kills GM before counter
   execution. Do not reuse325/357 on later admissions.
3. First ordinary hit plus reverse critical hit initially leaves `(86,575)`
   with both pilots101. A next first ordinary hit leaves GM247, then an
   ordinary reverse hit kills Dra-C: `(0,247)`. This is a conditional
   counter-kill route, requiring its own naturally obtained draw sequence.

The existing explicitly synthetic `both_critical` RNG fixture has an all-zero
ring (`sfc-owned-fixtures/prepare.py`), so its four next draws remain zero if
the complete first after-state is preserved. That can support the two-battle
candidate without reseeding. It is still an explicitly synthetic RNG test,
not a production SFC seed claim and not proof that normal map operations reach
the second selection. No new RNG or game-state fixture was written here.

### Minimal narrowed integration changes for real consecutive battles

1. Keep exact actor/pilot/weapon/level/terrain/upgrades and selected normal
   action identities. Admit fresh positive current HP no higher than each
   unchanged source-derived maximum. Capture current/max separately and use
   them consistently in packet, effective-robot and descriptor checks.
2. Capture actual pilot morale and recompute prepared core from it. For the
   first two-battle candidate, the narrow known boundary is100→101, not an
   unreviewed full morale domain. Keep reaction/limit, hit derivation and
   role flags source-proved. Do not merely delete `pilot+9==100` while still
   deriving combat from `Selection.morale=100`. Both the source selection and
   prepared pilot checks must reflect the same captured live value.
3. Replace only the new profile's GM ammo8 literal with a positive admitted
   count tied to the exact same selected finite-ammo index. A two-battle
   candidate needs the verified8→7 boundary; the three-battle ordinary route
   additionally needs7→6. Reject empty/unknown/infinite-as-finite mappings.
   The static effective weapon `+39` remains1/0 and is not an ammo count.
4. Rebuild the per-exchange raw snapshot from the fresh admission. It may
   remain exact/immutable through E0/B0/P0/E1/B1/P1 within one exchange, but
   must not compare a new exchange against the previous pre-commit robot,
   pilot, unit or resource rows. Preserve the no-link/mapflag4 guards and
   all unchanged neutral/equipment constraints. Do not relax coordinates,
   row identity, frame or unrelated status merely to force a route through.
5. The current bridge is intentionally single-use: admission requires stage0
   and last_ticket0, creates ticket1, and finish reaches terminal stage9.
   Real consecutive owned battles need an explicit new-profile next-exchange
   lifecycle at a verified ordinary map/selection boundary. Retain the same
   initialized owner and after-RNG; allocate a fresh monotonic ticket, new
   identity/raw snapshot/contract and empty commit proof. Do not reset owner
   RNG, ticket history or stage to simulate initialization. Do not reuse the
   old packet seal or allow re-entry while commit is active. Both first-kill
   publications and the original outer return still have to complete.
   The smallest first integration can cap this new profile at exactly two
   owned exchanges: the original full-HP battle, then its actual next fixed
   pair battle, followed by a terminal state. The three-battle example is a
   later extension, not a reason to enable unbounded repeated admissions.
6. Keep PS1 manual selection and original turn/action availability. The same
   enemy cannot be forced to re-act by editing acted flags. Waiting through
   a legal turn boundary is a candidate, but enemy movement, other battles,
   experience/level/morale changes and range/selection may violate the fixed
   profile. Unknown encounters must fail closed rather than silently fall
   back under an owned exchange. Reversing the initiating side is not part
   of this profile. If the ordinary route cannot reach the same pinned pair,
   stop at that verified limitation rather than alter a save or broaden
   arbitrary actor selection.

This narrows the next implementation target to actual per-exchange HP,
selected ammo and live morale, plus an explicit ticket lifecycle. The pure
lethal contract deliberately does not own these resource/morale/turn writes;
the future bridge must seal the accepted live values with the existing
source/rules/mapping evidence and pass them through the original writers.
