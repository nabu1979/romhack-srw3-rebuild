# Bounded first-opportunity classification

Diagnostic companion to the frozen HP-drain-v1 partial trial. It changes only
host classification state in semantic_runtime.cpp and its private header.
It does not change the original eligibility decision or replay trajectory.

The first nonzero queue observed in each source-selected side is classified
once. There are at most two classifications per owner timeline:

- context: existing support, task retirement, epoch/battle, phase, scene,
  caller registers, stack range and saved frame
- queue: the original exact three-channel initial queue tuple
- publication: the original completion, counts, result flags/amount/remainders
- display: the original HP/max/EN/pending/receiving fields
- accepted: the complete original predicate passed

This is the original short-circuit group order. The source transformation only
inserts constant-true host enum assignments between those original operands;
erasing them recovers the original predicate byte-for-byte. The complete
srw_semantic_drain_return guest reader/selector function remains identical.
Classification uses its existing host View. No guest read is added.

A separate boolean records whether any original pre-View unsupported return
occurred while the semantic owner was installed. It is not associated with a
particular queue opportunity or side, so it cannot prove why a side missed.
Installed ownership failures still use the unchanged fail-stop path. Neither
that bit nor classification affects guest return targets, result checks or
state. Timeline reset clears the diagnostic fields with the old replay state.

One terminal report is emitted only when PSX_SRW_SEMANTIC_HP_CLASSIFY=1. It
contains the five fixed counts and the boolean. No side ID, guest address,
value, register, argument, instruction, clock or general trace is output.
The old added-calls/completed-sides report is retained. The maximum diagnostic
payload is two classified opportunities plus one boolean, not a per-call log.

## Checks and recipe

prepare.py creates a fresh private output using the frozen runtime/core inputs.
test_prepare.py compares old and new pure decisions and state, first-failure
order, zero-queue exclusion, repeated-refusal caps, reset, and actual adapter
and CPS tests under O0, O2 and ASan/UBSan. Original guest-query text and query
counts are unchanged. Synthetic tests do not simulate real device timing.

build_o2.py --prepared private/visual-skip-hp-drain-classify-prepared-v1
--output /tmp/srw-hp-classify-native-o2-v1 rebuilds one TU and reuses 468 of 469
objects, including the unchanged HP-drain shard156. All inherited flags,
source/object/header/resources and input hashes are checked before and after.
No original or frozen file is changed. Build and trials use new temporary
paths and are privately archived with actual restoration checks afterward.

Native classification is diagnostic evidence. It is not a speed test or a
source justification to relax a guard. Once the category is known, the next
step is to return to the original source contract. The previous partial trial
and its success=false remain unchanged.

## Completed fixed trial

One isolated O2 diagnostic trial completed with scope begin=1, normal_end=1,
cancel=0, original publications 325/357, commit=1, and all five original
semantic lifecycle events. Display presentation was pending during the scope
and resumed afterward. The original HP-drain result remains 20 extra original
calls / 1 completed side. Its original success=false is preserved because the
planned 40/2 condition was not met.

The bounded report was context=1, queue=0, publication=0, display=0,
accepted=1, host_unavailable=0. This identifies the first failed group, not
its member or side. In particular the six existing plain_word checks feed
supported inside context; host_unavailable=0 does not prove those passed.
The queue/publication/display comparisons were short-circuited on the rejected
opportunity. The HP575 condition was not implicated and is unchanged.

Before and immediate-resume RGB images match the prior partial trial exactly.
The completed images retain identical top 640x256 stats; a small enemy-sprite
region differs. The next manual-response prompt was visually checked. This
is not whole guest/device-state equality or an audible audio test; SDL audio
was dummy. Existing cleanup events completed. Diagnostic host timing is
reported only as a trial attribute, not a performance comparison.

All 1,685 protected inputs and copied resources matched after execution.
The build's 24 files and trial's 11 files were separately privately archived,
actually restored and fully hash-checked; originals were retained. Public
results contain hashes and authored summaries, not game bytes or screenshots.

No further classification or guard change is introduced here. Follow-up work
returns to the original context/callback/task/phase/caller source contracts.
