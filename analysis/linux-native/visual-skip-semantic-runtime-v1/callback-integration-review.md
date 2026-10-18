# Callback and host-store integration review

2026-10-18. Read-only source review of `semantic_runtime.cpp`, its private-data
preparer, the selected trial-profile construction and the pinned original
sources. This review ran no guest code, made no new guest observation and edited
no runtime, patcher or original source. The only added file is this authored note.

## Result

No remaining concrete callback-target, additional-store alias or impossible-field
defect was found in the reviewed `callbacks()`, `bios_events()`, `plain()` and
`native()` gates **for the selected original-origin, ordinary-hit profile with
overlay loading disabled**. This is source-review readiness, not evidence that a
real entry passes, a build result or a successful trial.

The qualification relies on the companion fixed task/resource/audio contracts,
the original renderer/loader routes and their valid original ownership. It is
not a certificate for arbitrary malformed graphics data or a replacement BIOS.
No unresolved generic corrupted-state requirement is being added here.

## Findings corrected during review

1. Five SDK MMIO pointer bindings were initially missing. The reviewed adapter
   now requires word80125514=1F801070, 8012551C=1F8010F0,
   80125554=1F801114, 80125560=1F8010F4 and 80125584=1F801080.
   These cover concrete original IRQ/counter/DMA accesses, including the DICR
   write in the retained DMA-callback setter FDA2C and handler FD8AC.
2. The normal IRQ return uses game thunk8010B230, B0/17. The preparer now pins
   its table binding at RAM4A28 and the actual return routine [29CC,2A80),
   length0xB4, including its return delay instruction. The source counterpart is
   ROM[BFC209A0,BFC20A54). This returns through the original interrupted-context
   owner; it is not a new callback registration.
3. The new finite dispatch comparisons cover VM76 at80123584/32 bytes,
   VM77 at801235B4/32 bytes, VM7C at801236A8/12 bytes and the seven-entry
   CC274 mode table at80052FD0/28 bytes. The audio command window
   8011D034/64 bytes is also pinned. BOOT address-to-file mapping in the
   preparer is correct. These supplement the existing VM/70/61, primary-task,
   FA and F4 tables, shared-script window and complete loaded assets.
4. The runtime now compares the entire copied helper8015D9B4/1920 bytes to
   the pinned BOOT carrier at file offset12C880. This covers the copied VM
   helper used by the existing hook; it does not claim native registration at
   that RAM address.

The independent primary-task gate checks secondary+20 is zero in every record.
The finite admitted starts clear that field, and the admitted task bodies do not
install a secondary stream. Consequently the separate secondary table8001037C
is not an extra reached dispatch edge in this profile. This exclusion depends
on the fixed script identities, not only on the initial zero fields.

## Current callback and event gates

- The 16-entry normal-frame array is checked exactly, with original roots in
  slots0..5 and zero in slots6..15. The legitimate task and scene callbacks
  remain enabled. Later original cleanup removes its own matching callbacks;
  the entry array is not incorrectly imposed after that retirement.
- GPU producer/consumer equality plus producer<64 bounds both indexes. The
  empty ring does not execute stale unowned entries. Arm0/1, completion696F4,
  SDK table pointer8012A808, all nine GPU MMIO bindings, the debug/logger
  bindings and initialized SDK callback structure are checked. Initializing
  SDK entries are compared to their installed targets, not zero BOOT values.
- DMA channel2 allows only zero or106BF0; channel4 requiresF0C5C; other
  channels require zero. The companion audio guard checks all11 IRQ roots,
  mask0D, all8 VBlank entries, the CD callbacks, audio hook predicates and the
  complete37-entry sequence dispatch. These are actual current reads.
- The all-seven-channel DMA-idle preflight reads a local `DMADebugState` copy.
  Its source getter copies host state; its DICR getter is a pure value
  calculation. It does not perform a guest read, advance time or emit a log.
  Refusing every active or CHCR-busy transfer excludes an in-flight GPU
  readback/DMA destination alias before the additional tape stores.
- `bios_events()` correctly accepts physical, KSEG0 and KSEG1 aliases only,
  then bounds the entire event span inside physical[A000,10000). Length is
  bytes, divisible by28, nonzero and at most64 records. The arithmetic is
  nonwrapping under those checks; 64 is a narrow policy, not a BIOS limit.
- The event offsets match the pinned source: class+0, status+4, spec+8,
  mode+12, callback+16. Every callback, including free/dormant records, must
  be zero; allocated records require mark-ready mode2000 and a supported
  status. The audio handle's high16 must beF100 and its low16 must be below
  the current record count before the selected record is read.
- Current RAM comparisons cover A0/B0 trampolines/dispatchers, DeliverEvent,
  B0 event entries7..13, A0/2A memcpy binding and B0/17 return binding/routine.
  The configured pinned ROM identity remains the build premise for the ROM
  leaves. The saved fixture supplies private expected bytes and pointer-type
  examples only; its old values are never substituted for current state.

No checked SDK/event field was found to contradict its original initialization.
These are deliberately restrictive policies and can safely refuse an otherwise
valid unsupported phase. Successful source review does not assert that the
particular future entry has these values.

## Host-store and native boundaries

`plain()` checks the original byte-write binding, RAM identity/size, exception
state, host frame hooks, flush callback, DMA/render nesting and unsupported
replay/record/precise modes. It checks every aligned word intersecting both
replacement spans through the existing `srw_visual_wait_plain_word` before
either span is written. That predicate additionally checks CPU status binding,
cache-isolation state, host-store depth, ordinary-RAM range, text ownership,
overlay watches and executable-page marks.

`write_pair()` repeats the preflight and uses the original host byte-write path.
In the admitted branch that path has ordinary coherence/diagnostic bookkeeping,
but no allocation, guest callback or guest-cycle advance between partial tape
stores. This is not a claim that the original store path has no bookkeeping.

`native()` uses the correctly declared status/nesting APIs and checks the three
original text ranges, pending dirty-span intersection and registered text
identity. The separate data/helper comparisons cover the finite targets outside
those text ranges. The inspected status getters only copy host state.

One important configuration distinction was reported: loader `active` means
initialized, not currently executing. `overlay_loader_init` sets it to1 and
the unmodified normal profile has `overlay_cache=true`; that launch would be
rejected even with no registered dynamic target. This is intentional in the
selected trial: `run_trial.py` constructs and passes a private profile with
`overlay_cache=false`, relocates the existing executable/disc/BIOS references,
and checks the original profile remains unchanged. The active rejection is
retained to preserve the copied-helper ownership policy. Registered targets,
native depth and in-progress dispatch are separately rejected. Do not describe
this adapter as qualified for the unchanged overlay-enabled profile.

## Future-writer closure and placement

The added publisher/palette bodies do not register frame, SDK or BIOS callbacks.
Original GPU wrappers select pinned table targets and bounded inline-copy sizes;
normal queue consumption and completion continue on the original scheduler.
The admitted original SDK setters install/restore only the classified GPU,
audio and CD targets. The retained original OpenEvent creation uses mark-ready
mode with a null callback, so it cannot introduce an event-installed VM/task
reentry. Kernel event-header/context ownership remains original.

This closes the finite additional callback/binding obligation together with
the companion task/resource and audio writer proofs. An entry-only pointer
snapshot alone would not establish this closure. Foreign registrations,
unrelated active tasks and data writes outside the admitted original ownership
are excluded by the fixed-origin contract, not repaired by this adapter.

The audio terminal check is correctly placed at host normal end, downstream of
the original89/05 route. It is not imposed at tape restore before original
70/0F cleanup. Valid original release tails are distinguished from queued future
starts by the audio contract; this review does not claim immediate SPU silence.

## Reviewed identities

- `semantic_runtime.cpp`: `f8ab94f3bdb099ff58a8494060c25955bc774e0dfeef2e0e934ec66e93e94af8`
- `prepare_runtime.py`: `6b3db8e4d3ecfbfc52cbe6318c7101f51ee3d7eecee2d625884807225da7cc77`
- `run_trial.py`: `077c19c805587c404479cb7a50a73468a8672dc4dd09693f2537139e68bf593e`
- Frozen `runtime/src/memory.c`: `e55ae9f7611c9b104121052fda61ba0f0732d0b92f1583ca59ba97e72e6b9177`
- Frozen `runtime/src/overlay_loader.c`: `a8340b0b48e7706cfafe8c9561a5b8dfc276aa7525aaf6aac1f15b8530cad1aa`
- Frozen `runtime/src/dma.c`: `5462a62a0f4c08461534b3fe437ffee632317b3b02b0bccd695445e7227c4ac3`
- Companion `callback-entry-guard-contract.md`: `3f7bfda149f34dd7643fe3e040fb346b3ff930748217a5df0290afc715ad73a5`

Original BOOT/OpenBIOS pins and concrete routine anchors are recorded in the
companion callback contract. Current source changes require checking this
review's applicability again; these hashes are not a trial attestation.
