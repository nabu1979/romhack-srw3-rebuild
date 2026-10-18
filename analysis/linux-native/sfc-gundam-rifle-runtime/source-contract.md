# Narrow rifle runtime: source and current-state obligations

2026-10-18. New authored design for the independently frozen
`sfc-gundam-rifle-owner`. This directory is not a connected or validated game
runtime yet. It contains no original code, tables, RAM, save payload or new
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
