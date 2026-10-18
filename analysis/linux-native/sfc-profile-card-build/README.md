# Shared Lifetime plus ordinary-card native composition

Private prototype additions; no new third-party license grant.

This second composition keeps the first shared Session binary's main/bootstrap
and one profile_session translation unit. It replaces only the pinned VM shard
122 and adds the two ordinary-card bridge translation units. The input native
binary is 68ec9eab89c5f5180ecbf93ed70ddddbf17fa70d1be5a76f416e605c731d5ad4.
Three O2 objects are compiled, 467 reused, 470 linked. All captured source,
header and original object hashes remain unchanged. The original seam recipe
reverses byte-for-byte and preserves both generated occurrences at each side
of the original VM handler call.

Build result: c7c54b37da56f0566e5a74038c18f8722dbd5846295a5e95c38069285d1e1f04.
The three composition tests pass. Native acceptance also passed: one SFC rifle
battle, two ordinary Saves, No to return to the title, and CONTINUE in the same
process. The original map and unit menu were visually verified, then exit 0.
Host counters remained boot=1, publication=1, completed battle=1, save=2,
load=1; all card callbacks checked ring equality internally.
The first return question was accepted as Yes while correcting the test
controller direction, so the test intentionally performed a second Save
before selecting No. No snapshot was restored after battle admission.

The run harness uses an explicitly selected fixed test ring once at host boot,
a pre-battle fixture and copies of its matching valid reference memory cards.
After battle admission it permits ordinary controls only, with no snapshot
reset or new seed. Enable the strict card bridge explicitly. The acceptance
sequence is one rifle battle, normal Save, choose No to continue playing,
return to the title, then CONTINUE in the same process. Inspect normal map
input and fixed host lifecycle counts; the ring value is never logged.

This is not the product cold-boot policy, full-campaign SFC integration or a
whole-machine restore implementation. Unsupported card and combat routes stop.
Game data, runtime binary, images and saves remain outside the repository.
