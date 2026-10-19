# Original Start-route branch correction

Private authored source evidence. No new license grant. Original inputs and the
frozen v1/v2 implementations remain unchanged. No game or saved state is run.

## Confirmed finite equivalence

At script 80012779, original 85/08 dispatches through 80089098 and table
801225E8 to 80089728. The leaf reads the unsigned byte at 8013C048 and returns
5001 OR (byte << 1). It does not change the operand or write memory. The primary
wrapper writes only its saved return address on the native stack and restores
that stack. This is checked for all 256 input byte values with synthetic RAM.

The original class-5 main continuation is executed for all eight table entries:
values 0, 1, 3, 4, 5, 6 and 7 select the same 80012790 return command; value 2
selects 8001278B and its separate helper. The exact operand/opcode/wait-counter
stores and the complete RAM difference are checked. Values above 7 are not
accepted merely because the leaf can compute a return code: the finite table
contract does not cover their indexing.

The v2 Gate unnecessarily requires byte zero. The proposed v3 contract accepts
only the seven equivalent entries, retains the existing sampled value in
View.menu, verifies the exact original raw return and unchanged operand, then
expects 12790. Value 2 and out-of-range values remain unsupported. There is no
new read, guessed value, substituted original command, actor mutation or RNG use.

## Whole-route failure triage scope

The existing 42 original command/continuation cases were rerun successfully.
Start means the original 51/02 mapper really returned the mapped Start branch.
Remaining silent invalidation paths are lifecycle/snapshot change, a different
response, an unexpected command, another menu choice, the action-kind branch,
the event-condition branch, and menu cancellation. Original after-handler raw,
operand, source, stack or snapshot rejection instead returns an error directly.
Thus a recognized handler's direct snapshot store alone does not explain a
later discard; a snapshot explanation would require a change between callbacks.

The observed run004 discard has no recorded component reason. The static
correction is real, but these tests do not establish that it caused that run.
They do not establish scheduler-wide snapshot immutability, all helper effects,
a completed native battle, or authority for another encounter. The proposed
fixed failure classification is separate from these source tests.

## Reproduction

Run `python3 -B public/sfc-ordinary-saber-start-source-v3/test_source.py` and the
same command with `-O`. Three tests pass in each mode: all-byte leaf, all-byte
primary/subdispatch, and all-eight-entry main continuation. Only pinned original
code and authored synthetic RAM are inputs. Source hashes identify the proof;
no original code bytes, seed, card payload, captured RAM or images are included.
