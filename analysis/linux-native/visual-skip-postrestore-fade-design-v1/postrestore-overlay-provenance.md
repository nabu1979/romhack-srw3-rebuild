# Post-restoration fade: copied-code provenance and effect review

2026-10-18. Static-only review of the pinned current BOOT, existing generated C and the existing display-only MIPS reader. No guest execution, saved-state read/restore, observer, new guest logging, runtime/build change, or original-source edit. This authored report contains addresses, hashes and derived semantics, not copied game code. The three earlier residual reports and their manifest remain unchanged.

## Result

**The copied targets 8015E174 and 8015E1A8 are source-authenticatable. The provenance blocker is closed; runtime retiming is still blocked.** BOOT's entry routine copies a 400-byte carrier from loaded address8013BE70 to8015E174 before entering the game. This is a second boot copy, separate from the already-qualified title helper. Its source is the pinned BOOT, not an unidentified battle asset.

Original70/46 at80013868 uses unsigned step12. Its ordinary fade initializer is **256**, its last positive palette pass uses **4**, and its terminal branch does **not** perform another palette pass. With stable canonical inputs, step126 and step252 are algebraic endpoint-equivalent candidates;252 preserves the exact sequence256→4→0 and removes at most20 local pending VM opportunities. This is not a wall-time estimate or a runtime-ready transformation.

There is a concrete remaining dependency: the restored map callback can run a frame-indexed palette animator,80076608, which writes the canonical input palette and advances its own animation state. The fade itself does not exclude this callback. The static review has not proved that writer absent, that its inputs remain stable, or that fewer ordinary frame passes preserve its consumers. A saved fixture, or source identity alone, cannot establish these live conditions. The safe admitted retiming saving from this review remains **zero**.

## 1. Original boot copy and exact source identity

The pinned PS-X EXE has entry8013C000, payload load base80010000, payload size0x12C800, and file payload offset0x800. Its file length is0x12D000. Therefore a loaded addressA maps to file offsetA−80010000+0x800.

Generated shard277's8013C000 entry first copies the separate1920-byte title helper from8013C080 to8015D9B4. It then establishes source8013BE70, destination8015E174 and length400(decimal). The loop at8013C048..8013C05C loads/stores one word, advances both pointers by4 and decrements the remaining length by4. Only after completion does entry call8010B140 and transfer to80054274.

| Item | Source/file extent | Copied execution extent | SHA-256 |
|---|---|---|---|
| Full current BOOT | private/project/disc/SLPS_025.30 | PS-X EXE mapping above |2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319|
| Complete second carrier | file[0x12C670,0x12C800), loaded[8013BE70,8013C000) |[8015E174,8015E304) |cf38af90d964dc5c21568adc2906ccc52321620a02a6704a15f417e7eef27c4b|
| First entry wrapper | file[0x12C670,0x12C6A4) |[8015E174,8015E1A8) |c95cf6173aef93548990e7f58effc07afd19b1ed54d5858b3fba7cbc1bed44cb|
| Second entry wrapper | file[0x12C6A4,0x12C6D8) |[8015E1A8,8015E1DC) |f6966522873f0c56ff3de4de1de6226bf166f74e314c164482a7889b7d17f1be|
| Shared gate | file[0x12C6D8,0x12C7D8) |[8015E1DC,8015E2DC) |fae21e15f78c9bd6613760cf8058f4dd4fb93d1a3a6db054484660b0f987e4d8|
| Entry/copy stub | file[0x12C800,0x12C87C) |[8013C000,8013C07C) |97ae2a400a6ac6b83c3022782fb7c7b6c0c9f664dade1aca23234e0c0f17ea82|

The remaining40 carrier bytes are padding. Full400-byte equality is a simpler future identity predicate than qualifying only one entry prefix. These hashes authenticate the current approved image; they do not assert that the copied modification was present in an unmodified retail release.

The old title-helper range[8015D9B4,8015E134) ends64 bytes before this second carrier begins. Its existing1920-byte guard does **not** cover this fade code. The earlier reports' description of8015E174 as unresolved/outside their inspected payload is superseded only as a source-provenance limitation. Their callsite and writer-closure limitations remain.

## 2. Shared gate and actual post-restoration applicability

The shared routine8015E1DC is finite and store-free: only forward conditional branches, reads, integer tests and return. It contains no external call, device operation, allocation, timer mutation or audio cancellation. It returns boolean in s0. The wrappers deliberately use the caller-saved/saved registers expected by the surrounding original fade handler.

For selector0, supplied by8015E174, success requires:

- VM depth word8013BF98 equals0.
- VM operand pointer V=word8013BF78 equals80010C7E or80010C90.
- BytesV−1,V,V+1 identify70/46 with step16.
- word8013BD3C equals8019B9C0, whose bytes+16 and+18 both equal1.
- word80150D54 equals0 and word80150D50 equals2.
- word801503D8 has bit0 set.
- bytes80157B23 and80157C4F both have bit0 clear.

Selector3, supplied by8015E1A8, instead requires depth3, V=801C182F and70/47 with step16; the remaining conditions are the same. The second wrapper then rejoins original800D9C30. This establishes its identity and selection behavior; no70/47 retiming is proposed here.

At the post-restoration70/46 site80013868, V is80013869. Consequently this site cannot satisfy the selector0 address requirement, regardless of the other state. It takes the original fallback, assuming those copied bytes and normal dispatch actually bind at the callsite. Do not borrow the special successful gate's initializer16 or its altered flags for this occurrence.

The fallback retains two distinct branches. If80155800 bit0 is already set, it goes through800D99C0 to immediate6002 with no palette loop or mandatory pending yield. If bit0 is clear, it enters the256-initialized fade described below. The inner map route has opcode01 at13885 and13891, which sets bit0 through6A2A8. A separate later writer/path would be needed to clear it before the fade. The local source inventory alone does not establish which branch this actual occurrence takes.

The direct general-frame display path68DFC passes bit0 into80104A34, the SDK display-mask routine; it does not acknowledge the bit by clearing80155800. Its normal SDK path forms the GPU display-mask command. General-frame stores68FB0/68FC4 instead modify bit0x20. This is not a proof that every callback preserves bit0. Admission at the first genuine phase2 with q=256 would avoid confusing the immediate branch with a costly fade, but would not solve the remaining palette/callback proof.

## 3. Exact original70/46 phase effects

Let F=word80155800, q=halfword80155802, and phase=word8013BFA0. q overlaps F's upper halfword. Let canonical C=[8019C000,8019E000) and derived D=[8019E000,801A0000). Script step is an unsigned byte read fromV+1 atD9AA0.

### Ordinary phase0, reached only when the fallback's bit0 test is clear

- Carrier8015E18C sets initializer256 and supplies flag mask0x2000.
- D99D8..D99E4 stores F|0x2000, then q=256.
- D99E8..D99F4 clears256 halfwords, at D+32*i fori=0..255. Other derived halfwords are not blanket-cleared.
- D9A10..D9A48 scans4096 canonical halfwords. When the canonical value's bit15 is set, it calls original5FB8C(canonical,q), ORs bit15 into the return, and stores the result at canonical-address+0x2000. Canonical entries without bit15 set produce no derived store.
- D9A50..D9A60 increments phase0→1. The handler returns0, retaining its normal VM/frame opportunity.

### Phase1

D9A6C..D9A88 writes phase2 and sets F bit0, then returns0. This original activation stage remains separate from phase0 and from the first decrementing pass.

### Phase2 and exact terminal ordering

D9A8C..D9AB0 reads V, unsigned q and unsigned step. If step<q, it computes q−step, stores that positive q atD9AD0, and scans the same4096 canonical halfwords. The conditional call/store is atD9AFC..D9B10. It returns0 after the complete scan; phase stays2.

If step>=q, the handler sets return6002, reads F and clears bit0x2000 with the original mask. D9AC4 stores that masked word first; the delay-slot store atD9ACC then writes q=0. There is **no terminal palette loop**. The original VM handles the6002 continuation/phase reset; this review does not substitute its own completion or pop. Bit0 and unrelated low-half flags survive the terminal mask.

The immediate phase0 branch uses the same terminal store pair and6002 without any intervening palette calculation. Therefore a finite saved q alone is not evidence that phase0/1 occurred for this command.

### Arithmetic and nonvisual effects within the phase2 body

5FB8C, from5FB8C through5FC0C, has no memory loads/stores or external calls. For0<=q<=256 its channel masks implement saturating subtraction of floor(q/8) from each RGB5 component. The caller preserves bit15. Each pass reads **canonical C**, never the previous derived result, so it is not a recurrence over D.

That local fact is narrower than immutable input: another callback can modify C between passes. Within the handler, the non-stack writes are q, phase/flags as described, and the finite derived-palette stores. There are no direct SPU/CD calls, audio cancellations, callback-registration changes or resource requests in these local bodies. Ordinary intervening frames still execute real rendering, device progress and other callbacks; shortening their count is not evidence those effects are dispensable.

## 4. Algebraic candidates and honest bounds

With original initializer256 and step12, the positive phase2 values are244,232,...,4:21 positive scans. The following phase2 invocation performs the terminal writer only. Including phase0 andphase1, this is24 handler invocations and23 pending-return opportunities. The original last positive result is4, **not8**.

| Hypothetical step policy | Positive phase2 values | Pending opportunities including phases0/1 | Maximum removed opportunities |
|---|---|---:|---:|
| Original12 |244,232,...,4|23|0|
| Fixed126 |130,4|4|19|
| Fixed252 |4|3|20|
| First genuine phase2 only252, then original12 |4, then terminal4<=12|3|20|

The last two forms preserve an original positive pass at exactly q4, not merely terminal q0. Constant128 gives128 then terminal0, leaving a different last derived palette. Constant120 gives136,16 then0 and also differs. Positive steps249..255 share RGB arithmetic with original last4 because their lastpositive1..7 all quantize to0 subtraction, but252 retains the exact numeric lastpositive and avoids needing that extra relaxation. Zero does not progress this recurrence and is not a shortcut.

These are arithmetic statements for stable inputs and unchanged original writers, not admitted transforms. A first-phase2-only operand change would additionally require a separate precise ownership/restoration design for the immutable BOOT script byte; it is outside the already-restored battle tape owner's spans. No such owner is implemented by this report.

The20 bound is on removed local pending VM opportunities. It is not a physical video-frame count or a claim that20 frames are available in the measured run. The immediate branch offers0. Required device deadlines, full original GPU/SPU/CD processing, CPS and ordinary scheduler ordering cannot be bypassed to realize the arithmetic bound. No performance attribution follows from the parent-reported post-restoration elapsed interval.

## 5. Concrete map writer and consumer blockers

### Frame-indexed canonical palette writer

At13871,80/07 operand4E executes876B0. It resolves the original table80122554 entry14 and registers **80074E3C in ordinary frame slot14** through69758. Thus retirement of battle slots3/5 does not retire this restored map callback.

74E3C reaches76608(0) at75058 when map word M=801503D8 has bit0x10 set and the surrounding map/window-activity gate permits it. The earlier tests are at74FEC..75050. The local gate is not an80155800 fade-bit test. The same inner setup explicitly enables both map gates before returning:80/04/01 at138D5 sets M bit0x10 through86F3C/86F44, and80/0A/01 at138D8 sets M bit0 through878E0/878E8. Under this original route, merely pinning the normal map setup does not prune the animator. A later source-proved clear, selector/descriptor inactivity, or compatible evolution proof is needed.

76608 supplies concrete input mutation:

- It reads a terminated, at-most16-entry selector list starting at801503A2. Selector255 exits. Each selector chooses a12-byte descriptor at8012213C+12*selector.
- Descriptor+10 is used as a period. The callback tests word8013C020 modulo that period; with argument0 it skips work on nonzero remainder. Thus elapsed ordinary-frame/cycle state selects updates.
- It obtains the palette base through word8013BD24. Depending on descriptor flags, it rotates/copies within that base-relative palette or copies selected source frames into a base-relative destination. Concrete halfword stores are76738,767A0 and76878.
- The copy/frame branch increments descriptor+8 at768AC and wraps it at768BC. This is persistent animation state in addition to palette bytes.
- There is no bit13 exclusion in this function. Under valid original descriptors, destinations can intersect canonical C, the fade's next-pass input. Descriptor bounds, nonzero periods and pointer identity must be qualified; a literal-address search alone is not an alias proof.

Therefore the canonical pool cannot generally be called immutable during the fade. A possible narrower certificate could prove M's gate off with no re-enabler, or all relevant selectors inactive, or establish an exact writer/consumer relation for the admitted descriptors. None is established at the live callsite here. Preserving one positive q4 pass does not by itself prove a sufficient map-animation/consumer floor.

### Palette consumers remain after terminal

The ordinary68E08 path uploads256×16 halfwords (8KiB) fromD when F bit13 is set. With bit13 clear, it uploads256×32 halfwords (16KiB) through8013BD24, whose pinned BOOT base is8019C000. With that base, the latter upload spans **both C and D**. Clearing the fade bit therefore does not make stale derived bytes unobservable.

Another concrete map consumer is75E9C, reached from74F70 when the scenario word atword[8013BD3C]+14 has bit0x20 set. It selects base+0x3082 while fading versus base+0x1082 otherwise, then copies palette-derived RGB components into render primitives. Its source reads include75F08/75F40/75F78. Source/layout and render-buffer alias qualification remain required.

The map callback also updates pending68-record state at74E74..74F2C and reaches further rendering/window helpers. This report does not certify their entire future-use relation or all other ordinary/IRQ callbacks. The identified canonical animator is already sufficient to reject an unconditional step replacement. The original phase0/1 yields are necessary retained structure, not a proof that exactly one further pass satisfies every consumer.

## 6. Exact future live-binding requirement

A future runtime proposal needs, at the actual admitted70/46 occurrence, at least:

1. Same timeline/reset generation, exact script site80013868 and V80013869, original surrounding bytes/step12, original VM owner/depth/return stack, phase and original continuation. A first-phase2 seam must prove this command's actual phases0/1 completed and q256 is its untouched initializer, rather than accepting an arbitrary matching halfword.
2. Live400-byte equality at[8015E174,8015E304) to the authenticated BOOT carrier. The old title-helper equality is insufficient. Also bind original D9954/D99B4, D99C0/D99CC, phase2/terminal continuations,5FB8C and70 subdispatch to the reviewed generated/original code.
3. Actual dispatch ownership: no unqualified overlay implementation may claim the copied PC. The existing dedicated no-overlay profile/status contract can be reused only if active0/registered0, native-nesting/in-progress0, null overlay-flush callback and no static overlay dispatch are re-established for this call. The dirty-RAM interpreter and continuation binding must match the original reviewed route.
4. Palette pointer/base, valid canonical/derived extents, flags/q and no unowned write to them during a handler. Across frames, a complete finite qualification of map/callback palette writers, selectors, descriptor state and their continuation/read obligations. An entry byte comparison without writer exclusion/invariance does not prove stability.
5. All original resource/audio/graphics operations, phase0/1, pending CPS yields, VM termination, and normal device deadlines retained. No event deadline bypass, synthetic completion, cancellation or early commit. Own and restore any temporary operand modification without exposing it to unrelated VM occurrences or permitting fallback to restart completed work.

This list describes missing proof and a future fail-closed guard, not evidence that the existing run passes it. No additional live observation was made in this review.

## 7. Source pins and companion model

Generated private source shards used here:

- 119: 84d44c5084a09970c3b4c5212fd7962efb75f3a57e549fcd242fbb8db523b879
- 122: 864c863127580188b567a2af8e802f887bbc04ddced9f8423c84e864de443002
- 126: c517fabaf1a4abb469c32eed8d63cbc8fa06a5813816d50a95295749eef6e4ae
- 132: ae3af4e357b6c67f9f8e1960b97075831d3f4c22db03696bd180804079880fdb
- 160: 1cefdcab0dda9033392a442b91d255a66c8b2e301c7082d93d490c0c47939e02
- 277: f95c80bcf41135c6c6eac86e725dea15eed6f0da2d10dd6131d3098e7591a786

Additional anchors were read from the pinned BOOT with the existing display-only decoder. The neighboring check_source_model.py and source-model-validation.json were prepared independently by the parent. Their recorded result derives initializer256 and step12 from source, lists exact-last4 unsigned-byte candidates, and reports131072 synthetic arithmetic checks. That model explicitly says ready_for_runtime=false. It corroborates the local arithmetic, not map callback identity, immutable live palettes, entry branch selection, device timing, or performance.
