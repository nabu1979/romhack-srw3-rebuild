# PS1 semantic-tape recovery: bounded static findings

2026-10-19. Read-only inspection of the current private UI BIN/BOOT, generated
C, and repository revision `46a4de17cc1400cca7d75da91dd0191d1cf69164`.
No game execution, save loading, new runtime observation, guest-value logger,
build, original-file modification, or GitHub write. This report contains no
game byte arrays or generated game C. The directory name `public` does not
publish this file or grant any new license.

## 1. Exact original inputs are recoverable

Input BIN: `input/disc/SRW3_UI_20261013.bin` under the recovery root.
Its ISO directory supplies the extents below. Logical sector size is 2048;
each raw sector is 2352 bytes, with the user payload beginning at byte 24.
For logical file offset `x`, read raw file offset
`(file_lba + floor(x/2048))*2352 + 24 + (x mod 2048)`, splitting reads at
logical-sector boundaries. Do not read across raw ECC/subchannel gaps.

### F_BEFF.BIN;1

- ISO LBA: 215523
- Logical file length: 1339597
- SHA-256: `20a271a798875cf37bbd4b16632e6bd2f41c52c95aa5624c1d2b16b06333ca8f`
- Selected entry address: `4*id`
- Selected resource start: `4*id + LE32(file[4*id:4*id+4])`
- There is **no additional +4** in that formula.

| Resource | Table word | Resource file span | Length | SHA-256 |
|---|---|---|---:|---|
|154|0x6A396|[0x6A5FE,0x6AFA8)|2474|8a011d725dac5a47be74b9f4803f0b0ec6c68a89a9415a4107c400e6cbeec2c3|
|57|0x23B24|[0x23C08,0x2483F)|3127|0988d18067611ebb6cd6147091b558dac285511e8c8c3158a837ae6be511d546|

Both full-resource hashes match the old source-authenticated identities in
`visual-skip-semantic-palette-v1/prepare_runtime.py` and the palette review.
The resources are directly readable; these selected spans need no LZ decode.

| Resource | Main within resource | Capacity | Loaded main address | Main SHA-256 |
|---|---|---:|---|---|
|154|[0x2E,0x146)|280|0x801606DA|893f33c9d08a91ef445107ca5be1b578a4f8ca88ccd9aebb3ef0c151f05a4b25|
|57|[0x2E,0x170)|322|0x801636DA|48bf3b463ff1180414407f905f4a8e6bfe03ef4f08bff0c4ac3acc1b685ecfde|

The loaded bases 0x801606AC/0x801636AC and capacities are old adapter contract
values. Matching a disc input does not prove that a future runtime occurrence
loaded it at that address. Keep the live whole-asset equality gate.

### BTLTSR.BIN;1: common tasks

- ISO LBA: 156878
- Logical length: 78661
- Archive SHA-256: `3252dd5bed62fb9b1a325786e9abdfe976e7b97d53463efe37dcdaeea75dac0b`
- Relative table index 14 resolves to file offset 0x1143D.
- The span [0x1143D,0x13345), length 7944, reaches this file's end.
- Span SHA-256: `f5066750f86cc8afe3dc60404aa8b24f1b44b4ec05c84266313bb560a4705802`
- Old loaded base: 0x8015E6AC.

This matches the exact old common-task hash. The BTLTSR index is not a sorted
nonoverlapping extent list: indices 13 and 15 resolve inside this common span.
Do not infer a general resource size from the next index. The fixed length/hash
above, not a monotonic-table assumption, authenticates this extraction.

## 2. Recoverable original main structure

Both mains begin at resource+0x2E with original 70/0E counts 1/1, followed by
70/0C, 70/0B and VM69. Both end with original helper9 followed by VM08.
The following original helper sites can be recovered directly from the
authenticated main images; they are resource-relative opcode positions.

| Helper | Resource154 | Resource57 |
|---|---|---|
|1|0x66|0x8E|
|12|0x6C|0x94|
|2|0xA6|0xD0|
|6|0xBF|0xED|
|13|0x10E|0x15B|
|10|0x11F|0x156|
|9|0x142|0x16C|

The 70/12 subhandler is 0x800D7108, and original helper calls are three bytes.
The terminal VM08 lies at 0x145/0x16F. These are source landmarks, not an
authorization to remove the intervening program.

Other main commands include camera/setup operations, 7C/00, task starts
76/02..07, waits/signals 69/6A/6B, branches, and delays. A simple scan for a
byte resembling an opcode is not a complete VM decoder. For example, the
resource57 70/2C command at 0xF4 consumes six bytes on its nonbranch form;
the following apparent 73/01 bytes are operands, not an independent command.
Original branch-return classes must be interpreted with their VM semantics.

Source handler evidence in generated shard159 and BOOT tables:

- 70/0E -> D700C returns operand length 3 (four-byte command).
- 70/0C -> D6EE8 returns operand length 2.
- 70/0B -> D6D20 returns operand length 6.
- 70/14 and 70/15 -> D71DC/D7218 return operand length 4.
- 70/2C -> D8340 has multiple branch-return forms and a length-5 normal form.

## 3. Exact palette-copy transformation is recoverable

The old preparation script supplies these original palette bodies to its
assembler. The original asset bodies themselves remain untouched.

| Resource | Palette body | Original length | First E1 | F8 | Loop count |
|---|---|---:|---|---|---:|
|154|[0x43B,0x459)|30|0x444|0x454|16|
|57|[0x914,0x940)|44|0x91D|0x93B|8|

Each body begins with original E0 and ends with FF. Its loop executes exactly
32 ordered E1 operations (two sites times16, or four sites times8). The old
assembler expanded the final FF into the private
signal31 acknowledgment followed by original retirement: F5/9F/FF. All
earlier body bytes are retained by the baseline tape.

Current BIN read-only body hashes:

- 154: `746fca76a58d6db3bbabbf0ddffc6c2efcd26edae41c6f221b820a092a57c488`
- 57: `5be2bea0539e2bbb0c400c6d0b6e86e7c2e98d5bb6528de6055e46a4fbb1172c`

The optional four-pass transform is exactly two bytes in each **copy**:

- body[8]: 02 -> 03
- body[24] for154, or body[38] for57: 01 -> EC

The copied body length and F8 offsets stay unchanged. This is the independently
reviewed 19/11 -> 4/4 pass transform. Zero delay is not equivalent: literal00
wraps to255. Four complete task walks preserve the retained F00E terminal
source4/flag-clear/F6 state, not just its final palette write.

This is enough to reconstruct the private palette-copy operation. It is not
enough to choose its new main offset, enqueue relative operand, or task layout.

## 4. What the saved reports actually specify for a shortened tape

The following finite dependency constraints are explicit in surviving sources:

1. Preserve original prefix and 70/0E counts; retain original VM/CPS pushes,
   returns, scheduling, device progression, and the source-closed task graph.
2. An added publisher uses task ID8 with relation flag clear and signal31.
   Original task execution, acknowledgment and retirement remain mandatory.
3. Helper2 is invoked unconditionally after the E7 publisher acknowledgment
   on each side. Helper2 itself waits for attacker FF, performs F015 fade
   and signal0 synchronization, then original 70/13 and 70/01.
4. Preserve the post-helper2 70/0C F0 camera command before helper6.
5. Helper6 retains its VM0A delay1, F016 fade/signal0 sequence and recipient
   text start. Its return precedes palette enqueue. Signal2 is then set.
6. The palette and publishers use signal31; no later admitted writer sets
   signal0. Palette completion must precede cleanup of the retained intro.
7. Preserve helper13's side-specific position, final E6 publication, the
   original HP/EN consumers and all six original FD operations in their
   bank-phase order. The saved reports do not supply all their payloads.
8. The trailer is 70/3B, 70/1D FF, 61/09, then helper9 and the original return.
   Do not remove the pre-61/09 FF as a duplicate: it closes the last producer.
9. Helper9 retires original task ranges 0..0, 2..3 and 8..63. Original second
   resource loading and 70/0F cleanup remain outside this replacement's work.

The original task extended-opcode table maps FA/D7 to6450C (recipient EN),
FA/E6 to64578 (HP) and FA/E7 to64694 (attacker EN). This correspondence does
not specify the missing publisher tapes' complete bytecode or FD operands.

Old reported layout constraints:

- Used extents, including inline tasks: 193/280 and 234/322 bytes.
- First main_end:130, yielding original helper9 return0x8016075B.
- `task_offsets[1]` identifies each copied palette task.
- Second-main seam remains operand0x801636DB.
- Restoration remains at original operand0x80018461 before70/0F.

These counts and landmarks do not uniquely determine an assembler output.

## 5. Missing information and stopping boundary

The old `tape.py` SHA-256 is
`9019f77ddf88ba3cb906054522902718ce24585b47b4c4447a9c880f0dc324d1`.
The old full private expected-data header SHA-256 is
`c76cbaa30b533067001111b1675a1de6d1968d8d08bd677bb8ca0ab56bdf0615`.
Neither authentic artifact is present in the supplied recovery inputs. The
synthetic adapter-fixture header is not a replacement.

Still missing for exact historical reconstruction:

- Complete new main command order and exact source-prefix cutoff.
- Full publisher task bytecode, all six selected FD operands and ordering.
- All task/enqueue offsets and relative-address relocation rules.
- Second main_end and all inserted-task capacity/layout constraints.
- The original asset/header builder's immutable-region/extraction manifest.
- The missing publication-writer/in-place scheduler/terminal-field reviews
  that close the finite retained and omitted call graphs.

Therefore the three original resources and two original mains are exactly
recoverable, and the palette-copy transformation is exactly specified. The
historical shortened main images are **not** uniquely reconstructable from
these surviving constraints. A newly authored tape must be labeled a new
candidate with its own byte-layout, dependency proof and acceptance tests;
it must not inherit the old header hash, native timing or validation claims.

No runtime-ready tape, declaration of all-branch coverage, or implementation
is delivered by this static recovery.

## Sources

Repository paths at the pinned revision:

- `analysis/linux-native/visual-skip-semantic-runtime-v1/README.md`
- `analysis/linux-native/visual-skip-semantic-runtime-v1/semantic_runtime.cpp`
- `analysis/linux-native/visual-skip-semantic-runtime-v1/task-relation-source-review.md`
- `analysis/linux-native/visual-skip-semantic-palette-v1/prepare_runtime.py`
- `analysis/linux-native/visual-skip-semantic-palette-v1/test_palette.py`
- `analysis/linux-native/visual-skip-semantic-residual-v1/palette-delay-review.md`
- `analysis/linux-native/visual-skip-semantic-residual-v1/intro-barrier-review.md`
- `analysis/linux-native/visual-skip-hp-context-source-v1/README.md`
- `analysis/linux-native/visual-skip-hp-drain-design-v1/audit.md`

Private source inputs: the current BIN, UI BOOT and existing generated shards
122/123/159/161. No private asset bytes are embedded in this report.
