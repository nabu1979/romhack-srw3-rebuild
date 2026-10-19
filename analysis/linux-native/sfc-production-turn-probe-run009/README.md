# Ordinary turn input probe: run009

Private authored validation summary; no new license grant.

The unchanged v7 pending-menu binary cold-booted with a new private production
root and a copy of the known SYS test card. Ordinary CONTINUE completed with
unchanged Session ring. The map was visibly displayed. A single left cursor
input followed by Circle was intended to open the empty-tile map menu.
The runtime instead terminated with exit 86 at action-dispatch, reason memory.
No map menu screenshot completed; Wait, end turn, manual counter selection and
combat were not reached. The harness failure remains recorded, not accepted.

Static v7 source explains a possible empty-tile boundary: before() treats script
10D9E as candidate start and immediately calls capture(). capture() returns
false if the selected map byte is >=74, including an empty cell, and before()
converts that into Error::memory rather than an absent candidate. The aggregate
error does not identify the exact failed predicate in this run. No new guest
values or diagnostic instrumentation were collected to infer one.

This player-origin candidate is not needed to authorize the separate normal
enemy/manual-counter case. A new narrowly scoped counter-only integration can
remain idle outside its own actual weapon-writer entry while preserving the
original common battle admission fail-stop. That implementation is separate;
this run changes no gate and does not show it working.

Source binary/BOOT/config/SFC hashes and both source card hashes were unchanged.
No original save, PST restore, game-data modification or combat publication was
used. The test root received its ordinary first boot reservation. Private input
controls, runtime log and screenshots are preserved. Another visual trial was
active during part of this run; no performance comparison is valid.
