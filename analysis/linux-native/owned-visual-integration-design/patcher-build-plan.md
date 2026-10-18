# Proposed source preparation and isolated build

This file is a plan, not a runnable preparation command. The new patcher/build helper does not exist yet.

## New public patcher

Suggested location: `public/owned-visual-integration-v1/prepare_combined.py`.
Suggested new output: `private/owned-visual-prepared-v1/`.
Suggested new binary directory: `private/owned-visual-native-o2-v1/`.
All destinations must be absent and below the explicit private root; reject symlink/ancestor overlap with any input. Default mode verifies in memory. Emission requires an explicit private output. No game-derived source goes to stdout/public files.

Inputs to pin:

- Original BOOT and generated dispatcher, plus original shards 115,122,123,136,137,158,172.
- The exact owned-v4 build source manifest, owned preparation script and every selected SFC source/header dependency.
- Frozen visual game admission-v3 preparation chain (including v6 recipe), wait-v3 preparation chain, host ABI and scope headers.
- Frozen wait-v3 binary, build plan, object map, every reused object/source, existing shared headers and normal/state input pins.

Do not feed a previously patched shard into either original preparer. Both correctly require pristine source hashes. Instead verify both preparations independently from original bytes, calculate all insertions in original coordinates, and merge them deterministically. Owned additions precede visual additions at the shared declaration, commit-entry and commit-tail offsets.

Blind sequential application is unsafe: adding owned to visual can put owned before visual at the entry but after visual at the tail; adding visual to owned violates visual's pre-tail flush anchor check. Do not remove either preparer's hash/anchor checks to work around this. A new composition layer must explicitly verify the combined placement and restore each original prepared image by removing the other feature's spans.

For a minimal delta build, emit only:

- `SLPS_025.30_full_136.c`: exactly the existing owned-v4 prepared shard.
- `SLPS_025.30_full_137.c`: both integrations, with the ordering above.
- Combined manifest with both input identities, every added span's owner/position/order, restoration results, store/CPS checks and output hashes.
- A component source/include manifest selecting the unchanged eleven SFC component translation units and their pinned headers. Optional private copies must preserve their relative directory layout; compilation from unchanged hash-pinned public sources is also sufficient and involves no edits to them.

Reuse the other visual prepared shards and shard172 from the frozen base object map. Do not regenerate them in a subtly different profile. Across the ordinary game hooks there are 22 notifications at 20 distinct semantic positions (16 visual plus 6 owned, with two shared). The two separate native wait edges on shard172 are already present in the base; they are not new shared commit hooks.

Required checks before any emission:

- Unique owner and anchor for every hook; no unrecognized coincident insertion.
- Strip visual additions from combined137 equals owned-v4 prepared137 exactly.
- Strip owned additions equals visual admission-v3 prepared137 exactly.
- Strip both equals original137; original guest stores, original commit seven intermediate CPS calls, final latched target and IRQ/CPS handoff retained.
- Owned136 exact reproduction. The current in-memory candidate combined137 hash is 7c8283ffc142067d5f9e58d0331babf6aec4d406bce3bb38c840942486dae982; formatting/order changes must be reviewed and re-pinned rather than silently accepted.
- Visual decoder/runtime bridge, all predicates, SFC source/profile/RNG binding, native ranges and blocker setters are unchanged.
- Runtime host, IRQ, memory, cycles, SPU, CD, GPU and wait files unchanged from wait-v3. No IRQ dedup experiment, profiler companion or new logging added.

## Isolated O2 link

Use `private/visual-wait-native-o2-v3/build-plan.json` and object map, not the normal Debug base or the owned-v4 link line. The wait-v3 base has 449 unique objects and no SFC component already linked.

Replace its original136 object and visual-only137 object with the two newly prepared O2 objects. Add the eleven unchanged SFC translation units:

1. sfc-owned-trial/runtime_bridge.cpp
2. sfc-owned-trial/owned_trial.cpp
3. sfc-owned-packet/sfc_owned_packet.cpp
4. sfc-exchange-state/sfc_exchange_state.cpp
5. sfc-rng-wire/sfc_rng_wire.cpp
6. sfc-resolution-kernel/sfc_resolution_kernel.cpp
7. sfc-fixed-exchange/fixed_exchange.cpp
8. sfc-growth-input/sfc_growth_input.cpp
9. sfc-mech-input/sfc_mech_input.cpp
10. sfc-prepared-input/sfc_prepared_input.cpp
11. sfc-core/sfc_core.cpp

Expected: 13 compile steps, 447 reused objects, 2 replacements, 11 additions, 460 unique linked objects. Recompile the components under the base O2/C++17 and backend defines rather than importing old Debug objects. The existing SFC native builder documents its required include directories. New private generated/feature include paths must precede fallback original paths. Use only one visual scope object, one title decoder/bridge pair and one wait planner/runtime pair.

CPUState and the existing psx_cycles, psx_memory and interrupts headers were compared between the approved original runtime and wait-v3 and are byte-identical. Existing runtime symbols used by the SFC bridge retain their signatures. This supports reuse but is not a substitute for actual compilation/linking.

The builder should verify every input source/object/header and all three original binary hashes before and after linking; save the exact commands and object map. Write output, dependency files and logs only under the new private output. Copy ordinary assets/configuration without overwriting either original build. No shared runtime TU needs recompilation for this composition.

## Tests before a game trial

- Composition negative tests: wrong original/authored hash, missing/ambiguous anchor, prepatched input, unintended collision, reversed shared-hook order, modified final return, existing output and input/output alias. Verify failure emits no partial usable build.
- Source restoration tests above, plus declaration and C ABI symbol uniqueness.
- Combined ordering fakehost: SFC enter then visual enter; original commit tail then SFC finish then visual tail. An SFC rejection cannot reach visual normal-end; visual cancellation cannot reset SFC state/blockers. Disabled SFC preserves the frozen visual source behavior.
- Existing pure SFC ordinary/critical/miss arithmetic and visual exact secondary predicate/primary restriction remain unchanged. The pair3/2 is positive;7/6 and1/0 are visual-negative without weakening the SFC result protocol.
- Actual O2 compile/link must resolve all existing symbols and prove each replaced/reused object belongs to the manifest. No new gameplay measurement follows merely from successful linking.

## First authorized normal-control comparison

First require the combined ordinary fixture to finish with no Square, then the same explicit fixture with a normal fresh Square edge. Use separate copies of original slot7 and separate private process directories. Keep all four SFC environment inputs, software scope capabilities and existing one-frame input practice; do not invent another seed or change selected actions.

Positive Square run must show both existing SFC publications (325/357, flags3/2), one original SFC commit-tail completion, visual begin1/normal_end1/cancel0, wait applications greater than zero, held then resumed composed present, expected GM575/900 endpoint and ordinary map/next-prompt progression, then process exit0. Existing publication fields are feature result messages, not permission for new guest dumps.

A no-Square comparison keeps normal PS1 confirmation/action choice. Report any intended input difference between ordinary confirmation and Square confirmation. Before/after images should be compared with the same SFC fixture, not with the old PS1-only endpoint. Preserve all failures; a conditional refusal is not a successful skip. Reusing an old held-present timing constant is unsafe because SFC replaces some calculation work; stage the existing present request from observed lifecycle begin, and label timing bounds correctly.

Save/rewind remain blocked throughout after SFC admission, including after visual normal-end. Do not test an active restore as though it were permitted. A later second battle is still outside the SFC trial. Dummy audio runs cannot prove audible cleanup. No performance claim should precede the combined lifecycle/result comparison.
