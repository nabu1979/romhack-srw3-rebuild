# Remaining VSync callers: second fixed-category survey

Local private experiment, 2026-10-18. Survey-v1 and all earlier revisions remain
frozen. No new license grant. No loop is shortened by this companion.

## Purpose and source scope

Survey-v1 found 712696 negative-query branches but zero calls to its three
selected library flag loops and zero LCF retries. Source review then identified
three CD-library retry-head families, a DMA-3 wait, and a GPU timeout helper.
This revision substitutes five fixed counters to distinguish those candidates.
It adds no guest read, PC/value output, clock call, configuration relaxation,
or old observer. All original queries, loads/stores, device work, cycle charges,
conditions and IRQ boundaries execute.

Exactly five native notifications, each after the original successful slice:

- cd_retry_a: head FEA1C, owned by func_800FEA00, two-instruction call block.
- cd_retry_b: head FEC9C, two-instruction call block.
- cd_retry_c: head FF0F8, two-instruction call block.
- dma_retry: head FF7D0 in func_800FF768, two-instruction call block.
- gpu_timeout: 107114, three-instruction block in the 107110 helper.

These are head/helper entry counts, including first calls. They do not count
only successful backedges, do not prove a quiet arm was taken, and do not measure
CPU time. Some other negative-query callers remain outside these categories.
Selected native execution only is covered. Missing terminal output is not zero.

The first three routines have source-proven quiet arms: with the RAM interrupt
status getter returning zero, specific RAM status predicates and mode operands
can send control back without CD MMIO, data copying or callbacks. Other arms do
real work and cannot be omitted. Their shared VSync(-1) callee still performs
GPUSTAT/Timer1 reads and stack stores, so they are not pure-RAM wait substitutions.

The DMA candidate polls channel3 CHCR. The GPU helper is not itself a loop;
repeated callers poll DMA2 CHCR and in some arms GPUSTAT. They require separate
device proofs if ever selected.

## Lifecycle and preservation

The five-counter core, quiet interval boundaries and environment opt-in behavior
are identical to survey-v1. Only fixed labels and native insertion sites change.
Exact opt-in: PSX_SRW_VISUAL_SCOPE_AUDIT=1 and PSX_SRW_VISUAL_WAIT_SURVEY=1.
One terminal line includes valid/normal_end plus the five counts. Cancel,
overflow, duplicate begin or invalid category makes the summary invalid.

The patcher pins inputs and authored files, then checks every anchor before any
output. Removing tagged lines byte-restores all four original files. Generated
source is kept private. This is built from the same frozen combined binary as
v1, not from the instrumented v1 binary. Thus v1's eight native notifications
are absent, and original wait-v3 shards172/174 are reused.

## Reproduction

    python public/visual-skip-wait-survey-v2/prepare_survey.py \
      --output private/visual-wait-survey-prepared-v2
    python public/visual-skip-wait-survey-v2/build_o2.py \
      --prepared private/visual-wait-survey-prepared-v2 \
      --output private/visual-wait-survey-native-o2-v2
    python public/visual-skip-wait-survey-v2/run_trial.py \
      --binary private/visual-wait-survey-native-o2-v2/SRW3_UI_Native_Prototype \
      --run private/visual-wait-survey-square002 --port 4525 --square

All output paths must be new. Four O2 translation units: main, shards173/176,
and reporter. There are457 exact reused objects,3 replacements,1 addition,
and461 total. Existing headers and every original source/object/binary/state
are verified before and after. The intentionally updated shared SFC kernel is
not repinned; its exact historical snapshot and old object remain the basis.

Five source tests and pure/adapter tests in O0/O2/O2-NDEBUG/UBSan passed.
Independent read-only review verified source reconstruction, all source/output/
author/build/object/header hashes, constant-only arguments and lifecycle.

## Completed ordinary one-exchange trial

The existing frozen normal-control harness was reused with only the new binary
pin and survey opt-in. There was one run, using copied slot7, ordinary_hits and
normal one-frame Square. No new control command was introduced.

Result: begin1/normal_end1/cancel0;128511 wait-v3 applications; SFC publications
3/325 and2/357; one original commit completion; actual present held then resumed;
next counterattack prompt; quit and exit0. GM575/900 HP and80/80 EN were reviewed
visually. Both before and completed full screenshots are byte-identical to the
frozen combined Square baseline. No additional battle or save followed.

The single valid normal-end summary:

- cd_retry_a457296
- cd_retry_b53
- cd_retry_c3738
- dma_retry0
- gpu_timeout124

CD retry A is the strongest observed source candidate for the next shortening
proof. This is not full attribution of the prior negative-query count and is not
a CPU percentage or speed result. Its quiet-backedge frequency is not measured
by this entry counter.

## Next candidate boundary, not implemented here

A strict candidate is the taken FEBE4→FEA1C backedge, only after the source-proven
quiet path through the RAM getter, status!=2/5 and mode S6==0. Retry counter and
V1 advance by one; all other CPU/timing/cache fields and stack values need an
exact recurrence proof. Timeouts and status-changing iterations stay original.

This requires new narrow internal support, reported to the parent before any
implementation: a Timer1 next-count bound, threshold-bounded exact GPU poll
bookkeeping, and a quiet-prefix bound including device-sync lag and maintenance.
Mask-blind device events, CD input, SPU progress, GPU commands and cleanup must
remain ordered through the original scheduler. Current wait-v3 MMIO exclusion
must not simply be removed. No such shortening/helper is present in this build.
