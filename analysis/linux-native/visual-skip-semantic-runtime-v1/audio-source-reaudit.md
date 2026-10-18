# Audio admission and phase-source re-audit

2026-10-18. Read-only static review of the existing generated source, authored
guards/catalogue, and the already approved saved fixture. No guest execution,
state loading, new guest logging, new asset extraction, source preparation,
compilation, or runtime/source changes were performed. This note is the only
file added by this review. Saved-state checks are corroboration of layouts and
resource identities, never evidence that a later entry passes.

## Result

No concrete wrong audio/resource constant, initialization contradiction, or
misplaced completed-SFX/bank-absence requirement was found in the reviewed
entry, second-main, and terminal gates. The existing narrow successful-load,
timer-only profile remains a restriction, not a statement that every valid
ordinary game state must pass.

One proof boundary must remain explicit: the terminal `queues_quiet()` check is
stronger than the original `70/0F` audio-cleanup postcondition. The added `61/09`
precedes cleanup and the later original map/commit tail. Static absence or
completion of every possible original BGM/CD producer in that entire tail was
not established by this review. No concrete re-enqueue counterexample on the
fixed tail was established either. Retaining that condition as an additional
fail-stop policy, and checking it in the fixed trial, is different from claiming
that `70/0F` alone proves global queue quiet at `89/05`.

The finite changed-script ownership argument does not require a new proof of
all ordinary SDK musical commands, arbitrary corrupted saves, every allocator
free-list state, or the whole map renderer. It does require preserved resource
identity/lifetime, classified current sequence/bank owners, and the admitted
finite producer/callback/loader route.

## Entry gates

- Ring producer/consumer equality, count zero and bounded word positions match
  initialization `55058/5505C` and original consumer/wrap behavior. The CD check
  intentionally allows a stale terminal current index. `D58 == -1` is not a
  required idle postcondition. Terminal slot states `80/81/8A` and modes `0/1`
  are supported by the original queue/service contract.
- Service callbacks `554FC` and `5AB54`, the original 37-entry sequence dispatch,
  IRQ mask/root profile, audio VBlank/DMA entries, optional hook null profile,
  and five reachable per-track callback cells are consistent with the source
  initialization and existing callback-source contracts. The saved fixture
  independently agrees with these candidate initialization identities; that
  is not a current-entry assertion. The separate enclosing callback audit owns
  the complete host/GPU/BIOS side of this composition.
- `55120..55128` supplies pool `8015BD78`, five sequences and one track to
  `F5F5C`. `F5F64/F5F74` publish the signed halfword dimensions, `F5F94..F5FAC`
  produce the 176-byte stride, and `F5FDC..F5FF8` reserve mask bits 5..31. Exact
  current owner-mask equality is needed because moved FD calls may overlap in
  playback time; a frozen numeric low-five-bit mask would be wrong.
- Active BGM and actual SFX are classified separately. Inactive SFX tags and
  absent-bank IDs correctly allow stale handles. The inactive BGM requirement
  is deliberately narrower. Valid paused/transitional BGM or unrelated SDK
  owners may be refused without implying damaged original state.
- FD operands name resident bank slots, then `61B1C..61B34` maps through the
  loaded ID's low byte before `56DB8` searches it. The initial adapter profile
  `[0,3,FFFF,FFFF]`, followed by sound/count checks, respects this distinction.
  Banks 2/3 are excluded because original scene setup uses their nominal RAM
  reservation, not because unused pointer/handle cells must be zero.

## Timer-only text is an admission restriction

The predicate is source-exact. `D3FB4` identifies speaker 303. For that speaker,
`D3FD4` selects the timer branch when config word +20 has bit `80` clear.
Otherwise `D3FF4` selects the same branch when config byte +162 has bit `02`
set. Thus the guard's disjunction is correct; it must not be inverted merely
because an ordinary voice-enabled fixture could fail it.

The four bounded streams, allowed `000F`/`0010`/`0011` forms and `FFFF` boundary
are intentionally finite. `0012` has a different stage requirement and is
refused. The active pointer may be zero or any certified instruction boundary,
including the terminator. Original `D40E0/D40E8` advance by 10 or 4 bytes;
the guard does not require the active pointer to be the first stream byte or
prematurely zero. Separate field/metadata qualification and retained stage
order remain necessary. A voice-capable record is a profile refusal, not an
initialization defect or permission to change the user's configuration.

## Resource identity and cursor checks

The catalogue count, archive-index pointers, four destination words, relocated
SEQ/VH pointers and VAB pointer-array widths agree with the existing source
catalogue and loader formulas. `B+345 == 0` is a completed loader-stage
requirement. Source `5699C` clears it on successful completion; `56914` also
clears it on failure, so stage zero alone is not success.

SEQ data and the 32-byte VH header are immutable identity checks. Whole-image
equality would be excessive: the original VAB loader changes program/tone
records. The implementation correctly leaves those normal mutable fields out
of its digest. The saved fixture's resident bank-0/BGM sequence/header hashes
and three VAB pointer relations agree with their source-derived catalogue;
the original bank-1 is absent in that earlier fixture, as expected before the
animation's resource setup.

`F3F8C`, especially `F417C..F41D4`, initializes current/restart/bookmark fields
0/4/8/12 in the sequence body. The strict upper cursor bound was rechecked for
ordinary completed SFX: the meta-end path recognizes `2F` at
`F5950..F5970` and branches through `F5A9C` into `F5518`; the current pointer
has advanced past the type byte and still points at its length byte. Completion
does not by itself move that cursor one-past the entire SEQ allocation.
The source-authenticated resident bank-0 sounds 5, 8 and 15 each have their
end marker before the next sequence boundary with trailing padding. No concrete
completed-sound false refusal was found. This is not a new universal event
parser or proof for arbitrary music bytes.

## Second-main gate: success, not cleanup

The seam is the second main's first opcode, operand `801636DB`, before its new
publisher or FD. The retained first helper-9 return at `8016075B` follows the
current tape's `main_end = 130`; together with the two original pushes it
explains depth 10 and the expected suffix. It is not a constant borrowed from
the saved stack or valid for a different tape layout.

The original `70/06` path retains slot-1 reload. `5698C` publishes its new ID,
`5699C` clears the loader stage, and `569C0` retires the ring entry. Therefore
the second gate correctly expects IDs `[0,19,FFFF,FFFF]` and catalogue counts
`[57,1,0,0]`. Reusing full first-entry `qualify()` here would be wrong because
ID 19 has only sound 0 whereas the first side needs bank-1 sound 1. The adapter
instead reclassifies current ownership and calls the resource component.

Old bank-0 SFX may still be playing or naturally finished but open here. They
are permitted and classified. Old ID-3 sounds must have been stopped/closed by
the original slot-1 unload before replacement; ID-3 ownership at this seam is
not a legitimate successful-reload state. Sequence and VAB handles may be
released/reused, so the gate correctly recomputes owner bits rather than
requiring handles or the low-five mask to stay numerically unchanged.

The original command-09 failure exits also dequeue. Consequently a failed
resource load can reach an empty ring without ID 19. The current post-write
policy intentionally stops on that unsupported failed-load outcome; it must
not be described as proof that the original loader cannot fail. No relaxation,
fake success, retry of partial original work, or guard removal is proposed.

## Restore and terminal gates

These endpoints are distinct:

1. FD acknowledgment establishes completed original stop/open/start calls;
   playback can remain active.
2. Added `61/09` establishes ring-empty / D54-zero / D50-equals-2 under the
   finite no-late-producer relation. It does not stop sequences or unload banks.
3. Tape restoration is before original `70/0F`, so actual SFX and bank 1 may
   still legitimately exist there. The adapter does not impose absence there.
4. Original `70/0F` phase 1 calls `57070`, then `57108(1..3)`. Those clear all
   actual tags and the selected banks' IDs/counts. At the later terminal gate,
   requiring exactly those fields is source-supported under no repopulation.

`terminal_audio()` correctly does not require inactive handle words, desired
tags, BGM state, pending SPU key-off masks, or ADSR envelopes to be zero. The
original sound update and mixer retain pending key-off and valid release tails.
The original absent-bank early return is compatible with count zero because
the admitted profile already requires zero counts for absent banks.

The additional terminal global `queues_quiet()` predicate still needs its own
tail argument, as stated above. Source cleanup establishes no future
animation-owned SFX producer; that is narrower than every BGM/CD queue being
empty after normal map reconstruction. The fixed trial may establish that this
specific occurrence passes without turning it into a general cleanup theorem.

## Reviewed identities

- `semantic_runtime.cpp`: `b0ea77933d51fd453e1c36b865dcf0cdea04d7143d1bcbdfb33a13a61b10d260`
- `audio_guard.cpp`: `0a614120a95d095b87e5af7bb962d01e2d130743ac0051e92b0158cb1b389123`
- `resource_guard.cpp`: `298c17d3675ec6c466b867e981bdaa400aefb2e8b915e3582df37d5db552dd2f`
- `audio_guard.hpp`: `6996f0e07e381eb2127d427201ce197cf1e300f06e29f95f40dfe07a8780bd7b`
- Private source catalogue: `3b9de381870a35d5aa2b1ac3823bbaeb9443d60bc9115fcd46da0a42c02bdb9d`

Generated-source anchors are in existing shards 115/116/117, 158/159/161 and
168–172. Catalogue/source pins and detailed unchanged loader/cleanup relations
remain in `visual-skip-semantic-audio-v1/sources.json`,
`resource-provenance.md`, and the loaded-script review's
`audio-entry-guard-contract.md`, `audio-resource-lifetime.md`,
`audio-terminal-contract.md`, and `voice-queue-wait-contract.md`.

The new fixed Reject-to-label mapping does not change this reasoning: the
underlying audio guard remains one evaluation with the same read/decision
semantics. No actual semantic admission or successful phase passage is claimed
by this document.
