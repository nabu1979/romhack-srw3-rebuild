# Run015 finite original E7 return correction

## Observed failure and bounded conclusion

The preserved run015 audit confirms one accepted Square and one confirmed input,
then `calculation=0`, `branch_accept=0`, `sequence_reject=1`, and the first
`token_failure=return_stack`. Source rejection stayed at nine before and after
the input. The later save is an intermediate animation state, not completed map
return. The shared audit row cannot locate the failed opcode because confirmation
alone is not an audit trigger.

Static inspection proves one applicable v2 contract error: the loaded scenario
uses E7/03 to return from the exact E8/FFF5 frame. v2 recognizes only 08 as a pop,
so this original E7/03 necessarily rejects while tracked. The later slot10
contains the distinct E7 resume publication and cleared popped slot. This is
strong corroboration, not a snapshot of the first failed notification. Actual
first-failure causality remains for the next runtime comparison to establish.

## Original source evidence

- Original BOOT SHA256 is pinned by make_source_pins.py.
- Existing scenario entry is 80192844; instruction at 80192862 is E7/03.
- Opcode E7 dispatches to 800C1F00; entry [80122CA8] of table 80122C9C
  is 800C21A4. Both retained slot06 and slot10 have this original entry.
- private/project/generated/SLPS_025.30_full_151.c has dispatcher 800C1F00
  near line 28108 and handler 800C21A4 near line 29890.
- 800C21BC reads the live operand. 21C0 decrements the VM depth.
  21C4 stores the old operand at 80156488. 21D0 reads the popped return.
  21D8 clears the popped slot. 21E4 stores the decreased depth. 21F4
  restores the return operand. 21FC returns F000.
- The exact earlier E8/FFF5 at operand 80017010 pushes return 80017012
  and publishes captured [80156488] unchanged. Its tail adds no offset.
- For the observed player route this is depth 3 to 2, operand 80017012,
  stack[2]=0, and [80156488]=80192863. Slot10 retains the last two values.

## v3 implementation contract

The original game still executes every prelude instruction. No script, stack,
CPU register, result, or persistent setting is written by this bridge.

The already recognized E8/FFF5 normal return creates a host-only marker for its
new stack slot. The marker is created only while the confirmed request is pending,
after full normal native SP/RA/callee-saved/opcode/occurrence checks and the exact
E8 depth, return-slot, F000 and captured-target checks pass.

E7/03 can pop only this owned top slot, with return slot 80017012 and the original
E7 dispatcher/subhandler. Its normal return must have depth minus one, the captured
return operand, F000, zero in the popped slot, old E7 operand at 80156488, and all
surviving stack words unchanged. Existing base prefix/epoch/root/native pairing
requirements continue. An ordinary 08 pop also consumes the marker; cancellation,
root/epoch reset and authenticated battle exit clear every marker.

The four-byte entry 80122CA8 is added to the immutable table pins. The E7 native
handler was already inside the immutable native code envelope. The script body
at the external scenario address remains explicitly unproven provenance. No
external script range is relabelled pinned and no new generic E7/E8 variants are
admitted. The fixed calc/branch owner must still be reacquired after the prelude.

The first stack-failure audit is split into fixed reason names only: base depth,
base prefix, push depth, push slot, F000 value, E8 target, pop depth, pop operand,
popped-slot clear, E7 resume publication, preserved prefix, or unexplained depth.
It retains the first accepted-token failure. No values, PC, or new sites are logged.

## Tests and qualification limit

The old finite-E8 positive test used a synthetic 08 return, missing the actual
E7/03 behavior. v3 includes E8/E7 then fixed calc, branch, original commit and
outer exit, plus negative tests for each E7 effect and missing owned-E8 receipt.
It checks the additional table pin against static original BOOT input.

The generated hooks, four C ABI functions, source checker behavior, input-v2
rearm contract, and branch pure API are unchanged. Enemy slot07's external outer
caller prefix is still unsupported. Its proposed opaque-identity proof split is
intentionally deferred until the player runtime comparison advances.

No game execution or GitHub write was performed in producing this package.
