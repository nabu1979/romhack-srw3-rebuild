# Callback and BIOS gate source re-audit

2026-10-18. Read-only static audit of the fixed short-script ownership interval.
No guest execution, runtime restore, capture, logger, input, or guest write was
performed. The existing approved slot-7 file was read as a counterexample only;
none of its values is asserted to be the later D5660 state. The two new authored
files are this review and `verify_callback_sources.py`.

## Result

One concrete initialization-premise error was found in the earlier review:
frame slot 4 need not contain `800D45C4` on the admitted normal call chain.
Its correct narrow identity set is **zero or that exact original leaf**.
The other 15 frame entries retain their exact requirements. In particular,
this does not admit a missing task/scene owner in slots 3/5, a map callback in
slot 14, a slot-15 polling callback, or any unknown nonzero target.

The currently reviewed `callbacks()` implements exactly that exception with
one read per frame slot. No further wrong constant or normal-initialization
contradiction was found in its GPU, SDK, IRQ-MMIO or DMA bindings, or in the
current `bios_events()` predicates. This is source readiness for those gates,
not a successful admission or proof of arbitrary BIOS/graphics state.

The prior `callback-integration-review.md` statement that no checked field
contradicted normal initialization is superseded specifically for slot 4.
The earlier source registration address was correct; treating its execution
as an unconditional prerequisite of this normal battle setup was not.

## Frame slot 4: source and phase

1. The original VM function table at `8011DC08` maps opcode `7F` to `800DEDBC`.
   That subdispatcher reads the table at `801236C8`. Index 2 selects `800DF9B8`;
   index 13 selects `800E2C78`.
2. `DF9B8` initializes its separate control object and writes `800D45C4` to
   slot 4 at `DFAB4`. `E2C78` removes it only when the slot still equals that
   same pointer; its zero store is `E2C94`. Zero is therefore an original
   absent/retired state, not an invented replacement callback.
3. The admitted outer opcode `06` at `80011E5C` directly calls `800183EC` and
   saves `80011E61`, exactly the outer return required by the field guard.
   The fixed setup window `[800183EC,80018460)` reaches `70/05` at `1845E`.
   Its decoded command sequence has no `7F`, no generic frame-control `80`,
   and no intervening VM script call/jump to the separate `7F/02` script at
   `1829A`. Its handler-driven waits preserve that sequence.
4. The setup does execute `70/08(0)` and later `70/08(1)`. `70/08` maps to
   `D65EC`, which calls `CC274` with the script mode. Mode 1 calls `5B130`,
   installing slot 3 at `5B144`, then clears slot 14 at `CC530` and installs
   slot 5 at `CC534`. It does not install slot 4. Loaded assets and successful
   task-manager setup therefore cannot justify requiring slot 4 nonzero.
5. The other original frame setters remain classified: `54C34`, `55230` and
   `584D8` install slots 0/1/2; generic `69758` writes an indexed slot and
   `69770` clears one/all slots. VM `80/07` selects the pinned table whose
   nonzero entries are 13/14, not `D45C4`. No direct call to `DF9B8` appears
   in the generated normal setup handlers. Arbitrary pointer-alias writes
   remain excluded by the existing original resource/task ownership contract;
   this audit does not replace that condition with a literal-address search.

The old slot-7 file has slot 4 zero. It also has earlier-phase values in
slots 3/5/14, which the ordinary `CC274(1)` path changes before this entry.
Those old differences cannot justify relaxing slots 3/5/14. The source chain,
rather than the old snapshot, establishes why slot 4 is the distinct case.
The reported v8 fixed label identifies only the frame-table category; it
does not identify which current slot failed.

## Why both admitted slot-4 cases preserve this ownership boundary

`800D45C4..800D46D4` is a leaf with no `jal` or `jalr`. Its input read is the
existing controller halfword; its eleven possible stores are byte writes
only to `801524DC`, `801524DD`, or `801524DE` (the original object's +4/+5/+6).
Its base registers are formed from fixed `801524D8`, not guest-controlled
pointers. It neither changes a VM/task stream or queue, registers callbacks,
nor reaches either replacement main or the reserved task/signal storage.
Its input/control effects remain ordinary game effects when it is present.

When slot 4 is zero, the ordinary frame walker skips it. Accepting that
already-absent state adds no execution or store and does not synthesize a
control-object initializer. The short-script protocol does not depend on this
leaf for task enqueue, task retirement, publication, scene draining or its
signal acknowledgments. Slots 3/5 remain mandatory for those owners.
This is not a claim that removing a live slot-4 callback would be equivalent:
the adapter does not remove, insert or otherwise write any frame callback.

## Rechecked callback categories

- All six nonzero frame constants match their literal original registrations.
  Slots 6..15 remain zero at admission. Source-backed later cleanup and map
  reconstruction retain their own original registrations; the entry array is
  not imposed as a permanent post-cleanup invariant.
- GPU indexes `8012A978/8012A97C` are a 64-entry ring. Producer increment at
  `106B9C..106BA0` masks to 63; equality plus the producer bound bounds both
  indexes and excludes stale occupied queue commands. Queue-empty and DMA-idle
  are deliberate ownership conditions, not guaranteed consequences of loading.
- GPU table pointer `8012A848=8012A808`, logger pointer `8012A84C=8010A810`,
  debug byte zero, all nine `8012A954..8012A974` MMIO words, and the IRQ/counter
  MMIO words checked by the adapter match the pinned BOOT initializers.
  VSync's `80124418/8012441C` pointers are `1F801814/1F801110`.
- `8012A858` arm is set by the producer and cleared before completion dispatch;
  0/1 is the source-shaped policy. Display setup at `696B0` installs completion
  `800696F4` through `1049D4`. Its query-only VSync calls retain the earlier
  bounded leaf contract. Exit/reset paths may install zero; they are not this
  admission phase and no zero-completion relaxation is proposed.
- SDK structure pointer `80125510=801254F0` is correct. The seven-entry table
  consists of five BOOT targets and two initialized targets. `FD214` calls
  `FD740`, whose return is `800FD804`, and stores it at structure+20 (`FD2BC`).
  It calls `FD860`, whose return is `800FDA2C`, and stores it at +4 (`FD2CC`).
  Comparing those two installed entries to BOOT zero would be wrong; the
  current adapter already compares the correct installed targets.
- DMA channel 2's admitted `80106BF0` is the actual KSEG0 function pointer
  formed at `106A64..106A68` and installed with channel argument 2. The
  consumer's original removal uses zero. No physical/KSEG1 function-pointer
  alias is produced by those source sites, so none is additionally admitted.
- Audio initialization forms `800F0C5C` at `F1468..F1470`; `F14BC` passes it
  unchanged to DMA callback setter `FD0E0` with channel 4. Thus channel 4's
  exact target and array offset are correct. Global audio shutdown separately
  passes zero (`F44C0..F44D4`); it is not implied by ordinary sequence cleanup.
  Other channels' zero requirement remains the narrow initial profile.

No initial binding is replaced by a saved value. In the approved old fixture,
the fixed GPU/MMIO/SDK/DMA predicates had no counterexample; this is only a
cross-check of plausibility, not evidence that they pass at current entry.

## Rechecked BIOS/event categories

- `memory_get_bios_checksum()` returns the additive word checksum prepared by
  `memory.c`; the preparer's little-endian sum is the matching operation. The
  configured ROM SHA/build identity remains the premise. An additive checksum
  alone is not represented as collision-resistant identity for arbitrary ROMs.
- `InitEvents` stores the byte length at `124` and pointer at `120`, after
  multiplying count by 28. The adapter's physical/KSEG0/KSEG1 normalization,
  alignment and complete `[A000,10000)` span bounds are coherent and disjoint
  from the new tapes. The 64-record cap is an explicit restrictive policy.
- Actual `DeliverEvent` at RAM `2610` reads class/status/spec/mode/callback at
  offsets 0/4/8/12/16. Enabled is `2000`; callback mode is `1000`; mark-ready
  mode is `2000` and changes status to `4000`. The current mode and status
  constants are not reversed. `1000` is a valid disabled status.
- `OpenEvent` writes those same fields and returns `F1000000 | index`.
  The game audio creator at `F1474..F1488` uses class `F0000009`, spec `20`,
  mode `2000`, callback zero. It saves and enables that handle at `F148C..F1498`.
  Thus the adapter's tag, index bound and selected-record identity are correct.
- All nine direct original OpenEvent callsites were re-enumerated from BOOT:
  the eight card creations at `57530..575F4` and audio creation at `F1484` use
  mark-ready/null-callback mode. Free records may retain other stale fields;
  the all-record callback-zero test is deliberately stronger than merely
  excluding currently enabled callback events. It does not require free mode
  fields to equal `2000`.
- Low-16 indexing in Enable/Disable/Close/Test/Wait makes the checked audio
  handle bound a real alias guard. It must not be dropped just because the
  event table itself is bounded. Allowed original null-callback writers and
  unchanged event-header ownership remain the finite future-writer premise.
- The current eight fixed BIOS refusal categories preserve the old reads,
  short-circuit ordering and predicates. `certificate()` now preserves the
  specific category rather than overwriting it. The label strings contain
  no guest value. The final selected-record conjunction was only expressed
  as an explicit refusal followed by true; its semantics did not change.

The earlier small RAM dispatcher/binding comparisons and ROM identity are
retained. This audit introduces no whole-BIOS proof requirement, reset,
extra guest observation or blanket callback suppression.

## Reproducible source checks and reviewed revisions

`PYTHONDONTWRITEBYTECODE=1 python3 public/visual-skip-semantic-runtime-v1/verify_callback_sources.py`
passed. The verifier checks pinned source identities, direct normal-root call,
the setup's bounded command layout, independent slot-4 install/removal, its
leaf/store shape, exact initialized SDK roots, MMIO initializers, DMA channel
argument, and BIOS layout/handle instructions. It reads no save or live state,
writes no file, and emits only fixed status fields. It is a source assertion
companion, not a complete abstract interpreter or runtime eligibility test.

Reviewed `callbacks()` text SHA-256:
`fe02a40440116e3c7f4253fe08b512df32e689d911985ceff0d5e3db12e6b180`.
Reviewed `bios_events()` text SHA-256:
`7a30aad9fc322a94e37947d45f8847dd4f069940deac1f8748f698883e46e1dd`.
Function text includes its trailing newline and stops before the next function.
The complete adapter read at final inspection was
`b0ea77933d51fd453e1c36b865dcf0cdea04d7143d1bcbdfb33a13a61b10d260`;
unrelated concurrent category edits may change the whole-file hash.

Original BOOT, ROM and generated OpenBIOS pins are executable assertions in
the verifier. Game source anchors were cross-checked against generated shards
115,116,117,122,155,158,159,161,162,163,168,169,172,173,175 and176. The existing
task/resource/audio contracts supply the unchanged downstream ownership
premises. Their successful current-entry qualification remains separate.
