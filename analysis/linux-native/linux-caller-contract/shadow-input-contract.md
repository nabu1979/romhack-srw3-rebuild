# Static damage input preparation and shadow constraints

2026-10-18, approved UI input / psxrecomp53a057f. This is static source analysis, not a new observer, live snapshot or integrated SFC calculation. Private generated source and game data are not published.

## Input and record association

8007B598 (private shard128) receives attacker map slot in a0 low7, receiver-position slot in a1 low7, weapon slot in a2 low8. a0 bit80 controls a later half-damage path. a1 bit80 substitutes only the receiver-stat slot with byte UNIT_WORK+8; receiver terrain still uses its original position.

UNIT_WORK=[8013BD28]+0x10*slot; byte+2 chooses ROBOT_WORK=[8013BD34]+0x1E*row. Robot u16+0 is ID, byte+0x10 chooses PILOT_WORK=[8013BD38]+0x0C*row. Pilot+0 is ID, +2 level, +9 morale. These are static contracts, not current observed IDs.

In its 0x408 stack frame, D+10/D+1C0 are attacker/receiver effective robots, D+370/D+3A0 effective pilots. 800B627C/800B3E90 construct them. Effective weapon is attacker robot+0x2C+0x14*slot: +0 ID, +4 PS1 effective power, +6 bit8 attack selector, +6 low2 environment category, +0x0C packed terrain ranks, +0x0E signed PS1 hit modifier. The SFC weapon's hit modifier is an unsigned byte; these values cannot be substituted by position alone.

The weapon-list builder800B81A4 reads 4-byte entries at robot record+0x30: low11 of u16 is ID, high5 is placement slot, zero u16 terminates. Conditional entry bits and weapon-stage conditions affect availability. Effective weapon slot does not establish SFC list order. Builder800B84B8 resolves the self-relative weapon table and adds weapon-upgrade increments; using its power would violate base-only SFC weapon semantics.

## Terrain and SFC conversion limits

Unit coordinates +0/+1 select tile at [80150CF0]+0x40*y+x. Movement is unit u32 bits27..28; global mode is [80150391]&0x0F. PS1 tile damage/hit coefficients come from[80050E08]+2*tile. Category1 uses receiver environment for the attack joint adaptation too. Helper8007BC0C combines effective robot+0x24 and pilot+0x28 ranks.

Historical SFC conversion evidence is limited to mode9/movement1/tile24 space: PS1 rank slot3→SFC slot1, SFC scenario0/tileset2 candidate classes24/36/37/38 all100/100, exact class unresolved. This does not authorize filling every unknown terrain with100. SFC joint and weapon coefficients must be derived from SFC ranks under the selected environment.

## Why existing effective values are not SFC inputs

SFC prepared inputs require SFC pilot attack×10, base weapon scalar×10, armor_raw×10 plus capped pilot defense components, capped accuracy plus intuition, evasion components, unsigned weapon accuracy, size, five resolved terrain coefficients and both morale values. PS1 effective armor and attack bytes are different quantities. The damage routine alone does not establish hit-side accuracy/evasion, size or hit-tile conversion.

PS1 growth800B46C0 sums L−1 byte increments; the existing SFC reference sums L nibble increments with255 cap. Existing LEVEL_BASELINE_REPORT.md establishes that stored and displayed levels agree in both games, without a ±1 conversion: SFC displayed level1 applies the first increment. Thus this is a genuine baseline difference, not an indexing conversion; no evidence labels it an SFC bug. The user's SFC-growth requirement does not justify silently subtracting one to imitate PS1. Complete growth/special-state integration is still unfinished. Effective robot also contains a conditional armor bonus from UNIT_WORK flags. Non-neutral status flags cannot be mapped merely by matching effect names.

8007B598 additionally has HP-difference limits, special zero paths and a10..65000 clamp. The current 800B3E88 generated function returns zero, so its pairwise difference is inert in this input. None of these facts establishes SFC final hit/critical/defense flags.

## Existing builders have writes

800B81A4 clears gp+0x414/+0x3E0/+0x3DC and conditionally stores bytes under[8013BD3C]. Therefore invoking the original damage/builder chain again for a shadow calculation is not a pure read. A later shadow must consume an already-available, typed and validated snapshot or a separately proved side-effect-free preparation path; no such game-connected feed is implemented here.

Still open: current exchange identity and lifetime, full SFC growth integration, mech upgrades/parts, non-neutral effects, all terrain cases, final flags/RNG and sole commit ownership. Static selected-record byte equality remains useful but does not close these live-state contracts.

Sources read, not executed: analysis/sfc-ps1-rules/ps1/REPORT.md; integration/combat-boundary/live-adapter/REPORT_ja.md and terrain-semantics/README.md; sfc/REPORT_ja.md; approved generated shards128/146/147/148; sfc-prepared-input/sfc_prepared_input.cpp.

Growth-level evidence: `analysis/sfc-ps1-rules/integration/LEVEL_BASELINE_REPORT.md`. Historical L8 Amuro fixtures explicitly do not select a campaign initial level; the GM/enemy L2/L4 examples are diagnostic inputs, not a new campaign design choice.
