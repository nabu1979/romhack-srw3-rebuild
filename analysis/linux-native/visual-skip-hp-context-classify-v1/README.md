# One bounded context-contract classification

Separate diagnostic companion to frozen HP-drain-v1. The previous broad
classification found one context refusal and one accepted first opportunity;
the intervening source review did not identify a justified guard correction.
This companion is the one further agreed context split, not a generic trace.

The original first() Boolean expression keeps exactly the same operands and
short-circuit order. Constant-true host enum assignments mark five groups:
support, task retirement, phase (epoch/battle/P), scene, caller/frame. Before
queue qualification the marker becomes none. Only a context refusal counts.
Each existing source-selected side's first nonzero HP queue opportunity is
consumed once, even when accepted or rejected after context. At most two
opportunities are consumed per owner timeline. Reset clears only the added
host metadata together with the original core reset.

The entire existing guest reader and target selector remains byte-identical.
No new guest read, address/value output, argument, PC, clock or state write is
added. All replay, normal-return, fail-stop and post-arming checks are unchanged.
The original added/completed report remains. PSX_SRW_SEMANTIC_HP_CONTEXT=1
opts into one terminal line containing only the five fixed counts; errno is
preserved. No report is emitted per call or per opportunity.

The core is tested differentially against the frozen original under O0 / O2 and
ASan/UBSan, including mutations before/after arming, first failure order,
non-context exclusions, repeated refusal caps and reset. Actual adapter and
CPS source fixtures remain covered by the prior synthetic tests. These tests
are not real IRQ/device timing verification.

prepare.py requires pinned inputs and a fresh private output. build_o2.py
replaces only semantic_runtime.cpp and reuses the existing 468 other objects,
including the same original-leaf return seam. Build/run outputs are new /tmp
paths. The trial uses the unchanged ordinary Square fixture and preserves the
original 40/2 harness result, even if it remains false. Existing packages and
input files are retained. No original game bytes are published.

## Completed native result

The isolated one-TU O2 fork completed the same fixed Square battle with
support=1 and task/phase/scene/frame=0. Scope begin=1, normal_end=1, cancel=0,
original publications 325/357 and commit=1, all five semantic lifecycle events,
and presentation held then resumed. The next response prompt was visually
checked. HP replay remains 20 extra original calls/one completed side; the
original 40/2 harness success=false is retained.

Only supported is identified. It combines two callback identities and six
plain-word queries. Later groups were short-circuited on the refused opportunity;
their zero counters do not prove their predicates passed. This result supplies
no new HP, task, phase, scene or frame value and changes no guard.

Before/immediate-resume images are byte-identical to the frozen partial trial.
Final stats match; a small enemy-sprite area differs. Full guest/device-state
or audible equality is not claimed; SDL audio remains dummy. Host timing is a
diagnostic trial attribute and is not used as a speed comparison.

All 1,685 protected inputs/resources matched after the run. Build 24 / trial 11
files were privately archived, actually restored and fully rehashed; original
files remain. Pure tests passed O0/O2/ASan+UBSan and independent source review
found no must-fix. This closes the agreed context subdivision. Subsequent work
is limited to the original callback writers and plain-memory source contract;
no further subdivision or automatic guard relaxation is introduced.
