# Palette-delay shortening: four-pass retained-terminal candidate

2026-10-18. Static review of the current semantic tape, existing contracts, source-authenticated private asset arrays, and original BOOT/generated C. This review did not run the game, modify guest/runtime/code, add guest observations, or alter any original/report input. Only this authored report was created. Single-byte command values and site metadata below are transformation specifications, not copied script bodies.

## Decision

A minimal independent candidate can reduce each relocated palette task to **four ordinary task passes**, while retaining its original E0, all 32 original E1 invocations in their original order, its counted F8 loop, resource lookups, and original retirement/acknowledgment. Change two bytes in each privately supplied palette copy. Keep all main helpers, text waits, publisher acknowledgments, final camera command, and the original 61/09 audio/CD dependency wait unchanged.

The exact local reduction is 19→4 passes for asset154 and 11→4 for asset57: **at most 22 palette-blocking ordinary frame/task opportunities removed**, 15 + 7. This is not a measured whole-scene saving, a wall-time prediction, or a proof of 22 physical VBlank intervals saved. Voice/CD waits or other dependencies can absorb the opportunity; guest work inside a task pass still consumes its real cycles. No positive minimum end-to-end saving is established.

## Exact shape-preserving transform

Apply after authenticating the original full asset and palette extent, to a private copy of the palette body supplied to the new tape builder. Do not patch the original asset body at these sites, shared helper scripts, or common tasks.

| Asset | Original palette extent | Offset within palette copy | Original asset site | Expected byte | Replacement |
|---|---|---:|---:|---:|---:|
|154|[043B,0459), 30 bytes|8|0443|02|03|
|154|same|24|0453|01|EC|
|57|[0914,0940), 44 bytes|8|091C|02|03|
|57|same|38|093A|01|EC|

All numbers in this table except lengths are hexadecimal. Assert both expected bytes and original extents before transforming. Preserve every other byte of those bodies. Keep the existing final-FF expansion to the private F5(signal31),FF acknowledgment sequence. Byte count, inline task addresses, F8 relative branches, publisher enqueue positions, and the owned 280/322-byte main spans are unchanged relative to the current assembler output.

Important: the opening delay increases from 2 to 3 to retain the four-pass dependency floor. The loop delay is replaced by the already-used one-byte EC no-op. Simply changing both delays to zero is wrong: a task delay byte 00 stores 255 after the original subtract-one operation. Simply deleting the loop delay while retaining opening delay02 leaves only three passes and does not independently close the F00E settling obligation.

A more conservative one-byte-per-side alternative changes only opening 02→01 and retains every loop delay. It yields 18/10 passes and removes at most two palette-blocking opportunities total. Do not combine this fallback with the four-pass transform.

## Original handler proof and exact pass schedule

Original task interpreter 8005FFC4 reads a command byte. Values below BF take its literal-delay branch: at 80060004 it stores command-minus-one in task+25, advances the task stream one byte, and returns from the interpreter. The enclosing 8005C578 walk decrements a nonzero task+25 at 8005C5D4..8005C5E4 instead of executing that task's primary stream on that pass. It resumes interpretation only on a later pass that enters with delay zero.

EC's pinned table entry selects 800613DC. That handler returns input stream pointer +1, with no task-delay store. The original interpreter continues through its normal CPS handler return at 80060030. F8 at 800619FC keeps its initialized task-local loop counter and original signed relative branch. No synthetic host loop, direct palette store, return-value fabrication, deadline bypass, nested frame invocation, or extra guest callback is introduced.

Unchanged original loop facts:

- Asset154 E1 sites 0444/044B, F8 at0454, count16, backward target0444: exactly32 E1 calls.
- Asset57 E1 sites091D/0924/092B/0932, F8 at093B, count8, backward target091D: exactly32 E1 calls.
- Both tasks use E0 before their E1 sequence. Their counted loops are finite and self-contained; E0/E1 do not select resources through task identity.

Count passes from the pass that successfully starts/dequeues the palette task:

| Pass | Four-pass candidate |
|---:|---|
|0|Original E0 and EC execute; literal03 stores delay2 and returns.|
|1|Original task walk decrements delay2→1; no primary interpretation.|
|2|Original task walk decrements delay1→0; no primary interpretation.|
|3|All original E1/F8 iterations execute through original handlers; the replaced loop delay is EC. Final F5 sets31 and FF retires the task.|
|Next VM turn|Original VM69 observes/clears31 only after that complete task pass.|

The current19-pass path has pass0 E0/delay02, pass1 delay decrement, passes2..17 E1 pairs, pass18 final F8 fallthrough/retirement. The current11-pass path analogously has E1 quadruples on passes2..9 and retirement on10. Thus the count differences above are exact for the qualified task walk. Queue-admission delay is not shortened.

This preserves the engine's original CPS/slice/IRQ/deadline machinery and all ordinary full-frame GPU/SPU/CD processing. It deliberately changes script-level palette pacing and the distribution of E1 calls among passes. It does not preserve the identical number of old literal-delay yields, palette-upload sequence, SPU evolution, or intermediate pixels. If “preserve yields” means preserving every original literal-delay boundary, this candidate does not meet that stronger requirement; only the opening02→01 fallback preserves every loop yield.

## Why four post-helper6 passes are required

The current tape places the palette enqueue after original helper6 has consumed F016's signal0 with VM69, started recipient text, and returned. It then sets signal2. No later admitted task/main command sets signal0; the palette and new publishers use signal31, not0.

F00E begins at common+0399. It has an initial source4 palette copy; its animated cycle writes sources7,6,5,4 at common+03AF,+03BA,+03C5,+03D0. Literal01 delays follow each of those writes. F7 at+03D9 tests signal0 only after the source4 write. When signal0 is now clear, this finite tail can require up to four additional ordinary task passes to reach its source4 endpoint and F6 waiting state. A transient earlier observation of F016's acknowledgment therefore cannot justify immediate retirement.

Four-pass palette retirement is a sufficient independent barrier:

1. Palette pass0 is already after helper6 consumed signal0.
2. The full ordinary task walk gives the retained intro its pass on each of palette passes0..3, regardless of whether the intro record is before or after ID8.
3. If ID8 sets31 before the intro runs in pass3, the main VM still cannot consume31 until the subsequent VM turn. The intro's fourth pass therefore finishes before the successful main acknowledgment.
4. Only after that acknowledgment can the later publisher/stage/cleanup path reach helper9 and retire the intro records.

F00D's only palette source is FF/2; F00F's palette writes use FF/18. They have no alternative terminal palette source requiring a longer bound. Original intro selection and source identities remain mandatory. The specific F019 palette branch stays excluded by the existing ordinary-descriptor gate.

The original post-helper2 70/0C F0 camera command remains before helper6. Normal slot5 CC748→CD3AC copies S+26/+28 to S+22/+24; the four complete task/frame opportunities also preserve that required callback opportunity. Original F016 has already finished its last FA/7D, FA/7F read-gate clear, signal0 set and FF retirement before helper6's acknowledgment. The palette transform changes none of that fade terminal state.

## Palette endpoint and resource premises

Keep the existing resource/alias certificate from visual-terminal-fields.md. The destination is [8019C120,8019C140), whereas the retained intro's range is [8019C5E0,8019C600). Original E0 copies the16 entries. Every E1 uses selectorFF/21; it leaves the first destination entry untouched and steps each RGB5 component in the remaining15 entries toward the resolved source, setting bit15. The same ordered32 calls produce the same final recurrence result, including original null-source/no-write behavior.

The source pointer, selected pool index, side/configuration globals and32-byte source extent must remain authenticated and stable across the phase. No remaining producer may alias these palette destinations, task records, signals, or replacement spans. Retain successful queue admission, type0 loop initialization, ID8/signal31 exclusivity, original all64-record walk, allocator mode0x4, and task-processing gate0x20 clear. Do not replace the four-pass proof with elapsed host time or a timeout.

No new audio cancellation is introduced. Original voice-producing text, publisher FD operations, sound-resource lifetime, audio/CD consumers, final text FF, 61/09, and 70/0F teardown all remain. Earlier arrival at those waits may expose more waiting there; that is normal dependency preservation, not a reason to skip or forcibly complete them.

## Fixed helpers and duplicate waits

### Retain the shared fade helpers in this fork

Original helper2 at800186C0 waits for attacker FF, clears0, starts F015 at800186C5, waits0 at800186CB, then executes70/13 and70/01. F015 is common[0441,04A5): it has19 literal01 delays, with its last parameter write at049D, signal0 at04A2 and retirement at04A4. Its successful task duration is20 ordinary passes.

Helper6 includes original generic VM0A delay1 at8001870E, then clears0 at18711, starts F016 at18713, waits0 at18719 and starts recipient text at1871B. F016 is common[04A5,0509):19 literal01 delays, last parameter write04FF, FA/7F at0504, signal0 at0506, retirement at0508; likewise20 passes. These waits synchronize real retained task state and signal consumers.

Their bodies and the shared helper bytecode are outside the two currently owned replacement spans and are pinned immutable inputs. Compressing them would require a separately owned replacement design and revised signal/intro/scene/resource proof. Do not patch their original delay bytes as part of this minimal palette fork. The presence of19 fade delays is not a measured attribution of the remaining CPU time.

The helper6 VM0A operand1 is already its minimum positive delay. At69FE4, positive1 decrements tozero and returns D002, which advances and still yields. Operand0 instead returns zero without advancement and can wait indefinitely; it is not a zero-duration bypass. Removing the command or substituting a6002 result removes its original scheduling dependency and is not justified here.

The later original70/3D at80018805 is also stateful: D89D4 adds its operand to byte80155804 and only completes once the sum exceeds128, storing128 and returning D002. It is a real terminal-state writer with a final yield, not a disposable constant sleep. Leave it and all original return/cleanup phases unchanged in this fork.

### Duplicate terminal waits are not a frame-saving candidate

The authored trailer runs70/3B,70/1D FF,61/09, then helper9, whose first commands repeat70/3B and70/1D FF. D895C's satisfied return is6001 and D79B4's satisfied return6002: neither forces an extra frame. If their predicates stay terminal across61/09, the second checks already cost zero mandatory scheduler opportunities. Removing them can save only small command-dispatch work, not a source-proven frame.

Do not remove the pre-61/09 text FF as a duplicate: it proves the last text/voice producer has finished before the audio/CD drain wait. Otherwise61/09 could see temporary idle while the next text record has not yet produced its voice. Replacing helper9 with a custom cleanup tail to omit its repeated checks expands the independently reviewed scope for no guaranteed frame reduction. Keep both checks in this fork.

## Implementation checks for the independent fork

Before any newly authorized runtime comparison, pure builder tests should establish:

- The transform refuses wrong extent or either wrong expected byte; the supplied original arrays remain unmodified.
- Exactly four palette-copy bytes differ from the current tape's palette copies, at the specified relative sites; task lengths, branches and all other tape bytes are unchanged.
- The interpreted command sequence still contains one E0,32 E1 calls, the original F8 iteration count, and final F5/FF; retirement is on pass3 and main acknowledgment on a later VM turn.
- Every initial F00E cycle continuation settles to source4/F6 by the fourth complete pass after signal0 is cleared; test both relative record orders against ID8.
- Existing owner restoration, unchanged-refusal, queue/task ownership, original nested returns, audio/CD drain and no-cancellation tests still apply.

These are validation requirements for an implementation owner, not tests executed by this static review.

## Source anchors and identities

Read inputs: public/visual-skip-semantic-script-v1/tape.py; inplace-scheduler-contract.md, visual-terminal-fields.md, text-terminal-contract.md, phase-scheduler-review.md and companion voice/audio contracts; private source-authenticated asset arrays; existing task/main graph metadata; original BOOT/generated C. No saved-RAM read was used.

- Current tape.py SHA-256:9019f77ddf88ba3cb906054522902718ce24585b47b4c4447a9c880f0dc324d1.
- BOOT SHA-256:2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319.
- Asset154 length2474 SHA-256:8a011d725dac5a47be74b9f4803f0b0ec6c68a89a9415a4107c400e6cbeec2c3.
- Asset57 length3127 SHA-256:0988d18067611ebb6cd6147091b558dac285511e8c8c3158a837ae6be511d546.
- Common tasks length7944 SHA-256:f5066750f86cc8afe3dc60404aa8b24f1b44b4ec05c84266313bb560a4705802.
- Generated C shards118,119,120,122,159,161 were directly read and their hashes rechecked against source-pins.json. Key anchors:5C578/5C5D4/5C5E4,5FFC4/60004/60030,613DC,619FC,5F898,69FE4,D79B4,D895C,D89D4,DCF70.
