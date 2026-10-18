# Synthetic adapter lifecycle validation

`sh run_adapter_tests.sh` passes 15 unchanged-source cases and 46 lifecycle
cases in each of debug, O2, NDEBUG, UBSan, and ASan+UBSan builds. The captured
production adapter SHA-256 is:

`f8ab94f3bdb099ff58a8494060c25955bc774e0dfeef2e0e934ec66e93e94af8`

The runner verified that production source remained byte-for-byte unchanged
during the run. Results and the input hashes are in `adapter-tests.log` and
`adapter-tests-sha256.txt`. One existing size_t-to-uint32_t conversion warning
in `held_assets()` remains; the two authored fixture region extents are bounded.
The suite does not use `-Werror`.

## Exact test boundary

Both builds include a captured copy of the actual `semantic_runtime.cpp` and
link the actual `../visual-skip-semantic-owner-v1/script_owner.cpp`. They use
an authored fake CPU/runtime ABI, deterministic synthetic expected byte arrays,
and a 2 MiB synthetic RAM image. They do not load a game, saved state, private
expected-assets header, BIOS image, or resource archive. No guest instruction,
device, original runtime, or generated game shard executes.

The **unchanged-source** build preserves the complete adapter source. The host
and guard dependencies are test doubles: metadata equality succeeds by default,
field/task/audio/resource qualification refuses, BIOS identity refuses, and
the SFC readiness stub is explicitly controlled. These cases exercise disabled
no-op behavior, absent/short RAM and CPU rejection, the actual SFC/ordinary
store/native/overlay/DMA/static/asset gates, and refusal at the field dependency.
They also call the real second and terminal audio checks on deliberately
nonqualifying synthetic state. This does not provide a passing real certificate.

The **lifecycle** build substitutes exactly three complete function bodies in a
clearly marked generated test copy:

- `certificate()` returns the controlled admission test double.
- `second_audio()` returns the controlled second-phase test double.
- `terminal_audio()` returns the controlled end-phase test double.

Anchor checks reject a changed transform layout. No other adapter function is
substituted. In particular, native/overlay health checks, span identity checks,
original-frame prefix and live-reference scans, `queues_quiet()`, byte writes,
timeline/battle state, all lifecycle branches, the real Owner, and `_Exit(78)`
remain active. These success cases validate their orchestration under the three
assumed decisions; they do not establish full admission, source closure, audio
resource provenance, or safety of a real game trial.

## Assertions

- Disabled calls produce no RAM access or writes and retain empty ownership.
- Prewrite refusals preserve every synthetic RAM byte and empty ownership.
- Installation changes exactly 280+322 bytes, with exact replacement images;
  duplicate entry and unrelated VM dispatch do not repeat writes.
- A second-main seam is required before the exact restore seam. Missing,
  rejected, or duplicate second seams fail-stop.
- Restoration requires the original depth/prefix, no protected task/pending/
  VM references, quiet queues, and ordinary memory. Both original byte arrays
  are restored, with no writes anywhere outside the two spans.
- Completion and repeated phase notifications do not reinstall. Normal
  terminal is emitted once; the completed one-exchange fixture does not admit
  a later semantic skip.
- New-timeline cancel, health, and note discard host ownership without writing
  old bytes into the synthetic new image.
- Same-timeline cancellation/end/reentry, loss of active battle, foreign bytes,
  invalid restore frames/references, native/overlay/config/metadata failures,
  and failed terminal-audio decision exit with the real status78.
- Child processes use shared synthetic RAM/write counters. Each fail-stop case
  verifies exit occurs before the following simulated scope-release statement.
  That counter checks adapter return ordering; it does not execute or prove the
  separately patched visual-host call site.
- Reentry after the first installation or restoration byte, plus corruption at
  the final installation or restoration byte, stops without rollback, fallback,
  or additional writes. Expected cumulative counts are 1/603/602/1204.

Every case runs in a fresh child process so the production cached environment
switch and owner globals cannot leak from an earlier case. Stderr is checked
only for fixed adapter labels and synthetic assertion diagnostics. This suite
does not produce guest logs or any performance, audio-listening, result/RNG,
actual next-prompt, or full hook-order claim.

## SDK compatibility source revision

The current captured adapter SHA is a93d58b6d269241c72cff12b9feab2e21f2c03f9b2f197ec6057c945f459e8bd. The source-derived exact compatibility guard adds one unchanged-certificate refusal case. All five modes passed 16 unchanged-certificate cases and 46 injected lifecycle cases. The injected variant still substitutes only certificate, second_audio and terminal_audio; it does not prove full live admission. SDK byte identity is separately exercised against the private generated header in sdk-identity-validation.json. An initial standalone ASan run hit LeakSanitizer ptrace incompatibility; rerun disables leak detection only, with address/undefined checks enabled. No runtime guard was changed for that test-platform limitation.
