# Run014 diagnosis and the bounded correction

The preserved v1 runtime log reports `input_accept=1`, `confirmed=1`,
`calculation=0`, and `branch_accept=0`. The first printed sequence failure also
contains 14 additional source rejections. Those aggregate counters cannot prove
which notification first discarded the token.

Static evidence establishes two independent v1 contract defects:

1. The player prelude calls the original dynamic scenario script through
   E8/FFF5. Its return changes the live operand to RAM outside the BOOT script
   envelope. v1's source check rejects that operand before the binding sees the
   return. Once source rejection clears the saved call, a subsequent return can
   also produce a secondary sequence rejection.
2. E8/FFF5 performs a genuine VM push. v1 only recognizes 05/06/07 pushes, so
   accepting dynamic source alone would expose another rejection.

The original player route, statically decoded from the pinned BOOT, is:

- 52/00's original 5003 selects opcode 11DFB.
- 61/04, 61/05, 82/01, two 50/01 calls, then 03 to 11E31.
- 05 calls 12779, returning to 11E34; 06 calls 1700A, returning to 11E39.
- 1700A EE/17; 1700C E8/FF0B prepares a scenario-script pointer;
  1700F E8/FFF5 (operand 17010) pushes 17012 and enters that pointer.
- After its ordinary 08 return: 17012 82/01, EE/18, 11/00, then 17019 08.
- D0/02 flag 40 and F0 can bypass calculation. Two subsequent 85/1C calls can
  also select other original paths. Only the original paths that actually reach
  11E4F/89/04 (operand 11E50) are eligible. The host never synthesizes that path.

Original generated source evidence:

- Shard 151, 800C04A8: 800C04CC stores operand+2 at stack[depth];
  800C04E0 stores depth+1; 800C04E8 stores captured [80156488] as operand;
  800C04F0 supplies F000. Original native S0/SP/RA restoration is retained.
- Shard 151, 800C05E0..800C0630: FF0B takes the scenario selector from the
  descriptor at [8013BD3C], uses the original table [8013BD40], and publishes
  the pointer to 80156488. 800697BC resolves a table-relative script entry.
- Shard 122, 80069DE0/80069E40/80069F18 proves the existing 05/06/08 effects.
- Static parsing of existing run014 slot06 and slot10 found every one of the
  1,096 BOOT script blocks unchanged. Slot06's index 0B resolves to 80192844,
  outside 80010000..800547FF. This is fixture evidence, not disc-resource
  provenance and not a universal campaign address contract.

## Replacement contract

The implementation does not need to establish disc provenance for every
unchanged prelude instruction before it can retain a pending input receipt.
It does need to establish the actual owner of the calculation and changed
predicate. Therefore v2 separates these facts:

- `fixed_scripts`: immutable prompt/battle-anchor bytes still match BOOT.
- `LiveScript::pinned`: current operand and live return slots match pinned
  BOOT blocks.
- `LiveScript::external`: a valid RAM script address lies outside that envelope;
  its asset provenance is explicitly unknown. It is never reported as pinned.
- `LiveScript::invalid`: malformed address/depth or changed pinned BOOT bytes.

External live provenance is allowed only while a confirmed request is pending,
or after an already authenticated outer battle exit while awaiting a new prompt.
Post-exit external activity cannot itself open a new prompt; the full live proof
must first return to pinned provenance.
All original guest instructions still run. The binding keeps epoch/root,
original battle prefix, current opcode-to-native-table identity, paired actual
VM calls, SP/RA, callee-saved registers, bounded VM depth and finite stack effects.
Root change, another interactive 51/52/70/05 path, abnormal return, changed
fixed source, unknown stack effect, or ownership loss discards the request.

The only newly supported push is the original E8/FFF5 at operand 80017010,
dispatcher 800C02A8, captured two-byte subcommand FFF5, return slot 80017012,
F000 return, and exact captured target [80156488]. Ordinary 08 pops retain their
existing slot/depth checks. No general E8 stack exception was added.

At calculation admission, the live proof must again be pinned, depth must equal
the token's base, and the base prefix and exact 11E50/89/04 call must agree.
The original result calculation and its normal return precede the one local
D0/02 predicate permission. The action boundary retains its strong original
code rehash and fixed script/table, result-publication, native frame and owner
checks. No dynamic script bytes, VM state, result values, persistent flags, or
CPU registers are written by the binding.

## Diagnostics and test limits

The first discard after an actual local Square acceptance is latched as a
compile-time failure enum. Runtime audit prints only that enum and the existing
fixed counters. It adds no notification site, guest value, address, operand,
script dump, or continuous observer. Coldboot's `source_wait` is not latched as
a token failure. Later cascading errors do not replace the first reason.

Host tests cover both input profiles, finite E8 ownership and mutations,
transparent external prelude with strict calc re-entry, first-failure retention,
source pin failures, and two complete synthetic commit/exit/new-prompt cycles.
They are host state-machine tests, not execution or exhaustive emulation of the
original prelude, all campaign scripts, or all battle outcomes. v2 has not yet
been run in the game.

The parent's separate static check of enemy slot07 found one outer prefix slot
outside BOOT. This v2 does not qualify that initial enemy fixture. Its synthetic
enemy tests cover API/rearm structure with pinned prefixes only; they do not
establish external scene-prefix provenance.
