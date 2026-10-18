# Ordinary cold-boot SYS card lifecycle on the production owner

2026-10-18. Newly authored private validation; no new license grant.

Two x86-64 native runs used the production Host and card runtime, with no PST
restore, old fixture Session, injected seed, battle request, or raw guest capture.
Each cold-booted the integrated UI disc, selected CONTINUE, reached the map,
selected the ordinary Save command, chose not to continue, returned to the
colored title, and exited naturally with code 0. Images were visually checked.

Run 1 used a copied generated SYS test card. Run 2 copied the card that run 1
had just saved, so normal cross-process Save/CONTINUE is exercised. Both original
card sources and all executable/game inputs remained unchanged. This is one
known SYS slot/fixture, not arbitrary user-save or campaign compatibility.

Both runs had exactly one completed load and one completed save, zero cancelled
card actions, and an unchanged owned SFC ring across card operations. The same
0700 private host root was reused: generations 1 and 2, entropy requests 1 and 0,
one guest entry each, and zero battle publications/completions. Static decoding
of the two host-owned records confirms that the second reservation exactly
follows the first under the explicit reserve_warmup_plus_one_v1 candidate.
No seed values, card bytes, records, images, or game data are included here.

The boot reservation remains a candidate rather than exact emulation of every
SFC foreground counter tick. Normal battle admission and SFC actor ownership
are still separate work. General play, migration of user saves, ARM runtime,
handheld filesystems, audible output, and a product-ready default are unverified.
The software renderer used SDL dummy display/audio; rendered frames were saved
privately. The debug quit reply incorrectly says `emu busy or frozen`, but each
process exited 0 and emitted its normal process-exit lifecycle. A positive quit
transport acknowledgement is therefore not claimed.

Build: 10 compiled translation units, 458 linked objects, 448 reused, 202 existing
headers unchanged; 31 old fixture host units removed. The four original card
seams are retained at their existing source locations. The binary SHA-256 is
809e540a1c7d1b34d6ac65fe9e6d832bd09f4a5a6cc02f97e4235cb66f0757d8.
Build metadata distinguishes pre-run claims from this actual validation.
