# Native opening update hook, fixed SLPS-02530 revision

## Owned placement and lifetime

The replacement occupies exactly [0x800E97AC, 0x800E994C), the original 416-byte display callback. The next function begins at 0x800E994C and is untouched. No zero-run, disk padding, heap gap, spare RAM, executable extension, new allocation, startup patch, or persistent speed flag is used. The existing callback entry pointer remains unchanged.

The unchanged 32-byte stack frame retains s0 at +0x10, s1 at +0x14, and RA at +0x18. The previously unused word +0x1C now saves caller s2. This does not overlap the outgoing argument words +0x00..+0x0C. Every callback initializes s2 to 16; allowing an extra update sets it to -1. Every exit restores s0, s1, s2, RA and SP. No state survives the return.

## Inner update and strict bound

Original visual-pointer and signed thread-count rereads are retained after every VM invocation. The loop still processes the current record at visual+4+16*ordinal, and does not assume a permanently fixed count. Original setup, the three update callees, conditional four palette calls, renderer, and final graphics call are preserved. Calls and memory stores are rescheduled only with MIPS-I branch and load delay handling.

At the inner-update endpoint, an extra update requires all of:

1. Exactly 16 VM records were processed in this pass, and the local token is still 16.
2. The original signal field is zero.
3. R1 is held (game mask 0x0008).
4. START/circle are absent from held and pressed masks (0x0820).
5. Thread15's argument pointer equals the established opening normal-input state, 0x8016B928.

The extra path changes s2 to -1 before reentering the update. The ordinal s0 cannot be -1, so a third update is impossible. A negative-control mutation that removes this bound is detected by the executable host test's instruction limit.

The PC whitelist is evaluated after the update, when the opening's initial one-tick wait has advanced to the normal input state. START/circle move that existing record to the skip tail; the whitelist then stays false throughout the original 64-update termination sequence. Signal writes are never cleared by an added update while nonzero. The active-record condition rejects the identified stale-PC case where a later script initializes fewer than sixteen records.

The whitelist and scope remain fixed-revision/opening-specific. All other scripts, inputs, hardware, and emulators are not covered by the runtime acceptance.

## Safe compaction

- Absolute global 0x8013C060 is accessed as gp+0x370. Startup and every observed callback entry/return establish gp=0x8013BCF0.
- Palette destination offsets remain exactly 12,12,20,20, represented by the constant 0x14140C0C and consumed bytewise. The palette source advances 24 bytes per call as before.
- The VM-loop branch delay computes the next record address but does not store it unless another iteration runs. Pointer/count reloads remain dynamic.
- The immediate used to construct 0x8016B928 is sign-extended: LUI 0x8017 followed by ADDIU -0x46D8. Treating B928 as an unsigned low offset would be incorrect.

## Installation versus observation

Snapshot testing has a single paused installation phase in fixture_loader.lua. It verifies the complete original callback, fixed code gates and original scenario window before writing. Only changed bytes in the callback plus the existing six scenario table bytes may differ. The six redirects preserve the existing return/polling and cleanup paths; common voice handlers and BGM resources are untouched.

observe.lua reads game state and CPU registers, records actual update entries and callback returns, and supplies scheduled controller stimuli. It never writes PC or any CPU register. Its expected-extra field is a comparison oracle only; observed entry counts establish whether native code actually repeated. No debugger speed state drives the game.

A fresh-boot test must load the same-size patched EXE and scenario from a copied disc and use a separate read-only observer without calling the installer. It is a separate acceptance stage.

## Early rejected trials

native-natural-v1 stopped before installation because a Python name collision enlarged the expected scene window; the original-scene gate rejected it. native-natural-v2 installed the then-candidate bytes but stopped at the first callback before executing native instructions because Redux names register 30 s8 rather than fp. Both runs and exact source snapshots are retained privately, have nonzero status, and do not count as acceptance. The earlier PC-only candidate was superseded after a stale inactive-thread record was identified. Only the current guarded native hash is accepted.
