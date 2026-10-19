# Bounded ordinary manual-counter saber native integration

Authored experimental integration. `native_ready=false`. This directory contains the build recipe and host/stub verification; a real game result is a separate artifact. There is one production boot Runtime/Lifetime, no PST or fixture bootstrap, and one admitted saber encounter per process in this first endpoint.

## Scope

Cold ordinary CONTINUE and SYS Save use the frozen card state machine. Normal map-menu, Wait/turn and movement commands retain their original PS1 behavior. They do not create player-action authority. The old v7 player-origin token is absent, including its valid-blank-cell capture rejection. The actual secondary-weapon writer and original Start/event return must establish the separate finite enemy-first GM-saber receipt. Default counter choice without executing the manual weapon writer is insufficient.

Only the owner package's exact actor/weapon/source/numeric limits are admitted. Defend, evade, other actors, other weapons, lethal or special encounters are not converted to this saber case. Common ordinary producer admission and owned helper entries stop on unsupported input; no failed admission falls back to PS1 arithmetic. MAP/special/global battle-entry coverage and complete SFC movement/campaign behavior are not established. This target is not a general-play product.

## Ordering

- Strict explicit configuration, root validation, whole-source authentication and Endpoint/card allocations finish before the durable next-boot reservation.
- Only the production Runtime owns the Session. Ordinary load increments progress lineage at its established map-completion boundary; it never reseeds or rewinds the ring.
- Card begin acquires the sole card lease before erasing pending selection/owner caches. Progress apply or successful Save write requires another cache invalidation and exact operation-bound acknowledgement. A previously admitted endpoint stays consumed.
- Receipt notifications run only outside an active battle/card lease. Active battle notifications continue through the original owned commit/cleanup contract.
- P0 is prepared, the original store-cycle barrier runs, executable/backend guards and complete preparation run again, the pending token is checked, and the bounded flags store/readback and acceptance occur under one callback exclusion. Original generated code retains its damage stores. Post-effect failure is fail-stop, without a rollback claim.
- P0 is the sole ring-publication transition; P1 is cached. Every other host seam checks the expected ring. Exact original final cleanup returns the lease to idle. Normal exit checks completed/admitted counts and ring equality.
- Restore, fixture bootstrap, host reboot and snapshot/rewind remain blocked. There are no guest-value or RNG-value logs. Existing fixed host lifecycle outcomes and failure classifications are used.

The admitted-record guard retains exact high header/status words and full HP/morale/stage/parts/terrain constraints. Current coordinates and EN come from the original manual receipt. A legitimate case outside those limits is still unsupported; a native rejection is not proof of a game defect.

## Source/build recipe

Base: preserved `private/sfc-production-card-native-o2-v1`. Replace exactly the old production Host, card wrapper and backend objects. Compile 17 TUs, reuse 455, link 472. Exactly one production Session remains. No old player token, neutral/private owner or v1/v2 Session object is linked. The old immutable saber source and packet verifiers are the only allowed files from the GM trial directory.

Main, restore and generated C are reused. The existing four shared shards are compared by the frozen whole-source normalization proof for all 11 saber/rifle common battle hooks; the existing two before and two after card callbacks retain their exact reverse recipe. No callback is newly inserted. Each source/object/library/header is checked before and after build, and final symbols must contain the new Host/Endpoint/owner/receipt with no old owner/token/test namespace.

Commands from project root:

```
sh public/sfc-production-ordinary-saber-runtime/run_tests.sh
python3 -B public/sfc-production-ordinary-saber-runtime/test_builder.py
python3 -B public/sfc-production-ordinary-saber-runtime/build_o2.py --verify-only
python3 -B public/sfc-production-ordinary-saber-runtime/build_o2.py --output /tmp/sfc-production-ordinary-saber-native-o2-v1
```

Required native environment, in addition to the existing normal platform harness:

```
SRW_SFC_RUNTIME_MODE=ordinary_saber_counter_once_v1
SRW_SFC_CARD_RUNTIME=ordinary_sys_only_v1
SRW_SFC_BOOT_POLICY=reserve_warmup_plus_one_v1
SRW_SFC_STATE_ROOT=<new explicit absolute private 0700 test directory>
SRW_SFC_OWNED_ROM=<exact existing authenticated local SFC source>
SRW_SFC_OWNED_BOOT=<exact existing authenticated local BOOT source>
SRW_SFC_PROFILE_OUTCOME_AUDIT=1
```

Remove all other SRW_SFC_* selectors, PSX_LOAD_SLOT and PSX_SRW_VISUAL_* options. Do not copy seed/PST fixtures. A normal test SYS card may be copied to the separate harness card area, preserving the source card. Source files and user seeds/saves are not build outputs.

## Verification

Host tests feed the actual authenticated original-instruction evaluator's finite writer/Start/event return witnesses into synthetic RAM and the real C ABI. They exercise two synthetic cold boots, card Save/load/cancel, blank map-menu VM pass-through, exact manual receipt, admission, P0/P1, original commit/cleanup and Save after battle. Negative subprocesses verify unsupported battle, restore, recursion, backend/source/native-range failures, active card/exit, post-apply error, stale publication and store readback failure. A synthetic record change during the backend recheck after first preparation is rejected by the second preparation before publication. No game execution, live record collection or real user entropy is used by these tests.

The CPU header's store barrier is inline and is a no-op in the pinned no-overlay target. Tests do not substitute a separate external function for that inline implementation. Their between-preparation mutation is injected in the backend stub.

No new license grant. Existing third-party/dependency notices retain only their original scope.
