# Offline ordinary-dispatch contract audit, revision 3

The 199 finite candidate nodes are evaluated through the original primary and
subdispatcher instructions. Their returning raw values and VM operand changes
are then checked through the original main dispatcher. There are 254 supported
main-continuation cases and 2,107 assertions. No guest executes and no save,
card, seed or live memory is read. This audit grants no battle capability.

## Defects found in the frozen predecessors

- Both 51/01 input nodes, 117E0 and 11B42, legitimately return zero while no
  input is ready. Revision 2 rejected this ordinary waiting state.
- 60/06 at 11CDD and 11CDF also returns zero or 6001. Checking selected final
  constant-return sites was insufficient to establish its complete contract.
- Earlier revision 1 had operand/raw pairs which happened to compute the same
  next script. Those compensating mistakes are retained in history, not used
  as this audit's oracle.

The new recognizer revision consumes the independently evaluated operand
changes in its C++ synthetic tests. The original instruction evaluator does
not read the recognizer's expected raw values to execute a callee. Frozen
expectations are compared only after execution.

## Method and limits

`source_model.py` is a bounded integer abstract evaluator, not an emulator or
whole-game safety proof. It executes original control instructions, delay
slots, direct calls selected for this audit, and finite indirect subdispatch.
Sets merge conservatively; unknown values remain unknown. The first-menu
19-entry callback loop retains its concrete counter to avoid an unbounded
abstract table cursor. Unknown call results are clobbered and calls are listed
as opaque dependencies. Their general memory side effects and rendering
termination are not established here. The existing candidate checks of actor,
stack, selection and lifetime remain necessary at real before/after returns.

Register/load and comparison provenance are carried in abstract state rather
than inferred by looking backwards across control edges. A source break path
is recorded separately and cannot count as a successful return. Potential
load-delay use hazards are rejected; none remains on the reviewed successful
source paths. Arithmetic overflow/trap, HI/LO and device behavior are outside
this model's complete-machine claims. Invalid/unknown control or an empty
return set cannot be reported as resolved.

The 17 synthetic evaluator tests cover branch decisions before their delay
slot, delay-slot return assignments, jalr target capture, destructive slti,
boolean overwrites in branch delay slots, load-delay rejection, memory alias
invalidation, signed byte reads, break paths and unresolved loops. Tests pass
with normal Python and `-O`.

The return main path separately establishes:

- zero: same command/operand, yield;
- 5: signed 16-bit relative branch and immediate dispatch;
- 6: unsigned low-12-bit advance, fetch, immediate dispatch;
- D: unsigned low-12-bit advance, fetch, yield;
- 8: current pointer fetch and yield;
- F: current pointer fetch and immediate dispatch.

Consequently DFFF is not a negative-one waiting result. The BF/0A instruction
which materializes FFFFDFFF is a flag mask; the actual return is 6002.

The existing copied main-VM scope at 8015DD00 is authenticated against the
244-byte BOOT carrier at file offset 12CBCC. It is included in the main protocol
execution. Its special title/cache branches are not taken by these script
positions. Revision 3 adds the corresponding current-memory pin, plus the
60/76/7B dispatcher tables, to the functional candidate's source checks.

`evaluation.json` records all successful callee return alternatives, including
unsupported logical choices. `main-evaluation.json` covers the finite choices
the candidate can continue; other logical branches revoke it before any
battle capability is granted. Returns use synthetic known stack entries, not
saved game state; the recognizer still checks real call/return lineage.

Run `python3 -B test_model.py`, `python3 -B -O test_model.py`, and
`python3 -B verify_all.py`. The latter re-evaluates the authenticated sources
and compares both retained reports exactly. No source bytes are extracted.
New files are private authored prototype work with no new license grant.
