# Experimental ordinary-secondary result profile

This revision keeps game recipe v6 and admission companions v1/v2 unchanged.
It changes one decision in the v2 title decoder: secondary PS1 RESULT flags must
be exactly 0, 2, or 6, instead of exactly 2. Primary RESULT flags still must be
exactly 3. Every native-source, caller, SP/RA, captured VM prefix, root, mapping,
input-generation, host-capability, commit-entry and normal-tail condition stays
unchanged. There is still exactly one secondary halfword read, in the same
short-circuit position. No guest instruction, register, memory write, VM stack
update, RNG call, HP/EN commit or cleanup is omitted or replaced.

This is an experimental extension for the parent's existing fixed saved battle.
It is not a completed general-purpose miss/critical skip implementation.

## Why the old equality was unstable

The opt-in fixed-category trial identified `animation_secondary_flag_reject`
with all preceding animation guards passing. These flags describe the original
resolved result, not an invariant route ID. The category does not expose the
actual flag, so it does not establish whether that trial was a miss or critical.

The pinned original calculation uses this RESULT namespace:

- bit 0: direction/context; primary has 1, secondary has 0 in this profile.
- bit 1 (2): hit.
- bit 2 (4): natural critical, meaningful on a hit.
- bit 3 (8): lethal result.

The exact secondary set therefore contains an ordinary miss (0), ordinary hit
(2), or critical hit (6), with context, lethal, action/effect and unknown bits
absent. Orphan critical 4 is rejected. This is exact equality, not a masked
acceptance of arbitrary flags. It does not admit primary miss/critical or any
lethal skip. Descriptor flags use a different namespace and are not interpreted
by this new predicate.

## Original source evidence

BOOT identity is already required by every preparation layer:
`2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319`.
The following are addresses in that original source, not runtime observations.

- 8009426C initializes and calculates both direction records. The setup clears
  hit/critical/kill and other result bits at 94690..94768, and zeroes result
  damage slots at 94700 and 9470C. Context bit 0 is handled separately.
- 8009510C retains the result pointer in S3. Damage accumulator S2 starts at
  zero (95184). The hit test return at 951EC, followed by the ordinary FF
  selector test at 951FC, can take the miss exit at 95758 without setting hit.
- A hit sets result bit 1 at 95214/95218. The original critical helper 98224
  returns a boolean; 9522C..95244 replaces only result bit 2 from that boolean.
  The original damage calculation tests bit 2 at 952E0 and applies its critical
  multiplier. No critical calculation or random draw is bypassed here.
- At 95734..95754 the original damage/HP comparison sets lethal bit 3 when
  appropriate. Our accepted secondary forms all exclude that bit.
- Original 95758 and 9575C both publish generated damage, including zero for
  the ordinary miss exit. This feature never synthesizes damage from flags.
- 94A24 tests first-direction kill. With the corresponding unlinked condition,
  94A50/94A54 clear only secondary kill bit 3. Primary exactly 3 excludes that
  first-kill case in this visual profile.
- 94A68..94AF4 tests each result's hit bit. Its miss cleanup clears descriptor
  effect bits separately and clears result critical bit 2 at 94AF0/94AF4.
  Thus stale critical-without-hit is not a supported ordinary result form.

Independent existing semantic documentation is in
`../lethal-exchange-design/README.md`, sections Generation, First-kill
normalization, and Descriptor flag namespace. This revision does not adopt its
lethal-result support or modify that independent SFC work.

## VM and end boundary

The original 70/05 entry does not inspect these result flags. It pushes return
80018460 and enters the loaded animation script. On an original script return,
70/0F at that return address performs stage/audio cleanup without reading
C108/C110; its completed return leads through 18462/08 to 80011E61.
The existing post-animation route then reaches cleanup through original
05 at 80011E87, which pushes 80011E8A, and original 89/05 at 80011EEE.
The existing exact depth-7 commit entry and restored native normal-tail guards
remain the only normal-end authority. The source is executed in full regardless
of result form. Test fixtures verify this guarded outer lifecycle for all three
accepted result forms; they do not execute the loaded animation assets.

The loaded script's complete miss/critical branch bodies have not been proven
here to return or to avoid every possible input wait. Native title health checks
code identity/precise capability, not arbitrary guest progress or input waits.
Existing unknown opcode51/root-change/source-loss boundaries still cancel and
restore presentation; that is not a proof that every unknown wait is detected.
Production support needs that remaining input-wait/termination coverage. An
actual fixed-battle test must separately demonstrate begin=1, normal_end=1,
cancel=0, held/resumed composed presentation and the expected normal result.
Wait acceleration additionally needs applications>0 and a measured comparison.

## Prepare and build

From the project root, with a new absent output directory:

```
python public/visual-skip-game-admission-v3/prepare_game_admission.py \
  --generated private/project/generated \
  --boot private/project/disc/SLPS_025.30 \
  --output private/visual-game-admission-v3 --private-root private
```

Relative to admission v2, only `srw_visual_title_decoder.cpp` changes, plus the
new `ordinary_secondary_result.h`. Runtime bridge source, decoder ABI/header,
38 diagnostic counters, all five prepared original shards, and all runtime/
wait sources are byte-identical. Recompile just the title decoder with the new
output directory first in the include path. Reusing the v2 runtime bridge object
is valid; recompiling both title and bridge with the existing helper is also
valid. This does not require a runtime or host ABI change.

The same exact test-only `PSX_SRW_VISUAL_SCOPE_AUDIT=1` vocabulary is retained.
No new events, guest reads or logged values are added.

## Local validation

`sh public/visual-skip-game-admission-v3/run_tests.sh`

The pure predicate covers all 65,536 halfword values. Integration fixtures cover
normal completion for 0/2/6, duplicate tail, next-battle held input, rejected
context/orphan-critical/lethal/unknown bits, unchanged primary restriction,
invalid native tail, unknown menu cancellation, and restore. Every notification
asserts unchanged CPU/RAM; both direct decoder and actual runtime C ABI fakehost
bindings are exercised under O0, O2, NDEBUG, UBSAN, and ASAN+UBSAN. Python checks
restore the exact v2 decoder by undoing only the include and predicate, verify
unchanged read order, byte-identical prepared shards and original restoration,
and reject bad source/output identities. These are synthetic tests, not guest
execution or evidence of wait acceleration.
