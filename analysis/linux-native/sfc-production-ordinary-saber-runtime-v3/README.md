# Bounded ordinary manual-counter saber native integration v3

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
sh public/sfc-production-ordinary-saber-runtime-v3/run_tests.sh
python3 -B public/sfc-production-ordinary-saber-runtime-v3/test_builder.py
python3 -B public/sfc-production-ordinary-saber-runtime-v3/build_o2.py --verify-only
python3 -B public/sfc-production-ordinary-saber-runtime-v3/build_o2.py --output /tmp/sfc-production-ordinary-saber-native-o2-v3
```

Required native environment, in addition to the existing normal platform harness:

```
SRW_SFC_RUNTIME_MODE=ordinary_saber_counter_once_v3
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

## Scenario-index correction and source preservation

The v1 receipt incorrectly promoted an unrelated low nibble into the archive
scenario index. V2 admits only the original scenario-1 body and the real
event-11 no-dialogue route. EB comparisons are executed by the original game,
then each actual flag/result/operand is checked; no live roster is guessed.
The old source/runtime/run001 remain preserved. This is a source-contract
correction, not a change to the game scenario, actor statistics or manual choice.

`verify_revision.py` proves that six Host/wrapper/backend files differ from
v2 only in explicit v3 namespaces/includes/config mode and the fixed first-
discard classification. Boot/card/publication ordering and all guards remain
unchanged. No new executable span or generated callback is added. Source/header
closure and final symbols reject both old ordinary owner/receipt generations.
Transitive receipt/owner dependency pins are checked before and after build.

## V3 finite correction and diagnostic boundary

The original 12779 action-kind table sends 0/1/3/4/5/6/7 to the same return.
The receipt accepts only that set and checks each exact actual raw/operand;
2 and values above 7 still invalidate the candidate. Original-MIPS source tests
cover every leaf byte and all eight bounded table entries. The run004 cause
was not recorded, so this correction is not presented as its confirmed cause.

There are eight fixed discard reason strings. Only the first existing discard
per process prints one reason, derived from its already-executed predicate.
No new guest read or exported value is used. Existing successful outcome lines
are unchanged. A host C-ABI test discards twice, sees one reason line, and checks
no RNG publication; a successful kind-7 flow sees no diagnostic line.

The builder defines OUTPUT_PREFIX once as the documented v3 prefix. Tests
accept a fresh v3 output and reject v1/v2/lookalike/occupied outputs. This closes
the v2 README/prefix mismatch without changing the preserved v2 recipe.

Host C-ABI regression passes 345 parent assertions per mode at O0, O2/NDEBUG
and ASan/UBSan, plus child assertions. Recipe tests pass four cases in each
Python mode. Preflight counts are recorded separately after verification.
These host and source results are not a new native gameplay result.

## Requested stop checkpoint

The requested stop was received after the host regressions and while recipe
checks were running. Those bounded checks finished successfully. No v3 native
compilation, link, game launch, new seed generation or actual-card operation
was started. In build-preflight.json, compiled/linked/reused are planned recipe
counts only; output_written=false confirms verify-only mode. There is no v3
native binary or gameplay acceptance result.

After explicit resumption, the next step is the documented fresh /tmp v3 build,
then a new isolated native run with private ordinary-saber-turn-driver-v4. Its
input loop/acceptance contract is unchanged from v3; only build schema, runtime
mode and result schema were revised. The preserved reduced replay requires
visual title confirmation. Native evaluation must determine whether the finite
kind correction passes; if another candidate is discarded, only the approved
first fixed reason may identify its existing guard. Run004's actual discard
cause remains unconfirmed. Existing versions/runs/cards/archives stay preserved.
