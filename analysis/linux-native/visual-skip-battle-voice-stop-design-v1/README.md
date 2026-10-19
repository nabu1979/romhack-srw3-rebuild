# Battle-owned dialogue and XA closure: source-only design

2026-10-19 UTC. Authored design only. The accepted semantic-voice build, original source, assets and binaries are unchanged. No guest execution, saved-state read, new guest read, logging, snapshot, runtime change, audio-setting change, command enqueue or cancellation was performed. Source review used existing generated code and pinned BOOT, plus existing authored contracts. This package contains no original program bodies, media, dialogue or binary dumps.

## Decision

**Prefer investigating a quiet-entry, battle-owned omission of future voice creation before implementing live cancellation.** The existing accepted admission already requires an empty ring, zero outstanding requests, idle service and eight terminal request slots. Consequently there is no accepted live XA request to stop at installation. An unconditional original 0E here can corrupt the count because D58 may legitimately retain a retired type-2 slot.

A new explicit skip branch at the single normal text producer can omit future voice creation while leaving the original renderer, stage transitions, pointer advancement, real FFFF recognition and 61/09 intact. This is a deliberate new skip semantic, not a claim that the original game already implements it or that a skipped enqueue succeeded. It leaves timer-selected dialogue delays and all text-rendering cost intact.

Skipping the complete dialogue lifetime requires a separate, larger text-cancellation contract. No original selective normal-battle text-stop primitive was found in the classified route. CC580 does not stop normal text. CC6F8 also removes gameplay task processing, so it cannot be moved forward merely to close dialogue. The genuine original voice stop and normal service acknowledgment are documented below for a future live-request profile, but that profile is unnecessary for the existing quiet-entry route and is not yet qualified.

The two existing broad side intervals total roughly 3.35 seconds in one frozen diagnostic trial. They include text/voice, publishers, retained visual work, loading and all surrounding execution. Avoiding XA duration can plausibly remove a major per-line scheduler/device workload, but this static review cannot attribute that total to voice or promise a numeric saving. See [the frozen phase measurement](../visual-skip-semantic-residual-v1/phase-timing-validation.json). Map setup remains a separate interval.

## 1. The accepted installation is already quiet

The original audio guard, retained unchanged by the voice-v1 source transformation, requires:

- Ring count zero, equal read/write pointers, a valid aligned pointer inside the original ring.
- D50 = 2, D54 = 0, original service mode 0 or 1, and allocation cursor 0..7.
- D58 = -1 or a valid index 0..7. It deliberately does not require -1.
- Every one of the eight fixed requests has state 80, 81 or 8A.
- Pinned original audio/CD callbacks, SDK callbacks and finite future producer ownership.

The voice extension changes only whether a bounded future voice record is admissible after its added metadata/SDK certificate. It does not loosen the ring/CD checks. The install certificate executes before either script write. Ordinary guest execution does not occur between those guard reads and host-owned installation under the existing consistent-view/CPS/host-store contract.

This establishes **no counted live or queued XA request at that installation occurrence**, not a global claim that all audible BGM/ADSR tails have ended. The source does not justify issuing Pause or 0E merely because stale slot fields still say type 2.

An already-active text pointer is separately permitted at any authenticated record boundary, including its terminator. Quiet audio therefore does not imply an inactive text producer. Any omission gate must cover the entry-active traversal before the first new attacker start, all four later starts, both sides, and the interval after script restoration until the original scene callback is actually retired.

Source: `visual-skip-semantic-audio-v1/audio_guard.cpp` initial ring/CD checks; `visual-skip-semantic-voice-v1/prepare_runtime.py::audio_source`; `visual-skip-semantic-runtime-v1/semantic_runtime.cpp::certificate`, installation and restoration handling.

## 2. Narrow proposed semantic: do not create future owned XA

This section proposes a new behavior and its required proof. It is not an existing original opcode and is not implementation approval.

Original D3DEC selects timer versus voice from the unchanged user's configuration and speaker exception. On the actual voice branch, D4098..D40A4 constructs a scalar 0D command and calls 55410. Its return continuation is D40A8. That continuation immediately supplies new a0/a1/a2/a3 values and calls the renderer 74818 using the text pointer already held in s0. Later D40C0..D40E0 reloads scene state and advances the original stream. No enqueue result is consumed.

A narrowly scoped new branch can therefore express: **for this admitted skipped battle, do not request playback for this future voice record, then execute the ordinary text continuation**. It must not call 55410 and fake its success, deliberately fill the ring, rewrite the scalar to an invalid ID, change configuration, or pretend that a request was allocated or completed. The task's requested skip semantics, rather than an ignored return value, would authorize the omission.

The retained sequence is then:

1. Authenticate and install under the existing quiet-entry and same-battle owner contract; activate a new battle-owned omission latch before any subsequent D3DEC call.
2. Preserve the actual timer/voice branch choice. Only the actual voice-creation edge is omitted. The timer branch and any entry-time countdown continue unchanged.
3. Preserve every ordinary D3DEC entry gate, one-record-per-callback bound, portrait selection, progress increment, renderer call and pointer advance.
4. Preserve attacker 80 gate, original 1C yield, real attacker FF, recipient start/reset, original recipient 1C and final real FF on each side.
5. Retain all HP/EN publishers, FA/E6/E7/D7, 70/56, acknowledgments, six FD calls, bank reloads, drains and ordering.
6. Retain original 61/09 before side teardown and original 70/0F after both sides. Since no XA was created, XA cancellation is not needed. Other original ring/resource consumers still have to complete.
7. Close the latch only after its source-owned producer lifetime has ended. Script restoration alone is not enough: normal scene callback slot 5 remains installed until 70/0F phase 2 reaches CC6F8.

A source proof must show that skipping this call has no live caller register/stack effect needed by the continuation. a0..a3, v0/v1 and temporary liveness need an exact native/interpreter/CPS comparison, not an informal ABI assumption. s0, sp, ra, owner token, callback position and continuation identity must remain correct. The no-enqueue edge must be delivered identically when execution is generated-native, resumed CPS, or interpreter. A generated-only hook that is absent on an interpreter path is insufficient. Ordinary scheduling, cycle/IRQ progression and renderer CPS handling cannot be silently replaced by an immediate host return.

The latch must be tied to timeline + battle + admitted source/caller, default off, and fail closed on same-timeline owner loss. It must not intercept every 55410 call or suppress unrelated 0D sources such as 70/52, 61/08, 61/0A or the audio-control UI. Existing finite-route exclusion of those producers remains necessary. No new live observations or hook were added in this review.

**Benefit and residual cost:** This removes future XA setup/seek/read/duration/Pause work for omitted records. It still executes every text record and renderer. Any record that selects the original timer branch still waits its original duration; an entry-active timer remains. It therefore does not establish full dialogue skipping or zero residual side time.

## 3. Why the original scene controls do not provide selective text closure

CC748's normal text call at CC7F8 is unconditional once its mode bit selects D3DEC. The preceding S bits 0x100 and 0x400 govern drawing and HP/EN drain/render work; neither gates normal text. Clearing them does not stop dialogue. Selecting the alternate mode instead invokes another real timed stream and is not an approved skip.

- **CC274 mode 4 / CC580:** clears scene/display/side/task flags but does not clear S+2048, set FF or unregister slot 5. A subsequent CC748 still enters D3DEC in normal mode. Calling mode 4 early also changes side state used by the retained battle.
- **CC6F8:** conditionally removes original scene callback CC748 from slot 5, then calls 5B154, which conditionally removes the task callback 5BE78 from slot 3 and clears task-manager activation. It then executes mode 4. This is the real end-of-scene owner, but prematurely invoking it disables remaining publication tasks and scene HP/EN drainage. It supplies neither missing publications nor real text FF.
- **CC274 mode 0 / CC3EC..CC410:** resets text timer/pointer/progress/stage along with queues and publication fields and initializes task/resource state. It is scene initialization, not a narrow cancellation.
- **70/48 / D9D00, specifically DABE4..DACD8:** clears the normal text fields while resetting HP/EN queues/completion fields, changing sides and deleting resource groups. It is part of alternate-scene setup, not a callable standalone text-stop primitive.
- **CC274 mode 5 / CC624:** restores a VM continuation established by 70/4A, then invokes 58C58. The normal battle does not own that continuation. Its original scene-skip input cannot be transplanted here.

The direct original normal-text pointer writers found in the generated-source index are initialization, the attacker/recipient starts, D3DEC's ordinary advances, alternate 70/48 reset, and the separately excluded DB920/DB9F0 text route. This is a classified fixed-route result; it is not an arbitrary whole-program alias theorem.

### What complete dialogue cancellation would newly require

A true full-dialogue skip needs a distinct **cancelled-by-this-battle-owner** terminal disposition. It cannot synthesize FF or claim the normal terminator ran. At a safe callback boundary it would suppress only the normal D3DEC text subcall while leaving CC748's HP/EN work, slot-3 tasks, scheduler and audio/CD consumers active. Any in-progress renderer/text CPS continuation must finish or have a separately proved cancellation; admission must not abandon it halfway through.

The replacement VM tape would then have to stop creating further attacker/recipient text occurrences and remove their text-only waits. An entry-active text stream also needs the same explicit cancellation lifetime. Shared helpers are mixed-purpose: helper 2 begins with FF but later changes phase; helper 6 starts recipient text and also owns tasks/intro synchronization; helper 13 begins with important 70/56; helper 9 includes HP/text waits and real task/resource cleanup. Whole helpers cannot be omitted. Prefixes currently copied unchanged contain attacker start/80/stage behavior. These require new source-derived, independently reviewed tape fragments retaining every non-text effect and correct call/return ownership.

For a first full-cancellation design, do not clear normal text pointer/progress/timer fields at all. Keep its owner gate until original CC6F8 removes the producer, and prove that no remaining consumer or later scene observes those abandoned fields before normal initialization resets them. If that lifetime/nonobservation proof fails, the design needs a real title-owned text cancellation API, not a forced terminal store. The existing later FF guards would need an explicit cancellation-aware contract; weakening them without replacing the obligation would be invalid.

This broader design can remove timer-selected dialogue and renderer lifetime too, but it has materially greater semantic and continuation scope than voice-only omission.

## 4. Exact original live-stop contract, for a different future admission

Original 61/0C -> DD070 appends command 0E through 55410 and returns 6001. It ignores enqueue failure. Ring consumer 56CC4 calls 58C58 and only afterward advances/decrements its own ring head. 61/0D -> DD090 globally clears the ring before appending 0E and is excluded.

58C58 has no per-battle or per-handle argument. Its cancellation set is:

- The slot named by D58, if D58 is not -1 and that slot has type 2, **regardless of its state**.
- Every remaining state-83/type-2 slot among all eight requests.

For a selected type-2 request in real service mode, it issues original SDK Mute 0B and Pause 09, rereads D58, marks the selected request state 80 and decrements D54. Its scan retires the queued type-2 entries similarly. It does not clear D58, force D50 idle or remove future 0D ring entries.

A sufficient narrow live-stop profile would be:

- Future battle voice producers have already been closed and cannot reopen on the second side or after restoration.
- Ring is empty before appending this one stop. All relevant upstream 0D commands have already been admitted by their normal consumer. No 0D can follow the stop.
- D54 equals the exact cardinality of the counted live owned request set, within 1..8. Every counted request in this profile is the battle's type-2 request; other slots are terminal.
- D58 names one counted, selected type-2 request in a fully returned ordinary state 8B or 8C, with real service D50=3 and mode=1. Other counted slots may be queued 83/type 2. Noncurrent active requests, unknown types or orphan count membership reject.
- Slot identity is tied to the actual owned allocation occurrence, not just a reusable numeric slot or repeated voice ID. No unrelated voice can be inside 58C58's global type-2 cancellation set.
- The selected request and D58 are stable from the final qualifying boundary through both SDK calls and the later D58 reread. No reentrant normal service, external callback or host writer may retire/reallocate/change it in that interval.

The strongest placement is after a completed original CD service pass has selected/started the request and before the next audio-ring callback. With an empty ring, the original one-command enqueue has capacity; next ordinary slot 1 consumes the stop before slot 2 can naturally retire the selected request. This depends on the already-required ascending callback order and on proving no other CD-service entry occurs between those boundaries. A loose VM entry check followed by arbitrary frames is not sufficient.

A queued-only special case is possible when D58=-1 and every counted request is owned state-83/type-2 work. 58C58 then cancels queued requests without issuing a device command because none was selected. This requires its own genuine never-started proof; it is not evidence of a Pause acknowledgment. A stale terminal D58 must never be passed to 58C58 merely because queued owned work also exists.

If the request has already normally retired before stop commitment, skip the stop and retain its ordinary completion. Repeated cancellation is not idempotent. Count underflow, ring refusal or a reused selected slot cannot be repaired by forcing D54, D58 or service state. The existing quiet-entry build does not admit this live profile, so it would require a separate admission and provenance proof rather than changing a proof boolean.

## 5. Normal service/device acknowledgment after a valid live stop

The original source supplies a concrete normal acknowledgment path, with important limits:

1. Pause submission through FDE5C -> FEEE4 writes the original command MMIO before request retirement. Pause has zero parameters, so the missing-parameter exit is not taken. It resets SDK sync status at FF00C and writes command 09 at FF094.
2. SDK FE440 dispatches the device ACK3 to FE69C. Pause's original classification word is 1, so its ACK publishes SDK status 3 at FE718. This is an acknowledgment, not final completion.
3. The ordinary completion interrupt 2 dispatches to FE79C, publishing status 2 on the normal non-error path. FE99C, reached by FDDF4, accepts 2 or 5 as terminal statuses; with nonblocking argument 1 it returns zero while status remains 3.
4. Real game service 5AB54 calls FDDF4(1) at 5AB84 and returns without its state dispatch when the result is zero. Thus, with pre-cancel D50=3, it cannot publish idle 2 while normal Pause completion is still pending.
5. On normal completion, the service dispatch enters 5AD98; now D54=0 from the original cancellation, so 5AE50 publishes D50=2. No request-selection or new start is needed.
6. Original 61/09 -> DCF70 then observes empty ring, D54=0 and D50=2 and returns its real VM completion. Only after producer closure and this normal path may the retained resource teardown proceed.

The existing runtime source review establishes that its ordinary Pause stops read/play scheduling, resets XA decoding and clears canonical CD-input PCM before ordinary ACK/completion delivery. This is distinct from host output suppression. Its frozen source/object identity remains an enclosing premise; no new reset or device-time shortcut is proposed.

**Error qualification matters.** FE99C also returns error5 and can return -1 on its timeout route; 5AB54's first branch only distinguishes zero/nonzero. Therefore 61/09 is not a universal successful-Pause/error-free certificate. This design's real-completion argument is conditional on the original no-error SDK/device path, stable command ownership, original interrupt delivery and no intervening command replacement. A stronger fault-aware implementation would need explicit typed command/ack ownership and an authorized observation/design extension. It must not infer successful device completion solely from D54=0 or a returned 0E handler.

## 6. Resource and completion boundaries that remain mandatory

Type-2 voice owns a fixed request slot plus scalar ID/selector and canonical CD-input playback. It does not own an SEQ/VAB or ADPCM sample handle in the replaced script spans. Therefore it must not be stopped through tracked-SFX helpers or treated as a bank handle.

After both sides' retained gameplay publications and acknowledgments, original 70/0F phase 1 still calls 57070 for tracked SFX stop/close and 57108 for banks 1..3. Phase 2 reaches CC6F8 and actually retires scene/task callbacks. XA cancellation or omission performs none of those operations. Valid BGM and ADSR tails continue under their original owners. No global silence requirement, ring clear, SEQ allocator reset, or fabricated task completion is introduced.

The exact terminal contract is consequently: admitted same-battle ownership; producer closed or genuinely completed; original ring/CD completion reached for created work; all gameplay publications and task acknowledgments complete; original side/resource teardown; original callback retirement; then release the new text/voice omission lifetime. New timeline replacement discards only the host owner state in accordance with the existing restore contract; it does not resume abandoned same-timeline execution or replay publishers.

## 7. Before code

The next decision is which new semantics to authorize for a fresh isolated candidate:

- **Voice-only omission:** narrowest quiet-entry change; retains real FF and original settings, but leaves original timer/text costs.
- **Complete dialogue cancellation:** highest possible dialogue-time benefit; needs a new cancellation disposition, selective text-call lifetime and rederived mixed-helper/prefix tape.
- **Live-request cancellation:** only needed to broaden entry beyond the already-quiet profile; needs exact allocation/count ownership and the service/device acknowledgment contract above.

For any implementation, require pure adversarial tests for entry-active text, four restarts, mixed timer/voice records, stale D58, duplicate requests, timeline replacement, interpreter/native transitions, and owner loss before/after restoration. Live-stop tests additionally need full/refused ring, count mismatch, unrelated type-2 ownership, normal retirement before commitment, slot reuse, Pause busy/complete/error, and reentry during both SDK calls. These are proposed future tests, not runs performed here.

## Source consistency

BOOT SHA-256: `2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319`.

This review cross-checked 1,584 unique generated instruction-comment words in the reviewed ring, request, selector, service, callback, text, stop, cleanup and SDK ranges against BOOT with zero mismatches. Branches absent from generated comments were inspected with the existing display-only decoder. This is static source consistency, not runtime coverage or proof of a particular live occurrence. `source-validation.json` records hashes and ranges only.

Primary authored background:

- [Earlier original-stop assessment](../visual-skip-postrestore-cost-design-v1/original-voice-stop-options.md)
- [Frozen voice qualification](../visual-skip-semantic-voice-v1/README.md)
- [Original text producer and finite budget](../visual-skip-semantic-runtime-v1/voice-text-source-review.md)
- [Original request/resource lifecycle](../visual-skip-semantic-runtime-v1/voice-resource-source-review.md)
- [Retained runtime Pause ownership](../visual-skip-semantic-runtime-v1/voice-runtime-source-review.md)
- [Text terminal and helper ordering](../visual-skip-loaded-script-review/text-terminal-contract.md)
- [Frame callback and publication ownership](../visual-skip-loaded-script-review/callback-closure.md)
- [Retained task relation correction](../visual-skip-semantic-runtime-v1/task-relation-source-review.md)
