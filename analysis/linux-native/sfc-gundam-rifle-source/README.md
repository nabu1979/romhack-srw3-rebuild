# Gundam rifle: authenticated source and held qualification subset

2026-10-18. New independent C++17 component, authored only in this directory. Existing components, original inputs and runtime are unchanged. No game/emulator/guest execution, old observer, save reading, source edits, GitHub writes or new license grant.

## Completed boundary

`decode_sources(rom, ui_boot, request, output)` accepts only:

- Current UI revision; scenario selector 1; player map10/row0/robot1/pilot181; rifle2/mount1.
- Enemy map62/row22/robot224/pilot322, with SFC unit135 and **both** pilot-record aliases 161/169 retained. It does not select a new campaign person or substitute same-type map64/row20.
- The unchanged public `scene1_source_adapter::decode_scene1_sources` authenticates exact original SFC and UI BOOT buffers and resolves the player to SFC scenario0/unit39/pilot3/weapon56/mount1. The wrapper narrows the adapter's larger public scope to the current UI rifle only.
- This component's own bounded reader independently decodes the enemy pilot/unit/growth, both enemy mount lists, player rifle resource metadata, space ranks/coefficients, and scenario0/tileset2 tile-candidate consensus. It is not a wrapper around fixed GM source selections.

Source output is a scalar audit snapshot, not an authentication token. No production entry accepts an audit snapshot as source input. `qualify_subset` reauthenticates and decodes original buffers itself; it never trusts a caller-modified source result. Every failure and allocation exception preserves output. Inputs are const host buffers, whose lifetime and freedom from concurrent mutation remain the caller's responsibility.

## Static decoding

- SFC bank04 high-half pointers, exact selected offsets, two enemy pilot aliases pointing to the same record, bounded record accesses.
- Growth descriptor selects attack/piloting/accuracy/reaction/SP streams. Each selected pointer and target is checked, all 40 growth pointers are used only to establish the next-distinct boundary, and each selected extent must be exactly 50 bytes. Neither complete tables nor growth bytes are returned.
- PS1 self-relative table roots and entries are checked for bounded table counts, alignment, overflow, target outside the pointer table, exact selected record locations and readable record widths.
- Bounded terminated mount scans reject conditional entries, duplicate weapon IDs, duplicate slots, unknown requested mounts and unterminated lists. Enemy lists must contain exactly SFC51-slot0 and61-slot1, and separately PS1 826-slot0 and825-slot1. Both lists have maximum range1; PS1 lower bounds are also checked at1. **No new 826↔61 combat correspondence is created.**
- Rifle: SFC attributes0120, upper4, managed group0, maxammo10, baseEN0, threshold0, space rank7. PS1 rifle2/mount1 has group1→map0, range1..4, maxammo10, baseEN0 and qualification0. No SFC global minimum range is invented.
- Space metadata reads original pilot/unit ranks, joint coefficient, unit size coefficient and capability. Tile classes24/36/37/38 are only the existing scenario0/tileset2 candidate set; all hit/damage coefficients must agree. `exact_class_unresolved()` always returns true. There is no PS1 tile24→SFC class24 conversion, and no general map/terrain resolver.

Raw source values are not grown in `decode_sources`. The subset calculation reuses the unchanged growth implementation once per actor and the public scene1 builder for player growth/stage-zero mech validation. Enemy stage-zero armor/limit remain its raw source values. No damage, hit, critical, prepared battle input, result flags or packet is computed here.

## Immutable initial-role metadata

The two original source deployment candidates at file0x302C0 and0x302C8 are independently hash-checked, decoded as unit135/pilot161/L4, and required to agree. Their packed flags are used for initial policy low bits and the documented initial critical-halving projection. Both yield policy00 and halving enabled. The exact policy producer/preservation/projection spans are also hash-checked:

- 00A768..00A770 → file0x2768, 8 bytes
- 00A811..00A819 → file0x2811, 8 bytes
- 009BAB..009BB4 → file0x1BAB, 9 bytes

`InitialRoleMetadata` has no public value constructor or setter. Only successful authenticated production decoding can mark it source-authenticated. Its `establishes_current_policy()` always returns false. These are bounded **initial-role source facts**; they neither observe current SFC state nor derive policy from PS1 raw status. The live declaration separately requires preserved initial enemy role and neutral state. Changed/unknown role fails the subset check. No response policy override, effective response selection, or no-counter draw schedule is exposed.

## Current-fact declaration contract

`qualify_subset` accepts explicit caller-provided `LiveFacts` and a separate `AdmissionMoment`. Its return `Error::none` means only that the currently implemented subset checks passed.

- Origin must explicitly say caller-current-capture; saved, unknown and synthetic origins fail. Session, generation, capture and tick must all be nonzero and exactly equal the admission moment. These are **caller declaration consistency checks**, not live provenance authentication. The component cannot know whether a caller lied, reused old values or supplied the same invented numbers twice. There is no trusted reader registration or live source reader in this module.
- Exact player/enemy identity, scenario1/map1, selected attacker10/target62, selected rifle2/slot1, PS1 action1/FB are checked. FB is retained solely as an observed PS1 context value; it is not translated to SFC none/defend/evade.
- Player action-origin coordinates must equal current coordinates. Only the **attacker** is subject to this check. Enemy action-origin is ignored, so a target that moved on its previous turn is not rejected and callers need not fabricate its old coordinates.
- Coordinate domain0..63, Manhattan distance exactly4 and declared distance-map value4 are checked. This does not prove the PS1 distance-map producer or all SFC target-relation rules.
- The deliberately narrow candidate requires player L8, enemy L4, morale100/100, explicit neutral pilot/unit and absent parts, zero special/part counts, no link/embark/special action, all four machine stages0 and selected rifle stage0.
- HP must be positive and no greater than explicitly declared current maxHP (max65535); EN must not exceed explicitly declared current maxEN (max255). These are scalar bounds, not a complete maximum-stat or commit contract.
- Current selected ammo must be1..10 and bind to player map10/row0/robot1/pilot181, weapon slot1 and resource map0. Zero and FF are rejected. FF is never repaired to10 or interpreted as the SFC lazy-init sentinel. HP/EN/ammo are never filled from a save or source default.
- Explicit environment mode9, movement environment1 for both actors and PS1 tile24 for both retain the existing narrow space-role declaration. This does not independently prove the cross-version current environment correspondence.

The SFC ordinary attack route is00979A→0098C7→0099EF, not the counter-only02D8A6 filter. Rifle0120 does not meet the moved-weapon attribute exception `(attributes & 00C8) == 0088`, nor the range1 exception. The player-stationary gate is therefore mandatory. This implementation deliberately does not infer full ordinary eligibility from range, resources, action byte or a caller boolean; target relation masks, ordinary turn/action context, unresolved exclusion bit4000, linked-target resolution and other ordinary command rules remain unresolved. Bit4000 is never named “already acted.”

## Held output cannot become battle-ready

`Qualification` is default-constructible only as unchecked, has no public value constructor, and can only be populated by `qualify_subset`. No response enum, `eligible=true`, or “ready” variant exists.

Even after success:

- `subset_checked()` is true.
- `battle_ready()`, `ordinary_attack_eligible()` and `effective_response_resolved()` are always false.
- All six held-contract bits remain set: ordinary action/target semantics; effective enemy nonweapon response; single resource commit; player-first result/cleanup; RNG/restore lifecycle; trusted current-reader binding.

Consumers must not treat `Error::none`, source authentication, policy00 or out-of-range enemy mounts as full admission. In particular, enemy weapon range exclusion does not mean “enemy does nothing.” The policy00 no-candidate branch and its prospective0400 result, any lethal/suppressed-counter draw schedule, and PS1 FB semantics are outside this component. No caller input can turn those permanent held accessors true.

Remaining integration includes a trusted current capture/ownership reader, source-correct ordinary action/target binding, effective response and draw contracts, player-first publication and lethal cleanup/reward/experience, finite ammo's exactly-once original writer including miss/cancel/first kill, extra EN descriptors/writers, and restore invalidation. No RNG, result publication, ammo writer, commit, guest reader, live registration, runtime hook or packet implementation is present.

## Reused unchanged code

Linked production source files:

- `../scene1-source-adapter/scene1_source_adapter.cpp` through its public API
- `../scene1-actor-mapping/scene1_actor_mapping.cpp`
- `../sfc-growth-input/sfc_growth_input.cpp`
- `../sfc-mech-input/sfc_mech_input.cpp`
- Only the existing SHA-256 header utility from `../sfc-fixed-exchange/sha256.hpp`

The reader in `gundam_rifle_source.cpp` is independently authored. Fixed GM `selections`, `derive_actor`, replay/terrain code, prepared/core execution and existing runtime owners are not imported or linked. No existing source/API was edited. New files carry no MIT/SPDX or other new license grant; existing dependency notices are unchanged.

## Verification

Run from this directory:

    ./run_tests.sh
    ./verify_private_sources.sh ../../private/sfc-source/srw3-original.sfc ../../private/project/disc/SLPS_025.30

The tests compile and execute only authored host C++ code and unchanged pure arithmetic/hash dependencies. Debug, optimized and ASan+UBSan use the same suites; only LeakSanitizer is disabled for environment compatibility. Synthetic fixtures invent their values; they are not copied ROM/RAM/save arrays. Test-only seams require build macros and are absent from the production object. They cannot construct an authenticated initial role or a production qualification. Synthetic source's scene1 authenticated revision remains unknown.

The private CLI reports aggregate checks, full-input hashes and boolean boundaries only, never game bytes or actor/stat tables. It independently recomputes selected growth arithmetic in memory, verifies failure-output preservation, wrong tuple/revision/hash/size, source-role hashes and consensus, held success, finite ammo endpoints, saved-origin/changed-role rejection, input buffer hashes and final file-reread hashes. Its successful qualification is explicitly hypothetical host-test input, not a current-game admission or gameplay observation.

See `tests.log`, `private-verification.log`, `validation.json`, and `source_provenance.json` for results and hashes. No generated binaries or private input payloads are deliverables.
