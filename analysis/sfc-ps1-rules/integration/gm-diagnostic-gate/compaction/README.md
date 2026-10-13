# Bounded builder/tail compaction result

Private design artifact, 2026-10-13. No original bytes/listing are copied here.

## Result

Nine local replacements reclaim **244 bytes**: prefix **232 bytes** and tail
**12 bytes**. The original 1652-byte function would retain 1408 bytes before
adding a guard, adapter, or new arithmetic. This is a measured candidate, not an
upper bound on all possible compactions, and not proof that a complete candidate
fits. The original 312-byte arithmetic is untouched by this work.

| Self-authored replacement | Original span | Original bytes | New bytes | Saved |
|---|---:|---:|---:|---:|
| Linked selection | 8007B5DC..8007B608 | 44 | 36 | 8 |
| Attacker pilot load scheduling | 8007B644..8007B680 | 60 | 52 | 8 |
| Defender pilot load scheduling | 8007B680..8007B6BC | 60 | 52 | 8 |
| Unit-selection join | 8007B6D4..8007B708 | 52 | 36 | 16 |
| Tile default first | 8007B76C..8007B794 | 40 | 32 | 8 |
| Shared terrain adaptation | 8007B7AC..8007B938 | 396 | 212 | 184 |
| Tail flag-bit test | 8007BB2C..8007BB44 | 24 | 20 | 4 |
| Tail clamp-copy removal | 8007BBC0..8007BBCC | 12 | 8 | 4 |
| Epilogue return delay slot | 8007BC00..8007BC0C | 12 | 8 | 4 |

`replacements.py` provides `REPLACEMENTS`. Each object exposes `start`, `end`,
`nodes`, `size`, and `saving`. Call `block.assemble(new_pc, original_targets)` to
obtain self-authored 32-bit words and explicit control-target relocation records.
String targets are block-local labels; integer targets are original PCs whose
mapping the overall candidate must supply. Missing mappings fail closed.

All replacement ends except the returning epilogue require ordinary fallthrough
to the relocated original end. A whole-function audit must verify all original
branches and entries before deleting interior addresses. Merely concatenating these blocks
without a global relocation map is not a valid patch.

## Semantic preservation

### Linked selection

Initialize `s5` with unlinked `a0`, retain the same conditional table lookup,
and join before the common `a2 = fp & 255`. The same byte store happens in the
branch delay slot. Every register and every memory access has the same outcome.
The linked byte load is separated from any consumer by the common mask and
following original instructions. This saves two instructions, not one.

### Pilot preparation, twice

Keep ordered reads of the unit table pointer, unit ID byte, pilot table pointer,
and pilot ID byte. Prepare the pilot-table high constant during the unit-pointer
load delay. Perform `30 * unit_id` in `a1`, which is overwritten by the final
pilot-ID byte load before the call. At each helper entry, `a0`, `a1`, `v0`, `v1`
and all other non-link GPRs match the original. The first block preserves `s0`;
the second retains the original `s0 = unit_pointer` update. No value is assumed
to survive a helper call.

Each `lbu a1` is followed by `jal` and its independent `addiu a0` delay slot.
The load is visible before the helper starts. Both helper targets remain
800B3E90 and their order is unchanged.

### Unit-selection join

Select an offset, then read and add the common unit-table base once. The selected
offset is `s2 << 4` when the low two flag bits equal 1, otherwise `s1`. The same
table pointer is read exactly once. `v1` and `a0` match at the end. `v0` can differ
on the non-1 path, but its next original operation at 8007B708 is `lw v0`; the
intervening load-delay instruction at 8007B70C reads neither old `v0` nor this
temporary value. Therefore the difference is killed before use, including before
any helper boundary. The independent `lui a0` fills the table-load delay.

### Tile default first

Set `s7 = 100` before testing the original masked terrain condition, then perform
the same conditional table byte read. Avoid the jump over a trailing default.
All registers agree after the following original `lui v0` at 8007B794, which also
serves as the final `lbu s7` load-delay separator. The original preceding
`lbu s1` has an independent `addiu s7` as its new first successor.

### Shared terrain adaptation

The branch-level contract is:

- Unit kind 2 or 3: grade 0, without a map/helper/weapon read.
- Kind 0 or 1: read the map byte once; inspect its low nibble.
- Nibble 7, 8, or 9: read the weapon byte and use bits 6..7.
- Other nibble, kind 0: read the weapon halfword and use bits 4..5.
- Other nibble, kind 1: perform the same 800697BC call, read the same returned
  table byte, then use bits 2..3 of the weapon halfword if bit 6 is set, otherwise
  bits 0..1 of the weapon byte.

Unsigned `((nibble - 7) & 0xffffffff) < 3` is equivalent to the original
three-bit membership expression on every input byte. A selected shift of
0/2/4/6 determines the same load width with `(shift + 2) & 4`: halfword only for
2 or 4, byte only for 0 or 6. The load address stays
`sp + 20 * (s4 & 255) + 0x48`. Thus read widths, addresses, order, and values are
retained; the compaction does not rely on ignoring an extra high-byte read.

Grade 0..3 maps to 0/40/70/100 through zero-special-case and `30 * grade + 10`.
At the outgoing boundary:

- `s0` is exactly 0, 40, 70, or 100.
- `v1` is the original grade 0..3.
- `v0` is exactly 1 for grades 0, 1, 2 and 3 for grade 3, matching the original
  branch sequence rather than treating it as an arbitrary dead scratch value.
- `a0 = sp + 0x10`.
- All other non-link registers match, including arbitrary outputs of the optional
  helper. No new temporary register is introduced across the helper.

At the optional helper entry, `s0 = 0`, `v0 = 0`, `v1 = s4 & 255`,
`a0 = [80050E00]`, `a1 = 3`, and every other non-link register equals the original.
The helper condition and position among all original helper calls are unchanged.
The slot mask is repeated after the helper because its outputs are opaque.

All branch slots are occupied by ordinary non-control instructions or nops.
All data-load consumers retain an intervening instruction. No HI/LO instruction
is inserted, removed, or reordered, so helper-provided HI/LO state is retained.

### Tail and return

- Replace bit-extract-and-mask with a single `0x200` mask before a zero test. On
  the zero branch `v0` is equal. On the nonzero branch the temporary value is 512
  rather than 1, but original 8007BB44 immediately loads `v0`, and original
  8007BB48 is a nop before its first use. This is the second explicit dead-value
  discharge; no helper/caller observes that temporary.
- Compare against the already-loaded 65000 in `v0` directly, eliminating a copy
  into `v1`. Final `v0` and `v1` are identical.
- Move the existing stack restoration into `jr ra`'s delay slot and remove its
  nop. The preceding `lw s0` uses the independent `jr ra` as its load-delay
  separator. The returned stack pointer and restored registers are identical.

No stack slot is repurposed. No additional persistent RAM, table, scratch frame,
helper, memory store, or external function inspection is introduced.

## Validation and limits

`test_compaction.py` has 10 scalar/static tests plus one explicit private-input
identity check, all passing in normal and optimized Python with inputs supplied:

- 524,288 terrain low-byte combinations.
- 262,144 full-u16 weapon-field comparisons with original read-width selection.
- 65,536 full helper-byte combinations.
- Membership, slot/pilot scaling, flag-bit, clamp, encoding, relocation,
  branch/load-delay, no-HI/LO, and no-extra-store checks.

`differential.py` performs bounded host comparison of 4,096 synthetic cases per
local block, **36,864 cases total**. It reads the SHA-pinned original function
from the explicitly supplied private EXE, without copying original words to a
deliverable. A raw listing is not a required input. The test is a small Python
interpreter, not native/game CPU execution. It never runs or modifies an EXE or
medium. Opaque helpers may change every
GPR except zero/sp/ra, HI/LO, and synthetic memory, using equal host outputs for
equal non-link input state. The checks include 9,018 helper calls, ordered
read/write traces (address, width, value), live final registers, pending loads,
and HI/LO. All pass in normal and optimized Python.

Relocated `ra` values are excluded from direct equality. Preserving helper return
control is the normal relocation contract; this work does not prove equivalence
for a helper that semantically inspects the numeric return-PC literal. The two
temporary `v0` differences are discharged above. No other final GPR difference
is accepted. The tile block includes the following original constant load to
settle its final pending byte load; the epilogue tests an incoming delayed `s0`
load explicitly.

These are local scalar and synthetic-host checks. They are not a complete
symbolic proof, do not preserve cycle timing or interrupt observation, and do
not establish a global CFG/entry audit, whole-candidate relocation safety,
exception-unwind equivalence, or native execution success. The integrated
candidate still requires those gates. Unknown ordinary callers receive no narrower
input predicate from these compactions; no GM-only profile assumption is used.

Excluded idea: replace tail slot recomputation by `s3 + 0x3e`. It could save more
bytes only after establishing a cross-helper `s3` relationship. This work does
not assume that relationship or count those bytes.

## Whole-function bounded host integration

`whole_function_test.py` additionally compares the entire nominated damage
function against the integrated diagnostic candidate, from prologue to return.
There are **287 passing synthetic cases**, 2 selecting SFC and 285 retaining the
original arithmetic. Coverage includes all five known caller returns, an unknown
caller, both supported directions, unsupported directions/slots, wrong result
pointers, rejected result flags, and 256 varied fallback arithmetic fixtures.
The representative results are PS1 336 versus diagnostic 325, and PS1 326 versus
diagnostic 357. Fallback return values remain equal.

Compared items are helper order and declared argument tuples; all pre-guard GPRs
except relocated ra; prefix memory reads; all function and opaque-helper stores;
restoration of callee-saved registers, original stack pointer, and caller return
PC; selected arithmetic path; and final return value. Original fallback and tail
instructions have no direct reads or writes of a2/a3, independently checked from
the pinned source words.

The whole-function fixture explicitly assumes the helpers' callee-saved ABI and
declared argument signatures. Their outputs and side effects are synthetic;
their bodies are never inspected or run. The tail uses an explicit neutral zero
helper-result fixture. This does not establish observer wiring, arbitrary-state
profile safety, native helper equivalence, HP/EN/ammo commits, or game success.

## Explicit input setup and missing-input behavior

Set `PHASE65_PRIVATE` to the private input root containing
`inputs/ps1-original.exe`. The EXE SHA-256 is verified before any original words
are used. There is no workspace-parent fallback and no raw-listing dependency.
The integrated generator may also use the separately configured `PHASE65_REPO`
for its other tests; this compaction/whole-function suite does not need repository
data to synthesize its helper fixtures.

Without the private input, scalar/static tests still run but the source-identity
test is explicitly skipped, with separate passed/skipped counts in the report.
The differential and whole-function scripts report zero executed cases and
`skipped_missing_private_input`, replace their result JSON accordingly, and exit
with status 2. A missing source is never counted as successful source comparison.

## Files

- `replacements.py`: self-authored replacement generation API.
- `test_compaction.py`, `validation.json`: scalar/static checks and source hash.
- `differential.py`, `differential-validation.json`: bounded synthetic host checks.
- `whole_function_test.py`, `whole-function-validation.json`: integrated function
  comparisons with explicit opaque-helper contracts.
- `source_input.py`: explicit environment input resolution and EXE identity pin.
- This README: semantic contracts and explicit proof limits.
