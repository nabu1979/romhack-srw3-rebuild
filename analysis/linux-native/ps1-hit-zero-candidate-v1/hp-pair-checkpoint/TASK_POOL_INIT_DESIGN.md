# Candidate task-pool initialization correction (reviewed candidate implementation)

## Evidence
run102 HP11 positive control, same binary61cc5545…: inactive rows at the original input and pre-display observation000 already contain clip117 at +31 in odd slots. Active primary gauge tasks preserve117. FT4 upper Y/UV shift by exactly117, generating the observed columns. Original renderer8005C7E0 takes task+31; clipping branches8005D4EC/D508 and D55C onwards consume it. Retirement8005EE90 clears+31; reused counter gauge rows render normal geometry. Independently source-reviewed. The attribution step changed no code or gameplay; the subsequently reviewed implementation is validated in TASK_POOL_FIX_RESULT_20261021.md.

## Narrow proposed mechanism
Use the existing admitted empty, exclusive task-pool lease, not new allocation hooks or draw-result clamping. Snapshot the entire bounded40*count pool (count<=64) after all rejection checks and before any write. Apply the exact per-row original8005EE90 initialization once before enqueuing any owned effect. Preserve offsets28 and30, set scale halfwords12/14=256, flags=oldflags&0x200, reset precisely the remaining fields written byEE90. Pin the original helper bytes and verify source first; retain existing code/source guards. Function8005EDE0 supplies the original bounded range/40-byte-stride precedent.

## Mandatory reviewed conditions
- Pool must not alias actor/raw/results/source metadata, display lease/queue/globals, bank/source pins or other protected ranges. Admission is restricted to exactly8018661C/count64.
- Preserve existing no-active-task/empty-queue/exclusive-renderer checks and revalidate RAM owner, epoch, pool pointer/count throughout.
- Track owned rows; never overwrite foreign active/mutated ownership. Restore exact entry snapshot only at verified retirement, no active/queued foreign work, valid same epoch and pointers.
- Failure after mutation is isolated fatal; stale epoch cannot restore into a new timeline.
- Distinguish unused rows (must remain normalized unchanged) from owned rows undergoing original script/retirement transitions. Do not assume current active-bit-only scan detects all foreign writes.
- Exact restoration must be compatible with existing task lifecycle completion; no scope to alter combat inputs/results, admission, SE behavior or original binary.

## Required tests before runtime
Original reset equivalence over all65536 flag values plus patterned40-byte rows; allowed-written-byte mask; +28/+30 preservation; clipping117 regression; every preflight rejection leaves RAM unchanged; each pointer/count/epoch/alias/foreign mutation rejection; unused-row corruption; retirement exact snapshot restoration; stale-epoch no restoration; zero-hit/positive renderer and metadata regressions, old716800 admission parity, O2/ASan/UBSan. Independent postpatch read-only review before build.

## Runtime acceptance
Same new isolated binary, immutableHP10 andHP11 each normal/Square comparison. Composed before/during/after captures must show corrected bounded gauge/digit geometry; counters, metadata/pool restoration, one canonical commit and real next input; separate physical-audio unverified status. Keep prior raw actors:false discrepancy explicit. No success claim based solely on pixels or host tests.

Independent postpatch review found no major issue; fullsuite must pass before isolated runtime. Unobserved allocate-and-retire within one sampling interval may conservatively fail as foreign mutation; do not weaken guards without evidence.

## Original FF terminal shape correction
First runtime (run104, diagnostic107) stopped fail-closed at row0 retirement +25=1. Source independently confirms opcodeFF table8011D358 maps80061C0C; handler[61C0C,61C48) callsEF44,EE90, then61C2C writes+25=1 and returns0. Admission of this exact final shape is limited to observed-own-live→inactive. Byte25 2..255 and any mutation of stableinactive rows remain refused. Both tableentry and handler pinned. This corrects an overstrict prototype contract, not the game result or original source.
