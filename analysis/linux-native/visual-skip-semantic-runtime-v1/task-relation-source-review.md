# Fixed-entry task relation correction

2026-10-18. Static source review of the existing BOOT and generated C, with a
read-only review of the authored tasks-v2 guard. No guest execution, capture,
logging, original-code edit, or saved-state-derived acceptance constant.

## Result

The v1 rejection is based on an incorrect source invariant: the three original
pre-entry starts can legitimately set record flag `8`. Their parents are
**ID5 -> 1, ID6 -> 1, ID7 -> 4**. Both manual roots 1 and 4 must have flag 8
clear, so these relations terminate after one hop. A blanket exception for
out-of-range relation bytes is neither needed nor supported.

The reviewed tasks-v2 diff implements this bounded correction and preserves the
other task, pending-start, secondary-stream and pool checks. The actual refusal
label alone does not identify which live record caused the earlier failure.
This review establishes source semantics and the narrow gate, not successful
admission of a particular runtime entry or acceleration.

## 1. Original command operands are not pending-entry flags

The fixed BOOT starts are:

| BOOT address | Command | Task | Root | Raw flags | Installed parent | Effective pending flags |
|---|---|---:|---|---|---:|---|
| 80018437 | 76/05 | 5 | F017 | A013 | 1 | A053 or A153 |
| 80018443 | 76/05 | 6 | F008 | AE11 | 1 | AE51 or AF51 |
| 8001844F | 76/06 | 7 | F008 | AE11 | 4 | AE51 or AF51 |

The opcode-76 table resolves subcommands 05/06 to DD52C/DD624. Each handler
first ORs input flags with 0010, optionally XORs 0100 when the selected P bit 0
and bit 1 differ, then ORs 0040. DD594..DD5B4 and DD68C..DD6AC contain the mirror
comparison and toggle. Parent arguments are literal 1 at DD5DC and literal 4 at
DD6D4. 5F2B4 stores that argument to pending byte +3 at 5F2F4 and stores the
transformed halfword to pending +12 at 5F300.

The two exact mirror forms have identical relation ownership: the parent and
mask 0040 do not change. Admitting this bounded pair does not require guessing
which historical mirror branch ran from the current P. It also does not permit
other flag bits, a different root, delay, type, or parent.

Type-zero setup 5C288 copies pending +3 to record +26 at 5C320/5C328, installs
the primary, clears the secondary and calls 5F124 with pending flags.
5F190..5F1A0 replaces record mask 8 with `(input >> 3) & 8`, so input mask 0040
sets the relation flag. Nonzero-type setup preserves the existing relation and
flags; it does not give the later F000 start a new parent.

## 2. Relation consumers and retirement

* 5BE78 runs the task loop 5C578. Its primary-stream scheduling uses activation,
  pointers and delays, not relation byte +26.
* 5B570 follows +26 only while the current node has flag 8. Its initial test is
  5B5CC..5B5DC, indexed read is 5B5E8, and continuation test is 5B684..5B694.
* The ordinary renderer chain at 5C858, also present in the enclosing generated
  5CABC path, has the same pattern: flag test 5C858..5C868, relation read 5C87C,
  next-node test 5C918..5C928. A flag-clear parent ends the chain.
* Descendant retirement 5EF44 and its continuation pieces use a record's +26
  only when `flags & 9 == 9`. Otherwise they put FF into a temporary stack map.
  FE/FF traversal markers in that map do not establish an FF sentinel exception
  for a live task record's parent byte.
* F008 FA/43 at 6306C directly reads current-record +26 at 63074 even when flag
  8 is clear. It constructs the related-record pointer from that index. It may
  set flag 8 at 63174/63178 or 63284/63288 and clear it at 631E8/631F0. Its stores
  target only the current record's offsets 0, 4, 6 and 29; it never reparents.
  FA/7B at 63AEC also reads relation-derived presentation state and writes only
  current-record halfword +8. Thus the exact parent check must remain effective
  even while an occupied F008 has flag 8 clear.
* FE at 61BDC returns zero and clears secondary/delay/movement fields, preserving
  activation, flag 8 and +26. The task loop stores that zero return as primary
  at 5C5F4. Therefore terminal-active ID5 can retain parent 1 with primary zero.
* FF at 61C0C calls 5EF44, then 5EE90. The latter clears primary, secondary,
  activation, flag 8 and byte +26; the +26 zero store is 5EED4. A fully retired
  setup task is unoccupied and does not need its old parent identity.

## 3. Minimal current-entry gate and pending ownership

For all 64 records require a zero secondary word. Let occupied mean active bit
1 is set or primary +16 is nonzero. Permit flag 8 only on occupied IDs 5, 6 and
7. Require occupied IDs 5/6 to have +26 exactly 1 and occupied ID7 to have +26
exactly 4, regardless of flag 8. All other flag-8 records remain rejected,
including roots 1/4 and unoccupied setup records. Retain the original below-64
relation bound for other occupied records, with no new FF exception.

Retain the known F017/F008 continuation filters; only manual IDs 1/4 may be
occupied with primary zero outside those setup IDs. All other active/primary
records reject. Consequently every admitted parent edge goes from 5/6/7 to a
flag-clear manual root. There is no admitted chain, cycle, or ancestry leading
to the added private publisher ID8.

Only IDs 5/6/7 may be queued, with exact type zero, delay zero, source root,
parent and one of the effective flag halfwords in section 1. Duplicate IDs,
replacement of an occupied record and count mismatch still reject. A queued
setup cannot replace roots 1/4 or install an additional parent chain. Its
ordinary activation produces the same one-hop shape as an existing live setup.

## 4. Retained-flow preservation

This is the narrow retained route already described by the existing script,
entry-state, publication and audio-lifetime reviews. It is not a new arbitrary
script or whole-kernel proof. Under that finite route and its existing pointer,
callback and nonaliasing obligations:

* The retained F008 and F017 handlers above preserve their parent byte. F017's
  FA/D2 is read-only, FA/F6 writes display +8, and FE/FF are covered above.
* The retained 70/0B direct branch at D6DA4..D6DFC chooses manual record 1/4 and
  changes display flag 2. Its later type-one F000 start preserves root relation
  fields. The known F000 FA/42, delay, F9, F5 and FE closure does not establish
  a relation edge from either root.
* 70/3E at D8A1C supplies 5F124 with A031/A131 for root 1 and A211/A311 for root
  4, all with mask 0040 clear. Its record-5 relation store at D8B4C establishes
  parent 1 with A073/A173. This remains one-hop and cannot point to ID8.
* The original second-side F008 start at BOOT 18BF0 again uses 76/05 and parent
  1. Helper 6's explicit starts for IDs 2/3/5 use 76/06 and parent 4; the known
  dynamic intro/fade starts use 76/05 and parent 1. These future starts broaden
  live IDs during the retained program, not the fixed entry allowlist; their
  relation ownership still terminates at the same manual roots.
* The authored publisher uses 76/02 for ID8 with relation flag clear. The tape
  retains its source prefix, helpers 2/6/13/9 and palette program; it does not
  add FA/FF. The admitted finite graph excludes original FA/FF under the
  existing normal descriptor/mode gates. This exclusion matters: FA/FF operand
  2 can swap whole records 5/9 and repair +26, so admitting it would invalidate
  this narrow proof. See publication-writer-index.md sections 3 and 7.
* Ordinary 77/00 at DDAC4 calls 5EDE0 and 5EE90 over the requested inclusive
  record range; it does not reparent or perform a descendant walk. Helper 9 at
  BOOT 187DD/187E1/187E5 retires 0..0, 2..3 and 8..63. Roots 1/4 survive those
  ranges. Clearing root 0 is not a parent-ownership hazard for the actual 1/4
  setup links. Retirement is not a flush of arbitrary pending work; the exact
  pending-start and retained scheduling obligations remain in force.

The supporting scope is recorded in
`../visual-skip-loaded-script-review/entry-state-and-cps-contract.md`,
`publication-contract.md`, `publication-writer-index.md` and
`audio-resource-lifetime.md` in that same directory, and the authored layout in
`../visual-skip-semantic-script-v1/tape.py`.

## 5. v2 diff review and limits

Reviewed `../visual-skip-semantic-tasks-v2/task_guard.cpp` SHA-256:
`4526f911598dc36d376c90582e2718c5eda57e9f7bbc6f17391c8c7ad5b3d72f`.
Its two relation predicates and exact pending pairs implement sections 1 and 3.
The primary allowlist, secondary refusal, pending count/duplicate/replacement
checks and resource/pool gates are unchanged. It neither masks unknown flags
away nor admits a flag-8 manual root. The reader and its fixed read extents are
unchanged. Runtime integration and live qualification remain separate work.

The v1 README's pending A013/AE11 and parent 0/1 values, and its statement that
both pending constants have input mask 0040 clear, omit the opcode-76 argument
transformations. The raw BOOT operands themselves are correctly quoted there.
Its blanket clear-record-flag-8 condition is superseded only in v2. The old
implementation, tests and documentation remain historical evidence.

An approved saved fixture was statically inspected only to check its relevance:
its task-array pointer differs from the required current D5660 profile. It was
not used to identify the actually rejected record, derive expected bytes, or
justify admission. No current runtime parent, flag or pending entry is claimed
observed by this review.

## 6. Reproducible static verification

Run `python3 public/visual-skip-semantic-runtime-v1/verify_task_relations.py` from
the repository root. It reads and SHA-256 checks BOOT and generated shards
118/119/120/121/159/160/161 before and after analysis. It decodes 261 instruction
anchors/range words and matches 227 available generated opcode comments to
BOOT. Generated branch/jump sites without comments are decoded from the pinned
BOOT; their enclosing generated files are also pinned. It verifies the command
starts, enqueue transformations, setup mapping, direct-reader store ranges,
FE/FF behavior and chain-consumer test anchors. It executes no guest code,
uses no save, and emits JSON only.

Verifier SHA-256:
`9b187441dc75331e82f0273e9be38cfa03f52e55aae2e5107984363a9a46df21`.
The recorded successful output is `task-relation-validation.json`. Its one-hop
result is conditional on the authored gate and the retained-flow argument
above; the decoder is not a complete program or arbitrary alias proof.

BOOT SHA-256:
`2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319`.
All generated-source hashes are embedded in the verifier's `PINS` map, including
the newly relevant task handlers in shard 120 and opcode-76 handlers in 161.
