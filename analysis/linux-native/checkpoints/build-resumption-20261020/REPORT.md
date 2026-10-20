# Runtime build resumption — 2026-10-20 23:01 UTC

The owner explicitly resumed the existing task in Slack message 1792537110.063129, new thread 1792537054.632579: check the usage limit and continue the work. This supersedes the preceding pause for the existing bounded MAP presentation/fallback/zero-hit work only. SFC combat migration and broad miss exploration remain outside this resumption.

## Verified starting point

- Remote main was 4c97fe9f65ad01930bcb7015ffab8d40aaaccde9.
- The existing recovery directory and configured Ninja build survived. All 102 public-source files in the supplemental preservation ZIP matched the local files byte for byte. All present files in the saved build inventory matched their recorded SHA-256 values.
- The remote comparison from restored-source base f96445679caa0c9e68dd14c50646105a5e790856 to main contains documentation/checkpoints and the isolated hit-zero candidate, not updates to the implementation used by this v8 build.
- No build or runtime process was visible in the inspection shell. Process visibility can be namespace-limited; this is not an assertion about every executor. The existing Ninja build was reused rather than creating another build tree.
- No usable saved cloud coding environment was listed; the visible PC was offline and not authorized. Work continues in the existing dot cloud workspace, without touching that PC.

## Actual execution

`cmake --build build/runtime-v8-restored --parallel 2` resumed the existing configured build at 23:01 UTC. The first continued game compilation was shard 268, following saved shard 267. At 23:09 UTC the resumed build reported 52/112 commands. The earlier 651/760 and resumed 52/112 are different build invocations and must not be combined as an exact progress percentage.

No preview-limit error or compilation error has occurred in this resumption so far. This demonstrates that this attempt is executing; it does not establish an account-wide quota reset or promise a future reset time. Build completion, final executable verification, and rebuilt-runtime gameplay are still pending.

## Next verification

Finish the existing build, verify the output and run the preserved bounded defensive-route regression with fresh private saves. Check original single result commit and real directional input, not merely process exit or a map-shaped image. Preserve evaluated v6 separately from v8. The hit-zero renderer remains an isolated, host-tested candidate; it is not enabled or runtime-validated by this rebuild. Continue its existing authorized integration work only after the baseline gate is established, keeping natural fixture availability and audible output as explicit limitations.

Original input data, saves, candidate archives and evaluation records are preserved. No ROM, BIOS, game assets or private save bytes are added to the repository.

## Completed rebuild and bounded regression — 2026-10-20 23:26 UTC

The build exited 0 at 23:18 UTC and produced `SRW3_UI_private_recovery`, 76,329,536 bytes, SHA-256 `778f332acc0f255d6d3430744610328a406463b9d50e676c39209441525528bf`. The CMake target name differs from the actual output filename; the preserved probe's executable path was corrected to that actual output. No runtime implementation source was changed by this restoration.

- run067: the rebuilt v8 loaded the preserved pre-battle test state, displayed the defensive/no-counter result, retired its renderer and metadata lease, and committed the original result once without token failure. The later screen was the next reaction menu, not a free map cursor. Therefore the original left/right probe is not evidence of cursor response.
- run068: a fresh uninterrupted replay performed the defensive display, then accepted the next Square and displayed both sides of the next battle. Input, confirmation, calculation, branch and commit counters each reached 2 with token_failure=none. This demonstrates actual next-battle input acceptance. The captured down/up menu images did not establish selection movement; no such claim is made. The second completion counter was not separately logged and is not invented. Post-second-battle free-map operation is not newly established by this run.
- run069: the same new executable and same original pre-battle fixture used normal Circle instead of Square for the defensive route. Its post-battle state matched run067 in all six bounded comparison categories: full actor/robot/pilot/ammo rows, funds, reward aggregates, experience aggregate, action-resource byte and immutable result flags/damage. VM operand/depth/opcode also agree. Defender HP is 732/900, damage168; mutable presentation result+4 differs as expected. The comparison is not an all-RAM/RNG or all-campaign equivalence claim.
- Existing host tests passed again: O2, UBSan and ASan presentation/metadata suites, plus 6412 binding checks. These do not replace the runtime evidence above.

All three fresh runtime launcher processes exited0. Their quit request returned `emu busy or frozen`, which is retained as a control limitation; neither that response nor exit0 is used as proof of gameplay correctness. Inputs and saves were copied into new private run directories; no guest RAM/result/RNG edits were used. No preview-limit error occurred in the observed rebuild and tests. Physical audio/controller, ARM/handheld operation, all battle classes and natural hit-zero behavior remain unverified.

A supplemental private archive `agent-work/SRW3_private_v8_rebuilt_20261020_2326UTC.zip` contains the rebuilt executable, local authored source, probes, logs, images and copied test states. It supplements the existing 1412UTC base archive rather than replacing original inputs or claiming to be a standalone complete installation. Archive and remote verification details are recorded separately when complete. The next authorized implementation milestone remains the isolated hit-zero candidate's guarded integration and natural-fixture verification; the current work is a verified restoration/regression checkpoint, not completion of that feature or the whole project.

## Save authorization and backup verification

The owner explicitly approved saving this report, comparison data, README and backup verification to main in Slack message1792538917.295879, responding to the exact scope request1792538893.146459. This is documentation/data publication only; it does not authorize publishing new implementation changes.

Drive readback of the 35,864,995-byte supplemental archive matched SHA-256 `5584f7c84ad2b28cfca83684d486ac02efd0ccb90a207ad7b71e2f36de73b75b`. All 194 payload hashes and ZIP CRCs passed on the re-downloaded bytes. Private Drive file ID: `1Lge1GgRGeOLWyhbfWpNGMV0p8I9QX7LC`; existing base remains unchanged. Another machine's restore/run has not been tested.
