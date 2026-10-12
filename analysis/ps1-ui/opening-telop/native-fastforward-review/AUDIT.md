# Native R1 opening-telop independent audit

## Verdict

**PASS WITH LIMITS** for the five frozen-input, snapshot-installed native MIPS
runs and, separately, one naturally booted copied-disc run. This reviewer started
no game, changed no original input or producer artifact, and performed no external
publication. The two start methods have independently checked evidence.

The audited native callback is SHA-256
`87a2f2cb4ef4b4ca0f35ec818c6974024af337a03ad4188287e99f64197bf173`.
The builder source is SHA-256
`cbffde0b35be0a288b4783b749e767d30ad12cb26f03a84dd54279b6a7999245`.

## Placement, CPU contract, and resolved findings

- The owned function allocation is exactly `[0x800E97AC, 0x800E994C)`, 416 bytes.
  `0x800E994C` begins the next function and is not overwritten. There is no
  external cave, expanded executable, new heap object, or persistent RAM latch.
- A full aligned original-EXE scan finds no incoming encoded direct branch to
  the interior, and one absolute callback pointer at `0x80123974` to the entry.
  This is an exhaustive literal/encoded-target scan of that file, not a proof
  against every computed indirect entry. Runtime enters the callback at its
  original entry and returns to the original scheduler continuation.
- The original VM loop re-reads visual pointer and thread count after each
  callee. An initial countdown draft lost that behavior; the audited version
  retains the re-reads. Synthetic count growth and shrinkage are tested.
- The original 32-byte frame is retained. The added s2 save at SP+0x1C is
  distinct from s0/+0x10, s1/+0x14, RA/+0x18, and outgoing argument slots.
  s2 is initialized to 16 per callback and becomes -1 after the permitted extra
  update. Native entry, each inner entry, endpoints, renderer, and actual caller
  return are recorded. All twelve callee-saved/GP/SP/RA fields and saved-slot
  values are checked, not merely a final SP or an observer prediction.
- GP-relative replacement of the old absolute buffer selector relies on the
  engine's GP contract. The executable entry is `0x80054274`; instructions at
  `0x800542F4/F8` initialize GP to `0x8013BCF0`. Every observed callback entry
  and exit has that GP. No equivalence under arbitrary GP is claimed.
- Load delays and branch/jump delay slots are exercised by an independent host
  MIPS-I model. Its load/branch behavior has separate tests. Original and native
  callbacks are compared with adversarial ABI-compliant callees that overwrite
  caller-saved registers. This is synthetic testing, not game-runtime evidence.
- The final host matrix has 132 cases covering palette/no-palette, both buffer
  selectors, nonpositive/one/sixteen threads, held/released/skip input, signals,
  direct task cancellation, changed thread counts, and a deliberately artificial
  post-VM count change. Calls, consumed arguments, external writes, endpoints,
  renderer counts, saved registers, SP, and RA agree with the original callback
  plus the independently specified permitted extra update.

## Scope and skip lifetime

The narrow guard is **exactly 16 thread visits completed in this update plus
thread15 PC `0x8016B928`**, zero signal, R1 held, and no held/pressed START or
circle. It is not a general test that a slot is currently active in arbitrary
engine state.

Checking PC alone was insufficient: the common initializer does not clear all
inactive VM records, script initialization overwrites only its active records,
and task removal clears only the callback pointer. Natural completion can leave
the old thread15 wait PC behind. The audited thread-visit guard rejects the
known inactive-slot cases; a dedicated mutation test removes that guard and is
rejected. The -1 second-pass token cannot equal a nonnegative visit count, so
the additional update is limited to one even if a count changes afterward.

In the established opening, `0x8016B928` is the opcode6 input wait in the fixed
script buffer initialized at `0x8016A818`. Its unmatched-input path changes
neither visual pointer nor thread count. A skip match leaves this PC and enters
the existing `B939 → B93C → B93E` termination path. All eight old records were
checked against this lifetime, including both 64-update skip tails.

The three post-VM helpers do not replace the visual pointer or count on this
established path: they update per-thread counters, palette selection/copies,
and render-state palette fades. Observed shape palette indices are 0..15;
palette output and the fixed visual structure do not alias. No all-script,
malformed-state, all-input, or all-episode safety claim follows from this.

## Native runtime results

| Native run | Callbacks | Logical updates | Extra updates | Cleanup Vsync |
|---|---:|---:|---:|---:|
| Natural | 5,495 | 5,495 | 0 | 5,495 |
| R1 held | 2,763 | 5,495 | 2,732 | 2,905 |
| R1 toggle/release | 4,896 | 5,495 | 599 | 4,896 |
| START conflict | 754 | 1,412 | 658 | 865 |
| Circle conflict | 1,754 | 3,412 | 1,658 | 1,865 |

Natural/held/toggle match all 5,495 logical visual states, normalized object
states, 135,388 sub-VM invocations, signal positions, and all 58 active-object
configuration changes in the frozen baseline. Only the previously justified
renderer-populated object cache at offsets +0x0C..+0x15 is masked in logical
object comparisons.

START/circle each preserve one skip match, a nonaccelerated 64-update tail,
one terminal signal7, one main-VM read, one voice-stop command, one task15 clear,
and one transition to the first episode's introduction. Their common pre-skip
visual/object/flow prefixes agree. Narration enqueue is absent and BGM API/control
state is retained. Elapsed music position and total playback duration differ
with acceleration; there was no audio audition.

The five native body-block representatives (shape53..57) have byte-for-byte
identical complete framebuffer captures to the five earlier independently viewed
representatives. New native draw records place the corresponding full rectangles
inside the conservative central viewport. This is an exact-pixel bridge for
those five representatives, not fresh every-frame visibility/readability review.

## Provenance and evidence integrity

The observer does not write PC or GPRs. A separate loader performs one paused
snapshot installation of the callback replacement and the established six
narration redirect bytes. Its complete 2 MiB before/after diff is constrained
to those explicit regions. After that installation the MIPS instructions make
the reentry decision. Actual inner entries, endpoints, returns, and unchanged
final native-code bytes are checked independently of the Lua prediction.

The five runs reuse the same original snapshot and fixed disc/EXE/scenario/BIOS/
Redux inputs as the frozen acceptance runs, with fresh disposable memory cards.
Input identities and source hashes are verified; none of the five accepted runs
is the earlier PC-redirection prototype. v1 stopped at the original-scene
pre-install gate with zero callbacks/updates. v2 reached the first callback's
entry observation but failed because the register API exposes s8 rather than fp;
it recorded zero logical updates. Neither is a successful native-runtime test.

The frozen runner still accepts a legacy baseline argument, although its loader
always installs the native callback. No native result uses that option. Baselines
are read-only reuse of the earlier independently audited original-code records.
Any candidate-only wrapper must be distinguished from the frozen execution source.

Twelve damaged runtime-evidence variants are rejected after refreshing their
manifest hashes: empty/missing flow, empty draws, missing native entry/return/
update entry, altered GP at both ends, changed saved s2, wrong native iteration
state, wrong thread15 PC, modified final native code, and truncated framebuffer.
Six native-code mutations also fail the synthetic contract, including removed
signal/skip/stale-slot guards and broken iteration/register restoration.

## Rechecking

Run from this review directory with the existing private recovery inputs:

```
python -B -m unittest discover -v
python -O -B -m unittest discover -v
python -B audit_callback.py
python -B audit_static.py
python -B audit_body.py
python -B audit_runtime.py native-held-v3 native-natural-v3 native-toggle-v3 native-start-v3 native-circle-v3 --negative
python -B audit_boot.py
```

These commands never launch a game. The original-instruction, static, and
raw-runtime commands intentionally require the private established inputs.
For public-only use, run `python -B -m unittest test_mips_model test_public -v`
and `python -B verify_public.py`, also under `-O`. These execute the self-authored
native code against synthetic contracts and check saved evidence/source integrity;
they do not regenerate raw game evidence. General unittest discovery explicitly
skips the private original-instruction comparison when that input is absent.
Reports contain numbers and hashes only. The allowlist and its declared sibling
dependencies define the minimal relocation closure.

## Separate natural-disc boot

The copied CUE/BIN starts at the BIOS reset vector. No snapshot load, external
executable override, or observer CPU/RAM installation occurs. At the original
EXE entry the observer captures the entire loaded payload. At the opening's
main-VM entry it captures the entire selector1 scenario block. Both are byte-for-
byte equal to copies independently reconstructed from the fixed original files,
the generated 416-byte callback, and the six narration changes. The full copied
disc's SHA-256 also matches the launched input.

This run has 5,497 logical updates and 2,764 callbacks. Its initial two updates
precede the old snapshot boundary and are identified separately. The following
5,495 visual/object states and 135,388 sub-VM invocations exactly match the frozen
baseline. Actual entry/update/return ABI records, one renderer per callback,
zero narration enqueue, BGM controls, signal positions, one cleanup chain, and
the episode introduction are verified. R1 is held after callback30 and released
at the first Vsync after task removal. Cleanup is Vsync8,985, with observation
through Vsync9,585. This is one representative normal-boot result, not a fresh
five-schedule cold-boot matrix.

## Remaining limits

- The five-schedule comparison uses snapshot installation; the copied-disc result
  is a separate representative cold boot. Their coverage is not interchangeable.
- Fixed SLPS-02530 revision, fixed Redux/OpenBIOS interpreter configuration, this
  opening, and these schedules only. No hardware or alternate-emulator result.
- No guarantee of exactly 2× real-time speed, all-frame pixels, all glyphs,
  acoustic BGM preservation, or arbitrary button combinations/second pad.
