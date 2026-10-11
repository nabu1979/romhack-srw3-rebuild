# Representative space terrain contract

The natural battle's terrain boundary is resolved to coefficient semantics: PS1 displayed `宇` slot 3 corresponds to SFC displayed `宇宙` slot 1. PS1 tile 24 is displayed as `宇宙空間`; the four SFC tile classes displayed as `宇宙` all have hit/damage coefficients 100/100. This establishes a coefficient-only semantic consensus. The exact SFC class remains `None` and no cross-version numeric ID equality is assumed.

## API and verification

`terrain_contract.validated_space_contract(ps1_path, sfc_path, *, global_mode_byte, movement_state, tile_id)` verifies the exact source hashes and selected pointer/coefficient facts. It accepts only the investigated global low-nibble mode 9, movement state 1, and PS1 tile 24. It returns PS1 slot 3, SFC slot 1, tile damage/hit 100/100, all four candidate classes, and `sfc_exact_tile_class=None`. Other branches raise `ValueError`.

The coefficient result is explicitly scoped to original SFC scenario 0 / tileset selector 2. The validator decodes only that tileset's 256-byte class lookup, not any tile matrix, and proves every produced raw class is below 64.

All production gates are explicit `ValueError` checks and remain active with `python -O`. Four unit tests pass under normal and optimized Python. Original EXE/ROM and RAM captures were only read; no new game execution, patch, installation, or repository edit occurred.

`evidence(ps1_path,sfc_path)` reproduces `evidence.json`. `sfc_space_factors(robot_ranks=..., pilot_ranks=..., weapon_ranks=...)` accepts already identified SFC five-slot rank arrays only. It computes joint factor `30 + 5*(robot[1]+pilot[1])` and weapon lookup `[0,40,50,60,70,80,90,100][weapon[1]]`. It does not convert PS1 rank values.

## Label and consumer chain

PS1 status template pointer `80034044 -> 80034048`, entry 1 -> `80035241`, contains terrain labels 空/陸/海/宇. Calls at `80099404–80099430` enqueue selectors 2/0/1/3 in that order. Slot 3's consumer `800727D0–80072818` reads robot `+24 >>21` and pilot `+28 >>9`. Original font `80037FA4`, 32 bytes/glyph, confirms the labels, including glyph `50D=宇`.

SFC status template file `1CE47–1CE6B` contains 空/陸/海/宇宙 followed by four numeric fields. Producer `$01C996–01C9BE` emits joint rank sums in decoded-slot order 0/2/3/1. Unit-only producer `$01CAEA–01CB02` repeats that order. Four-bpp wide renderer `$00CBC6` uses font file `80856 + glyph*32 - 1000`; selected glyphs `16C/16D` read 宇/宙. The source font is not included here.

PS1 cursor tile UI `8009AAC0–8009AAF0` reads the same tilemap pointer at `80150CF0`. `8009AD14–8009AD44` queues `FF00|tile`, except a separate tile-11 case. FF dictionary dispatcher `80070F44` uses `[8001B384]=8001B388`; entry 24 resolves `8001B643`. The selected glyphs read 宇宙空間.

SFC map popup producer `$01C63D–01C677` resolves tile to `u8($7ED400+tile)&3F` and queues that class. Template file `1C63D` uses dictionary category 17. Category pointer file `52BC` -> `$06F2DE`. Four entries (24/36/37/38) resolve the same 宇宙 text `$06F3B5`. Their core coefficient pairs at `$009E1B+2*class` are all 100/100. The 64-entry pointer boundary is supported by the first string pointer `$F35E`, exactly 128 bytes after `$F2DE`. Only the selected space string and its matching pointers were inspected for semantic mapping.

## Raw-class high-bit bound

The popup masks classes with `3F`, but combat masks with `FF`. Dictionary label agreement alone therefore would not establish coefficient agreement for raw high-bit aliases. This validator closes that gap for the representative original first scenario:

- Metadata file `30002 &15` is 2; `$01B8AA–01B8B0` writes the selector to `$0E9B`.
- Class producer `$01B92A–01B978` indexes pointer table `$05FAAE`; selector 2 resolves `$05FB1C`, file `2FB1C`.
- Its run-length `(count,value)` stream ends at file `2FB3E` after generating exactly 256 class bytes. Zero count means 256 iterations, with output bounded by the original eight-bit X wrap. Values range 0..49, so no class has bits 6 or 7 set. Classes 24/36/37/38 are present.
- The separate `$01BD99–01BDAB` mutator replaces only class20 using `$01BDB0[12F6&7]`; all eight possible replacements are below64, and it does not alter the four space classes.
- The stream hash and aggregate expanded hash are included in evidence; no stream bytes, full class lookup, or tile matrix are published.

This is a bound for the named original producer and target tileset, not arbitrary corrupted RAM or other tilesets. In particular, SFC tileset3 is distinct; its force-slot1 branch must not be equated with a general space-mode identity.

## Native factors and source fields

For the natural actors robot211/pilot170/map-slot7 and robot224/pilot322/map-slot62, global byte `80150391=29`, active mode9, movement state1, and tile24 select PS1 space slot3.

- Robot slot3 source: static record `+1A &7`, copied into effective robot `+24` bits21..23.
- Pilot slot3 source: static record `+09 &7`, copied into effective pilot `+28` bits9..11.
- Weapon slot3 source: static record `+0B &3`, reordered into effective weapon `+0C` bits6..7.
- Both actors have native robot/pilot space ranks4/4: floor-average4 ->120%.
- Weapons784 (slot2, stage0) and825 (slot1, stage3) have space rank3 ->100%.
- Weapon825 power350+3*50=500; weapon784 power420. These are separate power inputs, not rank conversions.
- The original raw rank-override selector `(u16(raw+2)>>9)&15` is0 for both actors. Their four part bytes at decimal offsets18..21 are also0 in battle23 final RAM. Thus these observed states do not activate those rank overrides.

The exact static record addresses and glyph/source-span hashes are in `evidence.json`. Snapshot field addresses, hashes, and values are in `natural_snapshot_evidence.json`.

Native tile address is `u32(80150CF0)+64*y+x`; state is `(u32(UNIT_WORK)>>27)&3`. The damage/hit byte pair is at `u32(80050E08)+2*tile`, in that order. The SFC pair order is hit/damage. Natural tile24 has native pair100/100.

Native slot selection: state0 outside modes7/8/9 selects2; state0/1 in modes7/8/9 selects3; state1 elsewhere selects1 if the tile-class byte has bit40, otherwise0; states2/3 yield factor0. Weapon selection uses the same branch pattern and two-bit slots. Native joint rating0 vetoes, otherwise floors the average, then maps1/2/3/4 to60/80/100/120. Native weapon ratings0/1/2/3 map0/40/70/100.

Damage applies the defender tile coefficient if state!=0. Hit applies it if state==1 or globalmode==9. Native attacker joint adaptation uses the defender environment when effective weapon+6&3==1, otherwise the attacker's. These distinctions cannot be replaced by unconditional per-side tile lookup.

## Limits

This is a bounded source-derived space mapping, not all-terrain compatibility. The SFC exact class is not identified. Other modes/states/tiles, SFC's fifth decoded slot, pre-attack weapon eligibility, and equivalence of displayed rank letters remain outside the proven mapping. Original font previews and all source binaries stay private.
