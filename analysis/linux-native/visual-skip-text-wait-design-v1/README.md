# Ordinary battle text: no additional fixed dwell identified

2026-10-19 UTC. Source-only review of the pinned executable, existing generated C, and frozen text/audio contracts. No guest run, new observation, log/capture, saved-state read, runtime edit, configuration change, or original-file edit. This package contains authored analysis and a source-check result only; no game code, script body, dialogue, or binary dump is included.

## Result

**There is no further source-proven fixed text-display delay to remove on the four reported voice-omission edges. No text-wait acceleration patch is recommended from this review.**

Each of those edges is reached only after the normal text countdown is already zero. The voice branch never initializes that countdown. Omitting its future `0D` creation therefore leaves no new local text duration behind. After the original renderer returns, the ordinary parser advances; its next eligible callback can read the next command or the real `FFFF` terminator. The renderer does real synchronous parsing, buffer and graphics work, but does not impose an additional fixed frame dwell on this call path.

The parent's approximately 3.774-second wall / 3.82-second CPU result is an elapsed scope result, not a text-component measurement. Four intercepted calls prove four original voice branches; they do not by themselves prove that every possible entry-active or retained record was a voice record. A timer-selected record or an entry-active nonzero timer remains a separate possibility unless the existing occurrence certificate excludes it. No new observation was made to settle that question, and none is needed to reject the unsupported claim that those four voice records each leave a fixed text timer.

## 1. Every direct D3DEC progress gate

Use `S = 80156CB8`, `D = 80150D50`, `T = 80153798`, and `P = 80151450`. Structure offsets in this report are decimal unless prefixed with `0x`.

| Gate | Original source | Owner and terminal relation |
|---|---|---|
| `D+4 == 0` | D3E00..D3E08 | Outstanding CD request count. Original allocators increment it, and request retirement decrements it. It is not a renderer counter. |
| `D == 2` | D3E10..D3E18 | Original CD service state. Idle service is distinct from an empty upstream audio ring. |
| `u16(S+2046) == 0` | D3E24..D3E38 | If nonzero, decrement exactly once and return. Even the decrement from one to zero does not consume a record on that invocation. |
| `u32(S+2048) != 0` | D3E3C..D3E44 | Active ordinary control pointer. A null pointer is inactive, not completed text. |
| Recognized command | D3E4C..D3E94 | `000F` advances four bytes; `0010` processes a text record; `0011/0012` add stage gates; `FFFF` writes genuine FF. An unknown command makes no progress. |
| `S+2053 != 0` for `0011` | D3EC4..D3EDC | Progress is ORed with `80` before returning on stage zero. The retained original `70/1C` can then execute. |
| `S+2053 >= 2` for `0012` | D3EAC..D3EC0 | Progress is ORed with `C0`; the already-qualified one-increment profile rejects this form. It cannot be relabeled as a display timer. |
| Renderer call completes normally | D40B8, return D40C0 | Record progress has already incremented, but the control pointer advances ten bytes only after this original CPS continuation. Bypassing it would change real buffer/graphics work. |

A single D3DEC invocation processes at most one control record. It does not loop over a whole dialogue, read controller input, test a renderer-complete bit, or wait for a character-reveal counter. The scene bit `0x800`, portrait slot, text progress, and pointer are real state updates; none supplies an additional fixed dwell predicate to this function.

CC748 reaches this text tail at CC7D4..CC800 independently of its preceding HP/EN/visual branches. Normal mode calls D3DEC; the already-distinct alternate mode calls D4100. No mode or user setting should be changed to select a different completion behavior.

## 2. Ordinary text-field writer inventory

These are the explicit source writer sites found for the ordinary text fields in the existing generated C, with duplicate generated aliases counted once. The enclosing retained-route and alias/host-writer certificates remain necessary: an immediate-offset search is not proof against an arbitrary aliasing store.

### Local countdown S+2046

- CC3EC: normal scene initialization writes zero.
- D7A60 and D7B08: original attacker/recipient starts write zero.
- D4094: D3DEC's **timer-selected branch** writes the metadata-derived duration.
- D3E38: D3DEC decrements an existing nonzero duration by one and returns.
- D3DC0: separate D3CD0 audio/text helper writes the same metadata-derived duration. Its caller DB9F0 is the separate `70/52` route, absent from the retained graph.
- DBA40: that separate DB9F0 route decrements the same field.
- DB9DC: separate DB920 setup clears it before installing its own stream.
- DABE4: alternate setup's internal reset clears it. That setup is outside the admitted normal route.

The timer branch uses the original configuration and speaker exception: it is selected by `cfg[162] & 2`, or by speaker 303 with `u32(cfg+20) & 0x80` clear. The original computation reads the first metadata row selected by the ID index, independently of the voice consumer's selector search. For source duration units 1..512, its exact integer expression agrees with `floor(256 * duration / 35)`, giving 7..3744 callback decrements. This is a static arithmetic result, not seconds or an observed duration. All 512 scalar cases were checked.

On the **voice-selected branch**, D4098..D40A4 builds/queues `0D`; there is no S+2046 write. D3E24 has already established zero for the record. Original D3DEC subsequently calls the same renderer in either branch. A completed voice omission does not require a zero-store, fake success result, timer completion, or settings rewrite.

### Active pointer S+2048

- CC3F0 and DABE8: initialization/reset writes zero.
- D7A78/D7B20: original starts select one of the four prepared ordinary control regions using P's side bit.
- D40E0: original renderer-return continuation advances ten bytes.
- D40E8: original `000F` processing advances four bytes.
- DB9E4, DBADC and DBBD4: separate setup / `70/52` route installs or advances its own pointer; that route is outside the retained graph.

The ordinary FFFF path leaves the pointer on the actual terminator. It does not clear the pointer or skip ahead to one.

### Progress S+2052 and stage S+2053

- CC3F4/CC3F8 and DABEC/DABF0: initialization/reset zeroes progress/stage.
- Normal starts D7A40/D7A44 and D7AE8/D7AEC zero progress/stage.
- Alternate-mode start arms D7A30/D7A3C and D7AD8/D7AE4 write FF/stage 3. Those writes require the real alternate setup and are not available as an ordinary skip shortcut.
- D3F7C increments progress for a processed record.
- D3EC0 and D3EDC publish stage-gate bits C0 and 80 respectively.
- D3EA0 is the real ordinary FFFF writer of FF.
- D79A8 (`70/1C`) increments stage only below 3. Its original D001 yield remains important.

`70/1D` at D79B4 compares full unsigned progress for operands at least 80 and the low seven bits otherwise. An FF operand succeeds only on FF. The finite stream/start/writer certificate prevents an ordinary record increment from reaching FF by wraparound. It must not be weakened by a host counter or early synthetic completion.

## 3. Renderer 74818 has no independent fixed display dwell

D3DEC supplies `74818(0, 2, FFFF, 0, text)`. The relevant path is source-determined:

1. 6F9EC resets the two scratch cursors at GP+484 and GP+488 to the original 512-byte scratch buffer and clears that buffer through 69824.
2. The incoming mode 2 selects render bank/index 0 and fixed renderer-template index 28 at 74868..74870. This selection is not a time duration.
3. 748E4..748FC clears selected renderer flags. Existing bank flags can alter the display-mode decision, but the supplied FFFF parameter bypasses the optional 6EAC8 setup call on this path.
4. For the qualified nonnull, non-minus-one text pointer, 6E904 clears the original text-image buffer (8960 word stores) and marks its renderer state. It is real memory work, not a frame wait.
5. 72ACC receives mode zero and the original text pointer. It scans/copies the full bounded text into the scratch stream; EB..F5 escape forms consume a following operand, including an operand equal to FF. Its 72EDC scanner and scratch cursor writes remain original.
6. 71720 receives template index 28, resolves it through the original table, and interprets text/render commands synchronously. The pinned table cell is 800340B8 and resolves relative to that cell to 80035E32; the template ends at 80035E46. Only addresses, length and hash are published here.
7. 71720 continues after each ordinary command return. Its FF handler 711EC either returns from a nested text-command context or returns minus one to end the outer invocation. This is **renderer-command termination**, distinct from D3DEC's control-stream FFFF and S+2052=FF.
8. 74818 then sets the bank-use bit, clears its original flag, restores its stack/registers, and returns to D40C0. Only that original continuation advances the battle text pointer.

The fixed template's handlers select/reset coordinates and styles, consume the scratch text, update graphics, and terminate; they do not wait for a specified number of frames. The character path through 6F758 performs bounded glyph writes and cursor advancement via 6FC8C. FE dispatch through 71124/7124C can perform original image submission and primitive work. That work and its ordinary device/CPS completion are retained.

There is no new “renderer finished displaying for N frames” state to bypass between 74818's return and the next D3DEC command. This does not certify arbitrary corrupt templates, pointers, graphics aliases, GPU fault behavior, or every unrelated text mode. A lower graphics/device wait is real service work and cannot be reclassified as a cosmetic text delay because its caller renders text.

## 4. Audio/service countdown is separate and remains real

D3DEC's two service gates can delay text because **any** admitted CD request is active. They do not identify a voice owner by themselves. The unchanged side resource reloads therefore still matter even after four future voice requests were omitted.

For an actually created type-2 voice request:

- 58C38 increments D+4 after allocation and request initialization.
- Real state-83 service writes its initial `D+0x154` duration at 5A01C; synthetic mode writes the analogous duration at 595D4. Mode is not changed.
- The original frame loop at 68AD4/68AD8 subtracts the actual frame delta from D+0x154 while the selected request is state 8C, clamping at zero.
- Real state-8C service at 5AA3C waits for its normal delay threshold, reloads poll delay 2 at 5AA70, and checks actual CD location against the endpoint. Reaching the endpoint calls Mute then Pause before 5AB0C marks the request terminal and 5AB1C decrements D+4.
- Synthetic mode's original terminal path clears its duration at 59CE4 and decrements D+4 at 59D0C. It is not a substitute for real mode.
- Original service can publish idle 2 at 5AE50 after count zero. The real `61/09` predicate additionally requires the upstream audio ring count to be zero.

The broader explicit CD bookkeeping writers are also preserved: D+4 initialization at 58454; recovery rebuild at 5851C/58580; allocator increments at 586FC, 58C38, 58E78, 58FAC and 59200; ordinary retirements at 59BB8, 59C74, 59CB4, 59D0C, 5A910, 5A9D4 and 5AB1C; cancellation/helper retirements at 58D0C/58D60; and synthetic-mode inconsistency cleanup at 5AE3C. The service-state stores are 58458, 5ABC4, 5AC50, 5AD80, 5ADCC, 5AE34, 5AE44 and 5AE50. This inventory is ownership context, not permission to invoke recovery/cancellation or clear queues. The finite current-route producer/resource certificate selects the allowed subset.

An omitted future 0D has no allocated request whose timer needs accelerating. Any preexisting or unhooked request still needs the normal service path. No fake request retirement, D50/D54 rewrite, request-state rewrite, or forced deadline is justified.

## 5. Terminal ordering and concrete stopping point

Preserve the existing four original starts, attacker 80 waits, each original 1C stage increment/yield, attacker FF before recipient start, and final genuine FF before resource teardown. Preserve original renderer continuations, callback order, 61/09 and all 70/0F phases. The final ordinary terminator remains active until callback retirement; repeated callbacks can only reread it and cannot create another voice.

The adjacent `70/3B` wait is **not a text-renderer wait**. D895C reads S+1543 and the HP queue at S+1904. CC748's tail decrements S+1543, while the HP/EN callback path owns publication/draining. Those fields are separate from the ordinary text countdown S+2046. This review provides no new permission to accelerate HP publication, change those queues, or shorten cleanup phases.

A broader timer-selected-record policy could only be considered as a distinct semantic change with its own bounded ownership and writer proof. This review does not propose one: no occurrence evidence establishes that such a timer explains the remaining elapsed time. Clearing an existing timer, manufacturing FF, reentering D3DEC recursively, batching records across the original frame/stage boundary, disabling the original renderer, or changing voice settings would enlarge the semantics beyond the demonstrated four-call omission.

**Concrete outcome:** retain the current text path. Further source review should target an independently identified owner of retained work, rather than inventing a text dwell or claiming a predicted speedup. Certified additional text-wait saving from this review is zero; no runtime candidate is included.

## 6. Evidence and verification

`source-validation.json` records 5,576 distinct generated instruction-word comments checked against the pinned BOOT with zero mismatches, selected source hashes, renderer-template identity without contents, and the pure scalar duration-arithmetic check. The check does not contain every branch word, so the branch/control review also read the original BOOT through the existing display-only decoder. This is source verification, not guest execution or whole-program equivalence.

Companion frozen contracts: `visual-skip-semantic-runtime-v1/voice-text-source-review.md`, `voice-resource-source-review.md`, `field-review.md`; `visual-skip-loaded-script-review/text-terminal-contract.md`, `voice-queue-wait-contract.md`, `visual-terminal-fields.md`; and the current `visual-skip-voice-omit-v1/README.md`. Original valid renderer/buffer ownership, fixed task/callback/IRQ closure, live code identity, and ordinary device progress remain their existing premises. Existing frozen packages are unchanged.
