# One natural PS1 battle: minimum read-only handoff observation

Exact EXE SHA-256: `c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7`.
This audit reads the original EXE and existing reports. It does not run the game, patch memory, change repository files, or publish original bytes.

## Useful new finding

`80064578..80064690` is a strong static regular enqueue candidate, separate from the known absorption leaf `800DBC5C`. It chooses a result record using `80151450 & 2`, divides its remaining `+4` by the number of remaining presentation installments, decreases `+4`, and adds the quotient to `80157428`. The normal-candidate routine itself has no absorption-bit test; observed flags must establish that a particular traversal is non-absorption. Static confidence in the arithmetic/addresses is high; natural battle reachability and exactly-once ownership remain unproved.

At entry let current=`u8(8015742E)`, limit=`u8(80157431)`. If current is FF, or N=`(limit-current)&FF` is zero, it returns without enqueue. Otherwise Q=`floor(u16(result+4)/N)`; it writes result+4 minus Q, adds Q to the accumulator, increments current, and turns current into FF when current reaches limit. Q may be zero. This is an installment handoff, not necessarily a single full-D copy.

## Minimal fields

Record before/after values, sequence number, CPU PC, frame, cause, watched EA, access width, and GPRs. Use physical-address equivalence when comparing aliases. CPU write notification is pre-store; an expected register value is not a verified write.

- Results: two halfword triples at `8013C108/+2/+4` and `8013C110/+2/+4`. Store/load labels in existing reports are side 1 and side 0 respectively. Capture flags with every operation. Ordinary non-kill hit needs flag 2 set, flag 8 clear, flag 400 clear; preserve all bits rather than assuming these are the only meaningful flags.
- Display accumulator: `u16(80157428)`. Do not merge adjacent `+772` into the same semantic field.
- Installment state: `u8(8015742E)` (current), `u8(80157431)` (limit).
- Side/support selector: `u32(80151450)`; bit1 chooses result record. Capture full word, including bits 8/10 hex that influence descriptor selection.
- Descriptor bases from pointer table `80052818..24`: `8015A428`, `801557C0`, `8015D948`, `80156278`. They are four discrete descriptors, not an inferred uniform-stride array. Watch each `+E` current HP and `+10` max HP. Runtime A1 at display step proves which is used.
- Raw unit table: read `u32(8013BD34)` live. Original EXE pointer word is `8019AC28`. Raw HP is base + rawIndex*1E + 16. The commit reads the raw index with LBU, so 0..255 covers numerical candidates, but not all candidates are valid rows.

Static capacity evidence: next state pointer is `8019B9C0`, difference `D98=116*1E`; serializer copies D90 loop bytes then eight more bytes at `8006CB80..9C`. This supports 116 contiguous rows. The prior save-boundary report's D90 omits this tail. A 256-row diagnostic watch can overlap unrelated state after row115; report the row and exact EA and never call every overlapping write a raw-unit write. The saved copy-length correction is documented in ../save-boundary/REPORT.md.

## PCs, values, and verified after locations

All listed instruction identities and constant EAs have high exact-build static confidence. Reachability is an observation question.

1. Initial descriptor HP: `80094E14` writes V0 to S2+E, source calculation-unit address S3+16. Capture S2/S3, source HP, descriptor previous HP, all four descriptor fields, raw pointer and participant raw HP before the battle commit. After=`80094E18`. Max HP copy is `80094E20`, after=`80094E24`, source S3+1A. Entry `80094C70` is optional context. The ordinary caller contains calls at `800947D4/800948C8` before the producer call at `800949F8`; recording the initial HP is essential and cannot be replaced with a sample taken only after raw commit.
2. Damage producer: `80095758` writes S2 to S3+4, `8009575C` writes S2 to S3+2. S3 must resolve to one of the two result records. Pair after=`80095760`; sample flags and both damage fields together. Include `8009510C`/caller context only if needed to disambiguate two sides.
3. Regular enqueue entry: `80064578`, record result pair, selector, state bytes, accumulator, RA. Chosen result+4 read PCs=`800645BC` (bit1 set, 8013C10C) or `8006460C` (bit1 clear, 8013C114). Result remainder stores=`800645FC` or `80064650`, after=`80064600`/`80064654`; V0=new remainder and V1=Q, A2=Q already available on the side0 path. Accumulator store=`80064668`, A0=80156CB8, A2=Q, V0=new accumulator, after=`8006466C`. State increment store=`80064674`, after=`80064678`; completion FF store=`80064688`, after=`8006468C`. The common return PC `8006468C` can sample final state, including skipped calls. Logging the field watch as well as these PCs protects against another writer.
4. Display drain: `800D0C84` stores V0=new residual at A0+770, V1=step. After=`800D0C88`. Selected descriptor is A1; result record is A2 at this point. Step is max(oldResidual>>2,1). Ordinary descriptor store=`800D0CE0` (V0=newHP) or `800D0CE4` (zero floor). Both have after=`800D0CE8`. IMPORTANT: CE0 is the delay slot of jump at `800D0CDC`; PC+4 happens to be CE4 and is not the next executed instruction on that branch. Absorption descriptor stores `800D0CBC/CC4` also continue at CE8 and should be classified separately.
5. Raw HP commit: `8009598C` reads result+2 using V1=result pointer; `800959A8` creates S0=-D in a branch delay slot. Capture record+2 and flags here. At `80095A38`, the byte index comes from `(SP+S3)+1D0`; capture it from memory before execution or V0 at `80095A40`. At `80095A64`, V1=resolved raw row base, V0=new HP, S0=signed delta. Verify V1 equals liveRawPointer+index*1E. Before=`u16(V1+16)`, after=`80095A68`. Do not infer target from opposite-side number alone. Alternate kill-zero store=`80095E04`; classify a hit there as outside the chosen ordinary non-kill slice, not an ordinary success.

Known absorption consumer: `800DBC5C`, writes result+4 zero at `800DBCC4/800DBCE0` and residual at `800DBCE8`. Keep a separate classification if observed. Existing synthetic ownership fixtures directly initialized normal residual and did not run the regular candidate above.

## Ordering and acceptance

Do not pre-impose a rawHP/display order. Record a total event sequence, then establish when each owner acts. One battle can contain both action and counteraction. Partition by result record and installment state/selector while preserving the shared accumulator timeline.

For a successful representative handoff, require an actual ordinary non-kill non-absorption damage result (D>0), initial descriptor HP, paired result stores, naturally reached regular enqueue event(s), matching changes of result+4 and accumulator, accumulator consumption to zero with descriptor HP changes, and an actual raw HP write with matching result+2. Check that observed raw HP change occurs once for that result, and that descriptor draining leaves raw HP unchanged during the measured interval. This proves only the observed bounded battle, not global exactly-once behavior.

End successfully after that single battle returns to the already-verified map/control phase, outstanding residual has drained, and final participant raw/descriptor/result values have been sampled. No second battle, save write, reset/replay loop, patch, or broad VM analysis is needed. If the actual selected battle misses, kills, absorbs, follows a different writer, or fails to reach a required boundary, preserve that outcome as incomplete for ordinary handoff. A finite runner frame/event cap is a safety bound, not evidence of completion; report cap expiry and the last confirmed boundary rather than calling it a pass.

## Reproduction

`python audit_observation_points.py /path/to/boot.exe --analysis-root /path/to/analysis/sfc-ps1-rules/ps1 --output /path/to/observation-audit.json`

The analysis root must contain `result-boundary/`. In the intended published layout, `ps1/battle-handoff/audit_observation_points.py`, the default analysis root is the adjacent PS1 directory, so `--analysis-root` may be omitted. `--output` is always required. The output must not alias the EXE, this script, or the three dependency source files, including symlink/hardlink aliases. Output is written to a temporary sibling, flushed, and atomically replaced; the alias guard is checked before writing and again before replacement.

It verifies the original SHA and existing 17 EA proofs, 11 additional signed-offset/no-clobber EA proofs, 12 instruction anchors, eight tail-copy anchors, 3 negative controls, and input unchanged. Gates raise exceptions explicitly and remain enabled with `python -O`. No raw byte dump is written. Output also includes narrow span hashes and initial pointer words.

`python test_audit_observation_points.py /path/to/boot.exe --analysis-root /path/to/analysis/sfc-ps1-rules/ps1 --output /path/to/output-guard-validation.json`

The 39 checks passed: ordinary and optimized JSON outputs are byte-identical; altered header/instruction/pointer inputs are rejected; local instruction/tail/extent and alignment-dispatch/both-loop-exit gates are tested independently of the SHA gate in both modes; same-path/symlink/hardlink and source/dependency output aliases are rejected; failed JSON serialization and atomic replacement preserve existing output and clean temporary files. Tests use a temporary directory under the local audit directory and remove temporary EXE copies afterward. Original EXE and repository dependency source hashes are unchanged.


## Save-copy alignment clarification

The original source selects the aligned path using `ANDI V0,A2,3` at `8006CAEC`, followed by `BEQ V0,zero,8006CB50` at `8006CAF0`. Thus the pre-existing `D90` length gate at `8006CAF8` belongs to the unaligned path, whose loop uses LWL/LWR and SWL/SWR. The aligned loop begins at `8006CB50`, uses LW/SW, and has the same D90 length.

- Unaligned: `8006CAFC..CB44` copies 16 bytes per iteration for 217 iterations. The exit executes `J 8006CB80` at `8006CB48`, then NOP at `CB4C`.
- Aligned: `8006CB54..CB7C` also copies 16 bytes per iteration for 217 iterations. When the BNE at `8006CB78` is not taken, its delay-slot destination increment at `CB7C` executes, then control falls through to `CB80`.
- Both reach the same two-word LWL/LWR + SWL/SWR tail at `8006CB80..9C`. The fact that the shared tail uses unaligned-safe operations does not make it exclusive to the unaligned branch.

The corrected fields for this single copy are `loop_length=0xD90`, `tail_length=0x8`, `total_length=0xD98`, with output offset `0x1008`. The local audit adds 37 alignment/loop/path instruction gates and independently decodes dispatch, both loop-back branches, and the jump to the shared tail. The JSON `save_copy_paths` section records the two paths and common continuation. The narrow range hash now covers `8006CAE0..8006CBA0`.

No other serializer or save routine was inspected for this correction, and no existing repository file was changed.
