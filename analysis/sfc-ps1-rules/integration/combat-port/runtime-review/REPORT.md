# Independent bounded-runtime result audit

2026-10-11. Result: **pass within the stated boundary; no blocking defect found**.

This audit read the frozen run03 artifacts, run01/run02 history, run04 reproduction, current builder/observer/verifier source, the fixed original PS1 EXE and paired-input JSON. It launched no emulator and changed no original inputs, producer files, cards or snapshots. New files are restricted to this review directory and contain self-authored audit code, hashes and numeric findings. No ROM, BIOS, captured RAM, screenshot or generated game executable is included.

## What passed

- Independently recomputed all **42 core and retained-tail outputs**. Of these, **39 fit the existing SFC Python model's declared domain**; three are native-representation stress cases. This is agreement with that bounded model, not execution of an original SFC game or all-SFC equivalence.
- The fixed source EXE hash, paired-input hash, candidate hash, fixture hash, candidate-design source hash and model-source hash agree with the run03 manifest. Source and paired input remained unchanged across this audit.
- All six original slices are byte-identical to the fixed source, totaling **572 bytes**. Added return instructions lie outside the copied slices. The candidate is 312 bytes: 208 active bytes and 104 NOP padding bytes.
- Current observer source compares 258 words, **1032 bytes**, at candidate entry and resume. It compares **25 promised GPRs**, excluding the seven allowed outputs/scratch registers. Every one of the 42 observations reports an unchanged frame and no unexpected GPR changes. An independent instruction scan finds exactly the declared GPR write set and no candidate memory-store instructions. HI/LO are clobbered and are not promised preserved.
- Run03 performed **85 code-identity checks**, at 42 entries, 42 candidate resumes and completion. The checked ranges are the candidate and six original slices, not all emulator RAM or the entire bootstrap.
- Run03 and run04 fixture, manifest, case file and observed JSON are byte-identical. Run02 agrees on its recorded core/tail/flow observations but predates runtime code-identity checking.

Selected independently verified values:

| Case | Core | Retained PS1 return |
|---|---:|---:|
| Paired synthetic input | 650 | 650 |
| Zero attack / equal products / defense exceeds attack | 0 | 10 |
| Half flag with core 650 | 650 | 325 |
| Half flag with odd core 651 | 651 | 325 |
| Core 9 | 9 | 10 |
| Maximum native attack stress case | 531267 | 65000 |

The retained PS1 half/minimum/maximum behavior is deliberately visible here. It is not an implementation of complete SFC post-core damage handling.

## Actual observations were not substituted with expectations

The compiled self-authored bootstrap stores each returned `v0` into its case output. The first actual returned `v0` is separately saved, then loaded into `s2` for the original paired-result stores. It does not inject literal damage 650 into that route. All other 23 downstream output fields are direct runtime-memory loads followed by output stores. The Lua observer reads the core from `s1`, tail returns and flow fields from those output locations; it does not load expected values.

The verifier writes its expected flow dictionary only after exact equality with the observed dictionary. Eleven independent in-memory corruption controls were rejected, before any output was created, in both normal and optimized Python: incorrect actual core, tail, frame predicate, preserved-register list, reciprocal register, flow field, identity count, completion PC, manifest expectation, run status and fixture bytes. These controls add no emulator cases and copy no executable files.

## One constructed downstream flow

There are **42 arithmetic/tail cases plus one downstream flow**, not 42 full downstream tests.

Static call order and numeric observations agree:

1. Actual returned 650 reaches the original paired stores: result `+2 = 650`, `+4 = 650`.
2. The self-authored route copies `+4` to the presentation queue and clears `+4` once.
3. After the first original presentation call, displayed HP is 1338 and pending damage is 488; raw HP remains 1500.
4. After 41 presentation calls in total, displayed HP is 850 and the queue is zero; raw HP still remains 1500.
5. The original negative-delta preparation and ordinary raw-HP commit execute once. Raw HP becomes 850. The primary result remains 650 and secondary result remains zero.
6. Four additional presentation calls leave displayed and raw HP at 850 with a zero queue. Six checked surrounding guard fields retain their seeded values.

The separate deterministic drain model reaches zero in **23** steps. The fixture captures after one and 41 calls, not every intermediate step, so 23 must not be presented as an observed per-step runtime trace.

## Failed first run and evidence limits

Run01 returned code 3 at the entry observer because the Redux register structure has no member named `zero`. It produced no `observed.json`. Its candidate behavior remains **unknown** and it is not counted as a pass. The corrected observer uses `r0` and `s8`; run02 completed, and final run03/run04 additionally include identity checking.

The preserved 1032-byte frame is a **synthetic prepared fixture frame**, compared before and after the candidate only. It is not an untouched natural battle frame, nor a promise that every GPR remains unchanged through the retained tail's epilogue. Full before/after snapshots were not retained for a second independent comparison; preservation is supported by the reviewed observer predicate, its captured booleans and the candidate's no-store/static-write analysis.

No natural battle, original state builder, live parameter adapter, permanent patch, save/load path, hit calculation, RNG, kill/absorption/special path, real-console timing or dynarec behavior is established. Exactly one raw-HP commit is shown only for this constructed positive nonlethal flow. The route from result `+4` into the queue remains self-authored rather than the original natural enqueue chain. The runner uses a fresh private portable directory, but this audit does not independently establish historical immutability of every external save/card; fresh blank private cards may be created by the emulator.

## Portable reproduction follow-up

The parent's already-completed portable publication reproduction was compared read-only. Its `probe.exe` and `observed.json` are exactly equal to frozen run03. No CPU run was added for this comparison. This confirms the same fixture and observations; it does not expand coverage.

## Reproduction

Run from this directory or use absolute paths:

```sh
python -B audit_runtime_results.py
python -B test_verifier_rejection.py
python -B -O test_verifier_rejection.py
```

Numeric evidence: `independent-runtime-audit.json`, `verifier-rejection-controls.json`, `verifier-rejection-controls-optimized.json`, and `portable-reproduction-comparison.json`. The audit script expects the original recovery workspace layout and private inputs to remain available; it is not a standalone emulator runner.

## Published-layout recheck

The historical audit JSON preserves the original run03/run04 review. The portable scripts now take `--source` and `--run` explicitly and print JSON without replacing an existing file. The supplied-run audit was repeated against the fresh portable fixture; it matched the published runtime numbers, source/candidate/slice identities and compiled dataflow. The original and portable EXE/observed JSON are byte-identical; their manifests differ only in the recorded design-source hash after explicit-gate refactoring. Historical run01 failure is preserved as history, not silently declared a pass.

```sh
python -B audit_runtime_results.py --source /path/to/owned/boot.exe --run /path/to/private-run
python -B test_verifier_rejection.py --source /path/to/owned/boot.exe --run /path/to/private-run
```

The 11 rejection controls were repeated normally and with `-O` against the portable verifier. They are check cases, not new emulator runs or 11 additional unittest methods.
