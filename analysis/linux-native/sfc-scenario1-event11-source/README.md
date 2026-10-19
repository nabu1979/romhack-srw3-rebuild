# Scene 1 event 11: bounded non-dialogue return

Private authored static verification; no new license grant.

The UI disc scene-file table's index 1 occupies offsets 0x23BC..0x4E3C,
10880 bytes, SHA-256
2b816a321e8b20a5a2bd9d6a74d3c4b0ac62f6a140e4a42e6a65641c48d84ece.
At loaded base 8019141C, event 11 is 80192844. Scene index is progress+12;
the separately used low nibble 9 in another mode byte is not this index.
The old scene9 proof remains conditional and does not establish this scene.

E8/FF0B selects event 11, and E8/FFF5 pushes 80017012 and clears flag bits F00.
The admitted no-dialogue path consists of:

- 80192844 EB/01 compares the selected pilot pair 164,153; after return 6005,
  operand remains 80192845 and flag 100 must be set.
- 8019284A F0 returns 6002 with operand 8019284C and unchanged flags.
- 8019284E EB/01 compares 153,164; same contract, operand 8019284F.
- 80192854 F0 returns 6002 with operand 80192856.
- 80192858 EB/01 compares 169,181; same contract, operand 80192859.
- 8019285E F0 returns 6002 with operand 80192860.
- 80192862 E7/03 saves continuation 80192863, pops/clears the original return
  stack, and returns F000 with operand 80017012.

The ordinary dispatch low-length step advances from EB operand by five and
from F0's updated operand by two. No alternate dialogue branch is admitted.
If a comparison clears flag 100, the corresponding F0 instead transfers to
80192864, 80192864 or 801928AD, with return F000. Those are different paths.

Three tests pass in normal and optimized Python. Original MIPS handlers and
helpers execute over synthetic RAM: selector, stack push, three comparisons,
three non-dialogue branches, and final yield, with four initial stack depths.
A separate test checks all three alternate branch destinations. The synthetic
roster is intentionally absent from the comparisons; this is not a claim that
a live roster or its alias flags can be inferred from two participating pilots.
Runtime consumers must verify each actual original after-result, operand,
flag, scene identity and causal stage, rejecting any other path. They must not
replace the original comparisons with a guessed pilot match result.

Relevant original code spans used by tests are declared as SPANS in
 test_source.py. The whole BOOT and scene source are authenticated; no original
game bytes, generated game code, live capture or save data are included here.
This is static proof for an integration contract, not native battle acceptance.
