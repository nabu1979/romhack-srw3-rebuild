# Proposed next step: discard only redundant CD planner resets

Current measurement supports looking at CPU cost before investigating an absent
fixed wall-clock cap. It does not justify disabling any guest GPU/CD/SPU work or
removing IRQ/event observations.

The smallest source-proven host-only candidate is in cd_wait_runtime.cpp:

    if (!active) return;
    if (busy || !safe) { reset(); return; }
    if (!sequence_armed) return;

Every unsafe boundary currently calls Planner::reset even when it is already
unarmed. The current O2 object calls the out-of-line reset; that reset retains a
rep-stos over approximately521 initialized bytes. This shows a real removable
host operation, not its frequency or CPU share in the trial.

Proposed equivalent order:

    if (!active || !sequence_armed) return;
    if (busy || !safe) { reset(); return; }

The needed invariant is that sequence_armed=false implies initial Planner state,
sequence=0 and owner=null. Source has only the initial false and the common reset
as writers of false. The only planner.observe is pure and immediately followed
by owner/sequence initialization and sequence_armed=true before any callback can
run. reset does not alter busy, active, epoch or counters. Therefore repeated
unsafe/reentrant notes while already unarmed currently rewrite exactly the
same semantic state; the proposed early return skips only those rewrites.

Armed unsafe, wrong-owner, missing/out-of-order edge and reentrant notes still
reset. Backedge admission, source bytes/registration/dirty checks, full CPU
witness, four-loop learning, fresh revalidation, all deadlines and original IRQ
body remain unchanged. No cached IRQ verdict and no global permission bit is
introduced. No changes to the sequence's meaning, notifications, device state or
diagnostic result counts are permitted.

Before implementation, independently check this invariant against every state
writer and callback/reentry point. Differential tests should feed original and
candidate adapters identical lifecycle, armed/unarmed safe/unsafe, owner-change,
wrong-edge, reentrant-commit and successful-application sequences. Compare all
semantic adapter/planner state, original API call order, writes, CPU/RAM outcome
and existing counters. Repeated unarmed unsafe paths should perform zero new
writes, and the next four-loop admission must match the old implementation.
Do not compare unspecified C++ padding as a guest-state claim.

After source approval and tests, a new isolated output would replace only
cd_wait_runtime.cpp.o over native-v2. No header, IRQ object, clock source or
shard change is necessary. One fixed Square trial must retain actual prefixes,
normal tail, held/resumed display, fixed SFC/commit, image result and exit0; the
same two host CPU endpoints can show whether this removal matters. Prior VSync
reset idempotence had no demonstrated speed benefit, so this candidate remains
unproven and should not expand into broad IRQ caching if the gain is small.
