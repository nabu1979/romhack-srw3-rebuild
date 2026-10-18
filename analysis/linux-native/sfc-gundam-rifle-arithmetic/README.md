# Gundam rifle declared-input arithmetic

Private prototype, 2026-10-18. No new third-party license grant.

Composes the authenticated rifle source reader, its bounded caller-declared
qualification, SFC growth/core, and one-sided packet. It never treats a successful
subset check as a live battle proof. Both ready flags remain false.

The caller explicitly declares no player critical-halving modifier and no hit
adjustment. Neither absence is silently inferred from the new source metadata.
The known enemy initial role and both mount ranges are checked, but continuity
and current neutral facts remain caller declarations. All machine stages must
be zero; the raw source bases are therefore used once. No weapon upgrade term is
present. Finite ammo qualification is not a resource commit.

Failure preserves RNG/output through local calculation and final publication.
Source allocation exceptions propagate before publication. No guest memory,
new observer, game-state write, checkpoint restore, or ordinary card save occurs.

Private-source tests use authenticated inputs and explicitly hypothetical live
facts; they do not execute a battle. Tests check single-primary draw count and
exact RNG progression, modifier rejections and changed-role rejection. They do
not prove caller capture, the PS1 publication ABI or cleanup. Runtime integration
requires those independently reviewed contracts.

Run: sh public/sfc-gundam-rifle-arithmetic/run_tests.sh ORIGINAL_SFC UI_BOOT
The script changes into its own directory, so use absolute input paths.

The enemy source role contributes critical bit0100 through kernel profile2 and
its explicit direction-specific projection encoding. This is not the full enemy
raw word0140. The bit has no effect on this primary direction but is retained as
a recognized projected input rather than silently replaced by zero.
