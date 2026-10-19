# Completed HP-display consumer replay, fixed profile

Experimental isolated companion, 2026-10-19. Opt-in:
`PSX_SRW_SEMANTIC_HP_DRAIN=fixture-v1`. It is effective only inside the already
installed, source-qualified semantic Square owner. No runtime or game input
original is edited. Source preparation creates a separate private fork.

## Effect and scope

The only game seam is the genuine D0B98 JR return at D0DA8. All original body,
load/store, interlock, fetch, branch, JR charge, latched RA, delay slot and cycle
flush remain. A single local selected target is supplied to the existing IRQ
check and final CPS assignment. An eligible completed call selects CC7C4, the
existing caller JAL, rather than CC7CC. The dispatcher runs that original JAL,
sets RA=CC7CC and executes another complete original D0B98.

There is no synchronous host call into the guest, new guest write, queue-zero
store, interrupt disable, synthetic CPU result or whole-scene callback replay.
The original CFAF8 rendering and scene text/timer tail execute once after the
last call. Pending interrupts use the original processing with the selected
resume target. A sliced or escaped body is not treated as completed.

## Exact qualification

- Existing semantic owner, active host scope, same RAM/timeline/battle, native
  source/script/config health and ordinary halfword writer remain required.
- The original slot5 frame is bound by RA=CC7CC, S0=80150000, S1=5,
  GP=8013BCF0, bounded SP, saved S0=8015BD44 and saved RA=80068B14.
- Masked P is4/6 for first/second side; normal descriptor selection and scene
  drain flag remain required. Opaque unrelated P/scene bits are preserved.
- All three publication completion bytes are FF, both counts1, selected
  remainder consumed, fixed amounts325/357 and damage flags3/2 unchanged.
- Task8 is inactive with both streams zero; all32 pending IDs exclude8.
  No extra zero condition is imposed on its original retirement delay byte.
- Initial accepted queues are the exact first completed step244/268, with zero
  EN queues. Normal display fields are first left800/right819, second
  left711/right575; maxima800/900 and EN91/80 stay original.
- Every subsequent completed return must equal the exact expected next queue
  and display state and all captured qualification fields. The original
  consumer produces that next state; the host model only checks it.
- Maximum20 added calls per side,40 total. Natural queue zero returns through
  original CC7CC and the rest of the original frame. A completed side cannot
  acquire a new queue in this finite profile.

An unsupported initial drain occurrence retains its original continuation and
never starts batching. Installed-owner invalidation is distinct and fails
closed even before batching. After a replay target is selected, any current
owner/trajectory mismatch fails with the established exit78 path; it never
replays original animation or repairs partial state. Timeline reset/restore
discards only the old host replay state through the existing authenticated
owner synchronization. Normal terminal rejects an unfinished replay.

All palette/task acknowledgments, genuine text FF,61/09,side/resource cleanup,
70/0F, original commit and visual normal tail remain unchanged. The entry task,
callback, IRQ and normal-memory closures are the previously qualified fixed
original-origin closures, supplemented by current drain predicates. This is not
an additional proof for arbitrary corrupt resources or unrecognized callbacks.

## Evidence and limits

The companion design package includes the original-leaf source audit and
synthetic original-code differential. This package's tests use the actual
new adapter/core/prepared return and the extracted original CC7C4 JAL edge.
The repeated body's consume() in these adapter tests is an independent scalar
model; the separate original-leaf tests execute the unchanged generated body.
Together they are compositional host evidence, not a simulated complete PS1.

The tests establish decline immutability, original JAL/RA/SP preservation,
bounded two-side completion, exact field invalidation, installed-owner loss,
reset, unfinished terminal/refill failure, return slicing and selected-target
stability across an IRQ escape. Real device effects, interrupt restoration,
load-delay/interlock/deferred-cycle state and wall-time equivalence are not
proved by synthetic stubs. Original runtime handling remains in the native
binary; the completed fixed normal-control comparison is recorded below.

Intermediate display steps and complete frames are intentionally compressed.
The expected contract is unchanged fixed battle results and cleanup/resource
ownership, not identical frame/device/RNG/audio-envelope history. Raw battle
HP/EN and ammunition still belong to the original89/05 commit. This companion
adds no dynamic guest value/address/PC logging. Its only new terminal output is
a fixed label with added-call and completed-side counts; it has no per-call
clock or report.

## Reproduction

1. `python public/visual-skip-hp-drain-v1/prepare.py --output private/<fresh>`
2. `python public/visual-skip-hp-drain-v1/test_prepare.py` uses the pinned prepared
   v2 fixture, actual return edge and untouched original caller.
3. `build_o2.py --prepared private/<fresh> --output /tmp/srw-hp-drain-<fresh>`
   replaces semantic_runtime.cpp and shard156 only, reusing467 of469 objects.
4. `run_trial.py --binary <new binary> --run /tmp/srw-hp-drain-<fresh> --port <free>`
   runs normal confirmation. Add `--square --drain-off` for the same-binary
   reference and `--square` for replay. Semantic skip, voice omission and
   palette-four-pass selection remain enabled in both Square comparisons.

Only fresh isolated outputs are accepted. All original source/object/header,
binary, resource, state and RNG fixture hashes are preserved. The completed build/run evidence and publication manifest accompany this package.
The usual SDL dummy audio limitation remains: lifecycle/resource checks are not listening.


## Completed native comparison: partial application

Three sequential trials used the same new O2 binary. Normal confirmation passed
without entering the visual/semantic owner or adding drain calls. Both Square
trials reached begin1 / normal-end1 / cancel0, the same325/357 publications,
one original commit completion, all five semantic lifecycle events and the
next response prompt. Original source/save/RNG fixture, new binary/resources
and all1660 protected build inputs were rehashed unchanged after the runs.

The HP-drain ON trial completed only **20 added original calls /1 side**.
The planned40 /2 expectation was not met. Its original result.json retains
success=false and hp_drain_expectation_pass=false; neither the collector nor
archive helper changes that evidence. It is a safe partial-application result,
not successful validation of the intended two-side feature. Which side applied
was not logged. No gate has been relaxed to force a second application.

Observed external scope time was OFF3.6748 seconds / process CPU3.72 seconds,
ON3.4607 seconds / process CPU3.48 seconds. This single sequential pair differs
by approximately0.214 seconds wall and0.24 seconds CPU. The host read brackets
do not include all begin/end polling uncertainty; this does not establish a
stable speedup. Both Square cases retained the same voice omission and palette
four-pass option. Savings from separate experiments are not additive evidence.

All before images and the640x256 stats region matched. The immediate resumed
ON/OFF images also matched. The completed images differed in a small enemy
sprite region, so full-image equality is not claimed. Normal and ON completed
images visibly show the next response menu and GM HP575/900,EN80/80. Original
cleanup events and restored presentation were confirmed. Audible playback and
exact device/IRQ time histories were not measured with SDL dummy audio.

The build archive contains27 regular files and the trial archive34. Every
member was actually restored to a fresh temporary directory and SHA-256
compared; the originals were then rehashed unchanged. They remain private and
include no new guest captures. Public summaries contain identities, bounded
outcomes and host timing only. See native-validation.json,
archive-validation.json and trials-archive-validation.json.
