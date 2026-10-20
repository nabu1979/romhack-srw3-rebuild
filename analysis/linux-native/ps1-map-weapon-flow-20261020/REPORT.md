# PS1 SRW3: actual MAP weapon result/display flow

2026-10-20. Bounded read-only static investigation. No implementation, build, game execution, new software, ROM download, or original asset modification occurred. This report and its README index were subsequently archived as analysis-only documentation; the implementation/runtime pause remains in force.

## Decision-relevant result

There is a concrete reusable MAP presentation layer. The lower renderer commands for damage digits and the HP gauge consume an already-created queue entry and do not recalculate hit/damage or directly write raw HP. However, the original enclosing MAP result script is not display-only: it later applies the queued signed HP delta and can enter defeat handling. Replaying that whole script after the normal battle commit can apply damage twice.

The user's proposal to reuse the MAP presentation for normal attack and counterattack remains technically plausible. The earlier comparison's objection to replacing normal combat with the entire MAP calculation path does not answer that narrower proposal. This investigation does not prove an integration works or select an implementation method.

Two important corrections to easy assumptions:

1. MAP rewards/bookkeeping are partly updated before the result animation. The SRW64 example's reward order is not evidence for PS1 ordering.
2. A queue count of zero is not display completion. The last entry is removed from the pending count before its effect executes; gauge and number renderers also overlap.

## Evidence identity and method

- Repository context read at `efb76f17ac69e25513fd3ea139c7b3019b56dcd9`.
- Existing UI-integrated BOOT `SLPS_025.30`, SHA-256 `2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319`.
- Existing generated C corresponding to that BOOT, checked against original MIPS instructions and branch/load delay behavior.
- Existing disc resource `THIRD/MAP_EFF.BIN`, ISO extent `(232428, 53889)`, read in memory only. SHA-256 `77adaac8dac57fc89dd36d74dfbdb856a16b45acbc9f7dde3545402d281106b2`.
- `MAP_EFF + offset` below means the authenticated resource's offset, not a BOOT address. Its main script is loaded at `801C0000` for this flow.
- Current governance and tech-landscape README/catalog/PSXRecomp knowledge were read. A separate method assessment found SRW64's queue/HP-ownership design useful as a checklist, while retaining same-input generated C + original MIPS was the appropriate technique. No SRW64 address, initial-state numbering, or input-return claim was imported as PS1 evidence.

Relevant existing repository references:

- `analysis/linux-native/skip-method-comparison-20261019/PS1_MAP_WEAPON_REPORT.md`
- `analysis/linux-native/sfc-normal-attack-selection-plan/verify_sources.py`
- `analysis/linux-native/sfc-map-effect-child-contract/README.md`
- `analysis/sfc-ps1-rules/ps1/result-boundary/REPORT.md`
- `analysis/sfc-ps1-rules/ps1/resource-handoff/REPORT.md`
- `analysis/sfc-ps1-rules/ps1/counter-action/REPORT.md`

The existing reports are supporting context. New facts below were checked in the saved source/input, not inferred from names such as MAP_EFF.

## 1. Weapon-type MAP and the general MAP_EFF player are separate

The prior bounded identification connects weapon type 2 to script `80011C4F -> 80011C5A -> 80011CC7 -> 80011E95`. Type originates in weapon record byte 0 high bits, copied by the effective-weapon builder `800B85B4..800B85C8`. Prior authenticated examples are High Mega Cannon (record 32), Cyflash (295), and Psyco Blaster (940); names alone are insufficient because non-MAP same-name records exist.

`80011E95` is the start of the MAP branch, not the ordinary battle's immediately preceding return opcode at `80011E94`.

The ordinary nominal MAP branch calls:

1. `80012779` from `80011E95` for initial setup.
2. `80011F51` from `80011E98`: `89/0C` prepares attacker/weapon presentation metadata; the subtype selects an `81/03` weapon visual effect. It calls the general effect wrapper `80010B6C` at `80012109`.
3. `8001210F` from `80011E9D`: resource consumption and per-target result processing.

Thus the weapon-firing visual and the later per-target damage-result display are separate uses of the general effect queue/player. In this nominal script, the firing visual is dispatched before the final per-target `89/08` calculations. Selection/preview computation is a separate matter.

`80010B6C` saves the relevant image through `81/1B/0` and jumps to the loaded MAP_EFF main script at `801C0000`. The wrapper at `80010B80` supports the resource-load/restore path. Handler `800A59E0` implements `81/1B`; the known verifier connects selector 22 to `THIRD/MAP_EFF.BIN`, with buffer `801C0000` and limit `801D0000`. The general MAP_EFF renderer is also used for non-weapon effects and ordinary targeting feedback.

## 2. Per-target calculation and state ownership

`8001210F` executes `86/00/07/00`. Handler `8008A5BC`, table-7 branch `8008A748`, reads the MAP target count at `[*8013BD78 + 0x4440]` into loop limit `8013BF82`, and calls resource helper `80079FC4` at `8008A770` with actor `8013BFFC` and weapon slot `8013C0AC` without the 0x80 modifier. This is the attack's ordinary MAP ammo/EN consumption point, outside the per-target result commit.

The target loop index is `8013BF80`; relevant target-list entries are 8 bytes at `*8013BD78 + 0x4040`, including actor at +4 and expected position at +5/+6. The loop guards additionally compare stored robot/pilot identity. `85/07/00` handler `80089684` compares the index and limit; `86/01/00/01` at `8001218E` advances the index and the branch at `80012192` returns to `8001211A` while entries remain.

Within the nominal valid-target path:

- `89/01/01` fixes the secondary actor from the current target (`80093A9C`, source `8013C13C`, destination `8013BFFD`).
- Existing pre-result scenario hooks run through `8001700A`; post-calculation hooks run through `80017026`. These dispatch scenario scripts and were not exhaustively expanded.
- `89/00/00`, target/event checks, and `89/03` prepare context/policy.
- `89/08` at `8001214E` invokes MAP calculation `80096FC4`.
- `89/09` at `8001217C` invokes MAP bookkeeping/result enqueue `80097550`.
- `8001217E` calls `80010B6C` to play the queued result before progressing to the next target.

### Calculation result records

Normal `89/04 = 8009426C` and MAP `89/08 = 80096FC4` share `8009510C` as the result producer. Its output records are:

- side 0: `8013C110`
- side 1: `8013C108`
- +0: halfword flags
- +2: final damage used for committing effects
- +4: initially the same damage, but separately consumed by presentation paths

The core computes hit/history/critical/base damage and adjustments. Result display reads recorded values; it does not call this core again. For a future adapter, the mutable +4 field must not be mistaken for an immutable final damage record.

MAP calculation loops over two sides and can call the shared producer for either, depending on action codes. At `800974EC..80097518`, it then clears the secondary result's kill flag and zeros its +2/+4 damage. Therefore it is not a normal attack/counter pair producer. Claiming that MAP never calls secondary computation or RNG would also be wrong.

## 3. MAP `89/09` does more than enqueue and does not yet write ordinary HP

`80097550` uses side-0 result `8013C110`. On first target, it clears reward/item aggregation state (`8013C124`, `8013BF84`, and fields in `*8013BD78`).

For a qualifying hit/damage/faction path it:

- invokes money helper `8007DCD8` at `8009771C` and accumulates its returned amount in `8013BF84`;
- invokes pilot EXP helper `8007DE70` at `8009774C` and accumulates the returned amount in `8013C124`;
- increments pilot kill-count halfword +6 on the applicable kill branches;
- replaces lethal queued damage with the target's current raw HP, so the later signed delta reaches zero;
- collects qualifying dropped-item/list entries;
- applies special-defense target EN cost at `80097904`;
- marks applicable actor state bits at `80097A24/80097A34`.

These are state mutations before MAP result presentation, not a final reward-only screen. Prior source reports already established that the money/EXP helpers update their underlying state, not just return predictions.

At `800979A8`, it calls `800A5C20(targetActor, effectId, signedDelta)`:

- ordinary hit: effect `0x37`
- critical: `0x38`
- guard classification: `0x0F`
- special-defense family: `0x39` without result flag 0x40, `0x3A` with it
- delta is negative damage except the qualified absorption path, which supplies a positive delta

For the checked special-defense calculation branch (`800953BC..80095438`), a nonzero defense threshold return leads to zero damage and clear 0x40 when damage does not exceed the threshold; exceeding it sets 0x40. The labels of every special-defense subtype were not audited.

A missing hit bit 0x2 branches from `80097620` to `800979B0`, bypassing this result enqueue. This proves that **this producer does not enqueue a miss entry**. It does not prove that all possible scenario hooks or other screens never show a miss message. No explicit MAP-miss text path was established in this investigation.

## 4. Queue contract and dispatch

`800A5C20` only increments pending count at gp+0x3F6 (`8013C0E6`) and writes the next 8-byte entry into `80156A68 + count*8`:

- +0: 32-bit signed delta
- +4: 16-bit actor ID
- +6: 16-bit effect ID/control bit

Entry zero is the current entry; pending entries begin at one. There is no verified capacity check in this small enqueue helper.

Main command `81` dispatches through `800A44A4`, table `801228EC`:

- 00: `800A44E8`, reset effect-selection memory
- 01: `800A44F4`, effect selection and pending-count decrement; pushes a continuation onto the original main-VM stack
- 02: `800A4618`, select current effect actor
- 03: `800A4668`, enqueue a named effect with zero delta
- 04: `800A48B4`, clear pending count
- 05: `800A48C0`, shift the next queue entry into entry zero and update current actor/position; supports a high-bit special entry case
- 06: `800A4AC4`, apply HP/EN/morale according to its operand

MAP_EFF main loop at +0x24 checks pending count, uses 81/05 at +0x2B, calls positioning helper +0x334, then 81/01 at +0x30 dispatches the effect via the relative table beginning at +0x32.

`81/01` decrements the pending count at `800A455C/800A4560` before entering the effect. It pushes continuation +0x24 when more entries remain, or cleanup +0x2CE for the last entry. Consequently, pending count zero can mean “the last effect is still running.” Effect return and the original stack continuation matter.

## 5. Concrete damage-display family

Authenticated MAP_EFF table entries connect the MAP producer's IDs to these main-script paths:

- 0x37 -> +0x70C: hit effect at +0x16A0, gauge wrapper +0x1592, number wrapper +0x1311, then HP apply at +0x71B.
- 0x38 -> +0x749: critical visual +0x16D1, then joins +0x711 for the same gauge/number/apply tail.
- 0x0F -> +0x729: guard visual +0x1761, then joins +0x711.
- 0x39 -> +0x757: special blocked visual +0x1702, returns at +0x75C without HP apply in that branch.
- 0x3A -> +0x75D: special-through visual +0x172C, then joins +0x711.

These script paths consume existing delta/effect/actor data. They do not recompute hit or damage. Do not equate a visual subtype name with a complete result-policy contract.

### Pure presentation candidates, with stateful scratch

Renderer interpreter `8005FFC4` dispatches renderer opcodes through table `8011CF5C`; opcode FB enters `80065318`, nested table `8011DAA0`.

- FB/00 (`80065354`), operand 1: resolves the queue actor's map/screen position.
- FB/04 (`80065958`): snapshots queue delta into gp+0x1C4 and initializes formatted absolute damage and display counters.
- FB/05 (`80065A18`): emits sign/digit glyphs and steps the effect record's display state.
- FB/0C (`80066724`): reads current live HP through `800B627C` and current queue delta, prepares the HP gauge's before/after state.
- FB/0D (`80066978`, continuation `80066994`): draws and steps that gauge.

These functions change renderer records, display scratch/counters and graphics state, not raw HP. They are concrete lower-level reuse candidates. They depend on global current-entry ownership and on a pre-application HP baseline. Replaying them after normal HP commit without an explicit baseline would calculate a second visual delta from the already-reduced HP.

### Raw HP writer is separate

Main VM `81/06/00` calls `800A4AC4`. It resolves the queue actor through 16-byte actor rows at `*8013BD28`, follows the linked actor when row+4 bit 0x4 requires it, obtains the raw robot index from row+2, and builds effective data through `800B627C`.

It then adds queue delta to raw HP at `*8013BD34 + rawIndex*0x1E + 0x16`, clamps to zero and effective maximum, and writes at `800A4BE8`. Operand 1 analogously writes raw EN +0x18 at `800A4C58`; operand 2 updates pilot morale with bounds and linked-group propagation. This whole main handler is not a renderer-only API.

## 6. Completion, cleanup and return boundaries

The damage family intentionally overlaps gauge and number work:

- Gauge wrapper +0x1592 launches renderer +0x15B1 and waits with main 69/01 at +0x15AE.
- Gauge renderer sets shared signal bit 1 at +0x160E **before** its incremental FB/0D loop at +0x1619 finishes. That signal is readiness for the next stage, not full gauge completion.
- Gauge later waits for bit 2 before its renderer retirement at +0x1625/+0x1626.
- Number wrapper +0x1311 launches renderer +0x133A. Its root waits for child signal bit 1, sets bits 0 and 2 at +0x136A/+0x136C, then retires at +0x136E.
- Main number wrapper waits on 69/00 and then a ten-tick wait before returning.
- Main 69 handler `800DD0D8` tests the shared signal through `8005C550` and consumes it through `8005C4E8`. Signal word is `80153554`.

Neither pending-count zero nor gauge-ready bit 1 alone proves full display completion. The original dependent chain and valid task scheduling must be preserved. Static sequencing is not proof that every renderer allocation succeeds or that all children have retired at an arbitrary host poll.

After HP apply at +0x71B, 81/02 at +0x71E resolves/selects the queue actor, then 90/03 at +0x720 (`8008BC98`) rebuilds its effective robot/pilot through `800B627C` and `800B3E90`. The `85/0B` check at +0x722 (`80089860`) reads selected raw HP +0x16: nonzero returns at +0x728; zero branches to +0x5C1. That branch executes `89/06 = 800961A0`, which performs stateful defeat handling. Checked stores include actor flags at `80096398/800963B0`, raw robot +2 bit 0x4 at `800963D0`, map occupancy clearing at `80096408`, and further linked-actor cleanup. Thus whole-effect replay can duplicate defeat handling as well as HP changes; this is not a full audit of every defeat branch. The queue loop's final continuation reaches MAP_EFF +0x2CE and its cleanup/return at +0x333; the BOOT caller resumes at `80012183`, invokes the existing `800138F2` hook, restores selection context, and increments the MAP target index.

After the last target, the nominal path calls `800121D1` (conditional aggregate-result UI path), then runs existing post-action operations at `8001219C..800121B4`, including `90/04/03`, `90/06/01`, `90/07`, `89/0B`, and UI operations. `90/04/03` (`8008BD04`, branch `8008C058`) iterates the original MAP target list and clears action/status flags; `90/07` (`8008C2D8`) removes appropriately flagged actor/raw unit/pilot records. These are not mere screen cleanup.

The nominal path sets the main script return-state byte to 0 and returns at `800121B4` to the MAP caller `80011EA0`. That return-state selector leads through `80011EAB`, the existing `800138DE` hook, then sets state 1 and returns at `80011EB2`. The nominal MAP path does not enter the nearby ordinary `89/05` branch. Adjacent commands must not be interpreted as sequential fallthrough through a branch table.

This establishes an original script-return boundary, **not a new runtime proof of live cursor input, audio restoration, save consistency, or all exceptional event returns**. Scenario hooks, renderer allocation failures, signal ownership under concurrency, special targets, and all campaign exits remain beyond this finite trace. The pending implementation/build/runtime stop remains in force.

## 7. Candidate boundary for normal attack then counter result

Design candidate only; no code was written:

1. Preserve normal attack/counter selection and the normal result producer. Capture both completed results and fixed actor/raw-unit/weapon identities before shared globals can be reused.
2. Create presentation records that explicitly identify source actor, recipient actor, result flags/outcome, signed HP delta, immutable before HP/max HP, and final damage. Display the initial attack on its recipient and the counter on the original attacker only if the normal calculation says that counter occurred. Do not decide counter eligibility from a MAP path.
3. Reuse the authenticated visual/digit/gauge portions with a defined current-entry lease and renderer completion contract. Do not invoke MAP `89/08` or `89/09`, and do not blindly replay the original damage tail containing `81/06/00` and defeat handling.
4. Keep a single owner for canonical HP/EN/ammo/reward/kill/event changes. Retaining the original normal commit `89/05 = 800957A8` exactly once is one plausible candidate; it requires a display-only presentation boundary and proper before-HP snapshots. Alternatively, moving commit ownership to a MAP-like queue is a larger semantic change and is not established here.
5. Preserve special defense, absorption, zero damage, linked/substitute targets, kill-before-counter, no-counter, and original normal postlude semantics. Missing values must not be silently treated as zero. Presentation completion must precede reuse of queue globals and control return.

The basic attack/counter direction reversal is structurally easy to express with two presentation records. Correct state ownership, special cases, and termination are the real integration work. This finding supports a bounded prototype proposal after approval, not a promise that merely adding a reverse entry is sufficient.

## 8. Smallest useful next validation, requiring separate runtime/implementation approval

The next step should test a presentation-only boundary against a saved normal attack/counter case, with normal gameplay result ownership retained. Before changing code, the proposed contract should fix exactly which existing display scripts are invoked and how their before-HP input is supplied while excluding 81/06 and defeat mutations.

A minimal paired observation should record: normal result flags/+2 values, fixed actor/raw IDs, HP/EN/ammo before/after, reward/kill changes, original normal commit count, RNG call sequence, queue-current-entry lifetime, renderer signals/retirement, and first subsequent map input. Start with a nonlethal attack plus counter; then bounded miss/no-counter, lethal first hit, guard and zero-damage special-defense checks. This is a suggested validation scope, not work already authorized or performed.

Stop point: source tracing has identified the presentation/state boundary and original nominal return chain. It cannot prove executable integration, correct pixels/timing, or actual input responsiveness without the separately paused runtime work. No further broad reverse engineering is needed to state that boundary.
