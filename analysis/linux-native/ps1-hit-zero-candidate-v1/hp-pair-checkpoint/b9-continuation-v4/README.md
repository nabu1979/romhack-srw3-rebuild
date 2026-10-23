# B9 callback continuation candidate (isolated)

This is a host-side ownership-contract correction, not a game-script, calculation, input-state or admission change. The original immutable binary and previous candidate remain unchanged. These sources are not yet production adoption.

## Evidence motivating the correction

Natural run123, without reload after its initial HP10 input, completed the zero/positive-counter display, four original fallbacks and an old-profile positive defense display. Enemy64's lethal defense result (flags43, damage12) entered the original GM withdrawal dialogue. The host then rejected a legal callback stack push as `return_depth`; the next Square reaction was not rearmed. This is an adoption blocker, not a successful cancellation. The first isolated B9 implementation passed host tests but run127 rejected the second callback because the initial static design assumed replay would only return6007. Read-only run129 identified the source-confirmed second path (CAFD0 argument4, CAFD4 argument7 → B2130). This failed first design is retained as evidence, not counted as runtime success. Run123 was interrupted after preserving the evidence; no normal runtime exit result was recorded.

A separate read-only logging binary reproduced the exact rejection in run126, which exited normally. B9 at operand80192A36, sub2, dispatcher800CACDC changed depth8→9, preserved the eight return-prefix entries, placed opcode address80192A35 in slot8, selected callback8001637C and returned6000. Original handler800CAD98 rewinds the operand and calls800B2130 with script index22; the helper performs this push. The callback's08 returns to the B9 opcode for its normal retry.

## Narrow contract

Only the existing enemy-base6 shared dynamic continuation with prefix11E6E/1702E admits this one source-pinned callback. The lease records the finite two-stage sequence per confirmed transaction; a corresponding exact08 pop is required. The next dispatch must replay the same B9. It may follow the statically supported same-depth6007 branch, or the observed second callback: depth9, return slot80192A3D, entry800163B3 and return6000. That second callback retains its bottom return slot while ordinary nested calls run, then its exact terminal08 must pop to80192A3D. The next dispatch must be the original F0 at80192A3E. No third callback push is admitted. Unresolved callbacks/replays cannot close the shared phase. Source hashes remain required through the transaction. No general opcode/depth exception, forced unlock, result editing or gameplay modification is introduced.

`native_binding.cpp/.h` are isolated copies of the existing binding. `native_bridge.cpp` is the existing candidate bridge copied unchanged and recompiled against the new Binding layout. The existing presentation and nine-hook allocator shard objects are reused. `build.py` preserves hashes of both prior binaries.

## Validation status

Host tests include the previous binding suite, finite A/B-stage malformed push/pop/replay/join cases, ordinary nested05/08 within B, and mutation rejection for each of12 source pins. Final O2/UBSan/ASan executables each passed8900 checks; TEST_RESULTS.json separates the corrected test-wrapper issue from executable results. The unchanged presentation/pool/profile/sound suite completed in O2, UBSan and ASan, including 716800 old-profile parity cases per mode. Runtime validation and final saved result are recorded separately; passing host tests alone does not establish the full enemy phase or whole-project completion.

Private RAM fixtures, game code, PSTs and runtime binaries are not repository deliverables. The test accepts a local legally supplied two-MiB RAM fixture containing the pinned source spans.

The v2 finite callback candidate reached the original dialogue, but run130/133 still rejected its exact `52/00` text-input wait as `dispatch_interactive`. It did not commit/rearm successfully. Run134 read-only diagnostic identified operand80016519, depth10, B-stage active, nested return800163C5. Any pending fix must authenticate that dialogue site separately in both Binding and Machine, not authorize generic interactive continuations.

## v3 dedicated withdrawal-dialogue receipt

The observed input wait is not a fresh battle prompt: it is `52/00` at operand80016519, native dispatcher8006B608/subhandler8006B64C, depth10 with retained shared prefix and nested return800163C5. Only this site while the second callback owns slot8=80192A3D receives the new `withdrawal_16519` proof. Both Binding and Machine reject ordinary interactive calls without that dedicated proof. The already-consumed input token remains locked; its confirmation callback cannot turn a Square press into another battle receipt.

The pinned mask16 source enables six ordered input choices plus no-input. Its only native return values are5003,5005,5007,5009,500B,500D,500F. The handler has no guest stores or calls; both layers require unchanged operand/depth/prefix/native return ownership. This does not compare a volatile pre-call input sample with a later return. Other dialogue sites/branches remain unsupported until independently justified.

The isolated v3 build compiles Binding, bridge, source-proof and Machine objects against consistent local headers. Source-proof and bridge copies are otherwise unchanged. Existing presentation/allocator-shard objects are retained. Original files and all earlier binaries are preserved. The standalone Machine regression suite, including the exhaustive65536 input-selector model, is run alongside the Binding suite in each sanitizer mode.

## Reproduction layout

Restore this source subdirectory under the existing private `private/hp-pair-candidate/b9-continuation` workspace. It depends on the separately preserved project, approved runtime dependencies, original compile/link metadata, private legal game sources and the existing presentation/shard objects. Use `prepare_test_fixture.py` only with the preserved private pre-death checkpoint and existing comparison module; never publish its RAM output. `run_tests.sh` runs both host suites in all modes; `build.py` produces a new v3 candidate name and verifies prior binaries unchanged. This source-only checkpoint is not a standalone playable distribution or replacement for the older Drive archive.

Run135 reached the next enemy reaction with original commit1 and no rejection. Its harness incorrectly required `completed=1` in the last commit log: the bridge does not emit a new audit line for completed-only changes. The test stopped cleanly before trying the next Square. This is a harness evidence error, not a proved outer-return failure or a proved rearm success; run137 is the corrected behavioral check.

## v3 bounded runtime result (run137/138)

The same immutable naturally reached pre-death input (SHA256 64e62cc992344a9ae662e25a0cb4dd9c51da205e556901448f49129251cbe2f0) on the same v3 binary passed both Circle and Square. After the original withdrawal dialogue, all eight selected actor/raw/ammo rows, resources, money/EXP, results, participants/actions and VM metrics matched exactly at the next reaction. Independently recomputed PST metrics match the JSON. Both runtime exits were0.

Run137 then used ordinary Defense selection and Square without reload: confirmed/calculation/branch_accept/commit_complete reached2, completed1 and timeline_change1; the next enemy66 reaction was reached. This proves the repaired original death continuation and actual next-Square rearm within that epoch. All token_failure values were none. It does not mean all diagnostic counters were zero: Square source_reject305/cancelled306 and the no-token normal control sequence_reject1 remain recorded. These are not hidden or classified as whole-project success. The full phase from initial zero display and subsequent player MAP is a separate test.

Final v3 host tests:10470 Binding and69830 Machine checks in each of O2, UBSan and ASan, clean wrapper exit0. Earlier 8900 counts above describe v2 only. Raw fixtures/binaries remain private/local, and no in-game save/cold-load or ARM64 trial is implied.

## Remaining natural-phase boundary (run139)

From the immutable HP10 input with only its initial load, v3 completed the zero display and original commit, then continued normal Defense choices through GM withdrawal and further battles. Nine original commits completed in the same epoch. The tenth battle, enemy67 against Getter, naturally produced lethal flags42/damage134; its postlude triggered `return_depth`. The harness stopped as failure, while runtime exit was0. Exact failed call remains undiagnosed. This is not a full enemy-phase/player-MAP success and is not bypassed. V3_PHASE_BOUNDARY.json preserves sanitized metrics and hashes; no original outcome was changed to make the test pass.

## v4 second exact caller-site lease

Read-only diagnostic run140 identified the other legal B9 caller: operand801929E2/sub2, depth8→9, callback1637C, return slot801929E1 and6000, with all retained prefix/source checks satisfied. This is not a generic depth exception. The isolated v4 recognizes only the original GM site and this exact Getter site; its enum is selected on the first authenticated push, immutable for the token, and reset with completion/cancellation/epoch/root state. Fixed per-site tables bind A pop, replay, B pop, dialogue bottom slot and F0 join. Getter script10bytes are additionally pinned.

Both directions of cross-site substitution are negative tests; per-site A/B/nested/dialogue/commit tests and next-token different-site reset tests are included. Machine, bridge, source-proof and presentation semantics remain unchanged. The runtime evidence below now verifies the Getter callback and observed phase; this is not general production coverage.

Build environment: use the already-installed project sysroot, e.g. `LIBRARY_PATH="$PWD/dependencies/sysroot/usr/lib/x86_64-linux-gnu" python private/hp-pair-candidate/b9-continuation-v4/build.py` from the project root. No package installation is required.

## Verified v4 scope

All O2/UBSan/ASan host modes passed15974 Binding and69830 Machine checks. Independent source and test review found no generic interactive or depth expansion. Run141 Square produced an original miss while run142 Circle produced a lethal result; that mismatch is preserved, not suppressed. Run143 Square naturally produced lethal flags42/damage134 and traversed the Getter withdrawal dialogue to original commit1 and next reaction62/6, exit0 and no token failure. Its selected metrics match run142 only as a post-selected outcome-matched comparison; this establishes the exercised callback path, not general Circle/Square or RNG equivalence. No source, seed or result was changed to obtain the outcome.

Run144 subsequently closed the observed full enemy phase from initial zero without reload and demonstrated next-Square rearm after both withdrawal paths; details follow. Source/binary SHA and trial details are in BUILD.json, V4_TEST_RESULTS.json and V4_LETHAL_PATH.json. Older candidate binaries and public source remain unchanged.

## Observed whole enemy phase closed (run144)

Starting from the same controlled HP10 input with only its initial load, v4 completed zero-hit/counter446 and eleven original battle commits in one epoch. It traversed both GM and Getter withdrawals and accepted the next Square battle after Getter withdrawal. All four owned pool snapshots and metadata leases restored. The enemy phase finished and the next player MAP was controllable: VM80010D03/depth0, composed phase-menu turn7 (initialturn6), cursor right/left, unit-command menu, phase-menu and cancel back toMAP. Runtime and harness exited0; token_failure remained none and sequence_reject0. Independent review re-read the key states, logs and images.

The last audit reports completed10 because completed-only changes do not emit audit lines; do not rewrite this as completed11. Source rejection/cancellation counters are retained. This is the observed phase path, not general campaign/RNG equivalence or a whole-phase Circle control. Getter ended atHP0 through original combat, so a second exact-pair zero display cannot be tested from this branch without a different legitimate setup. No resurrection or result edits were made. The in-game suspend/cold-Continue test below closes that bounded gap; final ARM64 target trial and broader coverage remain, with audio deferred.

## Actual in-game suspend save and cold Continue (runs145–146)

Run145 loaded the verified final player MAP into a fresh private run with its own empty memory cards. Ordinary MAP Save created system data and showed save completion; after normal process exit the generated card was copied into a fresh run146 before launch. No original card/PST/binary changed. Run146 booted from BIOS/title with no PST load or resume state. Normal Load slots were empty; title Continue restored the saved MAP. This is in-game **suspend save / Continue**, not numbered scenario-save coverage.

Turn7, funds1000, aggregate EXP/resources and all17 selected actors' HP/EN/level/pilot/robot fields matched; normal cursor right, phase menu and cancel returned to MAP. Three withdrawn actors1/8/9 have different ammo-row hashes: original save8006CD3C..CDE8 omits rows with actor word+4 bit10000000, and load8006C888..C8F8 clears and skips omitted rows. Their stored flags satisfy that predicate; ammo becomeszero. Raw equality remains false, not hidden or called universal resource equivalence. This is source-consistent attribution, not dynamic last-writer proof. Battle scratch/participants/actions differ and are not persistence guarantees.

Both runtime and harness exits were0. A single quit request returned `emu busy or frozen` before normal exit in each run; this response is retained separately, with no duplicate quit. No candidate source change or new full host suite was needed. V4_SAVE_COLD.json and authored harnesses preserve sanitized evidence; raw cards/PST stay private. At that x86 checkpoint, ARM64 was not yet verified. Later ARM64 fresh build, bounded QEMU HP10/11 comparisons, suspend-save cold Continue and the private owner trial package are recorded in [ARM checkpoint](../../../checkpoints/arm64-v4-20261021/preparation/README.md). Physical PortMaster hardware, audio, all-campaign and second exact zero remain unverified.

## 2026-10-23 fixture-independent consecutive Machine regression

`run_machine_tests.sh` runs authored synthetic Machine tests independently of missing private BOOT/RAM inputs; it does not silently skip those source-dependent Binding checks or mark them passed. Baseline 69,830 checks per mode were preserved. The expanded suite covers all16 ordered pairs of player/enemy and displayed/original-fallback routes, completing two battles on the same Machine, plus stale receipt/native return and duplicate commit rejection. Final75,174 checks passed in O2/UBSan/ASan. Production `no_animation.cpp/.h` is unchanged. Independent review confirmed the assertions and source hashes. See `MACHINE_CHAIN_REGRESSION_20261023.json`. This is not a second real-game zero display, full campaign, RNG or hardware claim.
