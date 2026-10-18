# Narrow rifle runtime: source and current-state obligations

2026-10-18. New authored design for the independently frozen
`sfc-gundam-rifle-owner`. Revisions1/2 have been connected in parent-owned trials but have not completed
a battle; revision3 awaits its separate native validation. It contains no original code, tables, RAM, save payload or new
license grant. Original files and the GM integration are unchanged.

## Source-owned role and neutral resolution

The full SFC and UI BOOT identities are in `source-evidence.json`.

The existing authenticated rifle reader identifies SFC Gundam39/Amuro3 and
Dra-C135/pilot161-or169, and verifies both unit capability bytes are zero.
Amuro's scenario0 roster row at file302E8 selects pilot3, level8 and unit39;
the explicit placement at30314 refers to pilot3. Friendly placement
01AD1B..01AD3F constructs direct-page16 from terrain flags OR00C0 OR a bounded
roster offset/2, saturated at003F. The friendly builder00A567..00A56C copies
that word into1306. The proved terrain return domain is
{0000,0200,0400,0600,0800}; all these words and every bounded roster index
leave0100 clear. Later carrier OR2000 also cannot set0100. Thus the selected
initial friendly role supplies a critical-bit projection0. This proof does
not depend on GM's identity or the SFC placement coordinates.

The enemy's already-authenticated two initial-role candidates retain policy00
and critical-bit projection0100. The complete enemy raw word is not0100;
the projection must use kernel v2's explicitly named encoding. The reader must
never infer these SFC role values from PS1 FB or copy a PS1 word as SFC status.
Current role continuity remains a separate admission requirement.

The primary SFC pre-hit block02DA6C..02DAAF has three supported-domain effects
on working hit: defender capability04 plus its threshold can trigger random
evasion; attacker status1000 can force100; defender status0800 can force0.
Both authenticated unit capability bytes are0. With independently established
neutral current status0 on both sides, none of these effects runs. For this
domain the computed124 is the working hit. This does not license replacing
working hit with core hit in a nonneutral or arbitrary future battle.

The response00-policy/all-mounted-ranges-rejected contract comes from
`sfc-one-sided-packet`; it yields0400 and no secondary draw. FB alone proves
neither that policy nor the SFC response. Original enemy evasion helper E1 and
the original secondary-clear/descriptor completion still belong to the owner
sequence. No B1/P1 is fabricated.

## Current neutral and role guard

The first private trial should require the exact fixed scene/actor tuple,
original role/faction fields, no linked target/pilot/attached-child graph,
no parts, no mech upgrades, no unsupported raw effect bits and the checked
source-prepared neutral domain at every E0/B0/P0/E1 boundary. A complete
PS1 map+8 word0000FFFF contains lower-byte link sentinels and zero upper effect
bits. It is an admissibility condition, not an SFC status word conversion.
The exact pilot/robot records and relevant prepared capability/effect fields
must be bound too. A boolean supplied from an arbitrary caller is insufficient.

No spirit, faction change, support, carrier, transformation or linked-actor
operation may intervene in the phase-bounded test setup. The source role is
an explicit port-owned initial-role rule. This restricted fixture is not a
proof of all possible same-scene role mutations or general campaign mapping.

## Stationary origin: rejected shortcut and remaining boundary

The selected UI actor is8013C13C. Movement preparation800900F8..80090134 saves
that actor's coordinates to8013BFA4/BFA5. Original800933B8..800933E8 reads those
fields when restoring the selected actor's position. This establishes a real
temporary movement-coordinate producer/consumer, but not a persistent
per-actor action-origin record. Another source writer exists at800A4EE8 /
800A4EFC /800A4F08.

In approved slot10 the pair is(15,10), selected actor10 is at(6,20). Therefore
these shared fields are stale or belong to another operation and cannot be
used as this action's stationary proof. Equality with a historical save's
current coordinates would also be insufficient by itself.

The two menu branch tables are distinct:111B1 index2 targets1136A, whose call
11372 pushes11375;11205 index2 targets11282, whose call1128A pushes1128D.
This is source structure only. The complete menu-construction eligibility and
movement lifecycle are not yet proved, so these return addresses are not
named "unmoved" and "moved" merely from ordering or a matching position.

The old normal-flow report did not retain the exact button sequence. It is
preserved as an ordinary-play report, never reconstructed as an input trace.
The replacement is now the independently created fresh-phase fixture described
in `../gundam-fresh-phase-fixture/README.md`, with all64 original host requests
in its `host-controls.json` and private state/images identified by hashes.
The successful final checkpoint is1440063 bytes, SHA256
`21dd4ed2717dbd5fd57b753d870f24a49be46cbcb71a82df229d2bcde0d69fe7`.
The source process went from turn2 through two original GM defense exchanges
to the fresh turn3 map, then unit list, Gundam, attack, rifle and target, with
no movement-menu choice. This exact test history supplies the restricted
stationary origin; it is not a general action-origin producer.

An independent format-only read confirmed the known confirmation wait at
operand11DCB/depth1/return11375, selected10/62, action1/FB, exact actor/row
identities, distance4 in space, HP1500/800, EN100/96, neutral link/effect fields,
zero upgrades and current rifle ammo10. These are checkpoint facts only.
The reader rechecks actual current values at admission and every required
boundary rather than copying them from this save into a battle.

## Required fixture lifetime

For a fixture-bound runtime, checking an environment path or comparing current
coordinates is not enough. A receipt should identify the exact bytes actually
accepted by the ordinary successful restore, a fresh host generation, and
the known confirmation-wait state. Failed loads, another restore, rewind or
reset must invalidate it. The no-input wait and Circle-start path can continue;
Cross/back, movement/menu diversion or unexpected VM ownership must invalidate
the pre-admission receipt. After admission the owner and RNG are one-shot,
save/rewind must be blocked until their separate transaction codec exists,
and any boundary failure is fatal rather than falling back mid-exchange.

The planned adapter owns one authoritative Owner instance. Its binding digest
must be constructed from actual verified source/dependency pins; the pure
Owner's nonzero digest checks do not authenticate arbitrary external values.
Only prospective P0 publication advances the owned RNG. Original HP, EN,
finite-ammo, morale, action-bit and cleanup writers remain responsible for
their changes, with the separate endpoint checks in the frozen owner.

## Revision2: prepared-field writer audit

The preserved revision1 native run002 reached admission under the static-only
configuration, then stopped at its evasion boundary. Static inspection found
two unconditional contradictions in the authored prepared guard. It required
rifle +39 to equal upper range4, although original B865C..B8668 writes source
byte2 low6 there (0). It also required selector bit8 to be0, although
B85E4..B85F8 projects source byte1 bit4 there (1). The source record and writer
prove both errors without reading new guest state. The old generic failure
message cannot establish which check was encountered first or whether further
boundary errors remain.

Here m is the current prepared robot, p the current prepared pilot and
w=m+0x14*selected_mount. All offsets below are hexadecimal; mount1 means w=m+14.
The actual slot1 weapon fields occupy m+40..m+53 and do not alias the next slot.

| Checked field | Original writer / derivation | Fixed-domain obligation |
| --- | --- | --- |
| m+16 current HP | B6470/B6478, live robot row+16 | Equals this admission's current HP |
| m+18 current EN | B6960/B6970, live robot row+18 | Equals this admission's current EN |
| m+1A maximum HP | B65C8..B65DC, unit source+24/+25 | Gundam1500, Dra-C800 |
| m+1C maximum EN | B692C..B6940, unit source+22/+23 | Both100 |
| p+9 morale | B3FD4/B3FDC, live pilot row+9 | Both100 in this profile |
| w+2C weapon ID | B83A4, selected mount word masked07FF | Rifle2, exact mount1 |
| w+32 low2 | B85B4..B85C8, source byte0 >>6 | Context/type0; result bit0 uses its low bit |
| w+32 bit8 | B85E4..B85F8, source byte1 bit4 | Selector1, separate from context |
| w+32 bit9 | B85FC..B8610, source byte1 bit7 | Absorption selector1; opposing capability20 still forbidden |
| w+36 base EN | B8730..B8740, source+0D/+0E little endian | 0 |
| w+39 | B865C..B8668, source byte2 &3F | 0; no range meaning is assigned |
| w+3D lower range | B8750/B8758, source+09 | 1 |
| w+3E upper range | B875C/B8764, source+0A | 4; opposing capability80 still forbidden |

SourceProof now carries these distinct immutable rifle projections from the
fully authenticated record at file1DA39; the current reader compares live
prepared fields to that proof. SFC range qualification remains separate in the
source reader. Neither the current save nor PS1 prepared fields replace it.
The checked flags mask is0303 with expected0300. Other flag bits are not silently
claimed to have been proved by this mask.

Later-writer conditions are material: B8AC4/B8AFC may raise maxima, so current
zero upgrades and absent parts remain required. B8C6C can extend upper range;
the rifle source qualification byte at+10 is0, making the B8820..B8830 skill-range
path ineligible. The existing parts guard excludes B709C's separate extension.
The current exact range comparison also rejects any unexpected extension.
B83E8 affects only flag bits12/13. Later halfword updates at weapon+38 mask and
replace only low-byte pairs, preserving +39.

Tests do not copy the reader's expected constants into the positive fixture:
C++ constructs weapon fields from the actual authenticated record using the
original bit transfers. A separate static Python test decodes and verifies
writer instruction kinds, register operands, source/destination offsets,
shifts and masks, then derives the projections from those instruction fields.
It does not run instructions or an emulator. Old selector0/field39=4 and
independent context, absorption, EN and range mutations fail without advancing
the owner/capture. Actual bridge host-stub tests mutate selected static record
boundaries to confirm source-binding rejection.

Revision2 additionally compares the live selected unit/pilot records and all
mounted weapon records against authenticated BOOT, through the exact next-record
boundaries listed in source-evidence.json. Revision1's relative-table spans
bound the pointers but did not cover these record payloads. This stronger guard
is not a claim of complete transitive data-table auditing. The independent
source SFC arithmetic and existing live/current safety guards remain necessary.

On reader failure, only the already-returned Error enum's fixed name is added
to the existing fixed site/reason text. There are no added guest reads, register
values, addresses, numbers or success logs in this diagnostic change.

## Static-only backend configuration and restore guarantee point

The preserved revision1 run001 stopped at restore-commit with the existing
fixed reason overlay/capture/compiler. Its original game.toml had
runtime.overlay_cache=true (SHA256
0ace8bb38b609453a88359c6e97e650c52e7116187d252b613cd2119aebc041b).
Main maps that flag to deferred_overlay_cache. That worker enables overlay
capture and calls overlay_loader_init; loader initialization sets its active
state even without a registered replacement. PSX_OVERLAY_AUTOCOMPILE_OFF=1
only disables compiler command setup. It does not skip loader initialization
or capture setup, so it cannot satisfy this static-only bridge contract.

The independently copied same-directory game-rifle-static-v1.toml changes only
overlay_cache to false (SHA256
5c7a46622b3054d13ec635fdc381cb32ddbb46916c2835ceaf924cbb53ceac86).
Keeping the same directory preserves all relative paths. In a fresh process
this skips that complete deferred worker: no loader registration/active state,
no overlay native nesting or in-progress overlay call, no automatic capture
and no configured/busy compiler. The actual backend getters remain checked.
Native nesting here counts overlay candidate frames, not ordinary static
compiled-C call depth. Ordinary savestate restore does not restore the host
loader configuration. Thus no source reason exists to weaken or relocate the
restore-commit guarantee point. Run002 passed restore and admission under this
configuration, then revealed the independent prepared-field errors above.
The original configuration, both old runs, binary and prepared002 remain
historical artifacts; revision2 is a separate build candidate.


## Revision3: exact original action-header transition

The preserved revision2 run003 passed source admission and original commit,
then failed at scan-enter with the fixed classification identity. Static
inspection found that the old full-header invariant spans an original writer
that intentionally changes the player's action-ready bit. The log contains
no field values, so this is a source-proved contract contradiction, not a claim
that a particular failed field was dynamically captured.

The exact source route selects the player:82/03/01 at80011F07 reaches
80088524 and stores BFFC into C13C at80088574. The selected actor is10 in this
profile. Later88/0A/11 at80011F3A dispatches through80093498 to8007C064 with
mode1 and C13C. With scenario root+A0 bit3 clear, its original stores at
8007C0F0/F4 set map+4 bit27 and clear header bit26. All other bits are preserved.
The player header changes exactly0F001406→0B001406. The committed map flags
become admission flags OR28000000. These are different words and different bits;
no general complement relation is assumed.

The next88/09/11 at80011F3D reaches80093444→8007BED8. Player map+8 exactlyFFFF
and map+4 bit26 clear take its two no-write branches to the register-restore
epilogue. Neither helper changes enemy identity, positions, rows, faction,
environment, roots, selections, actor actions, pilot IDs or terrain tiles.
The new runtime freshly checks the relevant branch inputs rather than relying
on save-time values. The approved checkpoint's clear bits were checked only as
setup compatibility; they are not substituted for those live checks.

Three already-existing VM notifications become ordered semantic receipts:

1. Operand11F3B, opcode88/sub0A/11, depth2 with stack11375,11E8A: require the
   original pre-action player header, exact committed flags, C13C=10 and current
   neutral branch inputs before the first writer.
2. Operand11F3E, opcode88/sub09/11 under the same caller/prefix: require exactly
   the derived post-action player header/flags and unchanged enemy header/flags,
   C13C=10, and freshly recheck the second helper's no-write branch conditions.
3. Operand11F41, opcode90/sub04/01: require the same exact post-action endpoint
   after that no-write helper, then allow the later original removal scan.

Each receipt requires the original interpreter caller SP/RA and decoded
operand/opcode registers. Missing, reordered or repeated receipts fail. Only
this completed source-owned transition allows the post header during scan and
later cleanup; admission, E0/B0/P0/E1, commit and the first postcommit85 landmark
retain the exact pre header. No mask is applied to an arbitrary current header.
The existing owner digest continues to identify the admitted actor; a separate
receipt records this proved mutable action-state transition. Current pair
identity, graph closure, aliveness and retirement exclusions remain checked.

The original post-scan path preserves header/map+4 through terminal11376:
89/0B and89/0D return6001;82/01/01 changes only801503D8 bit2;51/00 resets menu
state; the nested85/21 and85/1E helpers return5001 into their original08 tails;
11/01 changes only GP+40D. Their relevant native bodies and dispatch entries
are now explicitly included in the bridge's native/static bindings. C13C=10
is needed at the three action receipts, not imposed as a general property of
unrelated future menus.

Host tests independently derive the original writer's masks and bit shift
from authenticated BOOT, then construct only synthetic RAM. They cover every
single-bit change in both headers and map flag words, wrong selected actor,
unsupported scenario/restore branch bits, omitted/order/repeat errors and owner,
receipt-capture and RNG preservation on rejection. Separate static tests check
instruction operands and the taken no-write branch targets. They execute no
guest instructions. The final original scan/pop/terminal contract is unchanged.
