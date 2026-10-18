# Shared v2 Session native integration

The x86-64 binary 786b936dd2c80732a210d513894d8f027ce116fcc43a5699c4e76af64e04b259
was linked from 39 fresh translation units, 441 reused pinned objects (480 total),
with all 21 previous host objects removed and 265 dependency headers checked.
Protected inputs remained unchanged. No game code or executable is included.

Both fixed modes ran in this same binary with one v2 Session owner. Rifle completed
one battle and original cleanup, normal Save, title CONTINUE, restored map and
responsive unit menu. Saber was selected through the ordinary weapon menu and
completed its first battle and original cleanup, reaching the next ordinary counter
prompt. No second saber battle or saber card roundtrip was attempted.

Each run had exactly one boot, admission, ring publication and causal cleanup,
with zero rejection, unchanged source inputs and normal exit 0. Rifle had one Save
and one load completion, both with the internal whole-ring unchanged assertion.
The only snapshot load was the initial fixture, before admission.

Both quit requests returned the existing busy/frozen response, while subprocess
wait independently observed exit 0 without timeout escalation. That response is
not reported as a successful acknowledgement, nor as proof of a guest freeze.

These are bounded fixed-profile tests. Product cold-boot entropy/persistence,
ordinary campaign dispatch, lethal/unsupported encounters and full SFC UI are
still unfinished. A fixture receipt does not prove arbitrary intervening menu
history. ARM handheld performance and the new v2 ARM build remain untested.

New authored validation notes; no new license grant. Game images, cards, states,
RNG wires and generated game sources remain private.
