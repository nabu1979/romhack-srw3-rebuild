# Prepared voice text: producer, stages, bounds and completion

2026-10-18. Static review of the existing pinned executable/generated source,
authored guards and retained tape. Display-only decoding used the previously
approved saved fixture; table bounds below were independently calculated from
the pinned executable. No guest execution, new guest observations, device
capture, asset extraction or edits to implementation/source files were made.
Saved state does not certify the later admission occurrence.

## Result

The existing timer-only rejection is an unsupported-profile restriction, not a
wrong configuration constant and not a requirement to change the user's voice
setting. The original voice branch is compatible with the retained ordinary
`80 -> 1C -> FF` order and final `61/09`. No added text-stage write, synthetic
timer, stream advance, CD cancel or fabricated completion is needed.

Admitting it needs a separate voice-metadata/current-CD resource certificate.
The existing timer metadata check pins only one index cell and its first row;
that is insufficient for the original voice consumer's range search. This note
closes the narrow producer/stage/count arguments and identifies the additional
metadata read closure. The parallel CD-resource review owns device inputs,
request consumers, destinations and their final ordinary retirement.

## 1. Exact original producer

Let `S = 80156CB8`, `P = 80151450`, and let `cfg` be the object referenced by
`8013BD3C`. `D3DEC` first requires `80150D54 == 0` and `80150D50 == 2`
(`D3E08/D3E18`). A nonzero `u16(S+2046)` is decremented and returns; a zero
`S+2048` also returns. It consumes at most one control record per callback.

For a ten-byte record at its current pointer:

- `speaker = u16(record+2) >> 6` (0..1023).
- `id = u16(record+4) >> 7` (0..511).
- `selector = u16(record+4) & 7F` (0..127).
- `u32(record+6)` is passed to the ordinary text renderer.

The timer branch is selected when `cfg[162] & 2` is set, or when speaker is
303 and `u32(cfg+20) & 80` is clear (`D3FB4..D3FF4`). The other branch queues
exactly `0D000000 | (id << 8) | selector` through `55410` at `D40A0`.
This is the existing setting-dependent choice; it must be preserved.

`D3F7C` increments text progress before the enqueue. `D40A8` does not inspect
the enqueue return. Both branches call `74818(0,2,FFFF,0,text)`, set scene bit
800, advance the active control pointer by ten bytes, and return. The voice
branch does not write a new text timer: the gate that admitted the record has
already established timer zero. Its subsequent delay comes from the original
CD service readiness checks, not the timer branch's metadata-derived duration.

`000F` advances four bytes without producing audio. `FFFF` sets progress FF
and leaves the pointer on that terminator. Unknown commands do not progress.
The portrait lookup is bounded to sixteen entries; this voice extension does
not expand the existing renderer/buffer/portrait alias scope.

## 2. Retained starts, stage gates and FF

Original `70/1E -> D7A14` and `70/1F -> D7ABC` each reset progress, stage and
text timer in normal mode. They select attacker stream 0/2 and recipient
stream 1/3 respectively, using `P & 2`. These are four bounded stream regions
at `80182A1C + 128*i`, with their separately qualified text buffers.

The unchanged fixed tape has exactly one attacker start in each original
prefix and one recipient start in each retained helper 6: four starts total.
Helper 2 waits for attacker FF before the recipient start can overwrite its
pointer. Each occurrence retains its one original `70/1C` increment/yield.
The first asset's helper 13 remains before E6 and the second's remains after
E6, including the original `70/56` prefix.

`0011` first ORs progress with 80 and waits for nonzero stage. Therefore the
original 80 wait can release the VM to execute the required stage increment.
`0010` needs no stage. With both forms, the finite pointer walk can reach
FFFF after ordinary renderer/CD returns. `0012` still needs stage at least 2
and must remain refused under this one-increment-per-occurrence profile.
Voice support provides no reason to relax that independent stage condition.

The active D3DEC path has no dependency on a removed drawing or animation
timer opcode: its direct progress predicates are the two CD-service words,
its own text timer/pointer, and the record's stage gate. CC748 reaches this
normal text tail independently of its preceding visual branches. Ordinary
renderer calls must still return with their existing buffer/alias contract;
this is not permission to bypass rendering calls or their CPS continuations.

New starts reset progress to zero, and a qualified stream has at most twelve
ten-byte records. Thus ordinary record increments cannot manufacture FF by
wrapping the progress byte in any newly started occurrence. The final FF
wait remains evidence of the real original terminator, under the unchanged
stream and writer certificate.

An entry-time active pointer may already refer to any qualified boundary,
including FFFF; it need not be null or the first byte. This extra possible
pre-start traversal is explicitly included in the capacity bound below.
No saved pointer, stage or configuration value is used as a live expectation.

## 3. Finite enqueue budget, including an already-active stream

`55410` refuses when the ring count equals 63 and returns zero without enqueue
(`55418..5542C`). Since the text caller ignores this result, capacity cannot be
assumed merely because every text record later advances. D54 readiness alone
also does not prove an empty upstream ring.

There is a conservative bound that does not rely on consumer speed:

1. Each admitted 128-byte control region contains a complete FFFF and only
   complete 4-byte/10-byte records. Hence it contains at most
   `floor((128-2)/10) = 12` ten-byte voice-capable records.
2. The already-active entry traversal contributes at most 12 before the first
   retained start replaces or clears it. A blocked traversal only reduces
   this count; ordinary pointer advancement cannot repeat a processed record.
3. The four retained starts contribute at most `4 * 12 = 48` further enqueues,
   even without using their distinct stream identities.
4. The only other ring-producing operation admitted by the existing finite
   retained-route closure is the second-side slot-1 reload: one 0A command and
   one 09 command. The six FD sites perform direct SFX calls, not ring writes;
   the previously qualified retained task roots add no FD/E5/audio producer.

Therefore at most `12 + 48 + 2 = 62` ring enqueue attempts occur from the
qualified empty entry ring until the restored original 70/0F boundary. Even
if no command were removed, count before each attempt is at most 61, below
the refusal value 63. Real dequeues and the first side's 61/09 only strengthen
this bound. It also covers capacity for both ignored-return loader enqueues.

This proof is conditional on the existing finite VM/task/callback/IRQ and
host-writer certificate: no extra text restart, stream rewriting, recursive
text callback, unrelated ring producer or ring-count corruption is admitted.
It is not a claim about arbitrary normal game activity. If that closed
producer set is broadened, recompute the budget or add a justified live gate;
do not copy 62 as a universal constant. No additional capacity gate is needed
solely for these bounded original voice producers under the stated closure.

### Named producer and consumer cross-check

A read-only fixed-call index was constructed from the existing generated C,
including CPS transfers, direct alias-body calls and intermediate continuation
entries. Its seeds were every 70 subhandler in the existing conditional main
graph (a superset of the retained 70 commands), CC748, 554FC, 5AB54, and all
sixteen original ring-dispatch targets at 8011D034. The 609-node reachable
index contains just two bodies with a direct 55410 call: D3DEC and D56C4.
The latter has exactly the two already counted D5E78/D5E80 enqueue calls.
The separate original voice helper D3CD0 is called by DB9F0, selected by
70/52; that command is absent from the retained graph.

Seeding only 554FC, 5AB54 and the sixteen ring targets gives 461 nodes, no
55410 producer, and no missing fixed-call target in that generated index.
This confirms that those sound/CD consumers retry or retire existing ring
commands rather than append another upstream command. Specifically, failed
58BC8 allocation leaves the same 0D head pending; successful admission or a
metadata no-request outcome advances/decrements the original head. The SDK
sound-update side retains its independently qualified null per-track/voice
hooks and original VBlank owner; it supplies no new scripted ring producer.

These counts are an index cross-check, not a whole-program reachability
proof. Indirect dispatches still need the existing pinned tables and finite
task/callback proof. The broad 609-node set reaches three external copied-code
entries, 8015DA54, 8015DAAC and 8015DDF4, not defined in these generated C
bodies; their unchanged original runtime/patch provenance remains an enclosing
premise. The index does not newly certify those bodies or arbitrary aliases.
No missing fixed target occurs in the narrower consumer-only index. The
finite producers stated above are used only within that already admitted
ordinary-route scope, not to widen the accepted callback or code profile.

## 4. Voice metadata reads exceed the current timer check

The original 0D consumer `56B94` first reads the unsigned count at `8010C304`.
ID zero or ID greater than that count dequeues without creating a request.
For an eligible ID it obtains two unsigned row boundaries:

- start: `u16(8010C304 + 2*id)`;
- end: `u16(8010C304 + 2*(id+1))`.

It scans five-byte rows from `8010C610 + 5*start` while the row index is less
than end, selecting the first row whose byte 0 masked by 7F equals selector.
No match dequeues without a request. A match passes scalar ID and selector
to original `58BC8`; it does not retain the text/control-script pointer.
The consumer review covers the later re-resolution of these same metadata.

Pinned BOOT facts, derived directly rather than from saved RAM:

- count = 387; first row boundary = 0; final sentinel = 9828;
- all 388 boundaries are nondecreasing;
- maximum group span = 102 five-byte rows;
- used count/boundary array ends at exclusive `8010C60E`;
- the 9828-row metadata body ends at exclusive `80118604`.

For each voice-capable record, additional live authentication must bind the
count, both relevant boundaries, and the searched row prefix through the
first match. With no match, authenticate the whole searched span. Pinning
the whole selected group is a simpler sufficient alternative. Bounds must
reserve complete rows and include the upper boundary cell; a first-row match
check alone does not prove the search or later request's data.

Original invalid-ID or no-match behavior is a legitimate no-request outcome,
not permission to invent a voice or force timer mode. An implementation can
preserve and certify that outcome, or explicitly refuse that narrower profile.
The existing field guard additionally reads/authenticates the timer-first row
even when voice would be selected; keeping that conservative restriction is
different from asserting it is a necessary read on every voice path.

Preserve config pointer/values, normal mode, prepared control bytes, metadata
identity and producer lifetime through the interval. Existing health checks
already retain cfg/+20/+162 identity; an added metadata snapshot cannot excuse
an unclassified later writer. Device/file selection and every actual metadata
derived CD request input belong to the companion consumer/resource proof.

## 5. Completion and cleanup boundaries

Frame callback slot 1 processes the audio ring before slot 2 services CD and
slot 5 invokes the scene/text callback. Successful 0D admission increments
D54; while it is nonzero, D3DEC cannot consume the next record. Lack of a free
request entry leaves 0D at the ring head for a normal later retry. The added
producer budget prevents a full ring without promising device completion.

FF itself does not inspect the ring. The retained final original
`61/09 -> DCF70` waits for the conjunction of ring count zero, D54 zero and
D50 equal to 2. It is after the last text FF and before helper-9 resource
teardown on each side. Thus no side-transition loader or final bank cleanup
is moved ahead of an outstanding admitted voice by this candidate.

After the final terminator, repeated text callbacks cannot enqueue again;
the remaining helper-9 path has no new text start. Original 70/0F later owns
tracked SFX stop/close, bank unload and scene callback retirement. Do not add
0E cancellation, clear queues, force D58 to -1, or require all BGM/SPU output
to be silent. The separate later terminal-global-quiet caveat remains exactly
as recorded in `audio-source-reaudit.md`.

Conditional liveness requires the original CD service and device route to
reach its normal ready/terminal state, or its original handled outcome. A
stalled/faulted device is not repaired by a finite host/frame timeout. This
note establishes stage/order and bounded producer inputs, not successful
runtime admission, actual voice completion or whole-SDK correctness.

## Source identity

BOOT SHA-256:
`2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319`.

Generated source shards (existing `SLPS_025.30_full_<number>.c`):

- 115: `6606ac758a3822cd453e68a44f041c35d972909858689b666c39d18d06daf985`
- 116: `05c194bb0d171a409dafce1f4f5d8a5df906d682363c902b1992c0443af0b733`
- 122: `864c863127580188b567a2af8e802f887bbc04ddced9f8423c84e864de443002`
- 158: `d3712670f63dfeb887dc73a0397f0e9a079a06b12c65c08d9c614b9e8659fb7b`
- 159: `02bbaf37161cbbe1838ca0661655376f8e45417784266018efc22f5321c0d4d1`
- 161: `7430b0fa56d84ed112da4ca848ff05ef32ece19ad15bee10ac3321def4ebe43e`

Retained tape source SHA-256:
`9019f77ddf88ba3cb906054522902718ce24585b47b4c4447a9c880f0dc324d1`.
The finite starts/known producers compose the existing
`text-terminal-contract.md`, `audio-resource-lifetime.md`,
`voice-queue-wait-contract.md` and `inplace-scheduler-contract.md` in the
loaded-script review. They do not independently re-prove arbitrary callbacks.
