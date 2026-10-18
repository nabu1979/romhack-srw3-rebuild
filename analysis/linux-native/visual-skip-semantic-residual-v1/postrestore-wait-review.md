# Post-restoration fixed-wait review

2026-10-18. Static-only continuation review after the loaded main spans are restored: original70/0F at80018460, normal return to80011E61, map reconstruction, and the original cleanup call at80011E87→80011EE9. No game execution, new guest logging, saved-RAM observation, code/runtime change, or original-file edit. This is a bounded review, not a complete transitive map-script certificate.

## Result

**No additional source-proven fixed-delay substitution is ready to implement in this region.** The directly established generic-delay opportunities are small: a two-tick wait at80013889 and one-tick waits at80013895 and80011E66. Only the two-tick wait has a possible positive-operand reduction, **2→1 at8001388A**, worth at most one mandatory VM/frame opportunity. Its map-state/frame-consumer ordering has not been proved dispensable, so this is an identified review target, not an approved transformation.

The parent reports approximately1.51–1.52 seconds from restoration to original89/05 completion in an existing-event host timing run. The inspected literal delays do not establish a causal attribution of that interval. No seconds, CPU percentage, or physical guest-video-frame saving can be inferred from their presence. Stateful cleanup, map loading/render reconstruction, original device progress, other script callees, and native execution remain unseparated.

## Established original ordering

- Original70/0F at80018460 reaches D7038. Its phase0 clears scene render/drain gates and returns9000; phase1 calls57070 and57108 for banks1,2,3, then returns9000; phase2 callsCC6F8 and returns6001. The two phase yields preserve distinct shutdown and callback-retirement stages. They are not a generic fixed sleep.
- Original08 at80018462 returns to80011E61. The original05 there calls8001385E and pushes80011E64. At1385E another original05 calls13871 and pushes13861. Preserve those real VM frames; do not jump directly to commit or fabricate a pop.
- The inner map route starts80/07 at13871 and includes80/00 at13874,80/01 at13877,80/0B at13879,90/00 at1387C,90/01 at1387E,90/02 at13880,84/05 at13883, then82/00 at13886. These are real state/resource setup commands.
- The known inner sequence includes delay2 at13889,91/00 at1388C,82/02 at1388F, resource/setup opcode50 at13892, delay1 at13895, and map wait/setup work beginning13898. Original7A/01 waits occur at1389C,138A8,138B4, interleaved with81/0D and7B/05,06,07. There is no source justification to classify those predicate waits as cosmetic time.
- The already-qualified noninteractive51/00 reset is at138C1. Its normal completion and original nested returns remain required. The rest of the map loader's transitive graph is not newly certified by this local command inventory.
- The outer13861 continuation executes80/0C, then60/0F and60/05, and70/46 at13868. After the known reconstruction return,89/0A at11E64 is followed by generic delay1 at11E66 and original06 at11E69. That call targets80017026. The following opcode12 at11E6E computes its relative-branch selector from byteGP+1037; selected branches and that additional callee are not universally fixed by this review.
- Original05 at11E87 calls11EE9 and pushes11E8A. The cleanup prefix82/03 at11EE9 and90/03 at11EEC precede original89/05 at11EEE. Preserve the original commit handler and normal native tail, including the established depth/prefix guard. Its completion is not permission to omit later outer-script cleanup or skip the next-prompt check.

## Exact generic-delay semantics and bounded opportunity

Original0A→69FE4 reads its16-bit operand into the original shared VM phase/count. On a positive count it decrements once; the final decrement returnsD002, which advances and **still yields**. An operand ofzero returnszero without advancing, so it can wait indefinitely. Zero is not a valid immediate-completion substitution.

| Original opcode site | Operand | Safe claim from source | Current disposition |
|---|---:|---|---|
|80013889|2|A hypothetical positive reduction2→1 removes at most one VM wait opportunity; finalD002 yield remains.|Unproved map/frame-consumer dependency; retain2.|
|80013895|1|Already minimum positive count.|Retain1; do not write0 or synthesize a6002 return.|
|80011E66|1|Already minimum positive count.|Retain1; do not write0 or remove its yield.|

These literal-delay facts cover the identified sites, not every nested branch of the post-restoration route. The safe certified saving from this review is therefore **zero additional frames**; the only named unproved positive-operand candidate offers at most **one local scheduler opportunity**.

## Why13889 is not yet admitted

The preceding82/00 at13886 uses its original mode0. Handler881AC reaches883B8 and768DC, which derive/store map cursor-relative values and positions in the structure at801503D8. That is a real initializer. The following91/00 at1388C has operand81 and sets flagbit0 at80152A3C through8C414;82/02 then performs additional map control. Thus the wait lies between state initialization and later consumers, not inside a privately owned palette-only loop with a proved terminal recurrence.

This review has not closed all ordinary frame callback reads/writes during those two opportunities, including map/cursor state and queued GPU work, nor shown that one opportunity is sufficient at every admitted entry. A completed initializer call alone does not prove that all asynchronous readers have consumed its state. Before a2→1 candidate, establish exact callback/task ownership, frame ordering, camera/cursor terminal relation and any GPU resource dependency using original source. Do not infer it from the fact that a later map image looked correct.

There is also a separate ownership boundary:13889 is immutable shared BOOT script data, outside both restored loaded-main spans. The current in-place script owner's installation/restoration mechanism does not authorize or track this byte. A future approved candidate needs its own authenticated bounded ownership/restore policy, not a write after the prior owner has declared completion.

## Stateful fades and resource waits remain real work

70/46→D9954 is not a fixed generic delay. Its phase0 transfers through8015E174, an overlay target outside the inspected BOOT executable payload and absent from the inspected generated-function set. Later ordinary phases set activation state, decrement halfword80155802 by the script operand, update selected palette entries through original processing, and only finish by clearing the relevant flag and zeroing that halfword. The actual step operand at13868 is12(decimal). Raising it, zeroing the state, or jumping to its final phase could remove palette-processing calls and needs an independent overlay/resource/terminal proof. It is not an allowed shortcut under the present “retain GPU/SPU/CD processing” constraint.

Original80/0C at13861 performs real VRAM readback/patch/reupload work, as already described in visual-terminal-fields.md. Opcode50 at13892 loads/decompresses/copies graphics data and calls the original GPU upload path before returningD002. Neither is a timer merely because the VM returns/yields around it. The original7A/01 predicate waits and all loading/commit callees remain untouched.

No new sound cancellation, CD cancellation, skipped device deadline, synthetic queue completion, or forced renderer completion follows from this review. The palette four-byte candidate can be tested independently without changing this post-restoration region.

## Sources and limits

Direct static sources: BOOT SHA-2562c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319; generated C shards122,123,126,131,132,133,135,136,137,150,159,160; companion palette/visual/text/audio contracts; existing game-recipe-v6 and game-admission-v3 VM-return contracts. No original code/script bodies are included here.

Key verified anchors:69FE4,69DE0/69E40,6A23C,6A2A8,6A324,768DC,8550C/85550/86244/87DD0,88168/881AC/883B8/88488,8C414,934F4/957A8/97A58,D7038/D7050/D706C/D7094/D70B4,D9954/D9A6C/D9A8C/D9AD0, and the original cleanup prefix at11EE9. The command inventory is not a claim that unreviewed conditional branches are taken or that opaque overlay behavior is equivalent under retiming.
