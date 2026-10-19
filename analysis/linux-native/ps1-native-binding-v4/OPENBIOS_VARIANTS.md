# Finite OpenBIOS caller-code variants

This is static source classification, not a runtime observation or permission to
ignore code mismatches. The entire original code envelope remains checked.
Only three 16-byte windows have two individually SHA-256-pinned alternatives.

## Pinned sources

- Original BOOT: `2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319`
- Bundled OpenBIOS ROM: `fabe498fbf224e4721f12f31b6f5fe0659205e341dc4e5c5f91b9bd1a1011c57`
- Saved generated `OpenBIOS_full.c`: `13c2538e06cdc78303089736e247c12095651a289cedb7386e5217cc6c6069e6`

All three are enforced by `make_source_pins.py`. No generated game or BIOS C is
copied into this public package.

## Exact original transformation

Original game functions in shards 177/178 call BIOS B0/57 with normal return
addresses 8010A61C, 8010BE28, and 8010BEA0. OpenBIOS ELF-symbol seed metadata names
BFC05BB0 `getB0table`; its generated body passes its caller RA to `patch_hook`
at BFC07E84. Thus the first word after each original B0/57 call is the patch
candidate, not arbitrary RAM selected from a matching saved-state value.

`patch_hook` hashes 16 original words using the BFC07DBC `patch_hash` function
and the B0 mask at ROM offset A4FC (`55 A6 C9 FF`). Its table at ROM offset A480
selects these exact handlers:

| Caller | Computed original hash | Original table handler | Name | Replacement word at caller+8 |
|---|---|---|---|---|
| 8010A61C | C29DF18F | BFC080D0 | `_patch_card2#2` | 10000009 |
| 8010BE28 | F803A6A6 | BFC0810C | `_patch_pad#1` | 1000000B |
| 8010BEA0 | CEF165BA | BFC08220 | `_remove_ChgclrPAD#1` | 10000007 |

Each selected execute handler writes caller+8 and zeroes caller+12, returning
1. The shared `patch_hook` continuation at BFC07FDC/BFC07FE0 then zeroes
caller+0/caller+4. The resulting four words are therefore precisely
`[0, 0, listed_branch, 0]`. Other side effects of these BIOS handlers remain
the original runtime/game's responsibility; this binding neither performs nor
reimplements them.

The static patch-hash calculation, unique table match, and exact derived
postimage digest are regenerated and checked, rather than accepting any bytes
seen in a saved state. The parent independently reported that its existing
slot06 static RAM image matches all three derived postimages and that the
40 changed bytes occur only in these three windows.

## Native boundary

The four immutable spans between the windows retain fixed BOOT SHA-256 plus
runtime native/dirty checks. Their total is 824,232 bytes. All input, VM,
result-calculation, selected branch, and commit instruction contracts remain
inside those immutable spans. The three 16-byte windows are SHA-checked at
every relevant callback as either the exact original or exact derived
OpenBIOS form. Unknown changes fail closed.

The patched BIOS-facing helpers are **not** asserted to be native. Their own
existing generated guards and dirty/interpreter fallback remain authoritative.
No broad code/data interval is exempted. Fixed code is checked again immediately
before an armed input action and pending branch choice, so mutable runtime
reference blessing alone cannot authenticate a changed action boundary.

## Cold boot

Initial source pinning waits for a known prompt VM-dispatch candidate. Earlier
unproven boot/input notifications do not permanently determine the source
identity. The candidate still has to pass the input adapter's complete original
menu, CPU frame, script, table, and VM-prefix checks. Subsequent code/native
failure after certification remains sticky for that epoch. Host tests cover
unproven boot followed by a valid prompt and all eight combinations of the
three independently valid patch windows, with unknown-window mutation refusal.
