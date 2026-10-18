# Reachable F00E continuations at the four-pass palette barrier

2026-10-18. Static supplement to the pinned palette-delay-review.md, which remains unchanged. No guest execution, guest observation, or code modification. This clarifies why the four-pass bound covers the F6 waiting position as well as the final source4 palette, and identifies an overbroad initial state in the first synthetic model.

## Result

The four-pass candidate remains sufficient under the existing ordinary task-walk/no-recursive-VM contract. A model that starts at “about to write source7” immediately after the main VM clears signal0 admits an unreachable between-pass state. Starting from that state would indeed take four write passes plus another pass for F7/F6. At a legitimate VM boundary, a task that previously observed signal0 set has already performed source7's write and reached its following literal01 in that same preceding task pass.

The correct active-cycle entry set after helper6 consumes signal0 is therefore **after source7, after source6, after source5, or after source4**, not before source7. A task already blocked at F6 stays blocked and already has its required palette endpoint.

## Exact source edges

F00E root: common+0399. Initial source4 E0: +039E. Signal wait F6: +03A6. Its successful continuation +03A8 executes FA/BA, C3 at+03AC, C0 at+03AD, source7 E0 at+03AF, EC at+03B6 and literal01 at+03B7.

The subsequent cycle writes source6 at+03BA, source5 at+03C5, source4 at+03D0, with literal01 at+03C2,+03CD,+03D8. Signal-test F7 is+03D9. Its true backward target is+03AD. Its false fallthrough is C4 at+03DD, followed by F9 at+03DE whose target is the F6 at+03A6.

- F6 dispatches to800618F8. For operand80, the signal-set branch at8006192C returns stream+2 directly through8006195C. It does **not** set task+25. The signal-clear path writes task+25=1 at80061954 and returns the same F6 pointer.
- F7 dispatches to80061974. Both its true relative branch and false stream+4 branch return without a task-delay store. Thus a true F7 immediately continues through C0/source7/EC to literal01 during that same task interpreter invocation.
- FA/BA at63E6C..63EBC writes only task presentation flag bits. C3/C4 at60270/60288 write only task flagbit1. C0 at60224 writes the display-ID byte. EC at613DC advances the stream only. None provides an intervening task-delay boundary.
- E0 completes through its original lookup/copy/CPS continuations before interpretation proceeds. A native CPS/slice return can suspend that work, but it does not authorize another main VM/frame invocation in the middle of the task interpreter. The already-required no-recursive-VM/normal-frame ownership premise is essential here.

Consequently, when the preceding full task pass ended, either F6 was still waiting, or an active cycle had completed at least source7. A VM69 clear cannot occur between that pass's successful F6/F7 test and its source7 write.

## Worst-case schedule after signal0 clear

For the longest reachable continuation, the previous task pass wrote source7 and stopped at its literal01. The main VM then consumes F016's signal0 and eventually enqueues the four-pass palette task. Signal0 stays clear afterward.

| Complete post-clear task pass | F00E action |
|---:|---|
|1|Write source6, reach its literal01.|
|2|Write source5, reach its literal01.|
|3|Write source4, reach its literal01.|
|4|F7 sees clear0; C4 clears its display flag; F9 reachesF6; F6 sees clear0, writes delay1, and returns its unchanged F6 pointer.|

Starting after source6/source5/source4 takes3/2/1 passes respectively. Already waiting atF6 may alternate delay1→0 and unsuccessful F6 checks, but its pointer remainsF6, its cycle-display flag is already clear, and its palette remains source4. Its exact delay byte need not match an older longer path because helper9 subsequently retires the record normally.

The palette task retires in its fourth pass. Even if ID8 precedes the intro record in the task array, the full fourth task walk completes before the next main VM turn consumes signal31. Therefore F00E reaches its waiting pointer and clears the cycle display flag before the successful palette acknowledgment. No assumption that source4's own literal01 is omitted is needed.

This also explains why final source4 alone would be a weaker test: it can be written one pass before the original F7/C4/F9/F6 tail. The strengthened model should include that final tail and assert the pointer/flag state, using the reachable entry set above and both relative record orders. The original synthetic model's four-write start was conservative for the palette endpoint but did not itself prove the claimed F6 terminal position.

## Unchanged prerequisites

No later signal0 setter is admitted after helper6's acknowledgment. F015/F016 have already signaled and retired; new publishers use31. Keep normal complete task walks, source/record/queue ownership, no foreign task replacement, unchanged intro selection, original callback/CPS behavior and no recursive VM entry. Pending or fresh F00E initialization that runs with0 already clear writes its initial source4 and waits atF6; it cannot enter the animated cycle without a later forbidden signal0 set.

Source identities are those rechecked in palette-delay-review.md. Additional direct anchors reviewed here:618F8/6192C/61954/6195C,61974/619A0/619C0/619E8,61A5C; common F00E metadata from the authenticated7944-byte common-task segment. Only semantic positions and behavior are reproduced.
