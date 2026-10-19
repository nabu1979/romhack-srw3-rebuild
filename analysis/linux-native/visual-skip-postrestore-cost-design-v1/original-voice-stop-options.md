# Original voice-stop options: source-only assessment

2026-10-19 UTC. Read-only review of existing authored contracts, generated C and pinned BOOT code/tables. Only this authored report is new. No guest execution, saved-state read, logging, runtime change, voice-setting change, queue modification or frozen-package edit was performed. The current semantic-voice candidate remains unchanged. Timing attribution is owned by the separate postrestore CPU work; this review does not establish that voice causes the remaining elapsed time.

## Finding

There are genuine original cancellation entry points, but **none is a proved drop-in normal-battle dialogue/voice skip**:

- The controller-driven scene skip calls `CC274(5) -> CC624 -> 58C58`. It restores a scene-specific VM continuation established by `70/4A`, then cancels voice requests. The current ordinary battle text lifecycle has no established equivalent continuation.
- `61/0C -> DD070` enqueues the original voice-cancel command `0E`. It is a potentially reusable stop primitive only with new request/producer ownership and acknowledgment proofs.
- `61/0D -> DD090` clears the entire audio ring before enqueuing `0E`. It discards arbitrary pending commands and is unsuitable for the requested resource-preserving route.

The already successful candidate instead preserves ordinary text processing, real terminators and `61/09` before teardown. This is the presently qualified route, not evidence that cancellation can be inserted safely.

## 1. Actual original controller caller and admission

The frame path at `68EB0..68F48` first requires bit `0x8` in word `80155800`. It then processes a separate reset/exit branch (held bits `0x090F`, or `GP+0x24`) before the scene-skip test. At `68F08..68F28`, the skip test requires:

1. Scene word `S = 80156CB8` has bit `0x00040000` set.
2. Raw controller edge/repeat halfword `801557E2` contains `0x0800`.

At `68F30..68F40` it sets `S` bit `0x00080000` and clears `0x00040000`, then calls `CC274(5)` at `68F44`. This is not the candidate's fresh Square predicate (`0x0080` with its additional raw/mapped checks). The source bit is identified here without asserting an interchangeable input mapping.

The original mode table at `80052FD0` maps mode 5 to `CC624`; mode 4 maps to `CC580`. Original VM `70/08 -> D65EC` also calls `CC274` with a script-supplied mode byte. That wrapper does not establish mode-5 ownership by itself.

### Where the mode-5 continuation comes from

`70/4A -> DAD24` is the concrete setup writer found for the saved continuation fields:

- Its phased setup calls `CC274(0)`, reinitializing scene state.
- `DAE04` saves the current VM bank/depth byte `8013BF98` to `S+0x8E1`.
- `DAE10..DAE44` reads a signed relative operand and saves the resulting resume pointer to `S+0x8E4`.
- It queues original resource loading through `58D8C` for resource `0x15`, changes several scene/display/task flags and resets a separate text pointer field.
- `DAE68..DAE74` arms scene bit `0x40000` and clears the prior `0x80000` skip flag.

This is a distinct skippable-scene lifecycle. Inserting its setup into the current battle would reset scene state and add resource work. A current bit or pointer snapshot cannot replace proof that the setup ran and owns the continuation. The existing normal-text contracts already exclude unclassified alternate setup/writers.

### What mode 5 actually changes

`CC624..CC670` restores VM cursor `8013BF78` and bank/depth `8013BF98` from those saved fields, fetches the resumed opcode into `8013BF7C`, advances its cursor, and clears VM cells `8013C04C`, `8013BFF4`, and `8013BFA0`. It then calls `58C58` at `CC674`.

On return it clears scene bits `0x100000`, `0x10000`, `0x20000`, clears bit 0 of `80153350`, and returns 1. It does **not** write normal text progress `S+2052 = FF`, clear normal stream pointer `S+2048`, perform the retained task acknowledgments, execute the battle result publications, or call tracked-SFX/bank cleanup. Those responsibilities cannot be inferred from its return. Reusing the entire mode-5 entry would therefore require a proved safe resume program and ownership of every displaced VM continuation/task; none is established for the current tape.

## 2. Original stop primitive and its hazards

`61` dispatch is `DCCE8`, table `80123544`. Source entries `0C = DD070` and `0D = DD090` were checked directly against BOOT.

`DD070` calls `55410(0E000000)` and returns `6001` without checking enqueue success. `55410` can refuse when ring count is 63. Thus this VM acknowledgment means neither reliable enqueue without a capacity proof nor cancellation/device completion.

`DD090` first calls `55468`, which zeroes ring count, resets both ring pointers and overwrites the ring entries, then queues the same cancel command. Original provenance does not make this blanket discard appropriate to the requested scope.

Audio-ring consumer `56CC4` invokes `58C58`, then advances/decrements its own ring head and returns 1. `58C58` does the following:

- If current index `D58` is not -1 and the selected request has type 2, it does **not** first validate that request's active state or outstanding-count membership.
- In real service mode `D5C = 1`, it issues original SDK Mute `0B`, then Pause `09` through `FDE5C`.
- It rereads `D58`, writes that selected request's state to `80`, and decrements `D54`.
- It scans all eight fixed requests and similarly retires every state-`83`, type-2 entry. This scan is global to type 2, not scoped to one battle/dialogue owner.
- It neither clears upstream `0D` commands nor closes future text producers, and it does not clear `D58` or itself publish `D50 = 2`.

A stale terminal type-2 `D58` can therefore cause an extra decrement, including underflow from zero. Ordinary completion permits such a stale index; original `61/09` intentionally does not require `D58 = -1`. Cancel-after-idle, repeated cancellation and “enqueue stop after all voice commands” are not inherently safe. FIFO commands before the cancel may finish naturally before the cancel reaches the head. Commands after it can start new voice afterward.

Another original `0E` producer exists in `DEE60`: controller-driven audio-control UI branch `DF2B8..DF314` selects stop for its type-2 selection and queues it at `DF37C`. Its surrounding code displays audio/CD state and has separate play/stop controls. It supplies no normal-battle text-completion or cleanup contract.

## 3. Acknowledgment and cleanup that must remain distinct

The retained `61/09 -> DCF70` reads ring count zero, `D54 = 0`, and `D50 = 2`; only then does it return `6001`. It can acknowledge quiescence after a **correctly owned** original cancel, but cannot repair a corrupted count, exclude future producers, or distinguish discarded work from valid completion. Its proper placement remains before resource teardown and after producer closure.

The original Pause path in the retained runtime stops CD read/play scheduling, resets XA decoding, and clears canonical CD-input PCM. This is the ordinary command's effect, not a proposed mute setting or host-output trick. SDK command issuance and ordinary device/service progress must still occur. A canceled slot or returned VM command alone is not a new proof of device acknowledgment. Listening quality and real-device fault completion are unverified.

Normal battle text still needs its source-established lifecycle: attacker start, `80` gate, `1C` stage increment/yield, attacker real `FF`, recipient start/reset, recipient increment, final real `FF`. `D3DEC` contains no controller-cancel completion branch. Stopping one voice can let that consumer process the next text record and enqueue another voice; it does not skip the remaining dialogue or satisfy final text completion. No fake progress, timer overwrite, stream rewrite or forced alternate mode is justified.

Original `70/0F -> D7038` remains required: phase 1 calls `57070` and `57108(1..3)` for tracked SFX stop/close and bank release; phase 2 calls `CC6F8`, whose mode-4 cleanup differs from mode 5. Canceling XA does not free these SEQ/VAB resources or acknowledge pending result publishers. Valid BGM/ADSR tails remain owned by their original paths.

## 4. What could be reused, and what remains unproved

Reusable source building blocks are `61/0C`/`56CC4`/`58C58`, ordinary SDK Pause, `61/09`, and the existing SFX/bank cleanup. Reusing them requires an explicit new design, not enabling a proof boolean in the current adapter.

At minimum, a cancellation candidate must prove:

1. A genuine normal-battle producer-stop/skip continuation, including how final text waits complete without synthetic FF. The found mode-5 continuation does not supply this for the current tape.
2. Ownership of every current and queued type-2 request canceled; no unrelated voice is discarded. Retained result/HP/EN publications, task acknowledgments, resource replacement and side ordering must remain complete.
3. At the actual cancel occurrence, valid indices and exact count membership. A current type-2 request must still be a counted live request, or the call must be excluded; an entry-only check is insufficient. `D58` must remain the same owned selection through both SDK calls and its later reread.
4. No unsupported producer or request-service interleaving can invalidate that condition. A queued `61/0C` stop needs capacity, queue ordering, consumption and no-late-start proofs, including ignored-return handling.
5. Original scheduler/CPS/device progression through command execution and a real post-cancel `61/09` acknowledgment before the original resource cleanup. No timeout, forced ready state or global reset substitutes for this.

These are design and qualification gaps. No voice modification or execution trial is recommended on the strength of this static review alone. The immediate useful choice is to retain the accepted semantic-voice route while the separately authorized timing work identifies the real remaining cost.

## Source anchors and verification

Existing authored references: `visual-skip-semantic-runtime-v1/voice-text-source-review.md`, `voice-resource-source-review.md`, `voice-runtime-source-review.md`; `visual-skip-loaded-script-review/text-terminal-contract.md`, `voice-queue-wait-contract.md`, `audio-terminal-contract.md`; and `visual-skip-semantic-voice-v1/README.md`.

Reviewed generated sources are under `private/project/generated/SLPS_025.30_full_<n>.c`. Relevant shards: 115 (ring), 116 (cancel), 117 (CD service/selection), 122 (controller caller), 155 (scene modes), 158 (text), 159 (VM mode wrapper/cleanup), 160 (scene setup), 161 (stop/wait VM commands), 162 (audio-control caller). Exact addresses above identify the reviewed code independently of generated line movement.

BOOT SHA-256: `2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319`.

Newly central shard pins:

- 116: `05c194bb0d171a409dafce1f4f5d8a5df906d682363c902b1992c0443af0b733`
- 122: `864c863127580188b567a2af8e802f887bbc04ddced9f8423c84e864de443002`
- 155: `92b3bbd8b6f336c65af0d915e2833c1217d5de2624cddc3dcf36ab14aaa61502`
- 160: `1cefdcab0dda9033392a442b91d255a66c8b2e301c7082d93d490c0c47939e02`
- 161: `7430b0fa56d84ed112da4ca848ff05ef32ece19ad15bee10ac3321def4ebe43e`
- 162: `4f41c76e274f30b68576b550bf4c461f94fea6c440e6ff83d8d7b1dd46f7881f`

458 distinct generated instruction-comment words in the reviewed caller/setup/stop/cleanup ranges were checked against BOOT with zero mismatches. Branches and omitted comment words were also inspected through the existing display-only decoder. This is static source consistency, not dynamic coverage or proof that any particular occurrence is admitted. No disassembly dump or game assets were saved with this report.
