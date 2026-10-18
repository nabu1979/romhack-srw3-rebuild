# Gundam rifle: one-shot nonlethal player-first owner model

2026-10-18. Authored C++17 component. Source contract: `../gundam-player-first-contract/README.md` and `rifle-resource.md`. No existing GM/runtime source was changed, no guest executed or captured, and no new license grant was added.

## Implemented boundary

`Owner` holds private state and an opaque `Token`. `begin` invokes the existing authenticated `gundam_rifle_arithmetic::evaluate_declared` on the original buffers itself. It does not accept a caller-created arithmetic/source output as an authenticated token. The current arithmetic uses the reviewed directional-v2 critical-bit projection, including the enemy's source-derived0100.

The candidate is deliberately limited to current declared HP1500/800, EN100/96, morale100/100, exact source tuple10/0/1/181→62/22/224/322, rifle2/mount1→FB, stationary range4 and the existing held source subset. Initial map flags10000000 and4 are excluded. Bit20000000 may already be set; the original commit OR does not prove that an initially set bit makes an action ineligible. Nor is SFC bit4000 identified as an action-completion bit. Selected current ammunition may be1..10, with both actual18-byte resource rows captured literally.

The source-derived core is725/hit124 in the private host tests. A prospective critical/lethal result rejects admission with owner, output token and public RNG unchanged. The model does not reroll, substitute a noncritical result, consume a rejected RNG state or fall back to PS1 after publication. A production caller must report/stop on unsupported admission; critical rejection is not a player-facing probability rule.

The one allowed sequence is:

1. `initialize` with an explicit experimental policy, nonzero reviewed contract bindings and explicit RNG state.
2. `begin`: calculate locally, retain the packet/pending RNG, and bind a current declaration and exact player-first frame. Public RNG has not advanced.
3. `evasion` direction0, `barrier` direction0.
4. `prepare_publication`: return a prospective next owner and the primary result address/flags/S2 damage only. The input owner is unchanged. The prospective owner advances RNG once and enters published0. The wrapper must commit this proposal with its checked guest publication boundary.
5. `evasion` direction1; there is no barrier1 or publication1 API/transition.
6. `producer_finish`: require original primary stores and original secondary flags/damage/display all zero, exact producer return/frame, unchanged precommit resources and all four descriptor cost/special bytes zero.
7. `commit_enter`: require original89/05, depth2 stack[11375,11E8A], records/display-completion and unchanged current resources. Authorize one original commit only.
8. `commit_finish`: require the original restored frame/return6001 and the named immediate endpoints below.
9. Ordered original removal return, inner pop and outer pop. Terminal is one-shot; it cannot return to idle or admit another exchange.

The private state prevents ordinary callers from modifying the cached packet or pending RNG. Copying an owner is intentionally supported for prospective transactions. **It does not prevent a caller from duplicating authority by running two copies.** A future bridge must own one authoritative instance, serialize/reentry-guard access and apply the prospective owner once. Tokens are process-local sequencing values, not cryptographic capabilities.

## Original commit expectations

The model produces no HP/EN/ammo writes and no secondary write proposal. At the unique immediate95DA4 return it checks:

- player HP unchanged; enemy HP reduced by the primary commit damage, still positive;
- both EN unchanged; all four descriptors' +16/+18/+1A/+1B zero;
- player persistent ammo index0 decremented1 even on miss; the remaining35 captured resource bytes unchanged, including unselected FF bytes;
- both captured map flag words OR20000000;
- player morale100 unchanged, enemy morale100→101 on hit or100 on miss under the separately declared closed direct single-pilot/no-attached-child graph;
- primary records unchanged and secondary records still zero. Display+4 is required0 at commit entry/finish but equal to damage at the earlier producer return.

These compare named mutable fields, not whole actor/pilot snapshots. Whole raw data is not assumed invariant. The exact ammo-row comparison applies only through the immediate commit boundary, not later recovery or map/turn activity. Lethal resource/removal, rewards/experience and multi-encounter behavior remain outside this first implementation.

## Important held runtime obligations

`runtime_ready()` always returns false. This is a pure owner model, with no guest-memory reader, source splicer, callback, runtime registration, lifecycle logger, save codec or native bridge.

Boundary booleans such as `current_reader_verified`, `native_contract_verified`, ordinary eligibility, neutral response, non-aliasing and closed pilot graph are **explicit external declarations**. Matching session/generation/capture/tick integers and identity digests do not prove current provenance or that those declarations are true. `source_prepared_consistent` is consumed only at E0/B0/P0/E1 while the corresponding prepared frame exists; it is not required at pre-builder admission or after the frame has returned.

A trusted future adapter still needs to prove:

- source-correct ordinary action/target rules, role continuity, current environment and response/modifier declarations;
- exact code/table/native/backend ownership and clean semantic ranges, including resource and linked-pilot enumeration;
- current bounded non-aliasing roots/actors/resources and no linked, substituted, embarked or attached-child pilot graph;
- original frame/table/selected-action/descriptor/prepared facts, with immutable digest excluding explicitly mutable fields;
- genuine causal original cleanup events rather than caller-generated attestations;
- serialized authoritative owner and all guest store/CPU/CPS/delay-slot/interrupt barriers.

The model only enforces declaration consistency, source arithmetic authentication and its own state transitions. It does not clear held readiness in source/arithmetic. It cannot authenticate arbitrary caller booleans or digests.

All rejecting calls leave owner/destination outputs unchanged. After any owned publication, a wrapper must latch a trial stop on rejection; it must not treat rejection as permission to run the rest using PS1 arithmetic. `invalidate()` makes the owner permanently unusable and performs no guest rollback. No active save/load/rewind restore is implemented. A generation change or stale token fails; it cannot repair a partially committed guest state.

## API and tests

The API is in `gundam_rifle_owner.hpp`; `gundam_rifle_owner.cpp` is the only new production translation unit. It links the unchanged pure source/arithmetic dependencies. No fixed-GM source selection or owner is linked.

Run:

    sh run_tests.sh ../../private/sfc-source/srw3-original.sfc ../../private/project/disc/SLPS_025.30

Two suites are explicitly separate:

- Synthetic state-machine tests link `test_arithmetic_double.cpp`, protected by a test-only macro. The fake arithmetic permits miss/critical/sequence coverage and makes no source-authentication claim. It is never linked into the original-input executable or production source.
- Original-input host tests link the real source/arithmetic/kernel. They authenticate both full inputs, evaluate explicit invented host declarations and RNG states, exercise the owner lifecycle, check original input hashes before/after and confirm permanent held readiness. They do not read a savestate or run a guest. Their synthetic declarations are not a successful live admission.

Debug, optimized and ASan+UBSan modes run both suites. Only LeakSanitizer is disabled for environment compatibility. Test logs contain aggregate counts and boolean limits, no ROM/RAM/stat tables or game instruction bytes. `validation.json` records final author/dependency identities. Build products in `.build` are local test artifacts, not deliverables.
